# Technical Spec: Phone number masking helper

**PRD:** prd.md
**North Star:** Backend developers on the Nova Sonic AgentCore Healthcare Call Center project can mask a patient's phone number with one call, so that the logs they write never show the full number.
**Author:** AIDLC Software Factory
**Status:** Draft

## 1. Context from the PRD

**North star (PRD section 1):** "Backend developers on the Nova Sonic AgentCore Healthcare Call Center project can mask a patient's phone number with one call, so that the logs they write never show the full number."

**Primary customer:** backend developers working in the jimini55/sample-Nova-Sonic-AgentCore-Healthcare-Call-Center repository (Python backend). They add log statements as part of normal work and handle patient contact data.

**Problem and cost:** logs can show a patient's full phone number, which is private health-related contact data, and developers have no shared, tested way to hide it. The cost is unmeasured. The PRD is a hypothesis until a log sample, incident, or review note confirms the exposure. Code check for this plan: at commit 0fa6942 no backend code logs a phone number (every `logger` call in `backend/` logs a fixed string, a count, a region, or an id, and the only `Phone` values are seed data in `infrastructure/scripts/seed_data.py`). The helper therefore guards future log lines, not an exposure visible in the code today. This does not change the PRD's decision to proceed.

**User stories in scope:**

| Story | Title | Acceptance criteria summary |
|---|---|---|
| US-1 | Mask a phone number for logging | Keeps the last 4 digits, every other digit becomes `*`, lives in `backend/tools/phone_mask.py`, no new dependencies |
| US-2 | Predictable output for formatted numbers | Only digits change; `+`, spaces, dashes, parentheses stay in place; last 4 digits kept even with separators between them; never more than 4 digits visible |
| US-3 | Safe on unusual input | 4 or fewer digits all become `*`; empty string returns empty string; None returns empty string; non-string input does not raise and shows at most its last 4 digits |
| US-4 | Tests prove the rules | One unit test per rule in US-1 to US-3; tests pass with no new dependency |

**Out of scope (the implementation must not reintroduce it):**
- Changing existing log statements to call the helper.
- Masking other private data, such as names or addresses.
- Automatic masking in the logging system, or a check that blocks unmasked numbers.
- New dependencies.

**Open [TODO] questions carried from the PRD:**
- [TODO: measure how many log lines or code paths handle a full patient phone number]
- [TODO: pull a log sample or code review note that confirms full phone numbers appear in logs today]
- [TODO: validate with backend developers that a shared helper is what they need, not only a rule against logging numbers]
- [TODO: validate that developers will use the helper without being forced to]
- [TODO: confirm how many developers work on the backend]
- [TODO: describe today's workflow step by step when known]
- [TODO: count current log statements that include a phone number, and set a target for how many use the helper (outside v1 scope)]
- [TODO: ask the team how developers will find out about the helper]
- [TODO: confirm showing 4 digits meets the team's privacy requirements]

## 2. Requirements

### 2.1 Functional Requirements

| Req ID | User Story | Requirement | Acceptance Criteria |
|---|---|---|---|
| FR-1 | US-1 | Add `mask_phone_number(number)` to the new file `backend/tools/phone_mask.py`. It returns a string in which the last 4 digits of the input are unchanged and every other digit is `*`. | `mask_phone_number("5551234567")` returns `"******4567"`. The function is importable as `from tools.phone_mask import mask_phone_number`. |
| FR-2 | US-2 | Treat only digits as maskable. Every non-digit character (`+`, space, `-`, `(`, `)`, `.`, letters) stays at its position. Count the last 4 digits across separators. | `"+1 (555) 123-4567"` returns `"+* (***) ***-4567"`. `"(555) 123-45-67"` returns `"(***) ***-45-67"`. |
| FR-3 | US-3 | When the input holds 4 or fewer digits, replace every digit with `*`. | `"123"` returns `"***"`. `"1234"` returns `"****"`. `"12345"` returns `"*2345"`. |
| FR-4 | US-3 | Return `""` for `""` and for `None`. | `mask_phone_number("")` and `mask_phone_number(None)` both return `""`. |
| FR-5 | US-3 | For any other non-string value, never raise, and show at most the last 4 digits. The conversion rule is in ADR-1, which the team chose. | `mask_phone_number(15551234567)` raises nothing, and the result holds at most 4 digit characters. |
| FR-6 | US-4 | Add `backend/tests/test_phone_mask.py` with at least one test per rule in FR-1 to FR-5. | `python -m pytest -q backend/tests/test_phone_mask.py` passes with no new package installed. |

### 2.2 Non-Functional Requirements

| Req ID | Category | Requirement | How Measured | Driver |
|---|---|---|---|---|
| NFR-1 | Performance | One call on an input of up to 32 characters takes under 100 microseconds on the CI runner. | One-time `timeit` run of 10,000 calls, recorded in the pull request. Not a CI gate, because a timing test is flaky. | Helper sits on log paths of a live voice call (`backend/agent.py`, `backend/tools/*.py`). |
| NFR-2 | Reliability | The function raises 0 exceptions for every input in the test matrix (string, empty, None, int, float, bytes, list, object with a failing `__str__`). | Parametrized tests in `test_phone_mask.py`. | PRD US-3: bad input must not break logging. |
| NFR-3 | Security and privacy | For every tested input, the output holds at most 4 digit characters. The helper never logs, prints, or stores its input. | A property-style test that counts digit characters in every output. Code review checks that `phone_mask.py` has no `logging`, `print`, or global state. | PRD US-2 and north star. |
| NFR-4 | Compatibility | Runs on Python 3.12 using only the standard library. Passes `ruff check` at the repository's pinned version. | CI commands in `CONTRIBUTING.md`: `python -m ruff check --no-cache backend infrastructure`, `python -m compileall -q backend infrastructure`, `python -m pytest -q`. | `pyproject.toml` (`requires-python >=3.12`), PRD US-1. |
| NFR-5 | Cost | New dependencies: 0. | `git diff` shows no change to `pyproject.toml`, `uv.lock`, `backend/requirements.txt`, or `backend/requirements-test.txt`. | PRD US-1, US-4, out of scope. |

Do not apply: scale (the function holds no state and does no I/O), observability and operability (the helper emits no metric and runs no process; see section 16).

### 2.3 Technical Prerequisites

None. `pytest.ini` already sets `testpaths = backend/tests` and `pythonpath = backend`, so `from tools.phone_mask import mask_phone_number` works in tests with no config change.

## 3. Constraints

- **No new dependencies.** Source: PRD US-1, US-4, and out of scope. The helper uses the standard library only.
- **Scope is one function and its tests.** Source: PRD decisions log (2026-12-11, turn 1 and 2). No edits to existing log statements, tool modules, `agent.py`, or `tools/__init__.py`.
- **File locations are fixed.** Source: PRD US-1 (`backend/tools/phone_mask.py`). Tests follow the existing layout in `backend/tests/` (flat `test_*.py` files).
- **Importing `tools.phone_mask` runs `backend/tools/__init__.py`.** That file imports all seven tool modules, which import `strands`, `boto3`, and the DynamoDB client. Source: existing code. Any caller or test of the helper needs those packages installed, as the CI already installs them.
- **The `offline` autouse fixture in `backend/tests/conftest.py` runs for every test.** It imports all seven tool modules and blocks real AWS HTTP calls. The new tests run under it unchanged.
- **Lint must pass.** Source: `CONTRIBUTING.md`: CI runs `ruff check` on `backend`. The pre-commit pylint and `ruff-format` steps have baseline failures in the repo, so they are not CI gates, but the new file should still be clean under both.
- **Python 3.12.** Source: `pyproject.toml`.

## 4. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation | Early warning sign |
|---|---|---|---|---|
| Technical: a digit from a non-ASCII script (for example Arabic-Indic) slips through and shows in a log | Low | High (full number visible) | Treat every Unicode decimal digit as a digit, not only `0-9`. Add a test with such a number. | The Unicode test fails, or a reviewer proposes `[0-9]` as a simplification |
| Technical: converting a non-string with `str()` raises, or prints digits the rule did not expect (a float such as `5551234567.0`) | Medium | Medium | ADR-1: guard the conversion so the function never raises, and test int, float, bytes, list, and an object with a failing `__str__`. | A test in the NFR-2 matrix raises |
| Data: the PRD's assumption that logs show full numbers is unvalidated, and the code check found no such log line today | High | Low (wasted effort, not harm) | Keep v1 to one function and its tests, as the PRD decided. Carry the evidence TODOs forward. | A log sample or review note shows the helper is not needed, or shows call sites the plan missed |
| Integration: `from tools.phone_mask import ...` loads `tools/__init__.py`, so a caller in a tool module imports through a package that is still loading | Low | Low | A submodule import of a partly loaded package works in Python. Not exercised by v1 because no call site changes. Test the import path in `test_phone_mask.py`, which imports the helper by the same path callers will use. | An `ImportError` when the first call site is added |
| Operational: nobody calls the helper, so full numbers can still be logged | High | Medium | Accepted by the PRD (call sites are out of scope). The team chose not to add a line to `CONTRIBUTING.md` or the README, so the helper's module docstring is the only pointer. Follow-up item for a later version. | Review of new log lines finds a raw phone number |
| Operational: keeping 4 digits still identifies a patient in some cases | Unknown | Medium | PRD open TODO. The keep-count is one constant, so the team can change it without changing the structure. | The team answers the privacy question with a number other than 4 |

**Accepted without mitigation:**
- Existing and future log statements that do not call the helper still log what they log. The PRD decided v1 only adds the helper and its tests, and the team chose a small change.
- The helper does not detect that a string is a phone number. It masks every digit in whatever it receives, so a caller that passes a non-phone string (an id with digits) gets masked digits. That is safe for logs, and acceptable.

## 5. Proposed Solution

A developer imports `mask_phone_number` from `tools.phone_mask` and wraps the value in the log call, for example `logger.info("Calling %s", mask_phone_number(number))`. The function takes one argument and returns a string. It never logs, never reads configuration, and holds no state, so it is safe to call from any thread and from the async code in `agent.py`.

The function works in this order. First, if the input is None it returns an empty string (FR-4). Second, if the input is not a string, it converts the value to text by the rule in ADR-1 and continues; if the conversion fails it returns an empty string, so the function never raises (FR-5). Third, it counts the digit characters in the text, where a digit is any Unicode decimal digit. Fourth, it walks the text once from left to right. When the text has more than 4 digits, a digit among the last 4 stays as it is, every other digit becomes `*`, and every non-digit stays in place (FR-1, FR-2). When the text has 4 or fewer digits, every digit becomes `*` (FR-3). An empty string passes through the same walk and returns an empty string (FR-4).

The tests in `backend/tests/test_phone_mask.py` call the real function with a table of inputs and expected outputs, plus one check that no output holds more than 4 digit characters (FR-6, NFR-3). No requirement is left unsatisfied. FR-5 follows the team's answer to the non-string question: convert with `str()` and mask like text, and return an empty string only if conversion fails (ADR-1).

## 6. Architecture

Nothing changes boundaries. One new module and one new test file join the existing `backend/tools/` and `backend/tests/` directories. The helper is a plain function, not an agent tool: it is not decorated with `@tool`, not added to `get_all_tools()` in `backend/tools/__init__.py`, and not added to `__all__` there (ADR-2).

```mermaid
flowchart LR
    Caller["Any backend module<br/>(tool, client, agent.py)"] -->|"mask_phone_number(number)"| Helper["backend/tools/phone_mask.py"]
    Helper -->|"masked string"| Caller
    Caller -->|"logger.info(..., masked)"| Logging["Python logging<br/>(existing)"]
    Tests["backend/tests/test_phone_mask.py"] -->|"calls"| Helper
```

## 7. Sequence Diagrams

### 7.1 Existing flows (as-is)

There is no existing flow that handles a phone number. Traced from source at commit 0fa6942:

- `agent.py::websocket_endpoint` logs fixed text and counts (`"WebSocket connection accepted"`, `"Using voice: %s"`, `"Loaded %d tools"`, `"Received input: type=%s"`). It logs no patient data. The text "answered the phone" in `receive_and_convert` is a prompt string sent to the model, not a stored number.
- `tools/authenticate_patient.py::authenticate_patient` logs `"Authenticating patient"`, `"Authentication successful"`, and attempt counts. It reads `PatientId`, `FirstName`, and `LastName` from the patient record (`clients/dynamodb_client.py::DynamoDBClient.get_patient`) and never reads a phone field.
- The other tool modules log fixed strings in the same style.
- `Phone` appears only in `infrastructure/scripts/seed_data.py`, which writes it to the patients table.

```mermaid
sequenceDiagram
    participant T as tool module (e.g. authenticate_patient)
    participant L as logging (logger.info, fixed text)
    T->>L: "Authenticating patient"
    Note over T,L: No phone number is read or logged today
```

### 7.2 New or modified flow (to-be)

```mermaid
sequenceDiagram
    participant C as Caller (backend module)
    participant M as mask_phone_number
    participant L as logger
    C->>M: mask_phone_number("+1 (555) 123-4567")
    M->>M: count digits, keep last 4, replace the rest with *
    M-->>C: "+* (***) ***-4567"
    C->>L: logger.info("Calling %s", masked)
```

No existing flow changes in v1. The diagram shows how a future call site would use the helper.

### 7.3 Failure paths

The helper has no network or disk dependency. Its one risky step is converting a non-string to text.

```mermaid
sequenceDiagram
    participant C as Caller
    participant M as mask_phone_number
    participant X as str(value)
    C->>M: mask_phone_number(obj with failing __str__)
    M->>X: convert to text
    X--xM: raises an exception
    M-->>C: "" (empty string, no exception)
    Note over C: Caller logs an empty value. Nothing leaks and logging continues.
```

The caller sees an empty string, the same result as for None. The function does not log the failure, because the log line could contain the value.

## 8. Data Model

No changes. Nothing persisted changes. The patients table already has a `Phone` attribute (seeded by `infrastructure/scripts/seed_data.py`); the backend does not read it, and this change does not touch it. No migration, backfill, or rollback applies. To roll back the feature, delete the two new files.

## 9. API Changes

No changes. No HTTP or WebSocket interface changes (`/ping`, `/`, and `/ws` in `backend/agent.py` are untouched). The new function is an internal Python import with no authentication concern.

## 10. Agent Tool Changes

No changes. The helper is not an agent tool, so the model never sees it. `get_all_tools()` still returns the same 7 tools, and the `7 tools` docstring in `backend/tools/__init__.py` stays correct.

## 11. Key Implementation Decisions

### ADR-1: Convert non-string input with `str()`, mask the result, and return an empty string if conversion fails

**Status:** Accepted. The team chose this rule (ftest-admin-1797004959@example.com): "Convert with str() and mask it like text; return an empty string only if conversion fails".
**Requirements affected:** FR-5, NFR-2, NFR-3.
**Context:** PRD US-3 says a non-string value must not raise and must not reveal more than its last 4 digits. It does not say what the function returns. Callers may pass an integer from a database field or a number read from a JSON payload.
**Decision:** If the value is None, return `""`. If it is a string, use it. For any other value, convert it with `str()` inside a guard, mask the text with the same rule as a string, and return `""` if the conversion raises.
**Alternatives considered:**
- Return `""` for every non-string value. It is simpler and cannot leak. It lost because an integer phone number would log as blank, which hides a useful fact (a number was present) and makes debugging harder.
- Raise `TypeError` for non-strings. It lost because PRD US-3 says the helper must not raise.
- Return a fixed placeholder such as `"****"`. It lost because it adds a second output format for developers to learn.
**Consequences:** An integer or float is masked like text, so the float `5551234567.0` yields `"*******567.0"` (the trailing `0` counts as a digit and the separator stays). The guard catches broad exceptions, which pylint may flag, so the code needs one targeted disable comment. A non-string whose `str()` is a long text still gets all digits masked, but its letters stay visible.

### ADR-2: Plain function in `backend/tools/`, not registered as an agent tool

**Status:** Proposed. Follows the PRD's file location.
**Requirements affected:** FR-1, FR-6, and out of scope (no tool change).
**Context:** The PRD fixes the path `backend/tools/phone_mask.py`. Every other file in that directory is a Strands `@tool` registered in `get_all_tools()`, so a reader could expect `phone_mask` to be one.
**Decision:** Write an undecorated function with a module docstring that says it is a logging helper, not an agent tool. Leave `backend/tools/__init__.py` unchanged.
**Alternatives considered:**
- Register it as an agent tool. It lost because the model would get a function that masks digits, which nothing in the PRD asks for, and a tool the model can call changes the agent's behavior.
- Re-export it from `tools/__init__.py`. It lost because the PRD limits the change to the helper and its tests, and the `7 tools` docstring and `__all__` describe agent tools.
**Consequences:** Callers import from the submodule path `tools.phone_mask`. Importing it loads the whole `tools` package (see section 3), which is a small cost for a function this size.

## 12. Testing Plan

| Req ID | Test Type | What it verifies | Defect it catches |
|---|---|---|---|
| FR-1 | Unit, parametrized | `"5551234567"` gives `"******4567"`; an 11-digit number keeps only its last 4 | Off-by-one in the keep count (3 or 5 digits shown) |
| FR-2 | Unit, parametrized | `"+1 (555) 123-4567"`, `"555.123.4567"`, `"(555) 123-45-67"` keep separators in place and keep the last 4 digits across a separator | Masking or dropping separators; counting characters instead of digits |
| FR-2 | Unit | A number with a non-ASCII digit script (`"٥٥٥١٢٣٤٥٦٧"`) is masked | A `[0-9]`-only rule that leaks other scripts |
| FR-3 | Unit, parametrized | Inputs with 0, 1, 3, 4 digits give all `*` (or no change for 0); 5 digits give `"*"` plus 4 digits | Short numbers shown in full |
| FR-4 | Unit | `""` returns `""`; `None` returns `""` | An exception or the text `"None"` in a log |
| FR-5 | Unit, parametrized | int, float, bytes, list, and an object whose `__str__` raises: no exception, at most 4 digits in output | An exception that breaks a log call, or a non-string that bypasses masking |
| NFR-3 | Property-style loop | For every input in the whole test table, the output has at most 4 digit characters | A path where more than 4 digits survive |
| FR-6, NFR-4 | Import check | `from tools.phone_mask import mask_phone_number` succeeds under `pytest.ini` | A wrong file path or package import error |

**Real dependencies versus fakes:** the function has no dependency, so the tests use none and fake nothing. The existing autouse `offline` fixture in `conftest.py` still runs; it sets fake AWS variables and blocks network calls, and it does not affect these tests.

**Failure paths (7.3):** the test for an object with a failing `__str__` covers the one failure path and asserts the result is `""`.

**Guards made to fail on purpose (task B-2):** the tests are run against three deliberately broken copies of the function. (1) Change the keep count from 4 to 5: the FR-1, FR-3, and NFR-3 tests must fail. (2) Replace the digit test with `[0-9]`: the Unicode test must fail. (3) Remove the conversion guard: the failing-`__str__` test must fail. Each break is reverted before commit, and the pull request notes which test failed.

**Edge cases:** empty, None, 0 to 5 digits, separators between the last 4 digits, letters or an extension suffix (`"555-1234 x89"` masks every digit and keeps the last 4 digits only), leading `+`, non-ASCII digits.

**New test infrastructure:** none.

**Existing tests affected:** none. The new file adds to the 5 existing test files in `backend/tests/`.

## 13. Task Breakdown

### Workstream A: Helper

| Task | Description | Dependencies | Points |
|---|---|---|---|
| A-1 | Create `backend/tools/phone_mask.py` with `mask_phone_number(number)`, a module docstring that says it is a logging helper and not an agent tool, and the rules in section 5. Standard library only. Advances FR-1, FR-2, FR-3, FR-4, FR-5, NFR-2, NFR-3, NFR-5. | None | 2 |

### Workstream B: Tests

| Task | Description | Dependencies | Points |
|---|---|---|---|
| B-1 | Create `backend/tests/test_phone_mask.py` with the parametrized tests in section 12, the digit-count check, and the import check. Advances FR-6, FR-1 to FR-5, NFR-3. | A-1 | 2 |
| B-2 | Run the three deliberate breaks described in section 12, confirm the named tests fail, revert each break, and record the result in the pull request. Advances FR-6, NFR-3. | A-1, B-1 | 1 |

### Workstream C: Verification

| Task | Description | Dependencies | Points |
|---|---|---|---|
| C-1 | Run `python -m ruff check --no-cache backend infrastructure`, `python -m compileall -q backend infrastructure`, and `python -m pytest -q -p no:cacheprovider`. Confirm `git diff` shows no change to dependency files. Advances NFR-4, NFR-5. | A-1, B-1 | 1 |
| C-2 | Run `timeit` for 10,000 calls on a 32-character input and record the per-call time in the pull request. Advances NFR-1. | A-1 | 1 |

The team chose to add only the helper and its tests, so no task edits `CONTRIBUTING.md` or the README. No section 16 operational requirement exists, so no OPS task is needed.

## 14. Parallel Workstreams

```mermaid
flowchart LR
    A["A: Helper (A-1)"] --> B["B: Tests (B-1, B-2)"]
    A --> C["C: Verification (C-1, C-2)"]
    B --> C
```

- **Can start immediately:** A-1. B-1 can be drafted at the same time from the rules in section 5, but it only passes once A-1 exists.
- **Blocked until A-1 is done:** B-1, B-2, C-1, C-2.
- **Fully parallel:** C-2 (timing) runs alongside B-1 and B-2.
- **Integration point:** C-1, where lint, compile, the full test suite, and the dependency diff all run together.

## 15. Definition of Done

- [ ] FR-1 to FR-5 pass the acceptance criteria in section 2.1, shown by `test_phone_mask.py`.
- [ ] FR-6: every rule has at least one test, and the file passes with no new package.
- [ ] NFR-1 timing is measured and recorded (target under 100 microseconds per call).
- [ ] NFR-2: no exception for any input in the matrix.
- [ ] NFR-3: no output in the test table holds more than 4 digit characters, and `phone_mask.py` has no `logging`, `print`, or global state.
- [ ] NFR-4: `ruff check`, `compileall`, and the full `pytest` run pass.
- [ ] NFR-5: no dependency file changed.
- [ ] The failure path in 7.3 has a test.
- [ ] Each guard in section 12 was watched to fail on purpose (B-2).
- [ ] No existing test, file, or log statement changed.
- [ ] Follows existing patterns: flat `test_*.py` in `backend/tests/`, module docstring, `from tools.<module> import ...` imports.
- [ ] The helper is not registered in `get_all_tools()` or `__all__`.

## 16. Operational Requirements

```yaml
telemetry_standard: none
metrics_backend: none
alarm_target: none
dashboard_target: none
source: stated
confirmed: true
```

The team chose no monitoring for this helper (ftest-admin-1797004959@example.com: "No monitoring for this helper"). The helper is a pure function with no process, request, or resource of its own. The alternative, an OpenTelemetry metric into CloudWatch, lost because a metric on a masking call adds instrumentation and runtime cost to a function the PRD limits to masking, with no alarm worth setting.

### 16.1 Metrics

No changes. No metric is emitted, so there are no OPS requirements.

### 16.2 Alarms

No changes.

### 16.3 Dashboard

No changes.

### 16.4 Incident response

No changes. A defect in the helper is a code defect found by tests or review, fixed through a normal pull request.
