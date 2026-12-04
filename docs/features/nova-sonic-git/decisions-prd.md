# Decisions — Persistent authentication lockout (PRD)

A running log of the decisions that shaped the requirements, newest session at the bottom, one paragraph each, so a later session does not re-argue something settled and the reasoning survives when the PRD is rewritten.

## Decisions

### 2026-12-04 — Initial PRD from the idea

**The idea's own description is the evidence.** No docs are attached and the VDP report is missing. jimini@amazon.com chose to proceed rather than wait for the report.

**The unconfirmed problem is recorded as a known gap.** The verification step has not run. jimini@amazon.com chose to proceed and record it, not block on it.

**The customer is not named, recorded as a known gap.** jimini@amazon.com chose to proceed without naming one.

**The acceptance criteria are the only measure of success.** jimini@amazon.com ruled out a separate outcome metric.

**Limiting harm to legitimate patients from name-based lockout is in scope.** jimini@amazon.com decided the PRD must address it, so it was not left as an accepted risk.

**The example values stay: a 15-minute window and 5 attempts per call.** jimini@amazon.com chose to keep them as given.

**The idea's design is a fixed constraint.** jimini@amazon.com decided to treat the design (storage, key, infra) as given, so the tech plan will not reopen it.

**Per-Cognito-user limits, CAPTCHA and voice bot detection are out of scope.** The idea states this; per-user limits need the JWT authorizer change, which belongs with the escalation-spam item.

### 2026-12-04 — Answers to the turn 1 questions (see the review round below for later changes)

**The north star is jimini@amazon.com's wording.** "No one can get into a patient's appointments by guessing their identity on the voice agent, and a patient who is blocked can always reach a person for help." It replaces the proposed sentence.

**The primary customer is the clinic.** jimini@amazon.com: the builder who deploys this sample and owns the risk. This reverses the earlier entry that left the customer unnamed. The demo user and the security team (reviewer, not customer) are not customers.

**The 15-minute window stays and expiry alone is not enough.** jimini@amazon.com: shortening it "directly weakens brute-force protection", and an attacker can re-lock every window. Both alternatives lost for those reasons.

**v1 limits lockout harm with a fixed window and a path to a person.** The window is fixed from the first failure and attempts during a lock do not extend it. Every lockout response offers the office line or live escalation. Staff are alerted when a per-name lockout trips, with a hashed name key and no raw names. The message is neutral and the same whether or not the name exists.

**Step-up verification is deferred to v2.** A one-time code to the phone on file clears the name lock; for outbound calls the dialed number proves possession, so the lock is per call. jimini@amazon.com set it as v2.

**The evidence is limited and the problem part-confirmed.** This is a demo with synthetic data and no production traffic. The VDP report covers ownership checks (PR #44), not authentication; this item came from code review. The in-process counter with no expiry is confirmed from code. The brute-force part is not worth fixing if a new call stays locked out, or if session limits make trying all 10,000 values take 30 days or more (about 1 session per 13 minutes). Even then, the missing expiry stays in scope as a small fix.

### 2026-12-04 — Review round

**The verification result sets scope by a decision table.** jimini@amazon.com: a new call that gets fresh attempts means full scope; a new call that stays locked means expiry and per-call cap only; mixed results mean full scope. This corrects the earlier risk line that the problem might not exist, because the missing expiry is confirmed from code.

**The 30-day guardrail is not enough for the north star.** jimini@amazon.com: 30 days is the worst case; the average is about 17 days, and 3 guesses per 15 minutes is about 3% per day per patient. The PRD admits the gap and leaves the target (expected time to success, or daily success probability) as a TODO. This corrects the earlier guardrail.

**Attacks across many patients stay a known remaining risk.** Per-name and per-call limits do not stop 3 guesses each on 100 patients, because the attacker can reconnect. A per-caller limit would close it and is deferred.

**Names are keyed with HMAC, not plain SHA-256.** jimini@amazon.com: names are easy to guess, so a plain hash can be matched against a list. This applies to the stored key and to alerts. It corrects the idea's design on this point.

**Staff alerts must be limited or batched.** An attacker cycling names could spam staff. jimini@amazon.com asked to add this to US-4, linked to the escalation-spam item.

**TODOs that can never be filled are marked not applicable.** Patients wrongly locked out and lockout complaints do not exist for a synthetic demo. The "unlimited across names" TODO is closed because the code confirms it. The line saying the VDP report is unavailable is removed: the report is held, but does not cover this item.

**US-4 gets tests, and US-3 states what happens at the cap.** Tests now cover US-1 to US-4. At the cap the agent refuses with the neutral message and offers the office line; whether the call ends is open.

**The scope gate uses the §8 target, not 30 days.** jimini@amazon.com: PRD §4 and Q4 said "not worth fixing" at 30 days or more, which contradicted §8 (30 days does not meet the north star) and §9 (the expiry fix stays either way). Both now say that if a new call stays locked or brute force meets the §8 target, the brute-force part drops out and the expiry fix stays. This corrects the 30-day gate in the earlier entry on evidence.

**Keep this document internal until the fix ships.** jimini@amazon.com: it describes an unfixed weakness and carries the VDP context. Check where "Approve" opens the PR first.
