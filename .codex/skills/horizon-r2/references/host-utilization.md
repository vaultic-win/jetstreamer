# Horizon host utilization

> For generation-supervisor, use [coordinator tending](coordinator.md) and its live planner. The older host targets, memory estimates and launch procedures below apply only to their original campaigns.

Use this guidance whenever choosing replay concurrency, resuming a host, replacing a completed
lane, or deciding whether the machine can safely do more work. The user's concurrency policy targets
90% system-memory utilization; measure verified upload throughput as the useful outcome as well.

## Current execution plan

Keep one `current_plan.md` in the host's campaign working directory. Record the assigned epoch
range and configured replay-lane target there. Read it on resume. The controlling agent owns
its decisions while other operators report their milestones.

Update the plan at **every 30-minute observation**, even when the chosen allocation still
fits, and **as soon as a decision changes** between observations. Examples include an
early finish, a failed start, a new disk or RAM constraint, or a change of launch order.
Record the observation time and decision time separately. Compare the previous plan with
what actually ran, report progress or the failed dependency, and explain the resulting
allocation. A clock or dashboard refresh alone does not complete the review.

Keep the following information together so another operator can execute the next step.

- Record host, range, executing count, target and shortfall. List each running epoch,
  phase, last measured progress and likely handoff. Track preparation, delivery and
  verification separately so each replay lane is counted once. For Foundation (201–300),
  also record how many distinct epochs are advancing in replay or verification toward the
  minimum target of three. Count an epoch once across both phases, using current invocation
  evidence. Backfill from the next qualified epoch when the combined count falls below target.
- Budget the **overlapping phases** of running jobs and prospective launches. Show
  physical free disk and available RAM, outstanding growth or peak working sets, guard
  reserves, and capacity left for the next action. Name the supporting measurement or
  receipt. Count resident data once and credit a release after its owner has drained and
  the space or reservation has actually been recovered.
- Choose which jobs can overlap and which should run in sequence. For each open lane,
  name the next epoch, operator, prerequisite, next action and trigger. Include useful
  stopped data eligible for retirement or offload, the bytes it would release, and any
  restore deadline. Mark missing quantities as unknown and identify how to measure them.
- Take the next feasible action and record its outcome. A subtarget plan needs a concrete
  recovery step and a fallback if its dependency slips. If the plan holds, record which
  progress and resource measurements support keeping it. Leave the next decision time
  or event visible. Keep current decisions easy to find by replacing superseded entries.

## Recover idle replay lanes

Keep several replay lanes executing whenever the memory-selected target and qualified work permit.
Use the host's configured operating target and measured per-lane resource demand. Show executing
lanes as a count against that target on the host's dashboard for its assigned range. Once at target, make replacement preparation the first
priority. In `current_plan.md`, match each expected opening to its next epoch or checkpoint,
owner, remaining preparation and launch trigger. Stage independent inputs and builds while
the current workers run. Reconcile the actual released resources at handoff.
Assess this at the start of each campaign work cycle, after a lane completes or fails, and after
cleanup or offload makes room. Use the accepted coordinated sample and authenticated events;
retain the single 30-minute resource-observation cadence. Do not wait for the user to ask why the
host is idle. Compare four distinct counts: desired, actually executing, admitted but waiting, and
proven. Derive the desired count from the existing RSS policy; dividing RAM by a worker's hard
`MemoryMax` is not the memory-utilization target. Check the accepted capacity receipt before
answering a capacity question and label any unqualified estimate explicitly.

For every idle lane, start its next action or name the exact resource or receipt it needs.
While that prerequisite runs, advance independent preparation or repair immediately.
Trigger the dependent step on the required receipt. A service-wide dependency can delay
admission past a completed substep. Bind the handoff to the substep that frees the resource
or supplies the evidence.

### Automatic checkpoint handoffs

Before a bounded replay ends, register its planned successor with the host controller, including
the exact predecessor invocation, terminal checkpoint, next interval, and qualified operators.
At the verified terminal and guard drain, run the next applicable preparation, admission, or
launch step. Let a verified prerequisite receipt trigger the dependent step. Fit the successor
against the live roster under the existing operation lock and require the usual guard and
first-progress checks.

Wire the existing controller or service manager to each transition while the predecessor
runs. For example, a clean replay with a verified terminal and drained guard triggers PoH
verification. Its successful completion receipt triggers the next qualified intake, replay,
or delivery step. If intake is needed, chain verified custody to inspection and inspection
to the prepared replay admission. Exercise the success, failed-receipt, and duplicate-trigger
paths before arming a new handoff. Install and verify the receipt trigger before
the predecessor exits. Use a persistent service-manager or controller trigger so
the transition survives an interactive session exit. On an already-closed
predecessor, reconcile the existing receipt as part of installation.

Key each transition by the predecessor invocation, accepted receipt identity, and successor
scope. Reconcile a recorded launch with the service manager under the operation lock before
retrying. Check receipts on controller restart so a missed event is recovered and a duplicate
event cannot launch a second worker. Check live fit immediately after the prerequisite passes.
When fit needs a new roster, retry as that roster commits. Record the specific pending
prerequisite or failed check in the plan and dashboard, including any transition that still
requires preparation. A closed interval with an eligible successor does not need a user
message or a separate observation timer.

When executing lanes are below target, the main agent owns the path to the next actual replay:

1. Check disjoint missing epochs across the full assigned range. Fill available proven capacity
   through fresh admission; expand beyond it by one guarded experiment under the existing policy.
   Prepare replacement candidates while current lanes run, including input, compatibility and
   accounting prerequisites; obtain fresh admission at launch rather than reusing stale approval.
2. If no candidate qualifies, identify each candidate's exact gate and execute the shortest safe
   step that opens a lane in the same cycle. Delegate independent epoch repair while the main agent
   advances admission and backfill. A backlog entry or an unchanged next-action description is
   insufficient. Record the attempted action, its result and the remaining critical dependency.
3. Treat obsolete reservations as active accounting repairs. Authenticate terminal owners and
   qualify release of ended obligations while retaining raw history and required artifacts. If an
   immutable live guard still includes a dead owner's reservation, qualify the required consumer
   and guard handoff; do not weaken the live guard or keep repeating its floor as the final answer.
4. When disk is the limiting resource, use the host's already authorized R2 scratch prefix through
   [the holding lifecycle](r2-holding.md). Reclaim completed, unneeded local data first; then park
   eligible closed artifacts with authenticated readback before retiring their exact local copies.
   If those measures are insufficient, use qualified checkpoint/stop/offload/restore/resume for
   selected work. Account for restore overlap, transfer time and executing write commitments, and
   identify which candidate the reclaimed bytes will admit. Keep the memory-selected target. Missing
   safe checkpoint, offload or recovery support is implementation work to advance, rather than a reason
   to accept an indefinitely reduced lane count. Preserve healthy unsupported jobs while qualifying
   that support on isolated work.
   Record an actual park/retire/restore action and its result, or the precise failed gate and the
   qualification action taken. Reuse the recorded host-prefix authorization. Do not reduce the
   desired count because local disk is full or count proposed offloads as reclaimed capacity.
   Bind each disk-blocked candidate to a concrete rotation budget: its local byte deficit, the
   eligible artifact set and verified reclaimable bytes, the next runnable working set to retain,
   restore staging/transfer allowance, and the next executable transition. Recompute fit after
   actual retirement against all live floors and growth claims. If one candidate still cannot
   fit, advance another disjoint candidate while resolving that deficit; do not stall the entire
   backfill queue behind one oversized epoch.
   Compare a rotating schedule with keeping every future epoch's inputs resident. Use the
   [phase-by-phase rotation budget](r2-holding.md#rotation-budget) to identify the largest safe
   concurrent working set and begin the next qualified transfer before those inputs are needed.
   Keep live commitments until their release is proven. Credit disk reclaimed by parking only after measured local retirement.

At every next-lane fit decision, assess eligible cleanup and offload sets alongside local disk
claims, even before disk is exhausted. If disk is not the failed gate, advance the actual accounting,
input or admission dependency; extra free space alone does not resolve it. Skill maintenance and
Git publication do not replace this operational action or close the recorded lane shortfall.

Required status correction and safety work remain immediate. Beyond those obligations, prioritize
opening replay lanes over discretionary optimization, repetitive metadata preparation or further
polish on one delivery job. Keep delivery moving alongside replay. A zero-lane interval is not a
healthy waiting state merely because an exporter, controller, watcher or repair agent is running.
Do not claim recovery from a prepared source packet, passing tests, a seal or a queued service:
verify the real worker identity, genuine guard and useful replay execution. Report replay lanes
separately from input preparation, export, verification, upload and parked work, with the sample
time, target, shortfall, concrete blocker and action taken to close it.

Carry unresolved lane shortfalls into the next work cycle as the main agent's immediate task.
Check the last attempt's result and execute its next dependency rather than recreating an already
qualified tool, repeating a source-only handoff or waiting for the next observation. Use existing
evidence and specific job completions between routine observations. If a prerequisite genuinely
requires a newer coordinated sample, prepare the executable continuation for that sample and
advance independent candidates meanwhile. Preserve the single observation cadence. Report a
shortfall as unresolved until useful guarded replay is observed; paperwork alone cannot close it.

## Establish the operating point

Inventory exact live producer/controller invocation IDs, zero-restart state, managed epoch claims,
scratch paths, guards, and authenticated R2 ready pairs before making a capacity decision. Exclude
duplicate or already-complete work. Record the host totals and the effective limits that can block
another lane:

- controller CPU arithmetic and per-lane quota;
- protected memory, memory reserve, scheduling admission, `MemoryHigh`, and `MemoryMax`;
- physical scratch use, evidence-backed remaining-growth claims, candidate incremental peak, and
  effective thresholds of the currently bound guards;
- live worker VMA counts, `vm.max_map_count`, the configured VMA stop, and credible VMA growth;
- I/O pressure, major faults, memory pressure, and any current verifier, uploader, or snapshot
  activity that materially contends with replay.

Before testing a guard alongside a live verifier, inspect the verifier's service and process
selectors. A host-wide census can match a fixture by its unit prefix or executable name across
systemd slices, including a node that is still validating inputs. Use a distinct fixture name
when it exercises the same behavior. If the test requires a production name, use an isolated
manager or wait for the verifier's next safe boundary. Before running a native preflight, check
that the active capacity provider accounts for that exact probe and its reservation.

On a busy host a global systemd reload can delay a guard's read-only manager queries past their
deadline and terminate an in-memory verification.
For a new, previously unloaded unit, install the qualified files in the unit search path
and inspect `LoadState`, `FragmentPath`, `NeedDaemonReload` and the effective `Paths` or
`ExecStart`. When the manager has loaded the intended definition, start the intended
unit directly. If boot persistence is required, use `systemctl --no-reload enable UNIT`
and verify the resulting link. Check the trigger condition before starting a path unit.
An already-present marker dispatches its service immediately. A changed definition that
is already loaded needs a suitable reload window or a separately qualified new unit.

Linking a dormant systemd unit with the default reload can clear the display-only
timestamps and PID embedded in `ExecStart` while the invocation and authoritative `MainPID`
remain live. Use the reviewed command-identity comparison for that case: exact executable,
arguments and `ignore_errors`, alongside unchanged invocation ID, `MainPID`, state and restart
count. Preserve raw observations. Do not treat display metadata loss as a restart, or normalize
away an actual command or owner change.

For qualified guard observation metadata whose source mode is mutable (for example root-owned
`0600` receipts), use its reviewed size bound and a no-follow stable capture of the exact original
bytes. Bind source path, SHA-256 and file identity before/after the read and at path recheck; ignore
only access-time changes caused by reading. Preserve the source ownership/mode and original schema,
then preserve the captured bytes as separate immutable observation evidence. Do not chmod the original,
relax immutable authority readers or promote a captured observation into launch/stop authority.

### Reconcile periodic guard invocations

Include each live producer's protective guard service in the fleet census, including ordinary
singleton guards. When the installed helper has no authenticated completed-guard rollover adapter,
run reconciliation inside the intersection of all relevant completed guard windows. Authenticate
each actual successful, inactive guard invocation, its no-trip receipt, unchanged producer/plan
bindings and armed timer deadline. Keep every actor in the census and preserve failures; an
unsupported guard name needs its real evidence, never a suffix-only normalization exemption.

If the intersection is too short, the existing immutable contracts may permit advancing the
safety checks once during that coordinated cycle. For manually startable `Type=oneshot` guards
with `Restart=no`, no `RemainAfterExit`, and timers driven only by `OnUnitInactiveSec`, one
`systemctl start GUARD_A GUARD_B` request can bring the unchanged checks together. An already
running activation may be coalesced. Authenticate each actual completion and receipt; a successful
start request alone proves neither protection nor synchronization. Honor any genuine safety trip
through the normal failure lifecycle. Preserve producer invocations, timer definitions and limits.

Derive the usable window from the earliest actual armed next deadline after completion. Retain
the qualified minimum window and execute the final preflight and fleet CLI consecutively in one
bounded operator call: an intervening model/tool handoff can consume the window. Select execution
timeouts from successful complete native runs and the operation's accepted limits, with a stop
margin. A failed fast run is not a duration estimate. A quiet dispatch window proves only the
initial guard state; it does not prove that a longer operation can safely span later guard
invocations. If the complete operation cannot fit, qualify genuine completed-guard rollover or a
supported handoff under the existing contracts instead of shortening required work to fit.
Preserve a timeout as a failed original invocation, then use a distinct reviewed attempt with
appropriate full-operation limits and unchanged protection. Unit tests and sealing alone cannot
establish operational success. This procedure grants no producer restart, timer stop/edit, unsupported rollover bypass
or repeated replay observer. Routine replay/resource observations and status audits remain on the
single 30-minute cadence.

Compare set-valued native properties such as `RestrictAddressFamilies` as exact sets; systemd
may reorder them. Preserve the raw response and reject duplicate or unexpected members. Capture
long JSON reports with `journalctl --all --output=json`: the default JSON output can replace a
long `MESSAGE` with `null`. Recover the same invocation's complete record before treating a report
as missing or retrying useful work.

`systemctl show` can omit an empty complex array such as `ExecStartPre`, even with
`--all`. Do not infer an empty property from missing text. When a required service
property is omitted, obtain the exact typed D-Bus property from that service's
escaped unit object and validate its type and empty-array value before representing
it as empty. Reject missing, malformed, unknown or nonempty evidence, and preserve
the actual query and all existing native identity and pre-start checks.

### Gate copy and build starts on actual guard proof

For a new copy or build whose guard must be bound after systemd assigns its invocation, make
useful work conditional on proof of the first genuine timer-driven guard success. A pre-start
sleep only provides setup time; it cannot authorize work when setup is delayed or interrupted.
Use a tested native pre-start check for a Root-sealed token beneath the actual `${INVOCATION_ID}`.
Publish that token only after the exact guard exits zero with no trip while the matching actor
remains in `activating/start-pre`, with zero restarts and `MainPID=0`. Bind the guard, actor,
admission and original journal evidence. Keep the guard active through the real operation.

Finish static review, directory setup, prerequisite sealing and the token-publication recipe before
activating the actor. Prewrite and check the bounded dynamic sequence that obtains the real actor
IID, binds and arms the guard, authenticates its genuine completion, and Rust-seals the matching
token. Run those dependent steps together without intervening model turns. Record the actual
deadline and fail closed if the sequence cannot finish within it; a later guard success cannot
repair an expired attempt. A different setup interval requires a distinct reviewed admission and
unit, retaining the original failure and every token/identity gate.

For namespace proof, wait for the known stable pre-start step and recheck the actor IID and
ControlPID around the read. A short prerequisite can finish between `systemctl show` and a
`/proc/PID/mountinfo` read. Retry that metadata capture only within the original setup deadline
and while the same actor remains in start-pre; never substitute another process or restart it.

Keep guard receipts separate from readable admission tokens. The existing reserve guard requires
its Root-owned receipt directory to be `0700`; token ancestors traversed by the service account
need Root ownership and readable, non-writable access for that process. Check actual owners,
modes, mount access and absent token paths before activation. Preserve source and prior targets.

Qualify native invocation expansion with metadata-only controls: a missing token must prevent
the work marker, the matching invocation's sealed token must allow it, and a new invocation must
fail while the old token remains. Reject environment overrides and symlink tokens. Apply the gate
to both cache copies and compilation. If setup fails, preserve the original outcome and use a
separately admitted attempt; never rearm the compiler or count a later guard fire as proof that
protection preceded work. This procedure does not require restarting a healthy existing producer
or changing the single 30-minute replay observation cadence.

Match a new job's systemd lifetime to its terminal verifier. If that verifier requires
`LoadState=loaded`, use its persistent service file; `systemd-run --wait` does not by itself
retain a transient unit after completion. Preserve the actual running receipt and exact PID1
start/completion journal. If systemd collects a completed unit, retain the real `not-found`
state and qualify recovery from those original proofs before promoting its result. Recreating
an idle unit does not restore the historical invocation or prove its execution.

Before an expected completion, check the deployed observer's terminal behavior. A live-only
primary role can reject a completed or collected producer and suppress the entire next sample.
Prepare an existing supported terminal-tolerant telemetry route without restarting healthy work.
If that route uses fallible diagnostic observations, preserve the original invocation, complete
unit census, memory and growth reservations until genuine terminal evidence establishes closure.
An unavailable diagnostic or missing primary row does not establish completion or free capacity.
Keep active work's status current through a compatible publisher or the authorized status-only
fallback; never rewrite an observer receipt or invent a diagnostic claim to satisfy a consumer.
If fleet accounting cannot consume that role, retain an explicit qualified capacity supplement
and do not use an incomplete lane count to authorize admission. Bind the actual terminal journal,
committed publication receipt and downstream owner before handing off delivery. Check the exact
producer's post-commit cleanup before adding a separate cleaner; credit only actual closed-owner
resource evidence, preserving archives, inputs and receipts.

Choose the desired lane count from memory alone, targeting 90% of total host memory used. Estimate
the marginal lane RSS from this century's observations, subtract measured non-lane usage once, and
update the count from actual host usage at the regular observation. Track the difference between
the desired count and the executing count. CPU/I/O govern sharing and throughput, while disk
pressure triggers checkpoint/offload/restore actions; they do not silently lower the desired count.
Prefer controlled oversubscription, with explicit selected victims and tested pressure-relief paths.
Runtime compatibility, non-overlapping ownership, integrity, VMA protection and the live disk budget
remain execution requirements. Missing recovery support is a concrete implementation task.

When the coordinated observer provides a host resident census, follow
`docs/horizon-host-resident-accounting.md`: subtract invocation-matched lane RSS from that same
census once and include kernel resident allocations. Do not derive non-lane resident usage by
subtracting lane RSS from `MemTotal - MemAvailable`; reclaimable mapped pages make those bases
inconsistent. Count private diagnostic replays and active delivery stages explicitly. If the
deployed target calculator does not support those owners, record the target as unavailable and
the missing accounting as the next task; do not reuse a different campaign's calculated target
or fill an older receipt with a new resource read.

Call the highest concurrency demonstrated by a clean coordinated observation under equivalent
runtime, lane shape, reserve policy, and guard settings the **proven operating point**. A valid
sample binds every live invocation and scratch tree before and after measurement, reports zero
restarts, covers the executing disk commitments, and remains below the VMA stops.
Do not transfer a proven count between materially different machines or lane shapes without new evidence.

### Change live limits with their controller policy

When a lane shows sustained `memory.high` events and direct reclaim despite ample host capacity,
consider a bounded memory-limit experiment on one lane. First inspect its actual controller's
adoption checks and saved configuration fingerprint. Some controllers require `MemoryHigh`,
`MemoryMax`, CPU and other native properties to match their launch arguments exactly, and include
those arguments in the saved-state hash. An isolated `systemctl set-property` change can therefore
make a healthy producer fail controller adoption and exhaust controller retries. Qualify the
matching controller/state/guard policy transition before changing such a live producer's limits;
do not rewrite a saved configuration hash to bypass that check.
If its current guard becomes unarmed while the controller is inactive, qualify a temporary
producer-bound guard before a planned controller handoff; an active timer alone does not cover it.

If recovery requires restoring limits, keep the producer alive. Check actual usage and reclaimable
versus anonymous/unevictable memory before lowering a hard cap; where appropriate restore the soft
cap first, allow safe reclaim, then verify enough headroom before restoring the hard cap. Preserve
failed controller history and bind any real replacement controller ID plus its first healthy native
guard fire before resuming the observation chain. Evaluate an experiment over a complete ordinary
observation interval after the change; a mixed interval or interrupted controller is not proof of a
throughput improvement. Keep every unrelated growth claim and guard floor intact.

## Qualify measured admission budgets

Start with current available bytes from the backing filesystem. Charge the incremental peak
of the candidate and the remaining incremental writes of work that is executing. Existing data
has already reduced available space. A stalled, queued, stopped or closed epoch has no future
allocation in the budget. Its retained files remain charged at their actual allocation. An active
verification, transfer, compaction or cleanup still has an executing phase when its writes are
independently observed and bound to its invocation.

When a stalled service still owns a writer that could resume, drive the exact repair, checkpoint
or controlled stop to reconcile its write authority before publishing the released capacity.
Take a fresh owner census after any transition. Keep a verified operating minimum only for a
real host dependency. Remove inherited floors and unused estimates that hold space for idle epochs.

An existing live guard remains an effective threshold until its verified replacement or drain.
If it includes reservations for stalled or ended work, fix the guard and admission generation
at the next safe transition. Report actual free bytes, executing commitments, the exact legacy
threshold if it still binds, and the action opening the gate. Do not copy a legacy threshold into
a successor. Reallocate from measured capacity immediately after the transition. When physical
space is tight, use the authorized R2 holding route and keep disjoint work moving while it drains.

Protect runtime-enforced available-memory floors as well. Bind each live owner's actual wrapper
and guard reserve. Use the larger of the host reserve and the largest enforced live-owner floor
once, then add the candidate allowance and protected remaining hard-memory growth once. Do not
add a shared floor per lane or substitute current RSS for remaining hard growth. Read inherited
thresholds from the running guard. Keep them local to that invocation when pricing a successor
against the 90 percent utilization target.
An admission path that cannot protect a live owner's enforced reserve is not qualified for that
owner; do not lower its guard or mutate its sealed wrapper to make another lane fit.

Allocation credited against future disk growth must be a proven lower bound. A guard's upper-bound
tree walk can count hardlinked paths or shared extents repeatedly, so its total alone cannot earn
that credit. Bind unique allocation to the exact owner, root descriptors and filesystem profile;
reject aliases, mount escapes or shared allocation that the qualified proof cannot account for.
Clamp credit conservatively across the coordinated sample, guard and current admission evidence.
Keep any required integrity scan inside that fresh admission transaction, without another routine
polling loop. Unavailable allocation proof grants no new credit or admission.

### Memory reservations from lane RSS

Observe RSS in the existing 30-minute resource sample, with the ordinary user-requested status
exception. Count each process in the invocation-bound lane once, including its parent and worker;
when controller and producer are the same unit, do not add their identical measurements twice.
Bind process IDs and start times and reject a changing/incomplete census for capacity decisions.
Record per-process `VmRSS` and `VmHWM`, and sum current `VmRSS` for the lane. RSS includes resident
file-backed pages; cgroup memory additionally accounts for file cache and is a separate metric.
Individual process high-water marks may occur at different times, so their sum is not a measured
concurrent lane peak. Assembly/restore/verifier roles should remain labeled separately from settled
replay when comparing lane shapes.

Nearby epochs usually need similar RAM when replaying the same phase with the same runtime and
AccountsDb settings. For a new lane, start with the nearest measured epochs in the assigned
range that meet those conditions. Record which epochs, phases and invocation-bound RSS samples
support the estimate. Compare several neighboring measurements when available. Bootstrap,
settled replay, compaction and restore can have different peaks, including within the same epoch.
After a runtime, account-layout or phase change, use a comparable measurement for the new profile
or qualify an initial estimate with a bounded run. Recalibrate at each coordinated sample as
the lane produces its own measurements.

The per-lane scheduling reservation is **at most 1.5× the maximum valid aggregate lane RSS observed
in its century**. Compute the ceiling in integer bytes as `(3 * maximum_lane_rss_bytes) // 2`.
Track that maximum durably with its sample identities as lanes finish or observers change. Use
measurements from the assigned range and record the century when the assignment spans several.
If that century has no valid observation yet, record an explicitly provisional estimate from
the nearest comparable epoch or the campaign's accepted initial estimate. Replace that estimate
as soon as the first valid local measurement is available.

Use this policy in newly sealed scheduling/admission generations. Preserve healthy producers and
their existing hard cgroup limits; scheduling reservations and hard stop limits are different.
Reassess inherited fixed reservations rather than counting both the RSS allowance and an older
per-lane allowance. Account for measured host/kernel overhead once, alongside distinct concurrent
verification/restore work, and document any genuine host reserve; do not hide extra per-lane
headroom in a repeated host reserve. Capacity still has to satisfy actual available memory,
pressure, disk, CPU, VMA and compatibility gates. An invalid RSS sample grants no capacity increase;
keep the last valid century evidence, diagnose the telemetry, and retain normal protection.

### Replay disk budget

Budget up to **1 TB of scratch per replay lane** (1,000,000,000,000 bytes, decimal) and
**about 200 GB per finished `.jet`** (200,000,000,000 bytes) as the initial output estimate.
Use a smaller measured scratch envelope when the worker and phase match. Replace estimated
output with known lengths or locally measured archive sizes from nearby epochs in the assigned
range. A valid output can exceed the planning estimate.

Start with available bytes on the backing filesystem. Add only outstanding writes for concurrent
phases. If the archive grows inside the scratch budget, count those bytes once. If a separate
output copy, restore staging or verification overlaps, add its incremental peak for that phase.
A stalled or drained producer has no further replay growth. Count its current files through
filesystem availability. Record executing delivery or verification writes under their actual owner.

When disk admission fails below the host's target, compare live guard thresholds, remaining
phase peaks and available bytes with the refusal. Correct closed-job allowances, duplicated
copies or repeated host reserves, then retry. Check RAM against current `MemAvailable` and
the lane's RSS measurements. [Memory reservations from lane RSS](#memory-reservations-from-lane-rss)

### Capped-shrink scratch estimates by century

Record the applicable century, worker/runtime and phase with each capped-shrink scratch estimate.
Use an accepted local estimate to plan a bounded admission while the candidate's full-epoch peak
is still unknown. Verify runtime capability and guard coverage, and retain uncapped historical
measurements with the profile that produced them.

Keep the scratch estimate separate from archive output, cached or restored inputs, assembly/copy,
verification staging and margin. Count overlapping phases at their incremental peak and avoid
double-counting an already protected allocation. Record the memory-selected target, actual executing count, local disk
headroom and any checkpoint/offload transition needed to reach that target. CPU/I/O statistics
inform sharing and useful throughput; compatibility and guards still have to qualify each job.

When live tree metering is needed, use the descriptor-based root-budget scanner. Snapshot loading
and AccountsDb maintenance rename and remove files while a scan runs; a walker intended for a
frozen capture can turn a normal vanished path into `ENOENT` and kill otherwise valid work.
Use the churn-tolerant scanner only within a qualified scan-time bound, and retain the stricter
capture walk for an actually frozen process group. Preserve a monitoring failure's
receipt and journal before correcting it; do not restart unrelated healthy producers.
Keep full-tree censuses off a replay's synchronous supervision path when the restore tree makes
them expensive. A scan deadline is unavailable metering, not evidence that the byte budget was
exceeded. For a separately admitted diagnostic, enforce its reserved filesystem free-space floor
directly, alongside hard memory and VMA controls; label the per-lane scratch amount as a planning
estimate. Do not claim an exact own-tree cap without a working qualified measurement or quota.
Retire failed preparation scratch only through a cleanup profile that accepts its actual evidence
schema. Bind the retirement profile to the failed invocation, preserve its run root, outputs and
receipts, rehash retained inputs, verify that the old guard is inactive, and check live references
before deleting the exact scratch set. Keep the replay incident open through recovery.
A directory name or unused R2 holding prefix has freed no local capacity.

Reassess the estimate with each existing coordinated observation. If measured scratch approaches or
exceeds the planning allowance, stop increasing concurrency, preserve the healthy work and update
the century/profile estimate and fresh admission using the actual evidence. Changes to a live
reservation or guard need an explicit immutable transition with protection maintained throughout;
preserve the original sealed plan. Reassess scratch before applying a profile to a different
century or runtime.

When an unqualified or inherited capacity estimate is the only reason a staged singleton cannot
launch, record the missing bound and stage the smallest useful bounded experiment to resolve it.
Do not leave an indefinite hold with no evidence-gathering next action. The experiment itself must
fit fresh admission, use isolated private output and scratch, and have a sealed work/time bound,
invocation-bound reserve/VMA guard, and terminal evidence capture. Do not disturb healthy replays.
Before starting a new service profile, validate its complete guard plan through the same static
validation entry point used by the deployed guard, including the service namespace, native or
worker binding, run root and budgets. Passing a native-PID helper test alone does not prove that
the outer guard accepts that service. Qualify native-input and full-replay service profiles
separately. If the first actual guard fire fails, stop only the new attempt, preserve its exact
terminal and guard evidence, and repair the guard before a freshly admitted retry; never leave
the new job running without its required guard or change an older healthy job's guard in place.
For a failure before archive recording begins, prefer an explicit bounded warmup reproduction.
Bind the cold bootstrap and enforce its entry limit in the worker when parent progress can run
ahead of execution. Retain the native fatal result and trace; a bounded diagnostic is neither a
repaired epoch nor authority to relax its runtime or publication gates.
After a bounded reproduction captures the native fatal transaction, compare its exact signature,
slot, raw message and finalized result before choosing another runtime experiment. Preserve raw
RPC bytes and distinguish post-commit trace observations from loaded account preimages. A newer
worker passing a short suffix does not qualify it for an older cold prefix; follow independently
checkpointed era boundaries rather than repeating an unchanged failing warmup or suppressing the
native error.

Measure restore baseline separately from settled replay growth: physical and apparent scratch,
file count, VMAs, CPU, memory peak/events, I/O pressure, transactions and account updates. Bind the
exact worker, parent, snapshot, runtime settings, and source interval. Use multiple comparable
windows and account for nonlinear growth, compaction, archive assembly, verification scratch, and
overlapping delivery work when proposing a conservative incremental-peak envelope. A short canary,
low current use, or a short checkpoint continuation cannot establish a full cold-epoch resource bound.

Use an optimized test harness for a full cold snapshot load/freeze qualification or performance
measurement. Bind its build mode, exact ignored-test selection, source and executable digest in
the preparation evidence. An inherited debug harness can exhaust the work bound without reaching
the native checkpoint; reserve it for an explicit diagnostic requiring debug behavior. Preserve
an already running attempt, capture its real terminal outcome, and qualify a separately sealed
optimized generation before retrying. Listing an ignored test is not executing or qualifying it.

Promote a smaller scheduling or growth estimate only through reviewed, sealed evidence and fresh
admission that protects all older invocation-bound remaining-growth claims and any verified host operating minimum.
Keep hard memory/CPU limits, reserves and VMA stops unchanged. Do not edit claims beneath a live
controller or equate a successful performance experiment with compatibility/plugin qualification.
If the evidence cannot bound the candidate, retain the conservative budget and specify the next
bounded measurement or clean-completion event that can resolve admission. Once it does fit, use
the normal work-conserving backfill path rather than waiting for another status report.

## Keep the host work-conserving

- Before an oversubscribed admission, select the lowest-cost resumable victim and bind its actual
  invocation, checkpoint procedure, pressure trigger and idempotent recovery plan. For memory
  pressure, checkpoint and stop that job to release its RSS; SIGSTOP/systemd freeze alone is not
  memory reclamation. For disk pressure, checkpoint/stop and park its closed files under the
  approved host prefix, authenticate complete readback, then retire the exact local copies.
  Restore and resume when pressure permits. Use the lifecycle in [r2-holding.md](r2-holding.md).
  Do not label a job resumable until its actual checkpoint/restore route has passed a bounded
  round-trip experiment. Keep unsupported healthy producers running while developing that route
  against isolated work. No arbitrary live-mmap eviction or unqualified process serialization.
- Maintain one disjoint next candidate in a dormant, no-trigger state whenever missing compatible
  work remains. Preflight its manifest, immutable package, cached input, controller configuration,
  hashes and capability evidence while current lanes run. Check the lane's isolated GCloud identity
  when the planned operation reads GCS. Preparation
  is not launch authority.
- When a lane completes cleanly or leaves the fleet, treat that terminal transition as an event,
  not a reason to wait for the next routine poll. Recompute fresh admission and backfill promptly up
  to the proven operating point. The 30-minute cadence limits routine sampling; it does not require
  an avoidable 30-minute idle slot after an authenticated completion event.
- Apply the same replacement policy after a failure or an admission/compatibility block requiring
  repair. Preserve and track that epoch, then assess other disjoint missing epochs across the full
  assigned range and promptly admit an eligible replacement. A repair must not monopolize an
  otherwise usable replay lane. Continue the failed epoch's repair alongside replacement replay;
  keep its current owner, next action and ETA accurate. If all replacements are blocked, record
  their individual gates and prioritize the shortest independent qualification that opens a lane.
  Use the latest accepted resource sample and an authenticated phase event where supported;
  preserve all admission, integrity and guard requirements without another routine polling loop.
- Actively resolve reservations that block otherwise usable lanes. A failed or terminal owner's
  reservation is a cleanup or accounting-repair task, not a reason to wait indefinitely. In the
  current cycle, either execute its qualified release or advance the smallest missing release
  proof, with a named owner and recorded result. Preserve raw history and required artifacts;
  release only the allowance whose continuing obligation has ended. An unchanged reservation
  and a repeated next-action description do not count as progress. When a release attempt fails,
  diagnose it immediately and continue independent staging or admission work.
- Do not start a producer until its exact invocation can be guarded. If invocation IDs exist only
  after launch, start the dormant controller under observation, immediately bind and prove its
  reserve/VMA guard, and do not leave it unattended before the first real sandboxed guard fire.
  Before an input-capability probe, validate the private run root itself and each required child
  under the actual service user. Creating mode 0700 children can leave an automatically created
  parent group-writable; check ownership, traversal and owner-only modes before spending time
  hashing large immutable inputs.
- If current concurrency is below the proven operating point and every gate passes, launch the
  staged replacement. If it does not launch, record the exact binding limiter or missing evidence;
  “waiting for utilization” is not a blocker.
- Overlap independent full verification, plugin verification, authenticated R2 upload, and remote
  readback with replay. Keep their receipt gates independent, and account for their measured I/O,
  CPU, and memory pressure when admitting another replay lane.
  Before the real verifier launch, prepare every directory required by its sealed wrapper,
  including nested receipt directories, with the exact owner and private modes. Run the wrapper's
  non-executing preflight in the actual sandbox. Creating only the state root can pass dispatcher
  preparation and still fail before the first archive hash. Preserve that failed invocation;
  reconcile a qualified replacement into the queue without restarting a healthy verifier.
  A completed private assembly releases its producer claim even while its independent scan is
  being prepared. Record the real terminal event and the pending delivery action; count only an
  actually launched scanner as active. Admit that scan against the current producer census and
  current guards, allowing for a complete private archive copy when the verifier needs one. Keep
  scan/assembly RSS separate from the century's settled replay comparison.
- Prefer independently replayable and publishable singleton epochs. Keep as many disjoint,
  root-verifiable singletons parallel as fresh admission and the proven operating point allow, and
  promptly fill every safe lane. Reuse sealed snapshot inputs where possible, but do not trade away
  per-epoch completion, verification, upload, and sidecar latency merely to avoid setup work.
  Preserve already-healthy legacy multi-epoch replays rather than restarting them.

Use event-driven systemd dependencies or timers for completion, guard, verifier, and uploader work
instead of frequent polling. Routine coordinated observations remain at least 1,800 seconds apart.
A completed stage may hand off promptly using a separately bound phase-event receipt against the
latest accepted resource sample. Preserve that sample's original clock, bind the prior stage's
clean terminal proof and the new live command/invocation, and retain the complete fleet history.
The event clock is not a new resource observation or launch permission. Clear an event selector
when constructing the next normal-cycle plan, while retaining its evidence and owner history.

Validate native queue-census framing on the actual systemd version before using it as an admission
gate. Some versions emit text for `systemctl list-jobs --output=json`. Use the reviewed typed
`Manager.ListJobs` D-Bus adapter where that occurs; validate its signature, return nesting, job and
unit identities, and preserve the existing queued-entry denials. Never treat a parse failure as an
empty queue or bypass the census to unblock admission.

## Reclaim disk at each control cycle

Audit reclaimable disk space during every existing 30-minute control cycle, even with ample free
space, and after a relevant completion, failure or retirement. Use the same capacity observation;
do not add a polling loop. Keep a ranked list of large retained directories and refresh the parts
that changed with bounded metadata scans so cleanup itself does not disrupt replay. Keep each
actionable candidate assigned a next action between audits; advance qualified cleanup without waiting
for disk pressure or the next scheduled check-in. Revisit the list before admitting work
that adds disk growth, when disk blocks admission, and when an offload or other relevant stage
completes; use accepted evidence and event receipts without resetting the routine observation clock.

Check obsolete build caches, duplicate reproducible inputs, old scratch generations and terminal
diagnostic outputs against the existing reclamation and retirement rules. Prove each exact target
is obsolete and unreferenced by live processes or staged launches, preserve required evidence and
reproduction inputs, and reclaim eligible space in that cycle. Preserve healthy replay, useful
resumable state, checkpoints, receipts and complete archives awaiting verification or publication.
Use qualified R2 holding when an artifact still needs durable retention; do not treat age alone as
deletion authority or remove another project's files without establishing ownership and eligibility.

Record each candidate's physical bytes, decision and blocking evidence, plus actual filesystem free
space before and after completed cleanup. Keep measured retired bytes separate from the free-space
delta while live jobs allocate or files share extents. Planned offloads and earlier retirements are
not newly reclaimed capacity. When a reference or qualification gate prevents cleanup, advance its
concrete next action and continue independent admissible work. Recompute admission after successful
reclamation and promptly use any capacity that permits another lane.

### Prove protective guard cadence

Configure the guard service's start-rate limit to permit its requested timer cadence. For a
one-second compiler guard, set `[Unit] StartLimitIntervalSec=0` and verify the manager's actual
`StartLimitIntervalUSec=0`; timer configuration alone does not disable service start limiting.
Before relying on protection, verify successful service exits and a sustained sequence of fresh,
hash-bound native guard receipts matching the exact plan and producer invocation, with stop
semantics enabled and no trip or observation error. Cover a bounded window beyond the default
start-limit window, and check
receipt age and gaps against the requested cadence. An active/waiting timer or one successful
manual fire does not prove that later scheduled guard starts are executing. Preserve failure and
repair evidence; keep healthy producers and their guard thresholds unchanged. This fast protective
cadence is not a replay/resource observation loop: routine coordinated observations and status
audits remain on the single 30-minute cadence, with the existing user-requested and event exceptions.

## Prioritize time to verified sidecar

When delivery is slow, inspect the actual sealed reader and its bound progress evidence
before increasing concurrency: an ordered whole-object hash may already use parallel range
GETs. Keep healthy readback running while testing a small, bounded, authenticated GET-only
range against identical local bytes. Bind the object length/ETag and range, retain transport
timings privately, and keep probe results separate from whole-object verification receipts.
A fast range or address-family comparison does not prove sustained archive throughput or
authorize sidecar publication. Apply a transport change only to a newly qualified deployment;
do not restart a healthy upload merely to try it. Use existing progress records for the
comparison and keep routine resource observations on the single 30-minute cadence.

Dispatch available independent verification, upload and readback work promptly; do not start extra
replay at the expense of starving already-complete archives in the delivery queue. Among disjoint,
compatible candidates that pass fresh admission, compare expected time until the authenticated
R2 sidecar commit, not merely epoch number or replay slots per second. Include input staging,
restore, remaining replay, archive close/import, independent full/current-plugin checks, required
boundaries, upload, whole-object readback and delivery-queue contention. Prefer qualified retained
work or checkpoint continuations when that end-to-end path is shorter.

Record the ranked shortlist, estimate basis and uncertainty, resource fit, selected candidate, and
why alternatives wait in the fleet's next-action evidence. Use actual phase timings and ready-pair
completion cadence to revise the ranking at the existing coordinated observation, not through an
extra polling loop. Label scheduling uncertainty without changing the mandatory definite numeric
status-JSON estimates; a ranking is never a substitute for an admission or integrity gate.
Keep the lowest unsupported assigned epoch on an explicit active qualification/recovery path;
short-job scheduling must not silently skip it or indefinitely starve older admitted work. Preserve
healthy legacy cohorts and cross-host ownership, stay within the assigned publication range, and
keep any verification tail outside that range private.

Known failures remain a priority repair backlog when a replacement singleton starts. Preserve the
failed attempt and advance safe diagnosis or qualified recovery alongside replacement replay;
repair priority does not mean leaving an eligible lane idle until that repair finishes. Keep each
repair's evidence, current owner, next unblocking action and last substantive progress in the
fleet's durable record. Neither reclaiming failed scratch nor deleting stale dashboard status
closes the repair incident; reconcile it until qualified recovery reaches a verified ready pair.

## Delegate epoch-specific repairs

Assign an epoch-specific diagnosis or repair to a dedicated sub-agent. Group epochs only when
they share the same repair and artifacts; avoid duplicate agents changing the same incident.
The main agent continues the fleet loop, assesses the memory-selected lane target, stages and
admits independent work, maintains the authoritative repair backlog, and reports progress.
Repair delegation must not turn missing compatibility evidence into an idle-host policy.

Assign that owner and start the next safe diagnostic or repair action in the failure cycle.
A backlog entry, status ETA or completed agent alone is not an active repair job. At each existing
audit, record the running job or the latest substantive repair result and its next executable
step. If work is blocked, record the exact dependency and advance independent repair work; when
agent slots are full, keep a named queue owner and dispatch the highest-priority item as a slot
opens. Keep replacement replay and failed-epoch repair moving together.

Give each repair agent the exact failed invocation, immutable inputs and receipts, remaining
integrity gates, scope of authorized changes, and ownership of files or an isolated worktree.
The agent builds, tests, seals and preflights the repair, preserves terminal evidence, and reports
the concrete next action or blocker. Coordinate overlapping files and Git integration explicitly.
The main agent retains responsibility for failed-epoch tracking and stale status-file cleanup.

Repair agents consume the main agent's latest accepted observation and fleet receipts. They do
not create routine polling loops or competing schedules. The main agent performs user-requested
out-of-band observations and distributes the resulting evidence. Before a repair agent launches
a host job, it sends the exact sealed plan, resource envelope and service scope to the main agent
for coordination against the complete fleet. This is internal admission coordination, not another
user permission request; existing user authorization persists. The main agent records the new
owner and accounts for it before admitting more work. Preserve healthy jobs and every normal
capability, resource, checkpoint, verification and publication gate.

An offline test that executes the real node or historical worker also appears in a
host-wide process census, even inside a private PID namespace. When an active verifier
checks host processes, run such a fixture under a qualification identity its guard
recognizes, or schedule it with the controller outside that verifier's lifetime.
Record the host PID, start ticks and cgroup of the test process so a guard rejection
can be traced to the exact invocation. Source review and fixture preparation can continue.

When agent slots are full, retain a prioritized repair queue with a named next action and keep
the fleet loop moving. Do not silently drop failed epochs or replace the campaign objective with
the easiest repair. Close an incident only on the usual verified ready-pair evidence.

### Avoid wasted native qualification windows

Before granting a timed native lease, check that the latest creation deadline leaves time for
handoff, pre-creation input readback and setup, using observed preparation timings with a margin.
The worker's runtime allowance does not cover work done before it exists. Recheck the clock
immediately before provisioning. If the creation window expires, preserve the unused admission
and start from a fresh accepted frame; never extend a live deadline.

For retained manual qualification scripts, run reusable blocks in isolated scopes with explicit
inputs and outputs. Exercise the remaining pure lookups together against saved actual artifacts;
separate document checks can miss a variable overwritten by another block. Keep saved observations
distinct from the fresh process, descriptor, clock and guard evidence required at launch.

Retarget a control cycle through explicit current fields in authenticated predecessor plans.
Preserve historical paths, unit identities and digest bytes; never replace timestamp substrings
throughout a source packet. Before launch, compare retained policy with the accepted predecessor
and authenticate every evidence binding. Before QA, verify each actual recipe selects the newly
compiled test image and distinct scope; passing an older test image does not qualify the successor.

Validate actual systemd values using their documented representation, including canonical mount
options such as `:rbind`, while retaining exact roots and option checks. Obtain log-file identity
from actual descriptors when the queried API has no file-path property. Apply the exact launcher's
lock and worker-census contract: an ordinary paused launcher may have no historical worker, while
a native gate may require same-PID lock ownership. Preserve separate positive-worker capability
requirements; do not invent an extra census predicate at a boundary where it cannot hold.

## Scale beyond the proven point

Increase beyond the proven operating point by exactly one replay lane at a time; capacity at or
below the proven point should be filled concurrently as soon as each singleton passes admission.
Before an experimental increase, require a fresh clean
coordinated sample of the current fleet taken at least 1,800 seconds after the preceding routine
sample, current no-trip guard receipts, complete admission arithmetic, and a dormant candidate with
disjoint work. Keep hard cgroup ceilings,
evidence-backed remaining-growth protection, and VMA stops unchanged.

After launch, capture exact controller and producer invocation IDs, install and manually prove the
invocation-bound guard immediately, and require its first real sandboxed timer fire to succeed.
The new count is not the proven operating point until a later clean coordinated sample covers the
entire expanded fleet for a stable window. Do not admit another experimental lane before that
sample. On a guard trip, pressure event, restart, identity mismatch, or reserve erosion, stop
scaling, preserve evidence, and follow the normal guarded recovery path.

## Decide from throughput, not appearance

At each coordinated sample, report both resource headroom and useful work:

- aggregate and per-lane transactions, account updates, or equivalent replay progress per second;
- physical scratch and VMA growth per unit of useful work;
- effective CPU, memory current/peak/events, major faults, pressure, and I/O;
- verification/upload backlog and ready-pair completion cadence;
- the current proven point, live count, staged candidate, and the exact limiter on another lane.

Compare settled incremental windows at equivalent work. A new lane is beneficial only when fleet
completion cadence improves without unacceptable per-lane collapse, pressure, reserve risk, or a
growing delivery backlog. If added concurrency reduces verified-and-uploaded throughput, return to
the last proven point through the guarded controller path; do not stop arbitrary unbound workers.
