# Technical Spec: Phone number masking helper

**PRD:** prd.md
**North Star:** Backend developers on the healthcare call center repo can keep patients' full phone numbers out of logs.
**Author:** AIDLC Software Factory
**Status:** Draft

## 1. Context from the PRD

**North star:** Backend developers on the healthcare call center repo can keep patients' full phone numbers out of logs.

**Primary customer:** Python backend developers who write or read log statements in the healthcare call center repo.

**Problem:** Logs can show a patient's full phone number, a privacy risk, and developers have no shared way to hide it. Cost: [TODO: measure how many log statements print a phone number today] and [TODO: count of log lines with full numbers per day]. The PRD is an unvalidated hypothesis until someone confirms that full numbers appear in logs.

| Story | Title | Acceptance criteria summary |
|---|---|---|
| US-1 | Mask a phone number | Digits except the last 4 become `*`; last 4 unchanged; `+ - space ( )` stay; 4 or fewer digits all masked; empty or None returns "" with no error |
| US-2 | Stop existing logs from printing full numbers | Every existing log call that prints a phone number uses the helper; a backend search finds none unmasked |
| US-3 | Trust the helper through tests | Tests for normal, formatted, short, empty, None; no new dependencies |

**Out of scope (do not reintroduce):** masking other patient data (names, IDs, addresses); changing logging libraries or log storage; automatic enforcement such as a log filter; phone number validation or formatting.

**Open PRD questions, carried forward:**
- Do full phone numbers appear in logs today? [TODO: validate with a code search or log sample]
- Risk: new log calls skip the helper. Mitigation: [TODO: team to decide, for example a review checklist].
- [TODO: confirm team size and who owns logging]
- [TODO: describe the step-by-step logging workflow and which log calls print phone numbers.]
- [TODO: number of people with log access], [TODO: compliance exposure]

## 2. Requirements

### 2.1 Functional Requirements

| Req ID | User Story | Requirement | Acceptance Criteria |
|---|---|---|---|
| FR-1 | US-1 | Add `mask_phone_number(number)` in `backend/tools/phone_mask.py`. It returns a string where every digit except the last 4 digits is `*`. | `mask_phone_number("+15551231234")` returns `"+*******1234"`. |
| FR-2 | US-1 | Non-digit characters stay in place. Only digits are replaced. | `"(555) 123-4567"` returns `"(***) ***-4567"`. |
| FR-3 | US-1 | If the input has 4 or fewer digits, mask every digit. | `"123"` returns `"***"`; `"1234"` returns `"****"`. |
| FR-4 | US-1 | Empty string or None returns `""` and never raises. | `""` and `None` both return `""`. |
| FR-5 | US-2 | Wrap every existing log call that prints a patient phone number with `mask_phone_number`. | A search of `backend/` finds no log call that prints an unmasked phone number. |
| FR-6 | US-3 | Add unit tests for the helper. | Tests cover normal, formatted, short, empty and None input and pass. |

Decided by the team: non-string input (for example an int) is converted with `str()` and then masked (ADR-1). Only ASCII digits 0-9 count as digits; other Unicode digits stay visible.

### 2.2 Non-Functional Requirements

| Req ID | Category | Requirement | How Measured | Driver |
|---|---|---|---|---|
| NFR-1 | Performance | One call on a 20-character input takes under 10 microseconds on average. | Micro-benchmark with `timeit` in a local run, not a CI gate. | Helper runs inside log calls on the call path. |
| NFR-2 | Privacy | Log calls printing an unmasked phone number: 0. | Code search in `backend/` for log calls with phone values (task A-3), re-run at release. | PRD section 8. |
| NFR-3 | Compatibility | Zero new dependencies; standard library only. | Diff of the dependency files is empty. | US-3. |
| NFR-4 | Reliability | The helper never raises for None, "" or any str. | Unit tests FR-4 plus a parametrized test with odd strings. | US-1. |
| NFR-5 | Scale, security, observability, operability, cost | Do not apply: a pure in-process function with no storage, network, or cost. Observability is covered in section 16. | n/a | n/a |

### 2.3 Technical Prerequisites

| Req ID | Prerequisite | Why it's required |
|---|---|---|
| TP-1 | Confirm the test runner and layout of `backend/` (for example pytest and a tests directory). [TODO: verify] | Tests must go where the repo runs them. |
| TP-2 | Confirm `backend/tools/` is an importable Python package (has `__init__.py` or is a namespace package). [TODO: verify] | The helper must import from log call sites. |

## 3. Constraints

- Python only, standard library only (PRD out of scope and US-3).
- File path and function name are fixed: `backend/tools/phone_mask.py`, `mask_phone_number` (idea, PRD).
- No log filter, no logging library change (PRD out of scope). Call sites change in place.
- Repository conventions: [TODO: verify] whether AGENTS.md, CLAUDE.md or CODING_STANDARDS.md exist; this plan could not list repo files, so follow any found.
- Masking must not log or store the unmasked value anywhere.

## 4. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation | Early warning sign |
|---|---|---|---|---|
| Technical: a log call is missed because the number sits in a dict, f-string or exception message | Medium | High | Search by field names and by values, not just the word "phone"; review each hit | Search finds new hits in review |
| Data: numbers pass through under other names (caller, ani, to, from) | Medium | High | Search for these names in A-3 | Hits on those names |
| Data: last 4 digits still identify a patient | Low | Medium | Accepted by PRD as an assumption | Privacy review objection |
| Integration: wrapping a call site changes a value used by code, not just the log | Low | Medium | Wrap only the log argument, never the variable | Failing existing tests |
| Operational: new log calls skip the helper later | High | Medium | Add a code review checklist item: "log calls that print a phone number use mask_phone_number" (task A-5). Team decision. | Unmasked numbers in the release-time search |
| Data: non-ASCII digits (for example Arabic-Indic) stay unmasked | Low | Low | Team chose ASCII 0-9 only; call-center numbers arrive as ASCII | A non-ASCII number seen in a release search |

**Accepted without mitigation:** automatic enforcement is out of scope per the PRD. Accepted because a log filter was deferred by the team. The review checklist is a human check and can be missed.

## 5. Proposed Solution

A developer imports `mask_phone_number` from `backend.tools.phone_mask` (import path [TODO: verify]) and passes the phone value as the log argument. The function returns "" for None or empty input. Any other non-string value is converted with `str()`. Otherwise it counts the digits, then walks the string once. Each digit before the last 4 becomes `*`, and every other character is copied. This satisfies FR-1 to FR-4. Task A-3 finds every existing log call that prints a patient phone number and wraps the value (FR-5). Unit tests cover FR-1 to FR-4 (FR-6). Nothing is left unsatisfied, except that FR-5 depends on a code search not yet done: the as-is call sites are unknown.

## 6. Architecture

One new module, `backend/tools/phone_mask.py`, with one pure function and no state. Existing modules that log phone numbers import it. Call sites: [TODO: investigate, to be listed by task A-3]. No component boundaries change, so no diagram.

## 7. Sequence Diagrams

### 7.1 Existing flows (as-is)

[TODO: investigate] Log call sites that print phone numbers have not been traced. This plan could not search the checkout, and no function is named here to avoid inventing one. Task A-3 traces each one.

### 7.2 New or modified flow (to-be)

```mermaid
sequenceDiagram
    participant Caller as Backend code
    participant Mask as mask_phone_number
    participant Log as logger
    Caller->>Mask: phone value
    Mask-->>Caller: masked string
    Caller->>Log: message with masked string
```

### 7.3 Failure paths

The helper has no external dependency. The failure path is bad input.

```mermaid
sequenceDiagram
    participant Caller as Backend code
    participant Mask as mask_phone_number
    participant Log as logger
    Caller->>Mask: None or ""
    Mask-->>Caller: ""
    Caller->>Log: message with empty value
```

The caller sees an empty string, never an exception.

## 8. Data Model

No changes. Nothing persisted changes. No migration or rollback beyond reverting the commit.

## 9. API Changes

No changes. No interface changes; only log output changes.

## 10. Agent Tool Changes

No changes. `backend/tools/` holds the helper, but it is a plain Python function, not an agent tool, and is not registered with the model. [TODO: verify that nothing in `backend/tools/` auto-registers every function in the folder as an agent tool.]

## 11. Key Implementation Decisions

### ADR-1: Implement masking with a single pass over characters, no regex or phone library

**Status:** Proposed
**Requirements affected:** FR-1 to FR-4, NFR-3, NFR-4
**Context:** The rule is digits-only masking that keeps formatting. No new dependencies are allowed.
**Decision:** Count digits with `str.isdigit`-style checks restricted to ASCII `0-9`, then build the output in one pass.
**Alternatives considered:** A regex with a lookahead lost because it is harder to read for a small rule. The `phonenumbers` library lost because it adds a dependency and the PRD cuts validation.
**Consequences:** Costs: a few more lines than a regex. Non-ASCII digits stay unmasked; the team chose to treat only `0-9` as digits. Non-string input is converted with `str()` first (team decision); the alternatives, returning "" or raising TypeError, lost because the first hides the value's presence and the second can crash a call.

### ADR-2: Return an empty string for None and empty input instead of raising

**Status:** Accepted (PRD)
**Requirements affected:** FR-4, NFR-4
**Context:** Logging code must never crash the call.
**Decision:** Return "".
**Alternatives considered:** Raising ValueError lost because a masking bug would take down a live call.
**Consequences:** Costs: a caller bug that passes None is hidden in logs.

## 12. Testing Plan

| Req ID | Test Type | What it verifies | Defect it catches |
|---|---|---|---|
| FR-1 | Unit | `"+15551231234"` gives `"+*******1234"` | Off-by-one in the kept digits |
| FR-2 | Unit | Parentheses, dashes, spaces stay | Formatting characters masked or dropped |
| FR-3 | Unit | 0, 3, 4 and 5 digit inputs | Short numbers leaking digits |
| FR-4 | Unit | None and "" return "" | Crash on bad input |
| NFR-4 | Unit | Parametrized odd strings (letters, extension "x123") do not raise | Exceptions in log paths |
| FR-5 | Search check | No log call prints an unmasked number | A missed call site |

Real dependencies versus fakes: none; the function is pure, so no fakes. Failure path in 7.3 is covered by the FR-4 tests. Guard-fail check: temporarily change the kept count from 4 to 5 and confirm FR-1 tests fail. Edge cases: 4 digits exactly, leading `+`, extension text. No new test infrastructure. Existing tests affected: any test asserting on log text with a phone number [TODO: investigate].

## 13. Task Breakdown

### Workstream A: Helper and call sites

| Task | Description | Dependencies | Points |
|---|---|---|---|
| A-1 | Create `backend/tools/phone_mask.py` with `mask_phone_number` (FR-1, FR-2, FR-3, FR-4, NFR-3, NFR-4). Confirm TP-1 and TP-2 first. | none | 2 |
| A-2 | Write unit tests for the helper in the repo's test location (FR-6) and run the guard-fail check. | A-1 | 2 |
| A-3 | Search `backend/` for log calls printing phone values, list them, and wrap each log argument with the helper (FR-5, NFR-2). | A-1 | 3 |
| A-4 | Update any existing tests that assert on logged phone text (FR-5). | A-3 | 1 |
| A-5 | Add the review checklist item for phone-number log calls (risk mitigation; supports NFR-2 and OPS-2). | A-3 | 1 |
| A-6 | Write the release checklist step that re-runs the log search (OPS-1, OPS-2) and the runbook note for OPS-3. | A-3 | 1 |

## 14. Parallel Workstreams

```mermaid
graph LR
    A1[A-1 helper] --> A2[A-2 tests]
    A1 --> A3[A-3 call sites]
    A3 --> A4[A-4 test updates]
    A3 --> A5[A-5 ops]
    A3 --> A6[A-6 runbook]
```

One workstream. Can start immediately: A-1. Blocked until A-1: A-2 and A-3. Fully parallel: A-2 and A-3. Integration point: A-3 merges with the helper and passes the full suite.

## 15. Definition of Done

- [ ] FR-1 to FR-6 pass their acceptance criteria.
- [ ] NFR-1 to NFR-4 are measured as stated.
- [ ] The 7.3 failure path has a test.
- [ ] The guard-fail check was watched to fail.
- [ ] No regressions in the existing suite.
- [ ] Repository conventions followed.
- [ ] No new dependencies.
- [ ] The search finds zero unmasked phone log calls.

## 16. Operational Requirements

```yaml
telemetry_standard: none
metrics_backend: none
alarm_target: none
dashboard_target: none
source: stated
confirmed: true
```

The team chose no monitoring tools and a manual search at release. The helper is a pure function with no runtime service. The checks below are manual.

- **OPS-1:** Count of unmasked phone numbers in sampled logs: target 0, measured by a log search at each release (task A-6).
- **OPS-2:** Count of unmasked phone log calls in code: target 0, measured by the code search at each release (tasks A-5, A-6).
- **OPS-3:** If a full number appears in logs, treat it as a privacy incident and follow the runbook in 16.4 (task A-6). Paging is manual: [TODO: set target, who owns the response].

### 16.1 Metrics
None emitted. OPS-1 and OPS-2 are manual checks.

### 16.2 Alarms
None, by team decision.

### 16.3 Dashboard
None, by team decision.

### 16.4 Incident response
Owner and severity: [TODO: set target, who is told]. Runbook: fix the call site, wrap it with the helper, and purge the affected log lines per log storage rules (OPS-3).
