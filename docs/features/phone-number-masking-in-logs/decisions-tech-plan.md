# Tech plan decisions log

## Decisions

A running log of the decisions that shaped the technical plan, newest session at the bottom, one paragraph each, so a later session does not re-argue something settled and the reasoning survives a rewrite. Requirements-level decisions live in decisions-prd.md.

### 2026-12-11 — technical plan

**The helper is a single-pass character walk with no regex or library.** The PRD forbids new dependencies and cuts phone validation, so a phone library lost. A regex lookahead lost on readability. The cost is a few more lines (ADR-1).

**Empty or None input returns an empty string.** This inherits the PRD decision accepted by ftest-admin-1797004959@example.com. Raising lost because logging must never crash a call. The cost is that a caller passing None is hidden (ADR-2).

**No monitoring; a manual search at release.** ftest-admin-1797004959@example.com chose "No monitoring; manual search at release". The helper has no runtime service. OpenTelemetry into CloudWatch lost because it adds machinery for a pure function.

**Non-string input is converted with `str()` then masked.** ftest-admin-1797004959@example.com chose this over returning an empty string or raising TypeError. Returning "" would hide a value that may hold a number; raising could crash a live call (ADR-1).

**Only ASCII digits 0-9 are masked.** ftest-admin-1797004959@example.com chose this over masking all Unicode digits. The cost is that non-ASCII digits stay visible (ADR-1).

**New log calls are guarded by a review checklist item.** ftest-admin-1797004959@example.com chose a checklist item over accepting the risk. A log filter stays out of scope per the PRD. The cost is that a human check can be missed.
