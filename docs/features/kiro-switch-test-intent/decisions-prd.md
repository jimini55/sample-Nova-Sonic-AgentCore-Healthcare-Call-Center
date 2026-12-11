# Decisions — Phone number masking helper (PRD)

A running log of the decisions that shaped the requirements, newest session at the bottom, one paragraph each. It exists so a later session does not re-argue something settled, and so the reasoning survives when the PRD is rewritten.

## Decisions

### 2026-12-11 — Inception, turn 1

**Existing log statements are out of scope; v1 only adds the helper and its tests.** The idea did not say whether current log statements must call the helper. ftest-admin-1797004959@example.com answered: "Out of scope: only add the helper and its tests." The alternative, updating every log statement that handles a phone number, lost because the team wants a small change. The cost is that full numbers can still be logged until a later version adds the calls.

**Proceed without evidence that logs show full phone numbers, and record it as a known gap.** The idea has no log sample, incident, or review note. ftest-admin-1797004959@example.com chose "Proceed, and record it as a known gap." The alternative, stopping until evidence is collected, lost because the team chose to move on. The PRD therefore treats the problem as a hypothesis.

**AIDLC Software Factory proposes the success metric.** The idea had no metric. ftest-admin-1797004959@example.com chose "Proceed; AIDLC Software Factory proposes one in the PRD." The proposal is in PRD section 8 and still needs team confirmation.

**AIDLC Software Factory proposes the rules for formatting characters, short numbers, empty values, None, and non-string input.** The idea was silent on these. ftest-admin-1797004959@example.com chose "Proceed; AIDLC Software Factory proposes the rules in the PRD." The proposed rules are in PRD user stories US-2 and US-3 and still need team confirmation.

**The primary customer is backend developers in the jimini55/sample-Nova-Sonic-AgentCore-Healthcare-Call-Center repo, and v1 is one function with unit tests and no new dependencies.** This comes from the idea, and validation rated it solid. No other customer segment was raised.

### 2026-12-11 — Inception, turn 2

**The north star is agreed as written.** The north star is: "Backend developers on the healthcare call center project can mask a patient's phone number with one call, so that the logs they write never show the full number." ftest-admin-1797004959@example.com answered "Yes, agreed as written." No change was proposed.

**The edge-case rules are confirmed.** Formatting characters (+, spaces, dashes, parentheses) stay in place. A value with 4 or fewer digits has all digits replaced with *. Empty and None return an empty string. Non-string values do not raise an error. ftest-admin-1797004959@example.com chose "Confirm all rules." No alternative was raised.

**Scope stays at one helper, its unit tests, no log call changes, and no new dependencies.** Asked for today's workflow and numbers, and for non-customers, the privacy view on 4 visible digits, and what would make the helper not worth building, ftest-admin-1797004959@example.com twice answered: "Use your recommended default. Keep the scope to the one helper mask_phone_number and its unit tests; no log call changes; no new dependencies." No workflow, number, non-customer, or privacy answer was given, so the PRD keeps those as [TODO] placeholders.
