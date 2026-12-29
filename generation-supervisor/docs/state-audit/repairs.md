# Repair and recovery audit

Ranked by potential delay, then repeated work. These are source findings. The tests below are proposals. No runtime frequency or cost was measured. Paths are relative to `generation-supervisor/src/`.

## 1. A failed save can strand an investigator

`recovery/lane.rs:736-766,831-836,1023-1074,1119-1129,1312-1320` records the generation before launch and removes the job before saving the answer. If both the answer and fallback failure transactions roll back, the row still says this generation owns the turn. A failed launch followed by a failed save has the same effect. Later polls skip it even with no job. The legacy broker also yields to the lane owner (`repair/handback.rs:18-23`, `repair.rs:1313-1316`).

Even if the fallback succeeds, it records a generic session failure. For a merge reply reporting corroborated R2 corruption, a rollback after `alert` also loses the block on further merges (`recovery/lane.rs:599-637,1153-1158`).

Keep a pending completion until its transaction commits. Block merges while saving a corruption report. Retry transient writes with bounded backoff and recheck generation, ticket, transcript head and diagnostic each time. Reconcile orphaned launch records before issuing another turn. An uncertain push requires ancestry reconciliation first.

Inject two commit failures and recover in the same generation. Require one saved result and no second agent or push. Change the transcript head and require a hold. Fail the write after `alert` and verify the merge block survives recovery.

## 2. One invalid diagnostic can block dispatch for every open ticket

`recovery/lane.rs:81-96,768-829` builds all sessions before dispatch. A single projection error, such as an oversized diagnostic, aborts this pass even for otherwise eligible tickets. Another call before the five-second poll deadline returns success without checking anything (`recovery/lane.rs:732-735`). That can clear the shared investigation error (`engine.rs:3679-3701,4145-4152`).

Quarantine an error confined to one ticket with its evidence digest and a bounded recheck. Exclude that ticket from dispatch, handback and peer context. Keep database, ownership, generation and shared corruption failures global. Distinguish a skipped poll from a successful check.

Pair an oversized projection with a healthy ticket and poll again before the deadline. Only the healthy ticket should run. The refusal must stay visible. A shared database failure must stop both.

## 3. Saved reviews can prevent handback or repeat indefinitely

`recovery/lane.rs:918-985,1080-1107,1227-1237,1263-1285` leaves a rejected review present. It gets no merge inspection, and the lane cannot offer a retry basis until a replacement review establishes release coverage. Any saved review also disables the early worker check and blocked-turn pacing (`recovery/lane/pace.rs:33-45,94-101`). Worker enrollment checks the ticket and drain without surfacing this obstacle (`engine/routes/worker.rs:185-216`). A legacy PR with a number or head returns the same status each time, adding another controller exchange every 30 minutes (`recovery/agent/review.rs:87-92`, `recovery/lane.rs:1160-1175`).

Show unresolved reviews in the worker plan. Pace unchanged rejected discussions and retain the rejection until an independently verified replacement supersedes it. Park legacy PRs for explicit reconciliation. Never translate an old PR into a direct push or treat a rejected review as release coverage.

Test a worker enrollment against a rejected review, advance the clock through several unchanged polls and require no retry. Verify a replacement merge enters the execution release before handback. A legacy PR must issue no write.

## 4. A transient merge error forgets failed corrections

`recovery/lane.rs:938-968` starts the 1,800-second window before branch access. `recovery/agent/review.rs:54-76,93-120,145-164,185-197,217-284,405-435` retains the correction and base, but the failure, sample proof and round count live inside one attempt. If the second reviewer call fails after a failed test, the next poll starts at round one without the failure. The same image can reach testing again, including another sample download. The original wall-clock deadline still applies.

Persist the failed image digest, bounded reason and rounds spent for the exact proposal, tip, tree and check inputs. Require a changed correction after a code failure. Revalidate fresh samples and the full tested tree before sealing. Preserve the original deadline, ancestry checks and live push permit (`recovery/agent/pull.rs:366-455`, `recovery/lane.rs:530-597`).

Disconnect the reviewer after round one, reload and reject the identical failed image before download. Move the tip and require fresh checks. Simulate a lost push response and verify ancestry before any further write.

## 5. Provider limits apply unevenly across tickets

`recovery/agent/goal/provider.rs:6-90` groups rate limits with transport failures. `recovery/lane.rs:255-269,732-735,2165-2182` delays each session independently, starting at zero and doubling from 15 seconds to one hour. New tickets can keep submitting during an outage and simultaneous failures can retry together. In the separate repair broker, a later short delay overwrites an earlier longer block for the same configuration (`repair.rs:1048-1065,1371-1381`).

Distinguish explicit throttling from ticket-local transport, authentication and policy errors. For a shared provider and configuration, retain the latest applicable expiry and allow one recovery probe before resuming queued requests. Keep transient outages outside repair failure budgets.

Stagger two 429 responses, add a new ticket and restart during the cooldown. Require one probe at expiry, unchanged failure counts and no delay for another provider. A 403 must not enter the throttle path.

## 6. A valid worker prompt can become stale during the turn

`repair/handback.rs:110-131,653-733,751-812` binds the grant to the full configuration and rechecks mutable dispatch conditions on request and acceptance. A release change or pending status write can invalidate the answer (`engine.rs:1418-1437`). The worker notice was consumed when the prompt committed, so a declined mature session can wait 30 minutes (`recovery/lane.rs:240-253,1030-1036,1263-1297`, `recovery/lane/pace.rs:26-70`).

Record the reason for a declined handback. On a verified change to that blocker, schedule one fresh basis check subject to provider, intervention and review limits. Require a new decision for the new basis. Preserve both transactional grant checks.

Introduce a pending status write mid-turn, reject the old decision and clear the write. Require one new prompt and no automatic approval. Repeat with a changed release and a spent grant.

## 7. Idle polls and long conversations reread evidence

`recovery/lane.rs:900-914,977-990` scans peers before deciding whether an early worker poll can use a basis. When few incidents are close in time, each candidate can recheck nearly every other ticket every five seconds. Each incident validates multiple receipts (`repair/incident.rs:125-175,274-277`). Move the peer scan after the due check. Reuse advisory projections only within one consistent read snapshot. Always recompute authorization.

`recovery/lane.rs:1030-1033,1124,1313` and `recovery/chat.rs:15-52,72-157` repeatedly export and validate history, including once for each 16 KiB response fragment. A valid latest envelope over 96 KiB can leave the prompt with no previous messages. Validate once per transaction, append in sequence, and include a bounded reference to oversized exchanges while retaining the full transcript.

Count incident reads on blocked early polls. Compare transcript bytes, sequence and head for a long split reply. Exercise a 100 KiB last message and refuse a modified earlier record.

## 8. Recovery timers can miss their intended cadence

`recovery/mod.rs:565-591,891-919,935-942` bypasses the due check for matched owners. Failure before saving a fresh exit observation can repeat every three seconds despite a recorded retry delay of up to 900 seconds. The E230 edit queue can also repeat receipt checks while all six slots are busy (`recovery/mod.rs:382-399,698-702,751-759`). Track failed inspection attempts separately from last successful evidence. Bound retries, retain ownership and revalidate queued work immediately before dispatch.

`recovery/lane/comparison.rs:627-636,650-686,734-754` starts an in-memory one-hour cooldown before spawning the probe. A spawn failure consumes that hour, while restart forgets it. A finished probe also holds the only slot while its epoch has an active turn (`recovery/lane.rs:773-784`). Give spawn failures a short retry. Persist actual query cooldowns by site and stage completed results separately until the diagnostic can be checked again.

Use a fake clock for repeated owner failures, six occupied slots, a failed probe spawn and a restart after a simulated query. Ensure a second epoch can probe while a result waits. Never infer vacancy from a failed inspection or attach a result during an active turn.
