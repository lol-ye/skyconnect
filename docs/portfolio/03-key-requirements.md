# 3. Key requirements

*Draft by Nicholas, 2026-12-05. Requirement IDs are from Assignment 1. The prototype plan maps them to the Assignment 2 workflows and the verification in section 8.*

| Requirement | What a user must be able to observe | Evidence |
|---|---|---|
| REQ-FS-001, REQ-FS-002 | The dispatcher sees the UTC schedule, records a delay and sees the revised estimate and at-risk flag. Automatic crew rechecks are a stretch item. | T3, T4 |
| REQ-PP-001, REQ-DM-001, NFR-PER-001 | Each booked passenger receives an in-app notice within 90 seconds of the delay. | T3 delivery and T8 timing |
| REQ-PP-002 | A passenger can select an eligible alternative and see confirmation. Seats and booking change together, and a repeated submission consumes only one seat. | T3, T5 |
| REQ-FS-005, NFR-INT-001 | When the simulated reservation provider is unavailable, the passenger sees an error and keeps the original booking. | T7 passenger case |
| REQ-CM-001, REQ-CM-002, NFR-COM-001 | A scheduler assigns a pilot subject to three simplified checks. Duties cannot overlap, rest must reach 10 consecutive hours and duty may last up to 13 hours. A failed or unknown check prevents approval. | T7, T9. Scheduler acceptance evidence is pending. |
| REQ-CM-006, NFR-SAF-001 | An override requires a reason and a fresh check. The audit identifies the actor, time, reason and outcome. | T5 durability and T10 override acceptance |
| REQ-SC-005, NFR-SEC-002 | The session identifies the signed-in user. Routes enforce roles and booking ownership. Passwords are hashed and five failed logins lock an account for 15 minutes. | T1, T2, T6 |
| NFR-PER-003 | At least 95% of 200 scripted requests receive responses within three seconds. | T8, sequential passenger reads on loopback |

The prototype uses synthetic records and a reservation simulator. Offline crew sync, cloud failover and payments are outside the delivery scope. [Project scope](../../PROJECT_PLAN.md) · [Test results](08-testing.md)
