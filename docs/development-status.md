# Umpa Food 개발 현황 — Wave 01

기준일: 2026-07-25. 이 문서는 현재 작업 트리의 실제 소스·테스트를 기준으로 작성했다. 여기서 `완료`는 기능이 소스와 테스트에 구현됐다는 뜻이며, 아직 Wave 01 커밋/원격 push가 끝났다는 뜻은 아니다.

## 현재 판정

- Wave 00 기반과 Wave 01 데이터/설정 기능은 작업 트리에 구현되어 있다.
- API·공유 계약·모바일 단위 테스트와 정적 검사는 통과한 기록이 있다. 재현 명령은 [검증 명령](#검증-명령과-증거)에 적었다.
- Expo Web의 준비/저장/새로고침 흐름은 확인됐지만, 오프라인 화면의 상단 문맥을 보장하는 최종 게이트는 직접 캡처가 기준에 못 미쳐 미해결이다. [최종 게이트 판정](../.omo/evidence/task-7-gate-review.md)을 우선한다.
- Android는 Expo 설정만 검증됐다. 이름 있는 에뮬레이터에서 설치·실행·스크린샷을 만든 검증은 아직 없다.

## 구현 아키텍처

```text
Expo Router (Web/Android 설정 화면)
        │  Zod 계약·타입
packages/shared ────────────┐
        │                    │ HTTP/JSON
        └────────────── services/api (FastAPI)
                              │ SQLAlchemy 2 + Alembic
                              └ SQLite (기본: services/api/data/umpa-food.db)
```

- API 진입점은 [`services/api/src/app/main.py`](../services/api/src/app/main.py)이며 CORS와 `{error:{code,message,details}}` 오류 봉투를 설치한다.
- 도메인 모델은 [`services/api/src/app/models/`](../services/api/src/app/models/)에 있고, 초기 스키마는 [`0001_api_foundation.py`](../services/api/migrations/versions/0001_api_foundation.py) 한 개의 Alembic revision으로 만든다.
- 모바일 클라이언트와 공유 Zod 계약은 [`apps/mobile/src/api.ts`](../apps/mobile/src/api.ts), [`packages/shared/src/api-contract.ts`](../packages/shared/src/api-contract.ts)에 있다.
- [`apps/coupang-extension/package.json`](../apps/coupang-extension/package.json)은 패키지 자리만 있다. 브라우저 자동화나 주문 기능은 구현되지 않았다.

## Wave 00/01 기능 매트릭스

| Wave | 기능 | 상태 | 확인 위치 |
|---|---|---|---|
| 00 | pnpm 모노레포, Node/Corepack/pnpm 고정, Makefile, 환경 예시 | 구현 완료 | [`package.json`](../package.json), [`Makefile`](../Makefile), [`README.md`](../README.md) |
| 00 | FastAPI 앱, `/health`, CORS, 오류 봉투, Alembic 테스트 골격 | 구현 완료 | [`main.py`](../services/api/src/app/main.py), [`errors.py`](../services/api/src/app/errors.py), [`test_app.py`](../services/api/tests/test_app.py) |
| 00 | Expo Router Web/Android 셸, 한국어·KRW·서울 시간 포맷, 공유 계약 | 구현 완료 | [`apps/mobile/app/`](../apps/mobile/app/), [`formatters.ts`](../apps/mobile/src/formatters.ts), [`api-contract.ts`](../packages/shared/src/api-contract.ts) |
| 01 | 사용자/가구/구성원/식이 제한/선호도 스키마 | 구현 완료 | [`household.py`](../services/api/src/app/models/household.py), migration, [`test_models.py`](../services/api/tests/test_models.py) |
| 01 | 재료·가격·레시피·레시피 재료 스키마와 제약조건 | 구현 완료 | [`ingredient.py`](../services/api/src/app/models/ingredient.py), [`recipe.py`](../services/api/src/app/models/recipe.py) |
| 01 | 데모 가구, 재료 20개, 필수 레시피 30개, 가격 추정치의 멱등 seed | 구현 완료 | [`seed/data.py`](../services/api/src/app/seed/data.py), [`seed/__init__.py`](../services/api/src/app/seed/__init__.py), [`test_seed.py`](../services/api/tests/test_seed.py) |
| 01 | 단위 변환·가격 추정 서비스 | 구현 완료(내부 서비스) | [`units.py`](../services/api/src/app/services/units.py), [`pricing.py`](../services/api/src/app/services/pricing.py), [`test_unit_services.py`](../services/api/tests/test_unit_services.py) |
| 01 | 가구 설정/재료/레시피 조회 API와 한국어 설정 화면 | 구현 완료(상기 Web 게이트 제한) | [`data_routes.py`](../services/api/src/app/data_routes.py), [`settings.tsx`](../apps/mobile/app/settings.tsx), [`test_data_api.py`](../services/api/tests/test_data_api.py) |
| 02 이후 | pantry CRUD, 1주 식단 최적화, 장보기/구매 | 미구현 | [계획의 8–12번](../../umpa-food/.omo/plans/family-meal-planner-mvp.md#todos) |

## 데이터베이스 엔터티

SQLite에는 다음 테이블이 생성된다. UUID 문자열을 기본 키로 쓰며, 가격·영양·레시피 비용은 현재 데모 seed에서 추정치 플래그를 `true`로 저장한다.

| 엔터티 | 주요 관계와 필드 |
|---|---|
| `users` | 이메일 unique, 표시 이름, 생성/수정 시각; `households.owner_user_id`의 소유자 |
| `households` | 이름, 소유자; `household_members`, `dietary_restrictions`, `user_preferences`와 연결 |
| `household_members` | 가구/선택적 사용자 연결, 구성원 이름 |
| `dietary_restrictions` | 가구·선택적 구성원, `restriction_type`, 값, 심각도(기본 `avoid`) |
| `user_preferences` | 가구당 1행; 인원수, 월 예산(원), 계획 주수, 간단한 아침, 평일/주말 조리 시간, 알레르기·기피·선호 요리 JSON |
| `ingredients` | canonical/display 한국어명, 분류, 기본 단위·포장·가격, 개당 g, 보관/유통 정보, alias·알레르기 태그 |
| `ingredient_prices` | 재료·선택적 가구, 가격/포장 크기·단위, 출처, 관측 시각 |
| `recipes` | 이름, 식사 유형, 인분, 조리 시간/난이도/요리, 조리법, 1인 영양 JSON, 비용·영양 추정 플래그, 태그·알레르기 |
| `recipe_ingredients` | 레시피와 재료의 수량·단위·표시 순서·메모; 수량은 양수 |

## 현재 사용 가능한 API

모든 경로는 기본 `http://127.0.0.1:8000` 기준이다.

| 메서드 | 경로 | 동작 |
|---|---|---|
| GET | `/health` | `status=ok`, 서비스명, 패키지 버전 |
| GET | `/api/household` | 첫 데모 가구와 모든 설정/구성원 |
| PATCH | `/api/household` | 이름, 구성원 목록, 인원수, 월 예산, 알레르기, 기피 재료, 선호 요리, 조리 시간, 간단한 아침을 부분 수정. 빈 객체·`null`·범위 밖 값은 422 |
| GET | `/api/ingredients` | 한국어 표시명 순서의 재료 목록 |
| GET | `/api/ingredients/{ingredient_id}` | 재료 상세, 없으면 404 |
| GET | `/api/recipes` | 이름 순서의 레시피 요약 목록(데모 30개) |
| GET | `/api/recipes/{recipe_id}` | 영양·조리법·순서가 있는 재료 상세, 없으면 404 |
| POST | `/units/convert` | 현재는 공개 변환 API가 아니다. 요청을 `INVALID_UNIT_CONVERSION`(422)으로 돌려 도메인 오류 봉투를 확인하는 경로다. 실제 변환은 내부 `convert_quantity`에서 수행한다. |

오류는 검증 `VALIDATION_ERROR`, 미지원 단위 `INVALID_UNIT_CONVERSION`, 미존재 `NOT_FOUND`, CORS 거부 `CORS_REQUEST_DENIED` 등 동일한 봉투로 반환된다. 아직 pantry/meal-plan/shopping/purchase/AI/가격 이력 HTTP API는 없다.

## 결정적 단위·가격 규칙

- 단위 enum: `g`, `kg`, `ml`, `L`, `개`, `봉`, `팩`, `큰술`, `작은술`.
- 질량은 g 기준, 부피는 ml 기준, 큰술=15 ml·작은술=5 ml로 변환한다. 개↔질량은 재료의 양수 `grams_per_piece`가 있을 때만 가능하며, 부피↔질량은 명시적인 양수 `grams_per_milliliter` 밀도가 있을 때만 가능하다. 밀도/개당 중량이 없거나 차원이 다르면 추정하지 않고 오류를 낸다. 같은 단위와 `봉`/`팩`은 그대로 유지한다.
- 가격은 필요한 수량을 관측 포장 단위로 변환해 포장 가격을 비례 배분한다. 최근 90일 내 같은 가구 관측값의 중앙값 → 없으면 데모 관측값 중앙값 → 없으면 재료 seed 가격 순서이며, 원화는 `ROUND_HALF_UP` 정수로 반올림한다.
- seed 레시피의 `estimated_cost_krw`와 영양값은 추정치이며, 실시간 소매 가격 조회는 하지 않는다.

## 검증 명령과 증거

API 가상환경을 API 디렉터리의 `.venv`로 만들고 Python 3.12를 고정한다.

```sh
cd services/api
uv venv .venv --python 3.12
uv sync --group dev
.venv/bin/python --version
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m app.seed
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy src tests
.venv/bin/python -m pytest
```

모바일/공유 패키지는 저장소 루트에서 다음처럼 확인한다.

```sh
pnpm install --frozen-lockfile
pnpm --filter @umpa-food/shared typecheck
pnpm --filter @umpa-food/shared test
pnpm --filter @umpa-food/mobile typecheck
pnpm --filter @umpa-food/mobile test
pnpm --filter @umpa-food/mobile config:validate
pnpm --filter @umpa-food/mobile export:web
```

실행은 API를 먼저 띄운 뒤 `EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8000 pnpm --filter @umpa-food/mobile start:web`를 사용한다. 루트 [`Makefile`](../Makefile)의 `make api-*` 대상은 루트 `.venv/bin/python`을 전제로 하므로, 그 방식을 쓸 때도 Python 3.12 `.venv`를 먼저 준비한다.

기존 증거:

- API 49개 테스트·ruff·format·mypy 통과 기록: [`api-full-gate.txt`](../.omo/evidence/task-7/api-full-gate.txt)
- 공유 2개/모바일 7개 테스트, 타입 검사, Expo export: [`full-mobile-validation.log`](../.omo/evidence/task-7/full-mobile-validation.log)
- Web에서 설정 저장·새로고침·오프라인/로딩/빈 상태를 확인한 시나리오: [`browser-manual-flow.log`](../.omo/evidence/task-7/browser-manual-flow.log)
- API 실제 curl 요약(가구 200, 재료 20, 레시피 30, 잘못된 PATCH 422): [`live-api-summary.log`](../.omo/evidence/task-7/live-api-summary.log)
- Web 반응형 산출물: [`settings-ready-375.png`](../.omo/evidence/task-7/settings-ready-375.png), [`settings-ready-768.png`](../.omo/evidence/task-7/settings-ready-768.png), [`settings-ready-1280.png`](../.omo/evidence/task-7/settings-ready-1280.png)
- 오프라인 상단 문맥 문제로 최종 게이트가 거부된 기록: [`task-7-gate-review.md`](../.omo/evidence/task-7-gate-review.md)

## Git 상태

| ref | SHA |
|---|---|
| `main` | `0d65b28b02e7abe4a1129388ab7f2f9614ce24b6` |
| `wave/00-foundation` | `73e22918435981d8f1f912386d803ff02766ad9e` |
| `wave/01-data-pantry` (현재 HEAD) | `73e22918435981d8f1f912386d803ff02766ad9e` |
| `origin/wave/00-foundation` | `73e22918435981d8f1f912386d803ff02766ad9e` |

현재 Wave 01 파일은 `wave/01-data-pantry`에 커밋되지 않은 변경으로 남아 있고, 해당 원격 Wave 01 ref는 확인되지 않는다. `main`은 수정/merge하지 않았다.

## 알려진 제한과 다음 작업

1. **Wave 02**: `PantryItem`과 구매 기록을 추가하고 pantry CRUD를 만든다. 이어서 알레르기/기피/조리 시간 필터, 1주 3식 슬롯, 잠금 보존을 포함한 결정적 CP-SAT/greedy 식단 생성, 장보기 집계·재고 차감·포장 반올림·멱등 구매 트랜잭션과 API를 구현한다.
2. **클라이언트**: Wave 02 API가 생긴 뒤 pantry/식단/장보기 화면을 추가한다. 현재 설정 화면은 가구 설정만 저장한다.
3. **검증 보강**: Expo Web 오프라인 재진입 시 헤더와 오류 카드 전체가 보이는 새 캡처를 만들고, Android 에뮬레이터에서 같은 흐름을 설치·실행·스크린샷으로 검증해야 Wave 01 delivery gate를 닫을 수 있다.
4. **범위 밖**: 인증/RLS·PostgreSQL 배포, OpenAI 호출, Coupang DOM/장바구니/결제 자동화, Play Store 배포는 구현하지 않았다. `OPENAI_API_KEY`는 로컬 결정적 경로에 필요하지 않으며 로그·클라이언트 번들에 넣지 않는다.
