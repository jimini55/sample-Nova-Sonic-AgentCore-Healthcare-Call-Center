# PRD

## 1. North Star

> Backend developers on the Nova Sonic AgentCore Healthcare Call Center project can mask a patient's phone number with one call, so that the logs they write never show the full number.

The team agreed to this north star as written (ftest-admin-1797004959@example.com).

## 2. Problem Statement

Logs in the healthcare call center backend can show a patient's full phone number, which is private health-related contact data. Backend developers have no shared, tested way to hide it. Nobody has measured how often this happens: [TODO: measure how many log lines or code paths handle a full patient phone number]. This PRD is a hypothesis until a log sample, an incident, or a code review note confirms the exposure.

## 3. Customer

- **Primary customer:** backend developers working in the jimini55/sample-Nova-Sonic-AgentCore-Healthcare-Call-Center repository (Python backend). They write or change code that logs call or patient details, and they must not expose a patient's full phone number.
- **Key characteristics:** they handle patient contact data, and they add log statements as part of normal work. [TODO: confirm how many developers work on the backend.]
- **Non-customers:** the team took the default and named no one further. The idea names only backend developers as users, so patients, call center agents, and operators who read logs are not users of the helper.

## 4. Evidence & Validation

| Evidence | Source | Status |
|---|---|---|
| Logs can show a patient's full phone number | Idea statement; no log sample, incident, or review note attached | [TODO: validate] |
| Backend developers are the people who write log statements | Idea statement | [TODO: validate] |

The team chose to proceed and record the missing evidence as a known gap.

**Unvalidated assumptions:**
- Full patient phone numbers appear in logs today. [TODO: pull a log sample or code review note.]
- A shared helper is what developers need, not only a rule against logging numbers. [TODO: validate with backend developers.]
- Developers will use the helper without being forced to. [TODO: validate.]

## 5. Current State & Pain

The team was asked for today's workflow and a number, and answered only with scope: one helper, its unit tests, no log call changes, no new dependencies. [TODO: describe today's workflow step by step when known.] What is known: no shared helper exists, and a full number can end up in a log line. The cost is unmeasured: [TODO: measure, such as N log statements that include a phone number] and [TODO: any incident or review finding that exposed a number].

## 6. User Stories

**US-1: Mask a phone number for logging**
As a backend developer, I want to pass a phone number to `mask_phone_number(number)` and get back a version that keeps only the last 4 digits so that I can log it without showing the full number.
**Acceptance criteria:**
- [ ] The result keeps the last 4 digits of the input.
- [ ] Every other digit in the result is `*`.
- [ ] The helper lives in `backend/tools/phone_mask.py`.
- [ ] The helper adds no new dependencies.
**North star link:** it gives developers the one-call way to keep a full patient number out of logs.

---

**US-2: Predictable output for formatted numbers**
As a backend developer, I want formatting characters such as +, spaces, dashes, and parentheses handled the same way every time so that I can pass numbers as they arrive without cleaning them first.
**Acceptance criteria:**
- [ ] Only digits are replaced or kept. Formatting characters stay in place (confirmed by the team).
- [ ] The last 4 digits are kept even when formatting characters sit between them.
- [ ] No input shows more than the last 4 digits.
**North star link:** it stops real-world number formats from leaking digits into logs.

---

**US-3: Safe on unusual input**
As a backend developer, I want the helper to handle short numbers, empty values, None, and non-string values without breaking my logging so that a bad input never causes an error or leaks a number.
**Acceptance criteria:**
- [ ] A value with 4 or fewer digits has all its digits replaced with `*` (confirmed by the team).
- [ ] An empty string returns an empty string (confirmed by the team).
- [ ] None returns an empty string (confirmed by the team).
- [ ] A non-string value does not raise an error and does not reveal more than its last 4 digits (confirmed by the team).
**North star link:** it makes sure the helper never becomes a new way to expose or lose a number.

---

**US-4: Tests prove the rules**
As a backend developer, I want unit tests for every masking rule so that a later change cannot quietly bring back full numbers in logs.
**Acceptance criteria:**
- [ ] A unit test covers each rule in US-1, US-2, and US-3.
- [ ] The tests pass without installing any new dependency.
**North star link:** it keeps the masking promise true over time.

## 7. Proposed Solution (User Experience)

1. A backend developer is about to log something that includes a patient's phone number. (US-1)
2. The developer passes the number to `mask_phone_number(number)`. (US-1)
3. The helper returns the number with the last 4 digits visible and every other digit shown as `*`. Formatting characters stay as they were. (US-1, US-2)
4. If the input is short, empty, None, or not a string, the helper still returns a safe result and raises no error. (US-3)
5. The developer logs the returned value. The developer sees the unit tests pass, which shows the rules hold. (US-4)

## 8. Success Criteria

Proposed by AIDLC Software Factory, as the team asked:
- Unit test coverage of the masking rules moves from 0 rules tested to all rules in US-1 to US-3 tested, with all tests passing.
- Digits of a phone number visible in the helper's output move from the full number to at most the last 4 digits, for every tested input.
- New dependencies added move from 0 to 0.
- Existing log statements that use the helper move from [TODO: count current log statements that include a phone number] to [TODO: set target]. This is outside v1 scope, so it is not a v1 gate.

Good enough for v1: the helper exists, every rule has a passing unit test, and no dependency is added.

## 9. Open Questions & Risks

- Open: what evidence shows that logs show full phone numbers today? [TODO: pull a log sample or review note.]
- Risk: existing log statements are out of scope, so full numbers can still be logged. Mitigation: record this as a follow-up for a later version.
- Risk: developers may not know the helper exists or may not use it. Mitigation: [TODO: ask the team how developers will find out about it.]
- Risk: the number's last 4 digits still identify a patient in some cases. Mitigation: [TODO: confirm showing 4 digits meets the team's privacy requirements. The team was asked and took the default without answering this.]

## 10. Out of Scope

- Changing existing log statements to call the helper. Deferred to a later version; the team decided v1 only adds the helper and its tests.
- Masking other private data, such as names or addresses. Cut from v1 because it does not serve the north star.
- Automatic masking in the logging system, or a check that blocks unmasked numbers. Deferred; v1 is one function.
- New dependencies. Cut; the team wants none.

## 11. Discovery: The 5 Customer Questions

**Q1: Who is the customer?** From the idea and validation: backend developers in the jimini55/sample-Nova-Sonic-AgentCore-Healthcare-Call-Center repo. Asked who is NOT the customer, the team answered "Use your recommended default. Keep the scope to the one helper mask_phone_number and its unit tests; no log call changes; no new dependencies." (ftest-admin-1797004959@example.com). No non-customer was named.

**Q2: What is the problem or opportunity?** From the idea: logs can show a patient's full phone number. Asked for today's workflow and a number, the team gave the same scope answer as above. No workflow or cost has been given.

**Q3: What is the most important customer benefit?** From the idea: logs never show a patient's full phone number. The team agreed to the north star as written (ftest-admin-1797004959@example.com).

**Q4: How do you know what the customer needs?** The team has no evidence. They chose to proceed and record it as a known gap (answered by ftest-admin-1797004959@example.com).

**Q5: What does the experience look like?** From the idea: a developer calls one function and gets the number with the last 4 digits kept. The team confirmed all proposed edge-case rules (answered by ftest-admin-1797004959@example.com) and chose to have AIDLC Software Factory propose the success metric. The team also chose to keep existing log statements out of scope.

**Discovery gaps:**
- No evidence that logs show full phone numbers today.
- Today's workflow and its cost are unknown.
- Non-customers are not stated.
- Whether showing the last 4 digits meets privacy requirements is unanswered.
- The proposed success metric is not yet confirmed.
