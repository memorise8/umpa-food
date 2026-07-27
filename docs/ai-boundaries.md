# AI boundaries / AI 경계

The current product path is AI-free. There is no OpenAI client, model call,
prompt, background job, or `OPENAI_*` setting consumer in the application.
Leaving `OPENAI_API_KEY` unset produces the same seeded API, deterministic meal
plan, price estimate, shopping list, and test behavior as a configured shell.

The following responsibilities are deliberately deterministic and must remain
server-validated even if an assistant is added later:

- dietary exclusion, unit conversion, budget/slot/lock constraints, and plan
  feasibility;
- pantry mutation, package rounding, price provenance, idempotency, and
  purchase recording;
- authorization and household ownership;
- API response schemas and persisted data invariants.

Any future AI adapter belongs server-side behind a typed interface. It may
suggest explainable text or ranked candidates, but it must not directly write a
meal plan, pantry item, price observation, shopping list, or purchase. The
deterministic service must validate and persist the final action, preserve a
no-key fallback, bound request data, redact logs, and keep provider keys out of
Expo public variables and client bundles. AI output is untrusted input, not a
policy or source of truth.

`OPENAI_API_KEY` and `OPENAI_MODEL` in `.env.example` are reserved placeholders
only. Their presence is not evidence of an implemented integration or approval
to send household data to a provider.
