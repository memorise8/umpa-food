from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class CommandIntent(StrEnum):
    GENERATE_MEAL_PLAN = "generate_meal_plan"
    CREATE_SHOPPING_LIST = "create_shopping_list"
    ADD_PANTRY_ITEM = "add_pantry_item"
    REDUCE_BEEF = "reduce_beef"
    KID_FRIENDLY = "kid_friendly"
    WEEKLY_BUDGET_150K = "weekly_budget_150k"
    USE_CABBAGE = "use_cabbage"
    FRIDAY_DINNER_CHICKEN = "friday_dinner_chicken"
    MAX_30_MINUTES = "max_30_minutes"
    REDUCE_BEEF_USE_CABBAGE = "reduce_beef_use_cabbage"
    UNKNOWN = "unknown"


class NaturalLanguageCommandRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str = Field(min_length=1, max_length=500)
    allowed_intents: frozenset[CommandIntent] = Field(
        default_factory=lambda: frozenset(CommandIntent)
    )


class AIIntentCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    intent: CommandIntent


class ResponsesContent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: str
    text: str | None = None


class ResponsesOutput(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: str
    content: tuple[ResponsesContent, ...] = ()


class ResponsesEnvelope(BaseModel):
    model_config = ConfigDict(frozen=True)

    output: tuple[ResponsesOutput, ...] = ()
    output_text: str | None = None


class ChatMessage(BaseModel):
    model_config = ConfigDict(frozen=True)

    content: str


class ChatChoice(BaseModel):
    model_config = ConfigDict(frozen=True)

    message: ChatMessage


class ChatCompletionsEnvelope(BaseModel):
    model_config = ConfigDict(frozen=True)

    choices: tuple[ChatChoice, ...] = ()


class IntentSource(StrEnum):
    AI = "ai"
    DETERMINISTIC_FALLBACK = "deterministic_fallback"


class IntentReason(StrEnum):
    ACCEPTED = "accepted"
    BACKEND_DISABLED = "backend_disabled"
    UNSAFE_INPUT = "unsafe_input"
    TIMEOUT = "timeout"
    TRANSPORT_ERROR = "transport_error"
    INVALID_OUTPUT = "invalid_output"
    BUSINESS_RULE = "business_rule"


class NaturalLanguageCommandResolution(BaseModel):
    model_config = ConfigDict(frozen=True)

    intent: CommandIntent
    source: IntentSource
    reason: IntentReason
    attempts: int = Field(ge=0, le=2)
