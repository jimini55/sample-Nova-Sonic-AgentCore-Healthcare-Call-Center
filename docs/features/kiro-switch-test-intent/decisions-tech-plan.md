# Decisions — Phone number masking helper (technical plan)

A running log of the decisions that shaped the technical plan, newest session at the bottom, one paragraph each, so a later session does not re-argue something settled and the reasoning survives a rewrite. Where a decision reverses an earlier one, the reversal says so. Requirements-level decisions live in decisions-prd.md.

## Decisions

### 2026-12-11 — technical plan

**The plan keeps the PRD's scope, even though the code shows no log line that logs a phone number today.** Reading the checkout at commit 0fa6942, every `logger` call in `backend/` logs a fixed string, a count, a region, or an id, and `Phone` appears only in `infrastructure/scripts/seed_data.py`. That supports the PRD's own warning that the problem is a hypothesis. The plan did not use it to reverse the decision to proceed, which ftest-admin-1797004959@example.com made ("Proceed, and record it as a known gap"), and it did not add call-site edits, which the team put out of scope. The alternative, widening v1 to add the helper to future call sites or a lint check, lost because the team chose a small change. The cost is that the helper guards future log lines only.

**Proposed, pending team confirmation: the helper is a plain function, not a Strands agent tool, and `backend/tools/__init__.py` stays unchanged (ADR-2).** The PRD fixes the path `backend/tools/phone_mask.py`, and every other file there is a `@tool` registered in `get_all_tools()`. Registering the helper would give the model a callable it was never asked to have, and re-exporting it would change a package whose docstring and `__all__` describe the 7 agent tools. The cost is that callers import from `tools.phone_mask`, which loads the whole `tools` package.

**Proposed, pending team confirmation: every Unicode decimal digit counts as a digit, not only `0-9`.** The PRD says no input may show more than its last 4 digits. A `[0-9]`-only rule would leak numbers written in other scripts, so the stricter rule wins even though it is slightly less obvious to read. This follows from the PRD's no-leak rule, and the team has not discussed it.

**Monitoring is none.** The helper is a pure function with no process or request of its own. ftest-admin-1797004959@example.com chose "No monitoring for this helper" over "OpenTelemetry into CloudWatch". The alternative lost because a metric on each call adds instrumentation the PRD does not ask for, and no alarm on it would be worth setting. Section 16 has no OPS requirements and is marked `confirmed: true`.

**Non-string input is converted with `str()` and masked like text; an empty string comes back only if conversion fails (ADR-1).** The PRD said a non-string value must not raise and must show at most 4 digits, but not what comes back. ftest-admin-1797004959@example.com chose "Convert with str() and mask it like text; return an empty string only if conversion fails". Returning an empty string for every non-string value lost because an integer phone number would log as blank, which hides that a number was present. A fixed placeholder lost because it adds a second output format. The cost is that a float such as 5551234567.0 logs as `*******567.0`, and a guard around `str()` needs a broad exception catch.

**The change adds only the helper and its tests, with no line in `CONTRIBUTING.md` or the README.** The PRD lists unawareness of the helper as a risk. ftest-admin-1797004959@example.com chose "Only the helper and its tests" over a line in either document, which keeps the change to two new files. The cost is that the module docstring is the only pointer to the helper, and the PRD's open question on how developers will find it stays open.
