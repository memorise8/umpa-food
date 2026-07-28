# AI boundaries / AI 경계

The product core remains deterministic. A server-only adapter can classify a
bounded natural-language command into an allowlisted intent, but it cannot
write product state. Leaving `OPENAI_BASE_URL` unset disables provider calls
without changing the seeded API, meal plan, price estimate, shopping list, or
test behavior.

The following responsibilities are deliberately deterministic and must remain
server-validated even if an assistant is added later:

- dietary exclusion, unit conversion, budget/slot/lock constraints, and plan
  feasibility;
- pantry mutation, package rounding, price provenance, idempotency, and
  purchase recording;
- authorization and household ownership;
- API response schemas and persisted data invariants.

The adapter uses the Responses API strict JSON Schema format first. An
OpenAI-compatible backend that rejects that endpoint may use Chat Completions
with the same strict schema. Pydantic validates every candidate, the current
allowlist applies business-state validation, and at most one schema repair is
attempted before a deterministic rule fallback. Timeouts and transport failures
also fall back without exposing provider details.

The adapter never persists raw provider output and emits no prompt, response,
key, or personal-data logs. Provider configuration stays server-side through
`OPENAI_BASE_URL`, `OPENAI_MODEL`, optional `OPENAI_API_KEY`, and a bounded
`OPENAI_TIMEOUT_SECONDS`. A no-key local service is enabled by a configured base
URL and model. A configured `0.0.0.0` host is documented as supplied but is
normalized to `127.0.0.1` for the client connection.

AI output remains untrusted input, not policy or a source of truth. A
deterministic service must validate any later action and remain the only layer
that persists a meal plan, pantry item, price observation, shopping list, or
purchase. Provider settings must never appear in Expo public variables or
client bundles.
