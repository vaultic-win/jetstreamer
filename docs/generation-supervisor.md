# generation-supervisor

**Design for review · account-updates · Foundation epochs 201–300**

**Implementation note** — See the [operator guide](../generation-supervisor/README.md) for available commands and deployment limits. The initial release supports independent controllers on separate servers with disjoint epoch ranges. Shared multi-host planning below describes a future deployment. Existing imported processes remain under their original controllers.

**A landing means the correct archive has passed authenticated R2 readback and public Jetstreamer playback, its matching checksum sidecar has been committed and read back, and the supervisor has durably verified the evidence.** Landing, local reclamation and historical audits have separate completion times.

## Review summary

| Decision | Proposed behavior |
|---|---|
| Who runs the campaign? | Rust owns every operation, admission, retry, proof and deletion. The only AI call is a scoped repair with one persistent conversation per epoch. |
| How does a host get snapshot access? | Reuse the operator’s existing Google Cloud CLI login, automatically renew access when Google permits it and request browser sign-in only when necessary. Prove a billed read as the actual download user. |
| How many lanes? | Fill the safe capacity of every enrolled host. Start with **250 GB output + 850 GB cache + measured GCS snapshot** per fresh lane. Learn conservative size estimates from Old Faithful CAR observations. |
| When will it finish? | Maintain a complete timestamped plan for every remaining epoch. Reoptimize on events and every minute. Always show the projected last landing, an uncertainty band and any assumed unblock dates. |
| When is an archive fully verified? | The checksum sidecar is the public commit. Confirm the pair and persist the matching proof once. Retire the live status independently. [Exact status and promotion contract](generation-supervisor-r2.md) |
| How is space recovered? | Reclaim eligible local data on the event that releases it. On pressure, park the safest closed data in the node's R2 scratch prefix. Restore on demand, verify locally, then automatically remove exactly those scratch objects. |
| What survives a restart? | All operation identities, evidence, claims, reservations, conversations and planned work. Adopt existing processes and reconcile unfinished transactions before acting again. |

Jump to [TUI](#1-what-the-operator-sees) · [Setup](#google-cloud-login-and-automatic-refresh) · [Epoch transitions](#3-epoch-state-machine) · [Status and promotion](#status-metadata-and-fully-verified-archives) · [Planning](#4-resource-planning-and-statistics) · [Repair](#5-repair-contract) · [Deletion rules](#6-storage-safety-and-immediate-reclamation) · [Recovery](#7-durable-execution-and-ctrlc)

## 1. What the operator sees

Illustrative layout with fictional numbers. All dates are UTC. `Finish` is an absolute time. `Left` is a duration.

```text
generation-supervisor    Foundation 201–300     52/100 verified 48 remaining    plan 184
Range finish  Dec 19 03:10   5d 06h left   P90 Dec 20 14:20   +1h 12m since plan 183
Assumes GCS restored by Dec 13 22:00 · both hosts available · primary alone Dec 21 06:30

    Landed epochs    ━ actual   ┄ forecast   ░ P10–P90           2.6 epochs/day observed
100 │                                                            ░░░░┄●
 80 │                                         ░░░░░░░░┄┄┄┄┄┄┄┄┄┄┄░░░░
 60 │                         ░░░░┄┄┄┄┄┄┄┄┄┄┄┄░░░░░░░
 52 │              ━━━━━━━━━━●┄┄┄┄░░░░
 40 │   ━━━━━━━━━━━          now
    └──── Dec 12 ───── Dec 13 ───── Dec 14 ───── Dec 16 ───── Dec 18 ───── Dec 19

Lane Host    Epoch State             Progress       TPS   Slots/s    Rate    State left   Epoch ETA (UTC)
 01  main      227 Generate          62% ██████░░░░ 3,930    2.05       —     22h 15m      Dec 15 04:00
 02  main      229 Warm up           80% ████████░░ 2,580    1.96       —      0h 31m      Dec 16 21:35
 03  main      256 Upload            76% ███████░░░     —       —   92 MB/s    0h 08m      Dec 13 23:10
 04  temp      260 Public playback   54% █████░░░░░ 251k    154.0       —      0h 22m      Dec 13 21:26*
 05  main      212 Repair index      2/4 steps          —       —       —      1h 10m ~    Dec 17 11:00 ~
 * existing archive audit, no new landing       ~ prior-based forecast     ! stalled or blocked

Host    Free    Promised growth   Restore    Reserve    Uncommitted   Replay busy/fit    Parked
main    3.8 TB      2.1 TB        0.2 TB     0.3 TB       1.2 TB           2/3          420 GB
temp    6.0 TB      0.1 TB        0.0 TB     0.3 TB       5.6 TB           0/0            0 GB

[1] Lanes   [2] Entire plan   [3] Storage   [4] Repairs   [5] Forecast history   [Enter] Inspect
```

The range header is visible on every screen, including when idle. Show the full date, year on rollover, remaining duration, confidence, forecast revision, bottleneck and change since last plan. On narrow terminals use a two-line lane row. Color supplements text.

- **Lane detail** shows epoch and attempt, host, exact phase and substep, phase progress, separate whole-epoch progress, elapsed time, replay slot and target, recent TPS and slots/s, bytes/s for transfers, state ETA, time to landing, landing date, confidence, sample age, and next dependency. A repair shows the failed stage and what it will resume.
- **Entire plan** shows every epoch, ordered by projected start or epoch number. Expand a row to see each remaining stage on a time axis, host, resource assignment, expected start/end, dependencies, restore and spill actions, and why the planner chose it. Show both wall-clock gaps and queued work. A blocked epoch gets a conditional start and expected release time.
- **R2 detail** shows the live phase, sample age, owner, confirmed status readback, archive identity, checksum commit, reader checks, proof state and any pending status cleanup. Separate the inventory-ready count from the fully verified count and show how much work remains to prove historical pairs.
- **Storage** ranks reclaimable bytes, outstanding deletion intents, spill and restore transfers, and every retained item with owner, reason and release trigger. **Repairs** shows agent status, failure evidence, patch, retry count and escalation. **Forecast history** compares predicted and actual landings.
- The TUI reads an event stream. Redrawing it never triggers a fleet scan or grants authority. Controls include pause new admissions, drain, replan, inspect an incident, and quit the UI.

## 2. Control boundary

Propose a workspace crate and binary named `generation-supervisor`. Use Tokio for worker events, SQLite in WAL mode with full durability on local storage, and the repository's Ratatui and Crossterm stack. The parent owns decisions. A restricted Rust executor on each enrolled machine runs only a signed, expiring job specification from that parent. A single-host installation uses the same interface locally.

| Component | Responsibility |
|---|---|
| Supervisor | Sole owner of the range, durable state, placements, retries, credentials broker, publication, retention and reports |
| Host executor | Reconcile OS processes, grant local reservations under a lock, enforce limits and independent guards, return measurements and receipts |
| Existing Rust engines | Snapshot intake, historical replay, archive checking, Jetstreamer playback, R2 synchronization, holding and retirement |
| Repair broker | Launch an isolated GPT Astra Ultra task for a specific failure and collect a typed result |
| TUI and dashboard | Display a projection of the same committed state and plan |

Reuse `jetstreamer-node` and its versioned historical workers, `jetstreamer-horizon-observe` for measurements and guards, `horizon_pipeline` for playback, and `jetstreamer-r2` for inventory, transfer, readback, status and retirement. Adapt the receipt gates from `jetstreamer-r2-progressive` into a single parent-controlled delivery queue. Start with one canonical publisher per destination. Avoid starting an independent competing uploader loop.

Pin the exact source, features, artifacts, rules and archive format used for each operation. Existing epoch-specific adapters keep working until a generic Rust adapter passes their tests. Preserve the current 30-minute authenticated inventory, all canonical status keys, readbacks, host plan and existing Gent board, including idle cycles. Use the same forecasts for the TUI and published status. Correct changed or missed estimates on events. Hand over the reporting schedule only after verifying native cadence and single-writer ownership.

### Google Cloud login and automatic refresh

**The only supported Google identity is the operator’s gcloud user login.** Run `generation-supervisor setup` on first use and when enrolling a host. A public verification host can skip Google setup entirely. A remote host can also consume approved, sealed inputs from the primary host. Never copy a personal login or credential database between machines.

#### First use

1. Run discovery as the intended snapshot download user on that host. Check the saved binding, absolute gcloud executable and the exact login-session `CLOUDSDK_CONFIG`. Foundation uses `ubuntu`, `/home/linuxbrew/.linuxbrew/bin/gcloud` and `/home/ubuntu/.config/gcloud`. Confirm the selected identity through gcloud. Never search for key files, read credential databases directly or substitute Application Default Credentials.
2. Reuse a previously approved identity if it validates. On first setup offer the active user account as the default. If multiple accounts exist, require explicit selection. If none is usable, show the sign-in command. Use personal login with no billing override by default. Confirm any explicit Requester Pays project separately. Never switch identities or billing projects automatically.
3. Test a real read-only metadata request for a pinned snapshot generation with prompts disabled. Use the downloader’s actual user, SDK configuration, network and explicit account and any approved billing override. Verify bucket, object name, generation, object identity, size, CRC32C and MD5 when supplied. Test prefix listing separately if a job needs inventory discovery. Repeat the exact check for each selected snapshot before transferring bytes.
4. Save the validated binding atomically with a redacted receipt containing host, user, config reference, account, billing project, source identity, timestamp and revision. A host can be ready for one bucket and blocked on another. Revalidate at restart or on configuration change. Repeat setup with a valid binding without creating another prompt, download or worker.

Example first run on Foundation

```text
Google Cloud snapshots · Foundation
Account               [Use active gcloud user]   [Select another signed-in user]
Requester Pays project [principal-lane-200702]
[Test and save]  [Sign in through browser]  [Skip GCS on this node]
```

If sign-in is necessary, show the command for the selected binding in the operator’s own terminal. For a fresh login there may be no known email yet. For reauthentication pass the already approved email as the positional account argument. Browser approval, passwords, MFA and any returned code remain with the operator.

```bash
CLOUDSDK_CONFIG="$HOME/.config/gcloud" gcloud auth login --no-launch-browser
```

#### Renewal and recovery

Run one host-local credential broker as the login owner. Give only this process access to the private, writable login configuration. Keep tokens, SDK databases and browser codes out of worktrees, logs, the supervisor database, TUI, agents and worker environments. The broker accepts only approved source operations. It has no IAM management commands. Leave the credential configuration of a live downloader intact until it drains.

| State or event | Required transition |
|---|---|
| Ready | Show the last successful test, identity, billing project and next check. Recheck before a dependent dispatch and while transfers are pending. Keep independent capabilities enabled. |
| Renewal due | Let gcloud use its own refresh mechanism with prompts disabled. Serialize checks per binding. If a supported interface gives an expiry time, request a fresh read five minutes before expiry, or halfway through a lifetime shorter than ten minutes. Otherwise validate at least every 45 minutes while GCS work is active or queued. Use an in-process timer. Never force a logout or assume a successful probe extended the session. |
| Renewed | Validate the selected identity and authenticated metadata again. Continue or resume the exact pinned generation from a verified partial extent. If the partial cannot be proved, release it under the local cleanup rules and restart just the download. |
| Sign-in required | On a reauthentication challenge, invalid refresh grant or repeated unauthenticated response after one silent retry, open one incident for all affected epochs. Show the exact sign-in command, account and host. Warn early when the provider exposes a session deadline. Silent token renewal cannot bypass mandatory sign-in or MFA. |
| Permission denied | A denial of `serviceusage.services.use` needs a billing administrator or a different explicitly authorized billing project. A denied object read needs the source owner. Identify the exact failing permission and suppress login prompts. Never change IAM or billing automatically. |
| Source changed | A missing or mismatched pinned generation triggers fresh source selection. A new login cannot authorize using a different snapshot without validating its lineage. |
| Waiting for operator | Offer **Recheck now** and retry the metadata test with backoff from one to fifteen minutes while the problem is relevant. Timeouts and transient transport errors use bounded retries. Clear a blocked state only on a successful matching test. Replan affected epochs immediately. |

Headless setup returns a structured error for a missing capability. The running supervisor never waits on stdin. Keep the affected epochs in the full plan with a conditional ETA, charge no replay attempt, and continue independent verification, reporting, delivery and work with proven local inputs. Surface the incident on the TUI. A credential failure never sends a secret to a repair agent or gives it access to this configuration.

#### Read-only acceptance example

For an enrolled account, the equivalent probe below runs as the login owner using the saved configuration. The example assumes `ACCOUNT` contains the approved email. Use a generation from the campaign manifest. This request reads metadata only.

```bash
URI='gs://mainnet-beta-ledger-us-ny5/98063464/hourly/snapshot-98265248-DvghQiGPuwA2Z9vaxgY298VVLyjq7JJhcUu4tW4Tp4YV.tar.zst#1632781182437991'
CLOUDSDK_CONFIG="$HOME/.config/gcloud" gcloud --quiet \
  --account="$ACCOUNT" \
  storage objects describe "$URI" --raw \
  --format='json(bucket,name,generation,id,size,crc32c,md5Hash)'
```

The expected size is 10,297,576,600 bytes, CRC32C is `hXnj/w==` and MD5 is `ilaS+BNIigbSVlscJ9mZ9w==`. The object ID is the exact bucket and name followed by the slash and generation. Keep this Google access independent of R2 read, publication and scratch roles.

## 3. Epoch state machine

A lane is a slot for executing work on a host. An epoch is a durable job that can release that capacity while it awaits a repair or its delivery turn. A fresh job always follows the table. Recovery can skip a step only by proving its exact output still valid.

| State | Success condition and next state |
|---|---|
| Reconcile | Authenticate inventory and inspect current claims, local outputs and recoverable checkpoints. Select the earliest unproved step. |
| Planned | Select a compatible runtime, exact GCS object generation and measured size, Old Faithful CAR identities, epoch boundaries, host and resource budget. A current locked fit grants admission. |
| Acquire snapshot | Download the pinned GCS object into private staging, verify length and checksums, then install atomically. Reuse a matching verified local or restored copy. |
| Warm up | Restore the correct Bank and replay from the bootstrap through the boundary. Validate continuity and checkpoint identity. No pre-epoch records enter the output. |
| Generate | Produce the epoch's `.jet` with the existing historical pipeline. Require every expected position including skipped slots, correct terminal state, clean worker and guard closure, and immutable output identity. |
| Local checks | Run required full verification, proof of history, checkpoint and overlap checks, and the current `account-updates` reader over the exact file. Seal the hash, counters and stream digest. |
| Upload | The parent invokes the Rust uploader with exclusive destination ownership and no overwrite. An uploaded archive without a sidecar is staged. |
| Authenticated readback | Stream the entire R2 object, hash it and match the local SHA-256 and pinned remote identity. |
| Public playback | Run the current Jetstreamer plugin from R2, pinned to the strong ETag and length. Require all slots, finalization, matching counters and semantic digest with the same verification settings. |
| Commit readiness | Recheck the source, current reader, remote identity and ownership. Conditionally create the canonical sidecar, read the pair back and persist the receipt. |
| Landed | Count the fully verified landing once and enqueue status retirement. Release storage dependencies and immediately schedule newly eligible cleanup. Record outstanding boundary checks independently. |

Some stages are already internal to one Rust upload invocation. Record their progress without running them twice. Keep the necessary local checks before upload and the independent public replay verification after upload.

**Entry and exception rules**

- A verified ready pair satisfies the epoch. An optional audit of an existing pair streams directly and cannot increment landings. A matching staged object resumes at its earliest missing proof. A sidecar alone, a conflicting object, or an ambiguous writer freezes that destination for reconciliation.
- A terminal error in any stage records evidence and enters **Repair**. The supervisor drains only the failed invocation, pins what the repair needs, releases other resources and advances unrelated jobs. A failed guard is a failure even when the main process exited successfully.
- **Repair → Validate fix → Reconcile** is the only automatic path out of repair. A blocked permission, policy conflict or inconclusive result enters **Needs attention** with a specific unblock condition. No elapsed timeout counts as success.
- A pause stops admissions. A lost worker becomes **Reconciling**. A capacity overrun invokes the storage procedure before emergency stop. No state transition grants a deletion right by itself.

### Status metadata and fully verified archives

The [R2 status and promotion specification](generation-supervisor-r2.md) is part of this design. It defines the exact fields, object metadata, receipt identities, write conditions, recovery rules and tests. Three keys serve separate purposes.

| Event | Public result | Supervisor action |
|---|---|---|
| Work starts or changes hands | `epoch-N.epoch-status.json` contains a measured size, elapsed time, supported phase and numeric ETA through verified publication. | Refresh and read back on each 30-minute observation and promptly on handoffs, errors or stale estimates. Audit every status in the assigned range. |
| Upload finishes | `epoch-N.jet` is staged without a checksum marker. | Authenticate every byte and independently replay the public object with the current reader. Compare the full local and remote reports. |
| All checks pass | Create `epoch-N.jet.sha256` only if absent. Its exact contents are `<64 lowercase hex>  epoch-N.jet\n`. | Re-observe both objects, validate the evidence chain and commit **Fully verified** once. |
| Landing is durable | Conditionally retire the owned live status and verify absence. | A failed status cleanup stays visible and retries independently. A missing status alone proves nothing about the archive. |

The separate [inventory decision table](generation-supervisor-r2.md#5-restart-and-conflict-rules) covers existing pairs, incomplete uploads and conflicting evidence. The [retirement protocol](generation-supervisor-r2.md#6-status-retirement) also addresses confirmed inactive work. Neither path gives an agent remote credentials.

## 4. Resource planning and statistics

Use bytes internally and decimal GB for these operator defaults. Obtain the snapshot's exact object length before committing a slot.

```text
Initial disk estimate = 250 GB final .jet + 850 GB peak replay cache + measured snapshot
                      + other incremental storage and any simultaneous staging copies
```

A 15 GB snapshot gives **1,115 GB** before other overhead. If 3,600 GB is uncommitted after all other charges, three such lanes fit by disk, leaving 255 GB. RAM, CPU, I/O, qualified runtime and guard availability can reduce that count. Do not reserve disk for a future lane merely because it appears on the plan.

**Admission on each backing device** must leave

```text
measured free bytes
  − protected headroom
  − remaining growth of already admitted jobs
  − concurrent restore, spill, staging and cleanup overhead
  − new job's incremental peak
  ≥ 0
```

Charge each byte once. Resident files already reduce free space. A cache includes AccountsDb, ledger, indexes and temporary replay files and excludes the output and separately measured snapshot. Include any separately staged CAR or local export, imports, evidence and retained checkpoints in the correct category. Count shared copies by physical identity. Check tmpfs against RAM. Recheck actual free space after every removal. Forecast reclamation can inform future start times but cannot fund a launch.

Track hard limits as well as expected usage. Bound writers by enforced quotas or an independent growth guard with room for stop latency. Account for effective CPU sets and siblings, RAM and swap, VMAs, I/O throughput, network, service overhead and existing non-campaign load. Admit only after the worker and guard identities match the plan. Guard enforcement and admission checks run independently of the UI.

### Learning from Old Faithful CAR size

Store one observation per attempt with the epoch, runtime and cache policy, host class, target CAR byte length, warmup distance, snapshot size and generation, final archive bytes, **peak allocated cache bytes**, simultaneous peak, phase timings and completion reason. Measure the cache high-water mark during replay, including temporary growth. An end-of-run directory size is insufficient.

- Show count, min, max, arithmetic mean, median and P95 for both archive and cache, grouped by CAR-size band and comparable replay profile. Retain exact samples and ratios `jet_bytes / car_bytes` and `peak_cache_bytes / car_bytes`. Plot both relationships and forecast errors. Separate warmup-heavy and resumed jobs.
- Cold start uses 250/850 GB. With enough comparable observations, fit each target from nearby CAR sizes using a conservative percentile of ratios multiplied by the actual CAR length. Adjust cache for warmup and runtime. Blend sparse estimates toward the defaults. Missing or out-of-range inputs retain a conservative fallback.
- An overrun raises the next reservation immediately. Failed or capped attempts provide lower bounds and never lower an estimate. Deduplicate retries of the same epoch in the fitted population. Keep all attempts in the audit. As an initial policy, require 20 independent comparable completions and successful backtesting before lowering a default. Limit downward revisions to 5% per recalibration and display the sample count and margin. These are tunable proposals.
- Use expected values for scheduling and conservative upper estimates for admission. Keep observations from storage pressure, failed attempts and completed epochs after deleting their bulky data.

### Always keep a complete schedule

The planner saves an immutable numbered plan containing every epoch in the configured range. Each unfinished epoch has a chain of remaining operations, proposed host, dependencies, estimated resource use, expected start and finish, confidence and fallback. The scheduler validates coverage and dependency order before atomically replacing the previous plan. If replanning fails, display the previous complete plan as stale and require a fresh fit before any new start.

1. Fix active work and real commitments in place. Keep paused and blocked jobs visible with a release assumption. Every dependency, including a restore or reader build, consumes modeled time and capacity.
2. Simulate compatible placements on a calendar for each host and device, the shared uploader, verification workers and bandwidth. Release replay capacity into another epoch as soon as the actual stage permits it. A queued archive still occupies disk.
3. Pack as many useful simultaneous replays as safely fit. Among feasible plans prefer the earliest range finish, then earlier individual landings, reduced spill traffic and less churn. Prioritize completions that free a bottleneck. Age waiting jobs to prevent starvation. Reorder queued work freely. Move running jobs only at a qualified handoff.
4. Use a fast greedy list schedule followed by bounded swaps and host moves. Replan on every meaningful event and at least once per minute from locally available counters. Keep the current placement on near ties. Apply the next action under a fresh lock and record any difference from the forecast. Urgent disk pressure and failures bypass the periodic interval.
5. Treat `dev-temp06` as continuously available until withdrawn. Give it replay, verification and readback jobs its actual resources and installed runtime support. Prefer portable or reproducible work. Include transfer times. Maintain a second forecast with that host removed. A disconnect fences new work and prompts reconciliation before takeover. Keep recovery records off the temporary machine.

### ETA calculations

- Compute TPS, slots/s and bytes/s from monotonic counter differences over the same worker invocation. Use a short smoothed rate for display and a longer robust rate blended with history for forecasting. Separate skipped slots from produced blocks. A counter reset starts a new series. Zero observed progress triggers a stall assessment.
- Estimate **state time left** from remaining units divided by the blended rate. For fixed-cost operations use historic duration conditioned on elapsed time. If progress is unavailable, display a labeled statistical prior. Fold in repair and retry allowances. Keep an overdue state visible instead of silently rolling its ETA forward.
- **Epoch landing ETA** includes the current stage's remaining time, later stage durations, restore and transfer time, queue delays, and contention. Display state progress in its natural units. Use modeled work duration for whole-epoch progress. Reserve 100% for a verified landing.
- **Range ETA is always present.** Replay the entire remaining plan against historical duration and failure distributions, using live rates, current queues and correlated host slowdowns. Each simulation finishes when the last required epoch lands. Report the median of those finish dates, a P10–P90 band, and the critical path. The cumulative graph counts landed epochs at each simulated time. Do not sum parallel lane durations or divide remaining epochs by the current lane count.
- With insufficient data, simulate a deterministic baseline with explicit configured stage and recovery budgets. For an indefinite external block, show an absolute conditional finish using the assumed release time, the assumption itself, and the delay per additional blocked day. Never present that date as guaranteed. Show a separate time to finish cleanup when it extends beyond landing. Save the model inputs, plan revision and forecast errors for calibration.

## 5. Repair contract

Every failed operation produces a fingerprint, immutable evidence and one durable repair ticket. The broker requests **GPT Astra Ultra** using a verified provider configuration, for example a noninteractive Codex runner with a strict output schema. Confirm that the selected runner really supports this model. If unavailable, keep the ticket queued and show the blocker. Do not silently substitute another model.

Give the agent the exact failure and epoch, redacted logs, relevant code and receipts, previous attempts, replay and archive rules from the pinned skill, repository instructions, allowed files, and a disposable worktree. Limit it to source edits, offline tests, diagnosis and proposed cleanup. A restricted OS account and mount, network and command controls deny cloud credentials, Git push, R2 writes, campaign-data mutation, supervisor sockets, process management, replay and verification. An isolated broker handles model communication. Untrusted patches run tests without secrets. Production tools and deletion policy remain outside the editable boundary.

The agent says it is done by returning a structured result matching its ticket and attempt. The following is an example.

```json
{
  "ticket": "E212-A4-F1",
  "state": "done",
  "diagnosis": "reader_bug",
  "patch": "sha256:…",
  "evidence": ["sha256:…"],
  "retry_from": "local_checks",
  "release_artifacts": ["repair-temp-1"]
}
```

The parent validates the result and patch against the pinned base and permitted paths, runs isolated tests, integrates qualifying changes on `account-updates` through the authorized Git policy, rebuilds and verifies the actual reader or replay artifact, performs safe cleanup, and automatically retries. A proposed path, arbitrary command, or success sentence cannot authorize an action. Edits that weaken safety, evidence, permissions or deletion gates require review. Serialize conflicting source changes and preserve already-running binaries.

| Diagnosis | Parent response |
|---|---|
| Snapshot, index or Bank problem | Recheck the source and resume from the earliest valid input or checkpoint. |
| Replay defect or bad local archive | Preserve compact failure evidence, invalidate dependent results and regenerate privately. |
| Reader defect | Preserve identical archive bytes, repair and qualify the reader, then repeat affected checks. |
| Transfer or permission failure | Reconcile actual remote state. Reuse valid bytes and retry the affected operation after recovery. |
| Unclear archive versus reader failure | Keep both copies. Run parent-controlled comparisons with independent evidence before deciding. |
| Conflicting canonical archive | Block replacement. Preserve it and require a distinct explicit replacement decision. |

A transient retry inside a bounded transfer is part of that operation. Any terminal error opens a ticket. Coalesce correlated failures such as one expired credential into one incident with affected epochs. Use retry backoff, a configurable concurrency cap and a circuit breaker after repeated identical failures. A stale or duplicate completion message has no effect.

### One continuing conversation per epoch

Persist the agent session against `(campaign_id, epoch)`, independent of lane, host, attempt, phase and worktree. Resume that exact conversation on every later invocation, including a verification failure after a successful replay repair. Allow one active repair turn per epoch. Queue additional evidence in order instead of starting competing conversations. Separate epochs never share a private transcript.

Before each turn, supply the new failure, result of the last fix, current source revision, changed rules, remaining restrictions and previous action IDs. Keep a durable, redacted message journal with patches, decisions, tests, rejected hypotheses and parent outcomes outside disposable worktrees and off the temporary host. If a provider thread expires or exceeds context, reconstruct the same logical conversation from the journal and a versioned summary with links to exact prior evidence. Record session changes. Refresh authority and evidence on every turn. Old conversation text never grants current authority.

## 6. Storage safety and immediate reclamation

Separate state machines govern the epoch, its R2 proof and live status, each local artifact, and each remote scratch set. The database records every allowed transition and rejects every other transition. A cleanup queue is driven by dependency changes. Agents have no retention veto and cannot grant deletion permission.

### Objects with different powers

| Object class | Permitted operations | Deletion rule |
|---|---|---|
| Canonical `epoch-N.jet` and `epoch-N.jet.sha256` | Read, verify, create if absent through the publisher | **No supervisor delete or overwrite transition**, even on repair, cancellation or disk emergency |
| `epoch-N.epoch-status.json` | Existing conditional status publisher and reconciler | Only the existing verified-completion or proven-inactive status lifecycle, with the exact current identity |
| Supervisor scratch set | Create immutable objects, verify, restore | Only the dedicated cleaner, after verified durable restoration of that exact set |
| Other keys, another node's scratch, historical holding prefixes | No mutation | Never eligible |
| Local artifact or checkout | Registered creation and use under a managed root | Eager retirement after the artifact's own dependencies and safety checks pass |

Make these distinct Rust types and distinct capabilities. The supervisor exposes no generic `delete(key)`, recursive R2 delete, lifecycle expiration or prefix sweep. A scratch deletion executor accepts a journaled object ID and restore receipt. It derives the exact key itself. It has no API to receive a URL, arbitrary key, prefix, or agent-generated path. Use independently restricted credentials or a small authenticated gateway for object-specific operations. A textual prefix alone does not enforce access control.

### Non-negotiable deletion predicates

Every predicate must resolve to true from current, durable evidence. An unknown answer protects the item and creates a specific reconciliation job. The check and action run under a fence that prevents an intervening new consumer or replacement.

```text
may_remove_local(copy) =
    registered_and_owned(copy) AND exact_identity(copy) AND closed_and_drained(copy)
    AND no_local_consumers(copy) AND no_pending_restore_pin(copy)
    AND artifact_release_proofs_pass(copy)
    AND (logical_data_obsolete(copy) OR verified_recoverable_elsewhere(copy))

may_delete_scratch(object) =
    object.class == Scratch AND exact_owned_set_member(object)
    AND object.node == registered_owner AND immutable_key_never_reused(object)
    AND durable_restore_receipt_matches(object.set)
    AND all_required_restores_complete(object.set)
    AND installed_bytes_rechecked_and_pinned(object.set)
    AND atomic_delete_of_that_exact_identity_is_enforced(object)
    AND journaled_delete_intent_exists(object)
```

There is no time, pressure, operator convenience or agent override term in either predicate. The local collector treats an empty reference count as a signal to check the release rules. The final irreversible action requires every check above.

### Local artifact machine

```text
Allocated → Writing → Closed → Retained ─┬→ Eligible → Removal intent → Removed
                                         └→ Parking → Parked locally releasable → Eligible
Ambiguity at any transition → Protected → Reconcile
```

Register the private directory or output **before** creation. Record host, mount, root, inode, generation, size, hash where applicable, creator, consumers, whether reproducible, and the entitlement to restore or discard it. Separate logical need from a requirement to keep a particular local copy. A consumer takes a durable reference in the same transaction that permits its use.

**Retirement is mandatory as soon as all predicates are true.** Each producer exit, receipt, checkpoint, cancellation, worktree handoff, dependency release, successful restore and restart triggers a targeted sweep. Process eligible items ahead of speculative preparation. Reconcile missed events on restart and on a bounded watchdog. Initially, start a removal attempt within ten seconds of eligibility on a healthy host. Surface overdue items by age, bytes and exact blocker.

| Local item | Earliest release event |
|---|---|
| Temporary download fragments, test logs and verification scratch | Transfer or check has drained, outputs and compact evidence are durable, and no retry needs the file. |
| Agent checkout and build directory | Patch and provenance captured, tests drained, binaries installed independently, and no build or sealed consumer requires that tree. Use Git worktree removal only for registered supervisor worktrees. |
| Replay cache, ledger or snapshot | Last live and staged reader releases it and the required recovery path is proved or obsolete. Shared inputs stay until the last consumer exits. |
| Failed attempt | Failure evidence and required diagnostic inputs captured. Remove other private state immediately. |
| Verified local archive | Canonical remote receipt, required full and plugin proofs, both adjacent-boundary receipts, and no remaining local consumer. A boundary hold on an archive does not pin unrelated caches. |
| Local copy being parked | Complete remote custody, qualified restoration path and every original artifact-specific release gate. |
| Compact evidence | Preserve while referenced by audit, recovery, production or lineage. Manage it separately from bulk directories. |

The remover first prevents new references and persists an intent while holding the local mutation lock. Recheck active and planned consumers, running processes, open descriptors, mappings, mount points, links and filesystem identity. Use descriptor-relative operations under a private managed root. Refuse symlinks, unexpected hard links, replaced files, untracked children and crossing mount boundaries. For trees, freeze a manifest and validate each entry. Do not follow a new path after a crash. Resume partial cleanup by reconciling that same manifest. Verify absence, sync the containing directory and measure actual free space before releasing any reservation.

### Disk pressure and R2 scratch machine

Provision an explicit stable, unique node mapping. The requested directory is the R2 key prefix **`generation-supervisor-[node-name]-scratch/`**, for example `generation-supervisor-dev-temp06-scratch/`. Verify ownership before the first write. Keep older holding areas under their original rules. Use a private R2 destination for any non-public data. Never stage credentials, private keys or sensitive logs.

Each transfer gets a never-reused random set ID under that prefix. Blob keys include the set ID and file digest. A manifest binds each relative path, mode, byte count, hash, owner, epoch, generation, expected consumer and restart cursor. A separate local durable record kept by the parent stores those identities and upload receipts. Never share an object between sets. A logical set can have multiple required consumers.

**Trigger** on any observed or forecast reservation overrun, insufficient admission headroom, or an unsafe time-to-full given measured write speed and spill time. Freeze new disk-consuming starts on that device. Run immediately eligible local cleanup, recalculate the shortfall and plan the smallest safe spill sufficient to clear it plus hysteresis. Rank cold, closed sets by actual relief, next-use deadline, transfer time and restore cost. Reserve spill bandwidth and staging first. Replan after each verified release. A pressure event does not wait for the reporting clock.

| Persisted state | Required event to advance | After a crash or refusal |
|---|---|---|
| Reserved | Closed, stable, restorable set and exact source identities. Allocate unique keys and write upload intent. | Keep local files. |
| Uploading | Create without overwrite, journal multipart ownership, publish the immutable manifest last. | Reconcile the exact upload and objects. Never restart a blind upload. |
| Verifying remote | Read every object back through authenticated R2, compare its full SHA-256 and length, recheck local identities, sync custody record. | Keep local files if any proof fails. |
| Parked | Recheck local release predicates, remove only the exact verified local copies and measure the reclaimed space. | Remote copy stays protected, even after partial local removal. |
| Restoring | Reserve full restore overlap. Restore into private staging, verify every hash, length and required attribute. | Reuse verified progress. Keep remote objects and discard only proven bad scratch fragments. |
| Restored | Install without clobber, sync files and directories, reopen and verify the installed set. Record all required consumers' acceptance and commit a durable restore receipt. | Without that receipt, the remote copy is still protected. |
| Delete pending | Lock the set, pin restored local data against removal, recheck local durability, exact manifest, ownership, remote identities and absence of other restore obligations. Commit a deletion intent for each exact key. | Re-evaluate safety before any retry. |
| Deleting | Conditionally delete only those exact owned object versions. Verify authenticated absence individually. Remove the manifest last. | An absent key is reconciled against its prior intent. A changed object is protected and escalated. Resume remaining keys only. |
| Cleared | Persist the final deletion receipts, release restore pins and run local cleanup again. | Terminal, never reuse the keys. |

Deletion is **automatic immediately after verified restore**, even with abundant disk space. Hold the restored local pin until the last remote deletion is reconciled. A crash after a successful restore but before cleanup must not strand the set. Use file content IDs for integrity and a new random operation ID on every later spill of the same bytes. Keep the restore manifest in the local journal until the last remote receipt is durable. A restored file with more live consumers stays pinned locally. A loss of the temporary host alone is never evidence of restoration.

Enforce conditional removal with a backend that atomically matches object identity or with an independently enforced exclusive per-object writer and single-use keys. Test that capability before enabling destructive operations. If the backend cannot safely enforce it, keep the objects and expose the exact blocker. A LIST result, stale HEAD, matching basename, deadline, or apparently empty lane is never deletion evidence. R2 garbage collection has no age-based fallback. Unknown or abandoned remote sets stay protected pending reconciliation.

**When only live data is left**, checkpoint a lower-priority lane using its qualified restart path, stop and drain it, then park the closed set. Never upload a live writable ledger as a restart point. If a checkpoint is impossible, the guard stops the threatened job before exhaustion and opens a repair with retained evidence. Do not overcommit on the expectation that compression, a future upload or another job finishing will save it.

## 7. Durable execution and Ctrl+C

The proposed CLI would support these operations.

```text
generation-supervisor run --range 201-300 --state /campaign/foundation
generation-supervisor tui --state /campaign/foundation
generation-supervisor plan --state /campaign/foundation
generation-supervisor explain --epoch 212
generation-supervisor explain-storage --node dev-temp06
```

The same `run` command resumes. The parent maintains a single-writer lock, a durable transition journal, and a table of pending effects. Host executors persist accepted operation IDs locally and can return the same outcome after a reconnect. Keep compact, independently recoverable receipts outside all cleanup roots. Never copy live SQLite database files as a backup. Use a consistent snapshot and restore test.

| Durable record | Minimum identity and purpose |
|---|---|
| Campaign and host | Range, rules revision, host identity, boot, controller generation, scratch mapping and lease |
| Epoch, attempt and operation | Phase, predecessor proofs, selected code and input digests, unique operation ID, state version and reason |
| Execution and reservation | Host, service, invocation ID, PID and start ticks, executable, guard, resource limits, heartbeat and final drain |
| Artifact and dependency | Stable ID, exact source or installed identity, consumers, release conditions, custody and deletion intents |
| Observation and plan | Counter series, resource high-water marks, model revision, assumptions, expected and actual timeline |
| Incident and session | Epoch-scoped thread, turn ID, redacted transcript, repair result, trial and validation outcome |

**Transition contract.** Validate the event against the current state version and fencing generation. In one transaction record the next state, prerequisites, reservations and uniquely keyed intent. Commit before doing I/O. Have the executor reconcile that ID before acting. Verify the result independently, then commit its receipt and release or acquire dependencies atomically. Duplicate acknowledgements do nothing. A new attempt gets a new ID only after resolving the old one. The goal is one externally visible result per operation, even when a request or receipt is lost.

**Ctrl+C in the UI** detaches it. **Ctrl+C in the owner process** stops issuing work, flushes state and leaves already-guarded services in their own execution scopes. Unattended workers retain resource limits and stop safely if required controls are lost. No executor independently begins another phase. Abrupt power loss uses the same reconciliation path.

On startup, fence stale owners, reconcile the ledger with services, files, R2 inventory, upload IDs, scratch custody and repair turns. Adopt a matching invocation. For a dead invocation, collect terminal evidence or recover from the last verified checkpoint. Restart only the affected phase if no safe checkpoint exists. Never trust a PID alone. A missing host or expired lease is insufficient proof that an old writer stopped. Require a confirmed drain or enforced fence before reassignment.

| Interruption | Required recovery |
|---|---|
| Service started, launch receipt missing | Find the exact operation and process identity. Adopt or reconcile its terminal result. |
| R2 upload completed, acknowledgement lost | Inspect the exact remote key and compare bytes. Resume readback without uploading again. |
| Sidecar created, local commit missing | Authenticate the pair and recover the complete proof chain. Count the landing once or retain evidence pending. |
| Repair reply lost | Resume or query the same epoch thread and turn. Never apply a patch twice. |
| Scratch upload verified, local retirement partial | Preserve remote custody and resume the recorded local removal operation. |
| Restore installed, cleanup lost | Verify the installed identities, reconstruct the restore receipt, then resume conditional deletion. |
| Local file absent after crash | Resolve against its removal intent and remeasure free space. A different inode stays untouched. |

### Worked example of disk recovery

Suppose a cache forecast grows by 120 GB and puts a host 80 GB below its protected floor. A 140 GB closed set for a later epoch has no active consumer. After checking the spill itself fits, the supervisor parks it, verifies all 140 GB through authenticated readback, then releases the local copy. If the filesystem actually returns 137 GB, the usable gain above the floor is **57 GB**. The planner books the later 140 GB restore and its staging overhead. When that set is installed and verified, the cleaner deletes its own blob keys and manifest and verifies their absence. If the host crashes during the second deletion, recovery checks the exact outstanding keys without touching any other object.

## 8. Validation and rollout

Before enabling mutations, model-check the storage transitions with multiple consumers, duplicate events, stale leases and an interrupt immediately before and after every external action. Exercise the actual backend on disposable test keys, including a concurrent replacement during conditional deletion. The following are release criteria.

1. No possible transition deletes or overwrites a canonical archive or sidecar, another host's key or an object with a changed identity.
2. No remote scratch deletion occurs without verified, durable restoration. No local removal loses the last required recovery copy. No path with an active or staged reader is removed.
3. Once all release predicates remain true and the backend is healthy, cleanup runs to completion without an agent decision. Test this both with ample space and near the guard threshold.
4. Repeated interruption at every phase, including mid-upload, post-sidecar and mid-cleanup, converges to the same verified outcome without duplicate writers or double counting.
5. A malicious repair response cannot upload, run campaign binaries, weaken checks or name something to delete. A second failure in the same epoch sees its prior history.
6. Every committed plan covers the full range, has feasible resource overlaps, produces a numeric range forecast with explicit assumptions and reflects real stalls. Backtest forecast and reservation errors against historical campaigns.
7. Pass every [status and promotion acceptance test](generation-supervisor-r2.md#7-required-acceptance-tests), including lost acknowledgements, concurrent owner changes, mismatched bytes and idempotent cleanup.
8. Removing the temporary host mid-job preserves ownership, evidence and the full fallback schedule.
9. Exercise first setup with zero, one and several gcloud user logins, the wrong OS user or SDK configuration, missing Requester Pays permission, denied source reads, bad generation and expired credentials. Prove that no secrets appear in logs or agent context, headless startup cannot hang, an active downloader stays untouched, and a repaired binding resumes only eligible jobs.
10. Simulate concurrent renewal across ten lanes, a process restart during renewal, a mandatory interactive challenge, a 403 after valid sign-in and expiry midway through a download. Expect one refresh per binding, one prompt per incident, no unauthorized fallback and no replay retry for an authentication failure.

Start in read-only shadow mode against the existing Foundation inventory and running services. Compare resource decisions, cleanup candidates and estimated landings to measured outcomes. Then hand over one disjoint epoch, then both machines, then the entire range. Prove crash recovery and scratch restore-and-clean on a disposable set before using real artifacts. Do not introduce a second writer or second reporting schedule during migration.

**Review decisions.** This draft assumes the supervisor can integrate tested, scope-limited source fixes through the existing branch policy, while safety-policy changes and canonical replacements require separate review. The exact Astra Ultra model binding, enforceable scratch deletion capability, node mappings, retention dependencies and numerical tuning defaults must be verified before rollout. This document changes no runtime or R2 policy.
