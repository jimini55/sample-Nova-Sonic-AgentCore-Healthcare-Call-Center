# Technical Spec: Persistent authentication lockout

**PRD:** prd.md
**North Star:** The clinic that deploys this voice agent knows that no one can get into a patient's appointments by guessing their identity, and that a patient who is blocked can always reach a person for help.
**Author:** AIDLC Software Factory
**Status:** Draft

## 1. Context from the PRD

**North star:** see above (verbatim from PRD section 1).

**Primary customer:** the clinic, meaning the builder who deploys this sample voice agent and owns the risk of unauthorized access to patient appointments. Patients benefit; attackers are the adversary.

**Problem:** `authenticate_patient` keeps its failed-attempt count in the module-level dict `_failed_attempts` (`backend/tools/authenticate_patient.py:21-23`). It has no expiry and resets per process. Each call most likely runs in its own AgentCore microVM, so each call probably gets 3 fresh tries per name. Cost today: [TODO: measure guesses per hour an attacker can make]. This PRD is a hypothesis until the verification step runs (fail 3 times, hang up, retry with the same demo patient name). The missing expiry is confirmed from code.

| Story | Title | Acceptance criteria summary |
|---|---|---|
| US-1 | Lockout holds across calls | A lockout from one call applies in a new call; concurrent failures from two calls are both counted; no raw names stored, key is an HMAC. |
| US-2 | Lockout expires and success resets it | Lockout ends after 15 minutes and the correct SSN works; success resets the count; expiry is enforced even if records are deleted late. |
| US-3 | Cap attempts per call | The 6th failed attempt in one call is refused whatever the name; the agent refuses with the neutral message and offers the office line or live escalation. |
| US-4 | A locked-out patient can reach a person | Every lockout response offers the office line or escalation; the window is fixed from the first failure; the message is neutral and the same whether or not the name exists; staff are alerted on a per-name lockout using an HMAC of the name; alerts are limited or batched. |
| US-5 | Behavior is tested offline | Tests cover US-1 to US-4 with two sessions; the 84 existing tests pass. |

**Out of scope (the implementation must not reintroduce it):**
- Per-Cognito-user limits (need the JWT authorizer change).
- CAPTCHA or voice-based bot detection.
- A per-caller limit across many patients (deferred; known remaining risk).
- Step-up verification by a one-time phone code (v2).
- Shortening the window or relying on expiry alone.

**Open PRD [TODO] questions, carried forward:**
- [TODO: measure — number of attempts an attacker can make per hour]
- [TODO: validate that the count restarts at 0, using the verification step]
- [TODO: pull logs] ("Authentication failed (attempt n/3)" lines in CloudWatch)
- [TODO: check session-creation limits]
- [TODO: decide whether the call also ends.] (US-3, at the per-call cap) Settled in this plan: the call stays open (ADR-5).
- [TODO: set the limit; link to the escalation-spam item.] (US-4, staff alert limit) Settled in this plan: 5 alerts per 15 minutes, extras dropped (ADR-3).
- [TODO: set the target, either expected time to success of at least X days or success probability per day of at most Y%.] (PRD section 8)

## 2. Requirements

### 2.1 Functional Requirements

| Req ID | User Story | Requirement | Acceptance Criteria |
|---|---|---|---|
| FR-1 | US-1 | Store failed-attempt counts per name in a new DynamoDB table `AuthAttempts`, keyed by HMAC-SHA-256 of the normalized first and last name. `authenticate_patient` reads it with `ConsistentRead=True` before the patient lookup. | A lockout made in one session applies in a second session (new `PatientSession`). |
| FR-2 | US-1 | Count each failure with one atomic `UpdateItem` (`ADD FailedCount :one`). | Two concurrent failures leave `FailedCount` at 2. |
| FR-3 | US-1 | Store no raw name in `AuthAttempts`, in logs, or in alerts. | A scan of every `AuthAttempts` item finds no first or last name. |
| FR-4 | US-2 | Set `ExpiresAt` once, on the first failure (now + 15 minutes, env `AUTH_LOCKOUT_WINDOW_SECONDS`, default 900). Later failures and refused attempts do not move it. | A lock created at T is still in force at T+14 min and gone at T+15 min. |
| FR-5 | US-2 | Compare `ExpiresAt` to the clock in code. Treat an item with `ExpiresAt` in the past as absent and restart its count. TTL on `ExpiresAt` only cleans up. | With the item still in the table after `ExpiresAt`, the correct SSN authenticates. |
| FR-6 | US-2 | Delete the item on successful authentication. | After a success, the next failure counts 1 of 3. |
| FR-7 | US-3 | Count failed attempts in `PatientSession` (cap 5, env `AUTH_MAX_ATTEMPTS_PER_CALL`), whatever the name. Refuse the 6th with the neutral message. | In one session, 5 failures under 5 different names, then a 6th with a valid name and SSN is refused. |
| FR-8 | US-3, US-4 | Every refusal (per-name lock or per-call cap) returns one neutral message that gives the office line (1-800-555-ACME). It does not offer a team-member follow-up (team decision). The call stays open. The message is identical whether or not the name exists. | Lock responses for a real and a made-up name are byte-identical. |
| FR-9 | US-4 | When a failure sets the count to `MAX_ATTEMPTS` (3), publish one staff alert to the existing escalation SNS topic. It carries the HMAC key prefix, never a name. | A third failure publishes one alert; later refused attempts publish none. |
| FR-10 | US-4 | Cap staff alerts at a fixed number per window and drop the rest (team decision). Count alerts in a counter item in `AuthAttempts` (key `ALERT#<window start>`), using the same atomic `ADD`. | Past the cap, a trip still locks but publishes no alert. Cap: 5 per 15 minutes (env `AUTH_ALERT_CAP_PER_WINDOW`, default 5) (see ADR-3). |
| FR-11 | US-5 | Offline tests cover FR-1 to FR-9 with two sessions and moto. | See section 12. |

### 2.2 Non-Functional Requirements

| Req ID | Category | Requirement | How Measured | Driver |
|---|---|---|---|---|
| NFR-1 | Performance | The lockout check adds at most 50 ms p95 to a `authenticate_patient` call (one `GetItem`). | Timer log field `auth_lockout_check_ms`, p95 over the load test. [TODO: set target if the team wants a different budget] | Voice latency |
| NFR-2 | Scale | The table handles 10 failed attempts per second with no throttling. | PAY_PER_REQUEST; load test with 10 concurrent failures, count `ThrottledRequests` = 0. | Demo scale |
| NFR-3 | Reliability | No lost updates under concurrent failures. | Test with two concurrent failures leaves `FailedCount` = 2. | US-1 |
| NFR-4 | Reliability | If `AuthAttempts` is unreachable, authentication fails closed: refuse with the neutral message, never skip the check. | Fault-injection test with `ClientError` on `GetItem`. | North star |
| NFR-5 | Security | No raw names are stored. The HMAC key is not in code, the image, or logs. | Table scan test; repo grep for the key; review. | US-1 |
| NFR-6 | Security | The AgentCore role can reach `AuthAttempts` only through its own statement, with the four actions needed. | CDK synth assertion on the policy. | Least privilege |
| NFR-7 | Privacy | Logs hold no raw names or SSN digits (kept from today's logs). | Test that captured log output lacks the test names. | Existing pattern |
| NFR-8 | Observability | Lockout trips, per-call cap refusals and store errors are each counted. | See OPS-1. | Operations |
| NFR-9 | Operability | Window and per-call cap change by env var without a code change. | Test that setting the env var changes behavior. | PRD fixed values |
| NFR-10 | Compatibility | The tool signature and the success result shape stay as they are. The 84 existing tests pass. | Test suite run. | US-5 |
| NFR-11 | Cost | Demo scale; PAY_PER_REQUEST adds under 1 USD per month at the NFR-2 rate. No other cost applies. | AWS Cost Explorer for the table. | Demo |

### 2.3 Technical Prerequisites

| Req ID | Prerequisite | Why it's required |
|---|---|---|
| TP-1 | An HMAC secret key in an AWS Secrets Manager secret created by CDK (team decision), readable by the AgentCore role, with the secret ARN or name passed as env var `AUTH_HMAC_SECRET_ID`. The runtime reads it once at first use and caches it. | FR-1 and FR-3: a plain hash of a name can be matched against a list of names. |
| TP-2 | Run the verification step on a deployed stack and record the result in the ticket. | The PRD's scope table: full scope if a new call gets fresh attempts, expiry and per-call cap only if it stays locked. |
| TP-3 | `AuthAttempts` table, env var `AUTH_ATTEMPTS_TABLE`, and an IAM statement for the AgentCore role. | FR-1 to FR-6. |
| TP-4 | The moto fixture in `backend/tests/conftest.py` creates `AuthAttempts` and sets the env vars, and the `offline` fixture stops clearing `_failed_attempts`. | The module dict goes away, so the fixture line `modules[0]._failed_attempts.clear()` would raise. |

## 3. Constraints

- **Design is fixed (PRD decision):** DynamoDB `AuthAttempts` table, hashed-name key, atomic `ADD`, consistent read before lookup, TTL plus code-side expiry, per-call cap in `PatientSession`, table added in the CDK construct, role access to that table only, table name by env var. One deliberate change: HMAC replaces plain SHA-256 (PRD decision), and `ExpiresAt` is set once, not slid on every failure (PRD US-4 "fixed window").
- **Window 15 minutes and per-call cap 5 (PRD decision).**
- **Existing patterns:** tools are `@tool(context=True)` functions in `backend/tools/`, with a lazily built singleton `_db_client` and `get_db_client()`. Table names come from env vars read in `DynamoDBClient.__init__` (`backend/clients/dynamodb_client.py`). Infra lives in `infrastructure/cdk_constructs/` and is wired in `infrastructure/stacks/healthcare_stack.py`. CDK Nag (`AwsSolutionsChecks`) runs on synth, so new IAM wildcards need a suppression with a reason.
- **`PatientSession` is per call and in memory** (`backend/patient_session.py`); its docstring says it is not an authentication rate limiter. The per-call counter can live there; the cross-call one cannot.
- **Tests are offline:** `conftest.py` blocks real AWS HTTP and uses moto. No new test may reach the network.
- **No raw names or SSN digits in logs** (existing practice in `authenticate_patient`).
- **Out of scope items stay out** (section 1).
- **No new Python package** unless needed; `hmac` and `hashlib` come from the standard library.

## 4. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation | Early warning sign |
|---|---|---|---|---|
| Technical: a stale item past `ExpiresAt` still counts, so a patient stays locked (TTL lags up to days) | Medium | High | FR-5: compare `ExpiresAt` in code; conditional update restarts expired items; test with the item left in place | Test fails; patient locked past 15 min |
| Technical: the expiry-restart path races with a concurrent failure | Low | Medium | Conditional `UpdateItem` with a retry once on `ConditionalCheckFailedException`; concurrency test | Count off by one in the test |
| Data: HMAC key is lost or rotated, so old keys no longer match | Low | Low | Locks last 15 minutes; a rotation just clears them. Document it in the runbook | Sudden drop in lock trips |
| Data: a name that normalizes differently (case, spacing) dodges the lock | Medium | High | Normalize with the same strip/lower rule as today, and also collapse inner whitespace; test it. [TODO: investigate Unicode variants] | Test with variants finds a bypass |
| Integration: `AuthAttempts` unreachable or throttled during a call | Low | High | Fail closed (NFR-4, ADR-2); alarm on errors | OPS-1 error metric above zero |
| Integration: HMAC key source (Secrets Manager) is slow or down at start-up | Low | High | Read once per process and cache; fail closed if missing | Start-up errors in logs |
| Operational: an attacker cycling names floods staff alerts | Medium | Medium | FR-10 cap of 5 per window, extra alerts dropped | SNS publish rate |
| Operational: an attacker re-locks a real patient every 15 minutes | Medium | Medium | PRD mitigation: office line and escalation on every lockout, alert, neutral message | Repeat alerts for one key |
| Operational: the verification shows new calls stay locked, so the table is not needed for brute force | Low | Low | PRD scope table. Expiry-only path: store the first-failure time with the count in `_failed_attempts` and ignore entries older than the 15-minute window. This needs no table, HMAC secret, or IAM change. Scope is then this in-memory expiry fix plus the per-call cap (B-2, B-4). A-1 to A-3 and B-1 are not built. [TODO: confirm after TP-2] | TP-2 result |

**Accepted without mitigation:**
- An attacker who tries 3 guesses each on 100 patients is not stopped. The PRD defers a per-caller limit; it is a known remaining risk.
- The success probability per day (about 3% per patient) stays above the north star until the PRD sets a target. The PRD kept the 15-minute window on purpose.
- A burst of failures from two calls at the same moment can push the count one or two past 3 before a reader sees the lock. This is harmless: the lock holds either way.

## 5. Proposed Solution

When a caller gives a name and the last four SSN digits, `authenticate_patient` first checks the per-call cap on the `PatientSession`. If the call has already failed 5 times, it returns the neutral refusal at once (FR-7, FR-8). Next it normalizes the name, computes its HMAC-SHA-256 with the secret key, and reads that item from `AuthAttempts` with a consistent read (FR-1, FR-3). If the item exists, `ExpiresAt` is still in the future, and `FailedCount` is 3 or more, it returns the same neutral refusal (FR-4, FR-5, FR-8). An expired item counts as absent.

If neither check blocks, the tool looks the patient up as it does today. On a miss, it increments the per-call counter and sends one conditional `UpdateItem` that adds 1 to `FailedCount` and sets `ExpiresAt` only if it is unset (FR-2, FR-4). If the update returns a count of 3, the tool publishes one alert to the escalation SNS topic (FR-9, FR-10). The caller hears the existing "attempts remaining" message, computed from the new count. On a hit, the tool deletes the item (FR-6) and goes on exactly as today. A failed store call returns the neutral refusal (NFR-4).

Requirements not satisfied by this plan: the PRD's target for time to success is not a requirement here, because the PRD has not set it. At the per-call cap the tool only refuses and gives the office line; the call stays open (team decision, ADR-5).

## 6. Architecture

Changed components:
- `backend/tools/authenticate_patient.py`: remove `_failed_attempts`; call the new store; add the neutral refusal message.
- `backend/clients/auth_attempts_client.py` (new): `AuthAttemptsClient` with `get_lock_state`, `record_failure`, `clear`. It owns the table, the HMAC key and the clock.
- `backend/patient_session.py`: add `failed_attempts` (int) and two methods, `record_failed_attempt()` and `attempts_exhausted()`.
- `backend/clients/sns_client.py`: add `publish_lockout_alert(key_prefix)`, reusing the topic.
- `infrastructure/cdk_constructs/dynamodb_construct.py`: add the `AuthAttempts` table (not in `table_arns`, so the existing broad statement does not cover it).
- `infrastructure/cdk_constructs/agentcore_construct.py`: add env `AUTH_ATTEMPTS_TABLE` and a separate IAM statement for that table.
- `infrastructure/stacks/healthcare_stack.py`: pass the new table to `AgentCoreConstruct`.
- `backend/tests/conftest.py`: create the table in the `aws` fixture, set env vars, drop the `_failed_attempts` clears.

```mermaid
flowchart LR
  Caller -->|WebSocket /ws| Agent[agent.py + PatientSession]
  Agent --> Tool[authenticate_patient]
  Tool --> AC[AuthAttemptsClient]
  AC --> AA[(AuthAttempts)]
  AC --> Key[HMAC key source]
  Tool --> DB[DynamoDBClient -> Patients]
  Tool --> SNS[SNS escalation topic]
```

## 7. Sequence Diagrams

### 7.1 Existing flows (as-is)

`agent.py: websocket_endpoint` creates a `PatientSession` and passes it as `invocation_state["patient_session"]`. The model calls `authenticate_patient` (`tools/authenticate_patient.py`). The tool gets the session with `get_patient_session`, builds `attempt_key` from the lowercased names, and reads `_failed_attempts` (line 71). At 3 or more it returns the lockout message. Otherwise `DynamoDBClient.get_patient` queries `FirstLastSSNIndex`. On a miss it increments `_failed_attempts` (line 89); on a hit it pops the key (line 107), loads appointments, and calls `session.authenticate`. The dict lives in one process and never expires.

```mermaid
sequenceDiagram
  Model->>authenticate_patient: names, ssn
  authenticate_patient->>_failed_attempts: get(attempt_key)
  alt count >= 3
    authenticate_patient-->>Model: lockout message
  else
    authenticate_patient->>DynamoDBClient: get_patient
    alt not found
      authenticate_patient->>_failed_attempts: +1
    else found
      authenticate_patient->>_failed_attempts: pop
    end
  end
```

### 7.2 New flow (to-be)

```mermaid
sequenceDiagram
  Model->>authenticate_patient: names, ssn
  authenticate_patient->>PatientSession: attempts_exhausted?
  alt 5 failures this call
    authenticate_patient-->>Model: neutral refusal
  end
  authenticate_patient->>AuthAttemptsClient: get_lock_state(names)
  AuthAttemptsClient->>AuthAttempts: GetItem(HMAC key, ConsistentRead)
  alt locked and ExpiresAt in future
    authenticate_patient-->>Model: neutral refusal
  else
    authenticate_patient->>DynamoDBClient: get_patient
    alt not found
      authenticate_patient->>PatientSession: record_failed_attempt
      authenticate_patient->>AuthAttemptsClient: record_failure
      AuthAttemptsClient->>AuthAttempts: UpdateItem ADD FailedCount, set ExpiresAt if unset
      opt count == 3
        authenticate_patient->>SNS: lockout alert (key prefix)
      end
      authenticate_patient-->>Model: failed, N remaining
    else found
      authenticate_patient->>AuthAttemptsClient: clear
      AuthAttemptsClient->>AuthAttempts: DeleteItem
      authenticate_patient-->>Model: welcome, as today
    end
  end
```

### 7.3 Failure paths

`AuthAttempts` or the HMAC key is unavailable. The caller hears the neutral refusal; no patient lookup happens, and nothing is logged with a name.

```mermaid
sequenceDiagram
  Model->>authenticate_patient: names, ssn
  authenticate_patient->>AuthAttemptsClient: get_lock_state
  AuthAttemptsClient->>AuthAttempts: GetItem
  AuthAttempts--xAuthAttemptsClient: ClientError / throttled
  AuthAttemptsClient-->>authenticate_patient: StoreUnavailable
  authenticate_patient-->>Model: neutral refusal (office line, escalation)
```

If the SNS alert fails, the tool logs the error and still returns the lockout result: the lock holds, only the alert is lost.

## 8. Data Model

New table `nova-healthcare-auth-attempts` (CDK id `AuthAttemptsTable`), PAY_PER_REQUEST, `RemovalPolicy.DESTROY` like the others, CDK Nag DDB3 suppression with the same reason.

| Attribute | Type | Null | Notes |
|---|---|---|---|
| `NameKey` (partition key) | S | no | Hex HMAC-SHA-256 of `normalized_first + ":" + normalized_last` |
| `FailedCount` | N | no | Starts at 1 on the first failure; atomic `ADD` |
| `ExpiresAt` | N | no | Epoch seconds; set once at the first failure to now + window; TTL attribute |

No indexes. Queries: `GetItem` by `NameKey` (consistent), `UpdateItem` by `NameKey`, `DeleteItem` by `NameKey`.

Expired-item rule: `UpdateItem` carries `ConditionExpression: attribute_not_exists(ExpiresAt) OR ExpiresAt > :now`. If it fails, the item is stale, so a `PutItem` writes `FailedCount = 1` and a new `ExpiresAt`, conditional on the item still being stale; a second conflict retries the update once.

Migration: none; the table is new and empty. Backfill: none. Rollback: redeploy the previous stack; the table is deleted with it (demo data only). Existing tables do not change.

## 9. API Changes

No interface changes. The WebSocket `/ws` endpoint and the `authenticate_patient` tool signature stay as they are. The only visible change is the text of the refusal message (section 10). Authentication and authorization are unchanged (IAM/SigV4).

## 10. Agent Tool Changes

`authenticate_patient(first_name, last_name, ssn_last_four)` keeps its name, signature, docstring (the description the model sees) and result dict (`success`, `patient_id`, `patient_name`, `appointment_id`, `appointment_details`, `message`).

Changes:
- Refusals (per-name lock, per-call cap, store failure) return `success: false` and one fixed message: "For your security, I can't continue verifying identity right now. Please call our office at 1-800-555-ACME." The team set this wording and ruled out offering a team-member follow-up (jimini@amazon.com).
- The failure message "You have N attempt(s) remaining" is computed from the stored count.
- The docstring gains one line telling the model to read the refusal as given and not to offer a follow-up. The call stays open.
- Errors from the store do not raise; they return the refusal.

`escalate_to_agent` is unchanged.

## 11. Key Implementation Decisions

### ADR-1: Key names with HMAC-SHA-256, secret kept outside the table
**Status:** Accepted (PRD decision, jimini@amazon.com)
**Requirements affected:** FR-1, FR-3, FR-9, NFR-5, TP-1
**Context:** Names are easy to guess, so a plain SHA-256 of a name can be matched against a list.
**Decision:** Compute `HMAC-SHA-256(secret, normalized_first:normalized_last)` and use the hex digest as `NameKey`. Alerts carry only a short prefix of it.
**Alternatives considered:** Plain SHA-256 (the idea's design): lost because it is reversible by dictionary. Store raw names: lost because of FR-3.
**Consequences:** Needs a secret and its storage (TP-1, open). Rotating the key clears all locks. Slightly more code and one more start-up dependency.

### ADR-2: Fail closed when the attempts store is unavailable
**Status:** Accepted (jimini@amazon.com)
**Requirements affected:** FR-1, NFR-4
**Context:** If the store cannot be read, the tool must pick between skipping the check and refusing.
**Decision:** Refuse with the neutral message and offer the office line.
**Alternatives considered:** Fail open (skip the check): lost because an attacker who can cause throttling could then guess without limit. Fall back to the in-memory dict: lost because it brings back the bug.
**Consequences:** A DynamoDB outage blocks every authentication, though the patient lookup would also fail then. A mitigated cost: the office line is always offered.

### ADR-3: Alert once per lock trip, with a fixed cap per window and the rest dropped
**Status:** Accepted (jimini@amazon.com)
**Requirements affected:** FR-9, FR-10
**Context:** An attacker cycling names could trip many locks and flood staff. The PRD wants limited or batched alerts but sets no number.
**Decision:** Publish at the moment the count reaches 3 (once per name per window, because refused attempts never write). Add a global cap of 5 alerts per 15-minute window (jimini@amazon.com), counted in an `ALERT#<window start>` item in `AuthAttempts` with an atomic `ADD`; alerts past 5 are dropped.
**Alternatives considered:** Alert on every failure: lost, it floods. Batched digest (a scheduled Lambda): lost, the team chose the cap, and a digest adds a new component. Wait for the escalation-spam item: lost, the PRD asks for a limit in this version.
**Consequences:** Staff miss trips past the cap, and an attacker can use up the cap to hide a real trip. The CloudWatch trip-count alarm (OPS-2) still sees dropped ones.

### ADR-4: Fixed window set once, with code-side expiry and a conditional restart
**Status:** Accepted (PRD US-2 and US-4)
**Requirements affected:** FR-4, FR-5
**Context:** The idea sets `ExpiresAt = now + window` on every failure, which slides the window. The PRD says the window is fixed from the first failure. TTL deletion can lag.
**Decision:** Set `ExpiresAt` only when absent; compare it to the clock on every read; restart an expired item with a conditional write.
**Alternatives considered:** Sliding window: lost, it lets an attacker extend a patient's lock. Trust TTL alone: lost, deletion can lag.
**Consequences:** The update needs a condition and a retry path, so it is more complex and harder to test than one `UpdateItem`.

### ADR-5: At the per-call cap, refuse and keep the call open
**Status:** Accepted (jimini@amazon.com)
**Requirements affected:** FR-7, FR-8
**Context:** The PRD left open whether the call ends after 5 failures.
**Decision:** The tool refuses with the neutral message and the office line. The call stays open.
**Alternatives considered:** End the call: lost, because a patient who mistyped would be cut off, and the PRD's north star wants a blocked patient to reach help.
**Consequences:** An attacker can stay on the line, but every further attempt is refused without a store write, so it costs them time and gains nothing.

## 12. Testing Plan

| Req ID | Test Type | What it verifies | Defect it catches |
|---|---|---|---|
| FR-1 | Integration (moto, two `call_session`s) | 3 failures in session 1, then correct SSN in session 2 is refused | Count stays in process memory |
| FR-2, NFR-3 | Integration | Two concurrent failures from two sessions leave `FailedCount` = 2 | Read-then-write lost update |
| FR-3, NFR-7 | Integration | Scan `AuthAttempts` and captured logs for the test names | Raw name stored or logged |
| FR-3 | Unit | Same names give the same key; the key changes when the secret changes | Plain hash used |
| FR-4 | Integration with a fake clock | A fourth failure and a refused attempt do not move `ExpiresAt` | Sliding window |
| FR-5 | Integration with a fake clock | Item left in the table after `ExpiresAt`: correct SSN works, and a new failure restarts at 1 | Reliance on TTL deletion |
| FR-6 | Integration | Success deletes the item; next failure shows 2 remaining | Count not reset |
| FR-7 | Integration | 5 failures under 5 names, then a 6th with valid credentials is refused | Per-call cap missing |
| FR-8 | Integration | Refusal text equal for real and made-up names, and contains the office line | Name-existence leak |
| FR-9 | Integration | Alert at the third failure only; none on refused attempts; no raw name in the SNS message | Missing or duplicate alerts |
| FR-10 | Integration | 6 names trip locks in one window; exactly 5 publishes happen and all 6 locks hold | Alert flood |
| NFR-4 | Integration | `ClientError` on `GetItem`: neutral refusal, no patient lookup call | Fail open |
| NFR-6 | CDK synth assertion | Policy for `AuthAttempts` names only that table's ARN | Over-broad role |
| NFR-9 | Unit | Env var changes the window and the cap | Hard-coded values |

**Real versus fake:** moto stands in for DynamoDB and SNS (the repo's pattern); the clock is a fake injected into `AuthAttemptsClient`; the secret key is a test constant. The real BidiAgent dispatch from `call_session` is used.

**Failure paths (7.3):** NFR-4 test covers store failure; a second test makes SNS `Publish` fail and checks the lock still holds.

**Guards made to fail on purpose:** each new guard (lock check, per-call cap, expiry compare, no-raw-name scan) gets a test run first with the guard removed (or the secret stubbed to a plain hash) to see it fail, then restored. Record the result in the PR.

**Edge cases:** names with different case and extra spaces; apostrophes and "Mc" names; the exact second of expiry; 5th versus 6th per-call attempt; a success in the same call after 2 failures.

**New infrastructure:** `AuthAttempts` table and env vars in `conftest.py`; a fake clock helper.

**Existing tests affected:** `conftest.py` lines `modules[0]._failed_attempts.clear()` (two places) must go. Any existing test that reads `_failed_attempts` or counts DynamoDB calls on `authenticate_patient` must be updated. [TODO: investigate which of the 84 tests do.] Tests that assert the old lockout text need the new message.

## 13. Task Breakdown

### Workstream A: Infrastructure
| Task | Description | Dependencies | Points |
|---|---|---|---|
| A-1 | Add `AuthAttempts` table (PK `NameKey` S, TTL `ExpiresAt`, PAY_PER_REQUEST) to `dynamodb_construct.py`, expose it and its name in `table_names["auth_attempts"]`, keep it out of `table_arns`; add DDB3 suppression (TP-3) | E-1 | 2 |
| A-2 | In `agentcore_construct.py` add env `AUTH_ATTEMPTS_TABLE` and an IAM statement (GetItem, PutItem, UpdateItem, DeleteItem) for that table only; wire in `healthcare_stack.py`; add CDK synth assertion (NFR-6) | A-1 | 3 |
| A-3 | Create the HMAC secret in Secrets Manager with CDK (generated value), grant the AgentCore role `secretsmanager:GetSecretValue` on that secret only, pass `AUTH_HMAC_SECRET_ID` (TP-1) | A-2, E-1 | 3 |

### Workstream B: Backend store
| Task | Description | Dependencies | Points |
|---|---|---|---|
| B-1 | Create `clients/auth_attempts_client.py` with name normalization, HMAC key, `get_lock_state`, `record_failure` (conditional update, expired restart), `clear`, injectable clock (FR-1, FR-2, FR-3, FR-4, FR-5, FR-6) | E-1 | 5 |
| B-2 | Add `failed_attempts`, `record_failed_attempt`, `attempts_exhausted` to `PatientSession` (FR-7) | None | 1 |
| B-3 | Add `publish_lockout_alert` to `sns_client.py` (FR-9). Built only in full scope: the expiry-only outcome has no alerts | E-1 | 2 |
| B-4 | Expiry-only path, built only if E-1 shows a new call stays locked: store the first-failure time with the count in `_failed_attempts`, ignore entries older than the window, keep the window fixed from the first failure (FR-4, FR-5). Replaces A-1 to A-3, B-1 and the table-based parts of C-1 | E-1 | 2 |

### Workstream C: Tool
| Task | Description | Dependencies | Points |
|---|---|---|---|
| C-1 | Rewrite lockout logic in `authenticate_patient.py`: remove `_failed_attempts`, use B-2, neutral refusal (FR-8), fail closed (NFR-4), env window and cap (NFR-9). In expiry-only scope keep `_failed_attempts` with B-4's expiry | B-2, and B-1 (full scope) or B-4 (expiry-only) | 3 |
| C-2 | Alert on trip and the cap of 5 per window with dropped extras (FR-9, FR-10) | C-1, B-3 | 3 |
| C-3 | Add an `AuthAttempts` log field and the timer for the check (NFR-1, NFR-8) | C-1 | 1 |

### Workstream D: Tests
| Task | Description | Dependencies | Points |
|---|---|---|---|
| D-1 | Update `conftest.py`: create the table, set env vars, remove `_failed_attempts` clears, add fake clock (TP-4) | B-1 | 2 |
| D-2 | Write tests for FR-1 to FR-8 and NFR-3, NFR-4, NFR-7, NFR-9 per section 12, including the fail-on-purpose runs (FR-11) | C-1, D-1 | 5 |
| D-3 | Write alert tests (FR-9, FR-10) | C-2, D-1 | 2 |
| D-4 | Fix existing tests affected; run all 84 (NFR-10) | C-1, D-1 | 2 |

### Workstream E: Verification and operations
| Task | Description | Dependencies | Points |
|---|---|---|---|
| E-1 | Run the verification step on a deployed stack and record the result (TP-2) | None | 1 |
| E-2 | Emit lockout metrics to CloudWatch, no OpenTelemetry, and add the IAM permission for them (OPS-1) | C-1 | 2 |
| E-3 | Create the alarms (OPS-2) | E-2 | 2 |
| E-4 | Create the dashboard (OPS-3) and write the runbook for each alarm | E-2, E-3 | 2 |

## 14. Parallel Workstreams

```mermaid
flowchart LR
  A[A Infrastructure] --> D
  B[B Backend store] --> C[C Tool] --> D[D Tests]
  B4[B-4 in-memory expiry, only if new call stays locked] --> C
  C --> E[E-2 to E-4 ops]
  E1[E-1 verification] ==> A
  E1 ==> B1[B-1 store client]
  E1 ==> B4
  E1 ==> B3[B-3 SNS lockout alert]
```

- **Can start immediately:** E-1, B-2 (the per-call cap is needed in every outcome).
- **Blocked until:** E-1 is done for A-1, A-3, B-1, B-3 and B-4 (the result decides the scope: fresh attempts or mixed results mean full scope; new call stays locked means B-4 plus B-2 only, with no alerts, so B-3 waits for E-1); C-1 needs B-2 and either B-1 (full scope) or B-4 (expiry-only); C-2 needs C-1 and B-3; D-2 needs C-1 and D-1; E-2 to E-4 need C-1.
- **Fully parallel:** once E-1 is done, A and B touch different files.
- **Integration point:** C-1 joins the store, the session and the tool; D-2 and D-4 run against it, and the deployed stack check follows A-3.

## 15. Definition of Done

- [ ] Every FR passes its acceptance criteria (FR-1 to FR-11).
- [ ] Every NFR is measured as section 2.2 says; NFR-1 and NFR-2 have recorded numbers.
- [ ] Every failure path in 7.3 has a test.
- [ ] Every new guard was watched to fail on purpose.
- [ ] The 84 existing tests pass, with the changes listed in section 12.
- [ ] Existing patterns followed (tool singleton clients, env var table names, CDK construct layout, CDK Nag clean).
- [ ] No raw name appears in the table, logs or alerts.
- [ ] The verification result (TP-2) is written in the ticket and the scope matches the PRD table.
- [ ] OPS-1 to OPS-3 are in place and each alarm has a runbook.
- [ ] Open [TODO] items from section 1 are closed or carried to the next ticket.

## 16. Operational Requirements

```yaml
telemetry_standard: vendor
metrics_backend: cloudwatch
alarm_target: cloudwatch-alarm-to-escalation-sns-topic
dashboard_target: cloudwatch-dashboard
source: stated
confirmed: true
```

The team chose CloudWatch only, with no OpenTelemetry (jimini@amazon.com). The backend today only writes Python logs. Metrics go to CloudWatch directly, through `PutMetricData` or embedded metric format log lines. [TODO: investigate which works in AgentCore Runtime logs.]

### 16.1 Metrics
- **OPS-1:** Emit these metrics from `authenticate_patient` and `AuthAttemptsClient`: `auth.attempt.count` (count, every call to the tool), `auth.failure.count` (count), `auth.lockout.trip.count` (count, at count 3), `auth.lockout.refused.count` (count, per-name lock), `auth.percall_cap.refused.count` (count), `auth.store.error.count` (count), `auth.lockout_check.duration` (ms, p95 target 50 ms). Measured in CloudWatch.

### 16.2 Alarms
- **OPS-2:** (a) `auth.store.error.count` ≥ 1 in 5 minutes, one period: notify the escalation SNS topic subscribers. (b) `auth.lockout.trip.count` ≥ 5 in 15 minutes (the alert cap, so it fires when alerts begin to drop), one period: alert staff (possible name cycling). (c) `auth.lockout_check.duration` p95 > 50 ms over 5 minutes, 3 periods: ticket. Action target: the existing escalation SNS topic.

### 16.3 Dashboard
- **OPS-3:** One CloudWatch dashboard with panels: failures vs. attempts (`auth.failure.count`, `auth.attempt.count`), lock trips and refusals (`auth.lockout.trip.count`, `auth.lockout.refused.count`), per-call cap refusals, store errors, and check latency p95. Measured by the dashboard existing and each panel showing data in the deployed stack.

### 16.4 Incident response
- Store error alarm: severity high; page the existing escalation SNS topic subscribers (jimini@amazon.com); runbook: check the `AuthAttempts` table status and role policy, check the HMAC key source, and know that authentication is failing closed. Escalate to the stack owner after 30 minutes.
- Trip rate alarm: severity medium; staff review alerts; runbook: check for repeated keys (one patient re-locked) or many keys (name cycling), advise the clinic, and escalate to the security team if repeated.
- Latency alarm: severity low; ticket.
