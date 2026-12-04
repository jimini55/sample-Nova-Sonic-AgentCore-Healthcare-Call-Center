# PRD

## 1. North Star

> The clinic that deploys this voice agent knows that no one can get into a patient's appointments by guessing their identity, and that a patient who is blocked can always reach a person for help.

jimini@amazon.com wrote this wording in place of the sentence proposed in turn 1.

## 2. Problem Statement

The patient authentication tool locks a caller out after 3 failed attempts, but it keeps the count in memory that resets per process. Each call most likely runs in its own isolated session, so each new call probably starts at 0. An attacker who knows a patient's name could reconnect repeatedly and guess the 4-digit SSN suffix (10,000 values) with 3 fresh tries per call. In the opposite case, a long-lived process never expires the count, so three bad attempts with a patient's name lock that patient out until restart. The cost today: [TODO: measure — number of attempts an attacker can make per hour]. Patients wrongly locked out: not applicable, because this is a demo with synthetic data and no real patients. The problem is unconfirmed: the verification step has not been run.

## 3. Customer

- **Primary customer:** the clinic, meaning the builder who deploys this sample voice agent and owns the risk. (Source: jimini@amazon.com, who named the clinic as the customer. They are not the customer.)
- **Key characteristics:** owns the deployment and the risk of unauthorized access to patient appointments. Patients who call in benefit, but the clinic decides and carries the risk.
- **Non-customers:** the demo user, and the security team (a reviewer, not a customer). Attackers are the adversary. Per-Cognito-user limits, CAPTCHA and voice bot detection serve other needs and are out of scope.

## 4. Evidence & Validation

This PRD is a hypothesis until the problem is verified. This is a demo with synthetic data and no production traffic, so there are no call volumes, failure counts or lockout complaints.

| Evidence | Source | Status |
|---|---|---|
| Counter is an in-process dict with no expiry | Code, authenticate_patient.py:21-23 (jimini@amazon.com) | Validated from code |
| Each call runs in its own isolated session, so the count likely restarts at 0 | AgentCore Runtime docs (each session runs in its own microVM) | Platform behavior documented; [TODO: validate that the count restarts at 0, using the verification step] |
| SSN last 4 has 10,000 possible values | Arithmetic | Validated |
| VDP report covers missing ownership checks (fixed in PR #44). It notes "no rate-limit or lockout" only for the four appointment tools, not authentication | jimini@amazon.com | Validated; it does not support this item. The item came from code review |
| "Authentication failed (attempt n/3)" lines in the deployed demo's CloudWatch logs | CloudWatch | [TODO: pull logs] |

**Unvalidated assumptions:**
- Session creation is fast enough to make brute force practical. Trying all 10,000 values at 3 per call takes about 3,334 calls. If AgentCore session limits mean that takes long enough to meet the §8 target (the target is not yet set), the brute-force part drops out; the expiry fix stays. About 1 new session per 13 minutes gives 30 days, the worst case; on average an attacker succeeds in about half that time. [TODO: check session-creation limits]
- A new call gets 3 fresh attempts (run the verification: fail 3 times, hang up, retry with the same demo patient name).
- Attackers can know a patient's name and script reconnects.
- Name-keyed lockout lets someone lock out a real patient. This follows from the design; frequency is not applicable for a synthetic demo.

## 5. Current State & Pain

1. A caller starts a call and gives a patient's name and SSN last 4.
2. The tool counts failed attempts in memory for that process.
3. After 3 failures it returns the lockout message.
4. The caller hangs up and starts a new call. The count most likely restarts at 0 (unconfirmed).

The workflow breaks at step 4: lockout does not carry across calls. If a process lives long, the count never expires, so a patient can stay locked out. Cost: [TODO: measure guesses per hour an attacker can make]. Lockout complaints: not applicable, because the demo has no real patients.

## 6. User Stories

**US-1: Lockout holds across calls**
As the clinic, I want a lockout from one call to apply in a new call so that an attacker cannot get fresh guesses by reconnecting.
**Acceptance criteria:**
- [ ] A lockout from one call still applies in a new call (new connection, new session).
- [ ] Concurrent failures from two calls are both counted, with no lost updates.
- [ ] No raw patient names are stored with the attempt records. The stored key is a keyed hash (HMAC with a secret key), not a plain hash, because names are easy to guess and a plain hash can be matched against a list of names.
**North star link:** Persistent lockout stops brute force of the SSN suffix.

---

**US-2: Lockout expires and success resets it**
As a patient, I want the lockout to expire after 15 minutes and to clear when I authenticate so that a stranger's failed guesses do not lock me out for long. (The patient is the beneficiary here. The customer stays the clinic, which owns the risk of patients being locked out.)
**Acceptance criteria:**
- [ ] After 15 minutes the lockout ends and the correct SSN works.
- [ ] Successful authentication resets the count.
- [ ] Expiry is enforced even if stored records are deleted late.
**North star link:** Limits the harm to legitimate patients from name-based lockout.

---

**US-3: Cap attempts per call**
As the clinic, I want a cap of 5 failed attempts per call, whatever the name, so that one call cannot cycle through many patient names.
**Acceptance criteria:**
- [ ] The 6th failed attempt in one call is refused, even with a different name each time.
- [ ] At the cap, the agent refuses further authentication with the neutral message and offers the office line or live escalation. [TODO: decide whether the call also ends.]
**North star link:** Closes the route of guessing across many patients in one call.

---

**US-4: A locked-out patient can reach a person**
As the clinic, I want every lockout response to offer the office line or live escalation so that a patient blocked by an outsider can still get help.
**Acceptance criteria:**
- [ ] Every lockout response offers the office line or live escalation.
- [ ] The window is fixed from the first failure; attempts during a lock do not extend it.
- [ ] The message is neutral ("too many attempts") and is the same whether or not the name exists.
- [ ] Staff are alerted when a per-name lockout trips, using a keyed hash (HMAC) of the name and no raw names.
- [ ] Alerts are limited or batched, so an attacker cycling names cannot flood staff. [TODO: set the limit; link to the escalation-spam item.]
**North star link:** A blocked patient can always reach a person, so lockout abuse cannot cut a patient off.

---

**US-5: Behavior is tested offline**
As the team, I want offline tests of the above, and the 84 existing tests still passing, so that we trust the change.
**Acceptance criteria:**
- [ ] Tests cover US-1 to US-4 using two sessions.
- [ ] The existing 84 tests pass.
**North star link:** Proves the lockout works consistently.

## 7. Proposed Solution (User Experience)

1. A caller fails authentication 3 times with a patient's name (US-1).
2. The caller hangs up and calls again with the same name.
3. The agent returns the existing lockout message right away (US-1).
4. Within one call, after 5 failed attempts under any names, the agent refuses more (US-3).
5. After 15 minutes, the real patient calls, gives the correct SSN and gets in (US-2).
6. Success clears the failure count (US-2).

The team set the storage, key, and infrastructure design in the idea as a fixed constraint. It belongs in the tech plan, not here.

## 8. Success Criteria

The team chose the acceptance criteria as the only measure of success. No outcome metric is set.

- Guardrail gap: the 30-day figure is the worst case for trying all 10,000 SSN suffixes. On average an attacker succeeds in about 17 days. At 3 guesses per 15 minutes (288 per day), the chance of success is about 3% per day per patient. That does not meet the north star of "no one can get in by guessing". [TODO: set the target, either expected time to success of at least X days or success probability per day of at most Y%.]
- Attempts allowed after a lockout, across new calls, move from [TODO: measure; likely 3 per call] to 0 within the 15-minute window.
- Failed attempts allowed per call move from unlimited across names (confirmed from code: the counter is per name, so one call can try 3 per name for any number of names) to 5.
- Good enough for v1: every acceptance criterion in section 6 passes and the 84 existing tests still pass.

## 9. Open Questions & Risks

**Open questions:**
- Does a new call really get fresh attempts? Run the verification before building and record the result.
- What do the CloudWatch logs and AgentCore session limits show?

**Risks:**
- Lockout denial of service: anyone who knows a name can lock that patient out, and an attacker can re-lock every window. The team kept the window at 15 minutes because shortening it weakens brute-force protection. Mitigation: office line or live escalation on every lockout, staff alerts, neutral message (US-4).
- The verification decides the scope, not whether to fix. The missing expiry is confirmed from code, so only the brute-force part can drop out:
  - New call gets fresh attempts: full scope.
  - New call stays locked: expiry and per-call cap only.
  - Mixed results: full scope.
- Known remaining risk: an attacker who tries 3 guesses each on 100 different patients is not stopped. The per-name limit does not cover it, and the per-call cap does not help because the attacker can reconnect. Closing it needs a per-caller limit, which is deferred.
- Staff alerts can be spammed by an attacker cycling names. US-4 asks for limited or batched alerts; the limit is not set.
- This document describes an unfixed weakness. Keep it internal until the fix ships, and check where "Approve" opens the PR before approving.

## 10. Out of Scope

- Per-Cognito-user limits: deferred. They need the JWT authorizer change, which belongs with the escalation-spam item.
- CAPTCHA or voice-based bot detection: cut from this version.
- Per-caller limit across many patients: deferred. It closes the many-names attack that per-name and per-call limits miss.
- Step-up verification by possession (a one-time code to the phone on file clears the name lock; for outbound calls, lock per call instead of per name): deferred to v2.
- Shortening the window or relying on expiry alone: cut. A shorter window weakens brute-force protection, and expiry alone lets an attacker re-lock every window.

## 11. Discovery: The 5 Customer Questions

Answers are from jimini@amazon.com.

**Q1: Who is the customer?** "Primary customer: the clinic, meaning the builder who deploys this sample and owns the risk. Not the customer: the demo user, and the security team (reviewer, not customer)."

**Q2: What is the problem or opportunity?** From the idea: the lockout count resets per process, which enables brute force and lockout denial of service. Confirmed from code: the counter is an in-process dict with no expiry. Unconfirmed: that new calls get fresh attempts.

**Q3: What is the most important customer benefit?** "No one can get into a patient's appointments by guessing their identity on the voice agent, and a patient who is blocked can always reach a person for help."

**Q4: How do you know what the customer needs?** No production data: a demo with synthetic data. The VDP report covers missing ownership checks, not authentication; this item came from code review. CloudWatch logs are not pulled. If a new call stays locked out, or if session limits make brute force meet the §8 target, the brute-force part drops out; the expiry fix stays.

**Q5: What does the experience look like?** Acceptance criteria from the idea, plus v1 rules from jimini@amazon.com: fixed window, office line on every lockout, staff alert, neutral message. v2: step-up verification by phone code.

**Discovery gaps:**
- Problem not verified (verification step not run).
- CloudWatch logs not pulled; no numbers on attack or lockout frequency.
- AgentCore session-creation limits not checked.
- No outcome metric beyond the acceptance criteria and the 30-day guardrail.
