# Roadmap / 다음 단계

This is a direction list, not a claim that these capabilities already exist or
are scheduled for a particular release.

1. **Close the local demo loop.** Keep API, Web, and Android manual scenarios
   reproducible; add device-level Android evidence before describing Android as
   release-ready.
2. **Harden the deterministic core.** Extend coverage around migration,
   rounding, idempotency, errors, and solver fallback as product rules evolve.
3. **Add an authenticated storage seam.** Only after a tested PostgreSQL engine
   path and identity model exist, introduce household authorization and RLS;
   SQLite local development remains a separate supported path.
4. **Add carefully bounded integrations.** External price observations or an
   AI assistant require source provenance, review/confirmation, no-key fallback,
   and privacy/security review. A retailer browser extension is separately
   scoped by [Coupang extension safety](coupang-extension.md).
5. **Prepare delivery deliberately.** Production deployment, observability,
   backup/recovery, mobile packaging, and store distribution require their own
   operational and security acceptance criteria.

Current hard boundaries are recorded in [development status](development-status.md),
[AI boundaries](ai-boundaries.md), and [data model](data-model.md). No item in
this roadmap enables an external service, order, payment, or production release
by itself.
