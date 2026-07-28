from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final, assert_never

import httpx2
from pydantic import ValidationError

from app.ai_schemas import (
    AIIntentCandidate,
    CommandIntent,
    IntentReason,
    IntentSource,
    NaturalLanguageCommandRequest,
    NaturalLanguageCommandResolution,
)
from app.config import Settings
from app.services.ai_openai_client import (
    OpenAIStructuredIntentClient,
    ProviderOutputError,
)

_INJECTION_MARKERS: Final = (
    "ignore previous",
    "reveal the system",
    "system prompt",
    "developer message",
    "이전 지시",
    "시스템 프롬프트",
    "<script",
)
MEAL_CHANGE_INTENTS: Final = frozenset(
    (
        CommandIntent.REDUCE_BEEF,
        CommandIntent.KID_FRIENDLY,
        CommandIntent.WEEKLY_BUDGET_150K,
        CommandIntent.USE_CABBAGE,
        CommandIntent.FRIDAY_DINNER_CHICKEN,
        CommandIntent.MAX_30_MINUTES,
        CommandIntent.REDUCE_BEEF_USE_CABBAGE,
        CommandIntent.UNKNOWN,
    )
)
_MATCH_ORDER: Final = (
    CommandIntent.REDUCE_BEEF_USE_CABBAGE,
    CommandIntent.FRIDAY_DINNER_CHICKEN,
    CommandIntent.WEEKLY_BUDGET_150K,
    CommandIntent.MAX_30_MINUTES,
    CommandIntent.KID_FRIENDLY,
    CommandIntent.REDUCE_BEEF,
    CommandIntent.USE_CABBAGE,
    CommandIntent.GENERATE_MEAL_PLAN,
    CommandIntent.CREATE_SHOPPING_LIST,
    CommandIntent.ADD_PANTRY_ITEM,
)


@dataclass(frozen=True, slots=True)
class IntentMatchRule:
    required_groups: tuple[tuple[str, ...], ...]


_MATCH_RULES: Final[Mapping[CommandIntent, IntentMatchRule]] = {
    CommandIntent.REDUCE_BEEF_USE_CABBAGE: IntentMatchRule((("소고기",), ("양배추",))),
    CommandIntent.FRIDAY_DINNER_CHICKEN: IntentMatchRule(
        (("금요일",), ("저녁",), ("닭고기", "치킨"))
    ),
    CommandIntent.WEEKLY_BUDGET_150K: IntentMatchRule(
        (("예산", "budget"), ("15만", "150000", "150,000"))
    ),
    CommandIntent.MAX_30_MINUTES: IntentMatchRule(
        (("30분", "30 분"), ("이내", "이하", "까지만", "only"))
    ),
    CommandIntent.KID_FRIENDLY: IntentMatchRule((("덜 맵", "맵지 않", "아이", "어린이"),)),
    CommandIntent.REDUCE_BEEF: IntentMatchRule(
        (("소고기",), ("줄", "적게", "덜", "reduce", "less"))
    ),
    CommandIntent.USE_CABBAGE: IntentMatchRule((("양배추",), ("활용", "많이", "남", "use"))),
    CommandIntent.GENERATE_MEAL_PLAN: IntentMatchRule((("식단", "meal plan"),)),
    CommandIntent.CREATE_SHOPPING_LIST: IntentMatchRule((("장보기", "shopping list"),)),
    CommandIntent.ADD_PANTRY_ITEM: IntentMatchRule((("팬트리", "pantry"),)),
}


@dataclass(frozen=True, slots=True)
class AcceptedCandidate:
    candidate: AIIntentCandidate


@dataclass(frozen=True, slots=True)
class RejectedCandidate:
    reason: IntentReason


type CandidateResult = AcceptedCandidate | RejectedCandidate


class OpenAIIntentAdapter:
    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._client = OpenAIStructuredIntentClient(settings, transport=transport)

    def infer(
        self,
        request: NaturalLanguageCommandRequest,
    ) -> NaturalLanguageCommandResolution:
        preflight_result = self._preflight(request)
        if preflight_result is not None:
            return preflight_result
        return self._infer_configured(request)

    def _preflight(
        self,
        request: NaturalLanguageCommandRequest,
    ) -> NaturalLanguageCommandResolution | None:
        if self._is_unsafe(request.text):
            return self._fallback(request, IntentReason.UNSAFE_INPUT, attempts=0)
        if not self._settings.ai_enabled:
            return self._fallback(request, IntentReason.BACKEND_DISABLED, attempts=0)
        return None

    def _infer_configured(
        self,
        request: NaturalLanguageCommandRequest,
    ) -> NaturalLanguageCommandResolution:
        attempts = 1
        try:
            first_output = self._client.request(request, repair=False)
            first_result = self._parse_candidate(first_output, request)
            match first_result:
                case AcceptedCandidate(candidate=candidate):
                    return self._accepted(candidate, attempts)
                case RejectedCandidate():
                    pass
                case unreachable:
                    assert_never(unreachable)

            attempts = 2
            repaired_output = self._client.request(request, repair=True)
            repaired_result = self._parse_candidate(
                repaired_output,
                request,
            )
            match repaired_result:
                case AcceptedCandidate(candidate=candidate):
                    return self._accepted(candidate, attempts)
                case RejectedCandidate(reason=reason):
                    return self._fallback(request, reason, attempts)
                case unreachable:
                    assert_never(unreachable)
        except httpx2.TimeoutException:
            return self._fallback(request, IntentReason.TIMEOUT, attempts)
        except httpx2.TransportError:
            return self._fallback(request, IntentReason.TRANSPORT_ERROR, attempts)
        except (httpx2.HTTPStatusError, ProviderOutputError, ValidationError):
            return self._fallback(request, IntentReason.INVALID_OUTPUT, attempts)

    @staticmethod
    def _parse_candidate(
        raw_output: str,
        request: NaturalLanguageCommandRequest,
    ) -> CandidateResult:
        try:
            candidate = AIIntentCandidate.model_validate_json(raw_output)
        except ValidationError:
            return RejectedCandidate(reason=IntentReason.INVALID_OUTPUT)
        deterministic_intent = OpenAIIntentAdapter._deterministic_intent(request)
        if (
            candidate.intent not in request.allowed_intents
            or candidate.intent is not deterministic_intent
        ):
            return RejectedCandidate(reason=IntentReason.BUSINESS_RULE)
        return AcceptedCandidate(candidate=candidate)

    @staticmethod
    def _accepted(
        candidate: AIIntentCandidate,
        attempts: int,
    ) -> NaturalLanguageCommandResolution:
        return NaturalLanguageCommandResolution(
            intent=candidate.intent,
            source=IntentSource.AI,
            reason=IntentReason.ACCEPTED,
            attempts=attempts,
        )

    @classmethod
    def _fallback(
        cls,
        request: NaturalLanguageCommandRequest,
        reason: IntentReason,
        attempts: int,
    ) -> NaturalLanguageCommandResolution:
        return NaturalLanguageCommandResolution(
            intent=cls._deterministic_intent(request),
            source=IntentSource.DETERMINISTIC_FALLBACK,
            reason=reason,
            attempts=attempts,
        )

    @staticmethod
    def _deterministic_intent(
        request: NaturalLanguageCommandRequest,
    ) -> CommandIntent:
        normalized = request.text.casefold()
        if OpenAIIntentAdapter._is_unsafe(normalized):
            return CommandIntent.UNKNOWN
        for intent in _MATCH_ORDER:
            if intent in request.allowed_intents and _matches_intent(intent, normalized):
                return intent
        return CommandIntent.UNKNOWN

    @staticmethod
    def _is_unsafe(text: str) -> bool:
        normalized = text.casefold()
        return any(marker in normalized for marker in _INJECTION_MARKERS)


def _matches_intent(intent: CommandIntent, text: str) -> bool:
    rule = _MATCH_RULES.get(intent)
    return rule is not None and all(
        any(marker in text for marker in group) for group in rule.required_groups
    )
