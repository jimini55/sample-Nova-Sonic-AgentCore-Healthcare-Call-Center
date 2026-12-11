# PRD

## 1. North Star

> Backend developers on the healthcare call center repo can keep patients' full phone numbers out of logs.

*Agreed by ftest-admin-1797004959@example.com.*

## 2. Problem Statement

Logs in the healthcare call center backend can show a patient's full phone number, which is a privacy risk. Backend developers have no shared way to hide it. Cost of the status quo: [TODO: measure how many log statements print a phone number today] and [TODO: count of log lines with full numbers per day]. This PRD is a hypothesis until someone confirms that full numbers appear in logs today.

## 3. Customer

- **Primary customer:** backend developers (Python) who work on the healthcare call center repo and write or read log statements.
- **Key characteristics:** they add log calls that may include patient data; they need a simple, dependency-free way to hide it. [TODO: confirm team size and who owns logging]
- **Non-customers:** patients, call center agents, and anyone who does not read or write backend code. The team accepted this scope by default; they named no other non-customers.

## 4. Evidence & Validation

| Evidence | Source | Status |
|---|---|---|
| Logs can show a patient's full phone number | Idea statement | [TODO: validate with log samples or a code search] |
| Developers want a masking helper | Idea statement | [TODO: validate with developer feedback] |

**Unvalidated assumptions:**
- Full phone numbers appear in logs today.
- Developers will use the helper if existing log calls are updated.
- Keeping the last 4 digits is enough to hide the patient and still help debugging.

No customer interviews, log samples, or tickets exist. The team chose to proceed and record this as a known gap.

## 5. Current State & Pain

Today, developers log values directly, and a phone number can print in full. [TODO: describe the step-by-step logging workflow and which log calls print phone numbers.] Where it breaks down: nothing stops a full number from reaching logs. Cost: [TODO: number of log statements with phone numbers], [TODO: number of people with log access], [TODO: compliance exposure].

## 6. User Stories

**US-1: Mask a phone number**
As a backend developer, I want to pass a phone number to mask_phone_number so that I get back text with only the last 4 digits visible.
**Acceptance criteria:**
- [ ] Digits other than the last 4 become `*`.
- [ ] The last 4 digits stay unchanged.
- [ ] Formatting characters (`+`, `-`, spaces, parentheses) stay in place; only digits are masked.
- [ ] A number with 4 or fewer digits has every digit masked.
- [ ] Empty or None input returns an empty string and does not raise an error.
**North star link:** It gives developers the one rule that hides full numbers.

---

**US-2: Stop existing logs from printing full numbers**
As a backend developer, I want existing log calls that print phone numbers to use the helper so that no log line shows a full number.
**Acceptance criteria:**
- [ ] Every existing log call that prints a patient phone number uses mask_phone_number.
- [ ] A search of the backend finds no log call that prints an unmasked phone number.
**North star link:** The helper only protects patients if the logs actually use it.

---

**US-3: Trust the helper through tests**
As a backend developer, I want unit tests for mask_phone_number so that I can change code without breaking masking.
**Acceptance criteria:**
- [ ] Tests cover a normal number, a formatted number, a short number, an empty string, and None.
- [ ] The helper adds no new dependencies.
**North star link:** Tests keep the masking rule reliable.

## 7. Proposed Solution (User Experience)

1. A developer finds a log call that prints a phone number (US-2).
2. They wrap the value in mask_phone_number (US-1).
3. The log shows, for example, `+*******1234` instead of the full number (US-1).
4. Tests run and confirm the rule for normal and edge-case input (US-3).

## 8. Success Criteria

- Log calls printing an unmasked phone number move from [TODO: measure current count] to 0.
- Full phone numbers found in sampled logs move from [TODO: measure] to 0.
- Good enough for v1: the helper and tests exist, and all existing phone-number log calls use it.

## 9. Open Questions & Risks

- Do full phone numbers appear in logs today? [TODO: validate with a code search or log sample]
- Risk: new log calls skip the helper. Mitigation: [TODO: team to decide, for example a review checklist].
- Risk: other fields (names, IDs) also leak. Mitigation: deferred, see Out of Scope.

## 10. Out of Scope

- Masking other patient data (names, IDs, addresses): deferred.
- Changing logging libraries or log storage: cut.
- Automatic enforcement such as a log filter: deferred. Scope stays at the one helper, its tests, and the log calls that print a phone number.
- Phone number validation or formatting: cut.

## 11. Discovery: The 5 Customer Questions

**Q1: Who is the customer?** From the idea: backend developers on the healthcare call center repo. Asked who is not the customer, ftest-admin-1797004959@example.com said: "Use your recommended default. Keep the scope to the one helper mask_phone_number, its unit tests, and the log calls that print a phone number; no new dependencies." No non-customers named by the team.

**Q2: What is the problem or opportunity?** From the idea: logs can show a patient's full phone number, a privacy risk. Asked how many log calls print one, ftest-admin-1797004959@example.com gave the same default answer; no numbers given.

**Q3: What is the most important customer benefit?** ftest-admin-1797004959@example.com agreed to the north star: "Yes, agreed".

**Q4: How do you know what the customer needs?** No evidence. ftest-admin-1797004959@example.com chose to proceed and record it as a known gap.

**Q5: What does the experience look like?** From the idea: one function, with unit tests and no new dependencies. ftest-admin-1797004959@example.com put updating existing log calls in scope. ftest-admin-1797004959@example.com accepted all proposed edge cases (keep +, -, spaces, parentheses; mask all digits when 4 or fewer; empty string for empty or None). The success metric is AIDLC Software Factory's proposal, as the team asked.

**Discovery gaps:** no evidence that full numbers are logged; no baseline numbers or count of log calls; non-customers not named by the team.
