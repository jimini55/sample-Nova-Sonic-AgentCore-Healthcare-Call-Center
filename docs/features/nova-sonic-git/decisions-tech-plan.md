# Decisions — Persistent authentication lockout (technical plan)

A running log of the decisions that shaped the technical plan, newest session at the bottom, one paragraph each, so a later session does not re-argue something settled and the reasoning survives a rewrite. Where a decision reverses an earlier one, the reversal says so. Requirements-level decisions live in decisions-prd.md.

## Decisions

### 2026-12-04 — technical plan

**The idea's storage design is inherited as a fixed constraint.** jimini@amazon.com decided in the PRD that the DynamoDB `AuthAttempts` table, hashed key, atomic `ADD`, consistent read, TTL plus code-side expiry, per-call cap in `PatientSession`, and table-scoped role access are given. The plan does not reopen them.

**Names are keyed with HMAC-SHA-256, not plain SHA-256.** The PRD (jimini@amazon.com) ruled that names are easy to guess and a plain hash can be matched against a list. The plan applies it to the stored key and to alerts, and leaves the secret's storage open as TP-1. (ADR-1)

**The window is fixed from the first failure, so `ExpiresAt` is set once.** The idea set it on every failure, which slides the window; PRD US-4 says attempts during a lock do not extend it. The plan sets `ExpiresAt` only when absent, compares it in code, and restarts an expired item with a conditional write, because TTL can lag. A sliding window lost because it lets an attacker prolong a lock. (ADR-4)

**The new table is kept out of the shared table ARN list.** The existing `DynamoDBAccess` statement covers every table in `table_arns` and lacks `DeleteItem`. A separate statement for `AuthAttempts` keeps the role's access to that table limited to the four actions needed, as the idea asked ("that table only").

**The 15-minute window and the cap of 5 are env-var defaults.** The PRD kept those values; making them env vars costs little and lets tests change them without waiting.

**The HMAC secret lives in a Secrets Manager secret created by CDK.** jimini@amazon.com chose it over an SSM SecureString and a deploy-time env var. The runtime reads it once and caches it. It costs one start-up dependency, and the role gets read access to that secret only. (ADR-1)

**Staff alerts are capped per window, extras dropped.** jimini@amazon.com chose a fixed cap per window over a batched digest. A digest would add a scheduled component. Staff can miss trips past the cap, so the trip-count alarm still counts them. jimini@amazon.com set the number at 5 per 15 minutes over 3 or 10: enough for staff to see a pattern without a flood. (ADR-3)

**The refusal message gives the office line only.** jimini@amazon.com: "do not suggest team member f/u." The proposed wording that offered a team follow-up lost, so the plan drops it from the message and from the tool docstring.

**At the per-call cap the call stays open.** jimini@amazon.com chose refuse-and-offer-help over ending the call. Ending it would cut off a patient who mistyped; every further attempt is refused without a store write. (ADR-5)

**Store-error alarms go to the existing escalation SNS topic subscribers.** jimini@amazon.com chose it over naming a stack owner, so no new channel is built.

**Monitoring is CloudWatch only, with no OpenTelemetry.** jimini@amazon.com rejected the default OpenTelemetry proposal. Metrics go straight to CloudWatch, alarms go to the existing escalation SNS topic, and a CloudWatch dashboard shows them.

**E-1 verification blocks the table work, and expiry alone has an in-memory path.** Review comment from jimini@amazon.com: the PRD says to verify before building, and the result decides whether the table is needed. A-1, A-3 and B-1 now wait for E-1; B-2 (per-call cap) starts at once since every outcome needs it. This corrects the earlier risk row that said the expiry fix needs the store: expiry alone can be fixed in memory by keeping the first-failure time with the count in `_failed_attempts`, with no table, HMAC secret, or IAM change. If a new call stays locked, scope is that fix (B-4) plus the per-call cap.

**C-1 depends on either store path, and the alert waits for verification.** Review comment from jimini@amazon.com: C-1 was wired only to the full path. It now needs B-2 and either B-1 (full scope) or B-4 (expiry-only), and the diagram has B-4 feeding C. The ops node is renamed E-2 to E-4 because E-1 comes first. The optional change was taken: B-3 (the SNS lockout alert) now waits for E-1, because the "stays locked" outcome means expiry and per-call cap only, with no alerts. Starting it early would have cost only 2 points, but it could be wasted work.

**The tool fails closed when the store is down.** jimini@amazon.com accepted the proposal. Failing open lets an attacker who causes throttling guess freely, and a fallback to the in-memory dict brings back the bug. (ADR-2)
