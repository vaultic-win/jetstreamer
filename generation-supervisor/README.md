# generation-supervisor

A Rust controller for generating and publishing Jetstreamer epochs on Linux. It owns a durable plan, worker admissions, recovery, proof collection and storage cleanup. The terminal renders the persisted plan. Optional repair lanes can investigate failures, test fixes and merge them directly into `account-updates`.

**Start in shadow mode.** It refreshes local process identity, measures host capacity and saves forecasts. It never contacts R2, signs in to Google, calls a model, starts an epoch, cleans files or changes the dashboard. The display counts an undisputed archive with its canonical `.sha256` as verified. It tracks new landings and local cleanup evidence separately.

## Follow mainnet or run as a service

Use [the moving range and daemon guide](TIP.md) to start a paused
`1000-tip` campaign, install a systemd user service, or attach over SSH with
`generation-supervisor connect user@server mainnet`. A moving campaign probes
public mainnet and Old Faithful metadata even while paused. Live capture needs
a separate pinned source. Publication requires an explicit release.

## Try it

Build the standalone workspace from the repository root. Use the operator's ordinary account, a private directory and an absolute state path. Keep the same path when you restart.

```sh
cargo build --locked --release --manifest-path generation-supervisor/Cargo.toml
GS="$PWD/generation-supervisor/target/release/generation-supervisor"
export GENERATION_SUPERVISOR_STATE="$HOME/.local/state/generation-supervisor/demo"
mkdir -p "$(dirname "$GENERATION_SUPERVISOR_STATE")"
"$GS" run --range 201-300
```

With `CARGO_TARGET_DIR` set, use the binary under that directory's `release/`. For an **existing imported campaign**, skip the demo and set `GENERATION_SUPERVISOR_STATE` to the original directory. Run `"$GS" run --sudo-read` on Foundation. That option permits a noninteractive privileged read of an imported process's executable link when ordinary access fails. The global `--state` flag overrides the environment variable.

| Command or key | Effect |
| --- | --- |
| `run --once` | Reconcile once, save a whole-range plan and print a summary. |
| `run --headless` and `tui` | Keep a controller running and attach from another terminal. |
| `1` to `5`, Tab, arrows, Enter, Esc | Inspect lanes, the entire plan, storage, repairs and forecast history. Open or close the selected record. |
| `/`, digits, Enter | Jump to an epoch and inspect the latest sample, blockers and stage estimates. Esc cancels an entry or returns to the list. |
| `h`, then `y` | Open a confirmed R2 alert as a chat handoff and copy it in tmux. Use left and right to switch alerts and Esc to return. |
| `r2-handoff --epoch 231` | Print the investigation prompt for an active alert. Use the affected archive epoch. |
| `q` or Ctrl+C | Exit this terminal. In `run` the controller stops after its current work. Independent workers may still be running. In `tui` only the view closes. |
| `p`, `d`, `r`, `f` | Request pause, drain, resume or replan from the current controller. Shadow accepts only `f`. An offline controller accepts no commands. |
| `status --all`, `plan`, `stats`, `routes` | Print all rows, the full JSON schedule, observed CAR size statistics or the controller’s latest capacity and release checks. |
| `doctor`, `explain --epoch 231`, `explain-storage` | Inspect the import, gates, owner identity and resources. Use `--evidence` only in a private terminal. |
| `diagnose --epoch 253` | Inspect saved diagnostics and any replay investigation in a private terminal. |
| `backup --out /absolute/fresh.db` | Save and verify an online SQLite backup. Preserve the associated files separately. |

For a persistent service, use `"$GS" service install`, then `"$GS" service start`.
Attach with `"$GS" connect --local`. A service follows any valid execution
binding already installed for that campaign. Keep one writer per directory.
The following tmux example remains available for a foreground shadow session.

```sh
tmux new-session -d -s generation-supervisor -n controller "$GS" run --state "$GENERATION_SUPERVISOR_STATE" --headless --sudo-read
tmux new-window -t generation-supervisor -n monitor "$GS" tui --state "$GENERATION_SUPERVISOR_STATE"
tmux attach -t generation-supervisor
```

To leave both windows running, press **Ctrl+b** and then **d**. Run just the attach command to return. If you close only the monitor, you can open another view with `"$GS" tui` from a shell with the same state path.

The UI uses your terminal background. **ext** marks an external job and **pub** marks a delivery lane. A dash means the counter is unavailable. Zero means a measurement exists. The R2 snapshot time, the latest process identity check and each job's progress sample are separate observations. A fresh identity check alone cannot supply a transfer rate. When the stage sample is stale or an unmeasured stage reaches the model’s minimum remaining time, the lane shows an unknown live ETA. The plan still includes a time allowance and the JSON forecast marks that epoch with `plan_only`. A paused plan assumes a future release, so its predicted finish can move even when the estimated work stays constant. The monitor keeps the cached view visible when the controller goes offline and follows a new controller on restart.

Tabs 1–5 share the same dashboard and tab positions. The Lanes view separates active workers, R2 transfers, offloaded artifacts and waiting work. Elapsed and ETA refer to the current stage. Within each local or remote worker group, lanes with the soonest ETA appear first. Ties use epoch number. Lanes without a current estimate appear last with a dash. Transfers show byte progress when the size of every object is known. The local total sums fresh measurements across every page for disk allocation, cgroup RAM, anonymous and file-backed memory, TPS and slots per second. A partial total omits unavailable samples. File-backed pages count toward cgroup RAM, so the total can be higher than host memory in use. Host CPU and memory summarize the last minute of available samples. The calendar uses each unfinished epoch's projected final commit, including time for intake, replay and concurrent delivery. Its dates and uncertainty band depend on throughput, repair and release assumptions. A forecast never counts as a completed upload.

Before the first replay slot, **Check snapshot** measures a local checksum scan. **Starting replay** means a matched worker has no slot yet. **Restore snapshot** appears when the Agave archive loader has created its accounts directory in that attempt’s scratch space. The label covers extraction and Bank initialization up to the first replay signal. W and R measure writes and reads per second in that operation’s cgroup on the campaign volume. Cached reads can show zero. The viewer waits for comparable samples and never estimates completion or TPS from I/O. **Warm up** uses actual pre-epoch slot and transaction counters once available.

**I/O PSI 60s** shows Linux’s 60-second average percentage of time at least one task was waiting on I/O. The gauge beside CPU and RAM covers the whole host. Lane pressure in the startup row and details covers only that operation. Missing readings stay unavailable.

During generation, the slots/s column measures the change between consecutive samples from the same worker. It shows zero when the slot stays fixed and a dash until two comparable samples are available. Production and diagnostic ETAs use the average since generation began, then gradually discount older readings after 30 minutes. The controller saves the estimate between restarts. A new owner, changed slot target, counter reset or gap over three minutes starts a new average.

During local checks, the playback reader splits the archive into contiguous ranges. The supervisor matches the local reader to the running delivery and its pinned archive index. The progress bar and percentage show bytes read across all ranges. Read-ahead can put that figure ahead of verification. Once the reader has run for a minute and all remaining ranges have advanced, the slowest range sets the ETA using its average pace since playback began. Unmatched or stale readings and three minutes without movement in any remaining range suppress that estimate. Only the final receipt can advance delivery.

Diagnostic replay bars and ETAs follow the last applied slot when execution tracing is available. The ETA projects the remaining slots through the diagnostic target at the worker's smoothed pace. It requires fresh progress, covers any private tail and excludes the subsequent production attempt. Upload and readback bars show acknowledged and hashed bytes respectively. Each waiting repair agent names its own replay and shows the last applied percentage when available. Crossing a previous stop does not finish a diagnostic. The agent reviews the result after the replay exits.

**Public playback** shows an estimated bar, percentage and ETA after a minute of runtime and two fresh readings with advancing CPU time. The controller compares the matched public reader's CPU work with the same archive's local plugin and projects the remainder at the public reader's average pace. When it missed the local plugin it uses the combined local verification and playback cost. The details identify that more conservative baseline. Retries, network waits and uneven worker finish times can shift this estimate. Missing or stale evidence suppresses the estimate. The countdown ends if the reader exceeds its budget. Only the accepted receipt completes playback. The reader countdown covers playback alone. For managed deliveries, the overall forecast also budgets the uploader’s source recheck and the guardian’s checksum after marker publication. Until each pass has a measured pace, the planner uses the configured verification rate or comparable whole-stage timings.

The Lanes total sums all fresh local TPS and slot rates, including diagnostic replays, before rounding. It counts each worker once across all pages. A **~** marks an estimated rate or a total that includes one. These rates describe work on this host and do not add to production progress or the forecast.

**Upload** shows acknowledged byte progress, transfer speed and ETA. TPS and Slots/s show dashes during upload. The upload still contributes to resource totals. Its inapplicable rates leave throughput totals unchanged and do not make them partial.

During playback and verification, **~Slots/s** scales the fraction of the archive processed per second by 432,000 slots. Local playback uses bytes read, public playback uses estimated CPU progress, and readback and checksum passes use bytes hashed. **~TPS** scales the same fraction by the archive's transaction count. During local playback the supervisor uses the last production count within 128 slots of the epoch end. Readback and public playback use the verified local report. A missing count leaves TPS blank while Slots/s can still be shown. Pre-reader checks and transitions without fresh measurements show a dash.

**Source recheck** follows the uploader's local archive read after public playback. **Final checksum** follows the supervisor's independent read after marker publication. The JET already has a SHA-256 when generation finishes. The final pass checks the whole file SHA-256, multipart ETag and composite checksum concurrently using the same stream and a fixed 2 MiB pool. R2 identities must match before and after that pass. These bars measure bytes read from the sealed file. Their ETAs exclude any remaining receipt checks and cleanup. **Confirm R2 pair** covers the surrounding checks. Disk and memory readings continue while the supervisor verifies the result.

During R2 readback the supervisor estimates time remaining from ordered bytes hashed and elapsed time, including retries. Progress usually arrives in 1 GiB steps. For older workers without checkpoint timing, the controller waits for an increase in ordered bytes from the same uploader and at least a minute of readback. It saves the time of that advance and estimates speed from the start of the stage. The planner and monitor share this measurement. A monitor connected to an older controller can still time advances itself.

A tilde marks an estimated byte rate. Repeated polls cannot renew a checkpoint. After three minutes without an advance the live estimates disappear. The planner keeps the last measured pace for scheduling while the older worker still matches and marks the estimate as planning only. These estimates never establish verification or extend the delivery deadline.

**Disk used** shows the coordinator’s local allocation, other use and free space on a fixed 0–100% bar. The detail rows give each category’s share of the coordinator total. The [five-minute scan](README-storage.md#inspect-allocations-and-cleanup) measures allocated blocks on the artifact filesystem and samples usable capacity at the end, excluding reserved blocks as in `df`. With a partial, inconsistent or over-15-minute-old scan, the monitor falls back to used and free space from the latest valid plan.

**Free space** uses a second bar for the space still free when the coordinator made its plan. **Reserved** is the amount set aside for active writes (Growth), the disk floor and guard margin (Safety), and any temporary transfer overlap. The percentage is a share of free space. **Available** is what remains after those reservations. For example, reserving 300 GB out of 2 TB free shows 15% reserved and 1.70 TB available. The allocation scan and plan can have different timestamps. Reserved bytes never increase the disk-used percentage. Smaller panels combine the reserved categories, and the bar waits for a fresh matching plan and routing report.

The capacity line separates the assigned queue from repairs, holds and unassigned epochs. Queued work still needs a fresh fit. If the viewer lacks a current assignment for this controller and intake range, it shows pending work without guessing eligibility. A repair countdown marks the next ticket check. Restarting replay requires a separate retry decision.

Open replay tickets show the failed stage, exit code and last sampled slot when the ticket evidence matches the current attempt and saved worker result. Press Enter for details on narrow screens. The last slot records observed progress and does not establish the cause of failure or a safe restart point.

**R2 CORRUPTION** names the affected archive epoch, which may differ from the repair ticket. The alert persists across restarts and blocks further repair merges on this controller. Press **h** on any tab to see a ready-to-paste investigation prompt. Follow the [operator response](README-replay.md#merge-failures-and-release).

The **|** on a repair bar marks the previous failure. Yellow means the position is known or estimated. A **~** identifies the last sampled slot when the exact error location is missing. Red means the same error type and coordinates recurred on an open repair. Green means fresh replay progress passed the marker or the diagnostic finished successfully. Passing an estimate only confirms progress past that sample. The next approved replay keeps the marker. A private diagnostic stays private and cannot authorize a production retry.

The TUI uses AM/PM and localizes each timestamp independently, including the daylight saving transition. Set `TZ` to an IANA zone such as `Europe/Paris` or `UTC` to override it. Otherwise the viewer uses the system zone, defaulting to `America/New_York` on UTC or unconfigured hosts. The calendar and delivery counts use the same absolute completion times from the saved plan. A partial final week is marked. Longer forecasts group whole weeks to fit.

### Size and ratio columns

**Snapshot** is the byte length of the selected GCS generation, **.car** is the source archive length and **.jet** is the size of the current output. The controller uses a bounded anonymous Old Faithful HEAD request for missing CAR lengths. It checks active replay first, then the rest of the missing epochs in scope. Sizes use decimal units.

**JET:CAR** shows JET bytes written divided by the estimated CAR bytes replayed so far. A JET half the size of the replayed CAR shows `0.5x`. For example, at 3% of a 500 GB CAR, 6 GB written gives `0.4x` (6 GB divided by 15 GB). Replay progress uses exact slot counts and stops at the epoch boundary for a private look-ahead. Slot sizes vary, so the ratio is approximate. Snapshot setup, warmup, pending samples and stale samples show no ratio. Local checks and delivery use the full CAR and sealed JET when the live size matches. The active total divides total JET bytes by total replayed CAR bytes across comparable production lanes. Diagnostics show their own ratios and contribute to neither the total nor the forecast.

**Plan JET:CAR** includes durable history. The planner keeps one pair per epoch across restarts and replaces a partial pair with final measurements. Multiplying the CAR length by the unrounded JET:CAR ratio gives the projected JET size used for space and delivery forecasts. The actual archive length takes precedence.

**Size model** in the epoch details shows the planner’s inputs. For each missing size the planner takes the median of up to five closest measured epochs, at most 100 epoch numbers away in either direction. Without a measured CAR length, it prefers nearby finished JET lengths before applying the ratio to an estimated CAR. Estimates never become observations, progress counters or proof of a download.

Cache estimates use peak logical file lengths, counting each inode once. Older workers report allocated blocks as a proxy. The planner compares short and long warmups separately and learns from completed replays and fresh local generation samples with matched owners. It never scales the restored cache by replay percentage. The operating system’s available space and physical allocations still determine what can fit now.

### Change intake while running

Run these commands with `GENERATION_SUPERVISOR_STATE` set to this controller's private state. Here is an example of narrowing a 201–300 campaign.

```sh
"$GS" range
"$GS" range 201-250,271-300 --preview
"$GS" range 201-250,271-300
"$GS" range
```

The controller consumes the request between maintenance batches. Check `active`, `revision` and `continuing` in the last command. Existing work outside the range continues, including parked work, unless explicitly transferred. Unstarted epochs outside it leave the queue. Widening requires a newer authenticated cut for the added epochs. Use `range all` to restore the original intake when no epoch has been transferred. Changes never expand the execution release or provide a new replay adapter.

Use [private scratch handoff](README-storage.md#move-a-parked-snapshot-between-controllers) to make a verified parked snapshot eligible for another controller. Keep the source's continuing work out of the target's live assignment.

### Adaptive concurrency

Set `limits.initial_lanes` to enable a learned target and keep `limits.max_lanes` as the hard ceiling. With an initial target of 5 and a ceiling of 8, the controller can try 6 when capacity permits. Two snapshots 30 to 120 seconds apart must show the same six warmup or generation operations advancing before the target becomes 6 and a seventh slot opens. The best measured concurrency persists across restarts. Idle periods, stale samples, and downloads cannot set a record. Without an initial target the configured ceiling applies directly. A new binding may change these two counts and the SMT placement policy for future orders. Existing workers retain their CPU sets, limits and execution policy.

By default each lane has exclusive physical cores. Set `limits.smt_overflow` to `true` to allow separate hardware threads of a physical core to run different lanes. The scheduler prefers idle cores, never assigns a logical CPU twice and keeps each lane on distinct physical cores. In this mode each new intake must fit both its own memory requirement and the replay estimate. A running download keeps its smaller limit. To stop further expansion, lower the ceiling and turn off SMT overflow. Running orders keep their original affinity until they drain.

* **Target** shows the larger of the initial setting and the proven high, bounded by the ceiling and available CPU sets. **Trial** shows the next level available to test. **Forecast** shows the slots that fit the current stage mix. Every start still needs an eligible epoch and a fresh capacity check.
* **RAM** shows the lane's total cgroup charge. **Anon** and **File** show anonymous memory and file pages. The host gauge uses Linux `MemAvailable`, which already includes reclaimable cache. The planner discounts clean file cache and keeps kernel usage, dirty pages, pending writes, shared memory and locked pages in the working set. It credits only resident anonymous memory against the reservation.
* **Replay reservations** use the largest working-set peak among the ten closest distinct measured epochs within 50 epochs on either side. A retry includes its own epoch. Equal distances favor the lower epoch. If fewer than ten qualify, the coordinator uses all of them. With none, it reserves 80 GB (80,000,000,000 bytes). The same rule applies to admission, returning inputs, offload planning and forecasts.
* The peak is the estimate, with no extra percentage or half-limit minimum. If the old estimate from fresh production peers in the same profile and 100-epoch group is lower, it caps the estimate. That ceiling includes the previous 33.33% margin and half-limit minimum. A running warmup or replay still covers its own observed peak. Stale or unmatched owners reserve the full hard limit. Each order keeps its original cgroup limit, and the host RAM floor still applies.
* Diagnostics start at the full limit. Once local generation and fresh progress are confirmed, a diagnostic uses its own peak and comparable live peers with the previous margin and bounds. Without a peer, the controller must measure a positive slot rate. Diagnostics never train production reservations.
* When inventory reports a missing epoch with a known runtime and no prior attempt, the calendar uses the same RAM estimate from warmup through generation, even before assignment. It still schedules the wait for inputs and assignment. The P90 scenario keeps the full RAM limit for these unknown profiles.
* For unresolved handoffs, the calendar can lower the estimate after warmup and 20 seconds of generation only once the host has demonstrated the configured concurrency and has two fresh local producers within 50 epochs. Forecasts cannot authorize dispatch.

### Inspect RAM history

```sh
generation-supervisor --state "$STATE" memory-history
generation-supervisor --state "$STATE" memory-history --epoch 1001
generation-supervisor --state "$STATE" memory-history --baseline > candidate-epochs.json
```

The controller records fresh, matched local cgroup readings in SQLite with the corresponding progress update. The read-only report shows low, arithmetic mean and high bytes for working memory, total cgroup usage and anonymous memory by epoch, profile, production or diagnostic, and stage. Each distinct sample contributes once, even across restarts and retries. Averages round down. History survives landing cleanup. Older runs without measurements have no invented samples.

A production epoch qualifies for estimates after reaching a slot in that epoch. The controller checks the producer identity before and after each replay memory reading. A guardian's final progress report after the producer exits cannot train the estimate. During drain, the controller preserves the peak and stops crediting resident pages. Snapshot checks, transfers and publication never train this estimate.

The replay peak covers production warmup and generation attempts, including any peak retained from before controller adoption. The reported low, mean and high cover the actual sample window, so the retained peak can be higher.

The coordinator combines local peaks with [the shared baseline](src/memory/epochs.json) compiled into the binary. The December 31, 2026 baseline covers 127 samples from seven production epochs, including E1001. The baseline export keeps the highest replay peak and the most recent sample window per epoch without summing overlapping windows. Use an unfiltered export from a build at the current branch tip, review its diff against the shared baseline and run the memory and planner tests before committing it. Controllers use local history immediately. Other hosts receive shared updates with the next build. The controller never writes to a checkout.

Use **one controller per state directory**. On a second host, install the same build and initialize a fresh directory for a disjoint range. Each host schedules its own range. Never duplicate a live state directory to create a second writer. Enforce disjoint publication rights outside the program. The UI and plan support inclusive ranges of up to 1,000 epochs. Replay adapters cover qualified singleton epochs in 201–300 and the [private 259–260 verification cohort](README-replay.md#private-verification-in-epoch-260). Epochs 203, 205 and 207–212 require other historical routes. Other joint cohorts and arbitrary ranges need their own qualified adapters.

## Import the running Foundation campaign

Use the private descriptor from the accepted observation. This command expects the three evidence trees and deployed launch receipts to be available on the original host. Set `GENERATION_SUPERVISOR_STATE` to a new private location or the same previously imported directory. Stop any controller for that directory first.

```sh
"$GS" import --from /absolute/cut.json --sha256 "$CUT_FILE_SHA256" --sudo-read
"$GS" run --once --sudo-read
"$GS" doctor
```

The descriptor is a `foundation::Cut`. A bound file is an object with `path` (canonical absolute path) and `sha256` (lowercase hex of the bytes). Keep the descriptor, all referenced files and unredacted evidence private.

| Field | Required content |
| --- | --- |
| `observation`, `publication`, `board` | Bound records for the accepted observation, publication receipt and board frame. The adjacent `dashboard.html` must match its publication hash. |
| `boot` | The original boot ID. |
| `gaps` | Epoch to hold reason, including post-observation failures. |
| `additional` | Epoch to list of bound supplementary records. |
| `external` | Epoch to external report awaiting independent review. |
| `audits` | Epoch to bound prior playback acceptance. |

The last four are JSON maps keyed by decimal epoch. Use empty maps for absent data. The file digest protects the exact input. The normalized `cut` printed by `import` identifies that import inside SQLite. Repeating it returns the original summary. A different import cannot replace work. The transaction retains the original 100 rows and their evidence references. It authenticates the primary records and checks the shape of nested gate references. Those references still need their own checks before a related action.

`--sudo-read` permits bounded noninteractive reads of named legacy receipts during import and reading the process executable symlink for identity checks. Do not run the supervisor as root. Reconciliation compares the original boot, unit, invocation, PID, start ticks, cgroup, executable and limits. An asterisk marks a matched external owner. Imported sample times stay historical. New rates require fresh measurements.

**Imported ownership is observational.** Existing jobs keep their original controllers, artifacts and publication rights. The supervisor neither takes over their processes nor deletes their files. An outstanding local owner blocks new starts because its remaining disk growth is uncertain. A missing PID alone cannot release the claim.

### Run import checks alongside scheduling

Use a single persistent controller for the imported 201–300 campaign. `--repair-source` enables concurrent import checks and can use paid model calls. It works alongside planning and authorized execution. `--follow` watches the private campaign directory for an operator-approved release. **After a successful bind it can publish even when admissions are paused.** Omit `--follow` and `--execute` for observation and source review only.

Use `--probe-gcs` to check the bootstrap, seam and next checkpoint for epoch 264 with the login owner's personal gcloud configuration. Only add `--billing-project PROJECT` to explicitly bill a Requester Pays project. It enables the probe as well. Omit both flags to skip GCS.

```sh
REPO="$(git rev-parse --show-toplevel)"
"$GS" run --headless --sudo-read --follow --repair-source "$REPO" \
  --revision "$(git -C "$REPO" rev-parse HEAD)" --codex "$(command -v codex)" \
  --probe-gcs
# In a second terminal with the same state directory
"$GS" routes
"$GS" diagnose --epoch 230
```

The controller checks selected receipts, reprices each identified cohort and inspects legacy owners. With import checks enabled, `--sudo-read` also permits bounded reads of named exit records, matching journal entries and epoch 256 TCP counters. The monitor shows traffic only for the same service invocation and comparable sockets. Traffic never counts toward verified progress or an ETA. The personal login probe uses ordinary SDK refresh. It rechecks every minute while sign-in is required, after 15 minutes for other failures and after 25 minutes for a success. The login owner must handle any interactive sign-in or MFA. `diagnose --epoch 264` includes the probe timestamp and next check. Matching object metadata alone grants no admission.

`routes` shows the observation time, release, pause, outstanding local claims, scratch configuration, closed candidates before census and the disk gap for each additional lane. Joint estimates count each cohort once and add one staging allowance per concurrent lane. An unknown `index_and_log_bytes` or unmeasured input makes the estimate a lower bound. For example, the Foundation input for 259 requires a private tail in 260. Both archives occupy disk while 259 waits for delivery and during delivery. The disk projection confers no assignment or publication rights. Use `check-inputs --template "$CONFIG" --epoch "$EPOCH"` to inspect the candidate offline before preparing a release. The `private_tail_adapter` section distinguishes the imported manifest check from an enrolled attempt. General joint replay remains disabled.

Epoch 227 checks the original epoch 256 upload identity every minute. Its restricted census may fail while that uploader runs. A lost match still requires exit and drain evidence. Epoch 230 checks the pinned storage argument order before presenting a diagnostic edit. Its synthetic tests cannot establish the cause of the historical divergence.

The epoch 256 TCP average covers up to ten minutes of contiguous samples, weighted by elapsed time. It resets if a socket appears or disappears, a counter is missing or rolls back, or observations are more than 150 seconds apart. Three minutes of unchanged counters in both directions prompt an inspection. A quiet connection can coincide with local processing. This warning never interrupts the job or authorizes a retry.

For the imported epoch 256 uploader, **Public playback** means the last fresh observation matched the four-thread public verifier as the uploader’s only child in its service group. The observer checks the parent invocation, process start times, executable identity and digest, public origin, and exact verification arguments. It retains the reader PID, start ticks and CPU measurements. The phase reverts to **Upload/readback** if the child exits or the evidence expires. A change of reader or controller resets both measurement baselines.

**Reader CPU** measures the verifier’s user and system time across threads between consecutive observations. Each 100% represents one logical CPU on average. A TCP rate marked **partial** covers only connections with comparable counters in that direction. Connection changes reset the traffic average while reader CPU remains independently measurable. Neither measurement confirms verification, progress through the archive or an ETA.

The service countdown uses systemd’s monotonic activation timestamp and the original 24-hour runtime limit. Completion still requires independent receipts. The legacy epoch 256 uploader writes one root-owned mode 0600 receipt. The observer checks that exact file twice around the sealed local and public playback evidence, including the original PID, reports, inventory and timing. Only a separate immutable collector record matching the observed digests and an inactive service can establish observed completion. This grants no handoff or publication rights.

For epoch 264, the supervisor compares the pinned tree limit with the retained growth forecasts for checkpoint 114,163,221. The record in `diagnose --epoch 264` separates historical caps, forecast bytes and the proposed alternative. A forecast gap calls for a new measurement or an approved limit. It does not reserve space or change the guard.

Up to six isolated Astra Ultra turns can review source concurrently. The controller persists history per epoch, reuses results for unchanged inputs and retries failed calls with backoff. It supplies selected facts and pinned source to each turn. Agents have no shell or production access. A **Proposal** passed a text and syntax check. **Tested** refers only to the named source contract. **Recheck** waits for fresh evidence or a prerequisite. **Capacity** means the modeled cohort exceeds current available space. Clearing that estimate opens an investigation.

The import checker cannot apply edits, start a replay, publish to R2, release an owner or clean imported files. A reviewed correction must land in the repository and be selected by revision on restart. Older invocations using `--recover` and `recovery` still work.

For [persistent epoch repair goals](README-replay.md#dedicated-repair-goals), add `--repair-lanes` to the controller command above. **This authorizes direct Git pushes to `account-updates` during active execution.** An independent merge agent reviews each eligible proposal. The controller runs local checks and plays random segments from three verified R2 archives before pushing. Review the [requirements and manual checks](README-replay.md#direct-repair-merges) on each server first. A merged fix still needs a qualified execution release.

Add `--diagnostic-replays` to reproduce a failed local replay in its own lane. The guardian stops it after 30 minutes without progress. System-scoped Agave diagnostics also retain the production runtime limit. They use the same on-disk accounts index, unpack settings and buffer size. While restoring, the watchdog counts growing storage and index allocations belonging to the private replay child. Those bytes do not count as transactions or applied slots. A managed repair stays local unless the agent requests offload and the coordinator confirms critical disk pressure.

### Keep a historical lane working after an early restore abort

When authorizing a single historical epoch, add `--probe-idle-restore EPOCH` to its existing `run --campaign UUID --follow` command. For a user service the option goes after the service argument separator, for example `service print -- --probe-idle-restore 1000`. Review this option before installing the service. Leave it off for live capture, multi-epoch releases and automated source repair.

If normal admissions cannot fill the lane, the controller can now start one private diagnostic for that epoch without a controller switch. It requires a physically drained, unexplained Warm up SIGABRT before the first slot, clear resource evidence, a fresh ticket and the original verified input. The same authorization, placement, storage and status checks apply as for a named diagnostic below. Evidence review keeps its five-minute polling interval. Polling leaves independent restart deadlines intact.

The diagnostic stops after observing post-snapshot execution. Its reservation survives controller restarts, and any earlier diagnostic for this epoch prevents another automatic attempt. Keep the original failure and use `inspect-restore` after the drain. The repair still needs a reviewed production remedy. The controller continues to enforce pause, hold, expiry and resource limits when no work can safely run.

### Reproduce one historical Agave failure

Use this mode for an authorized private diagnostic on an idle campaign with one exclusive, system-scoped Agave assignment. Keep the original execution binding, replay node, three artifacts and pending ticket intact. Check the current ticket during its initial three-hour local repair window. The offline check verifies identity and eligibility. It does not reserve space.

```sh
generation-supervisor --state "$STATE" check --config "$CONFIG" --sha256 "$SHA" --diagnose-ticket "$TICKET"
```

After stopping the former controller and confirming its service cannot restart, start a single replacement under the same account with the same protected configuration. Use the original campaign UUID. This example runs in the foreground.

```sh
generation-supervisor --state "$STATE" run --headless --listen --campaign "$UUID" --execute "$CONFIG" --sha256 "$SHA" --diagnose-ticket "$TICKET"
```

For a restore-only investigation, add `--stop-after-restore` to the run command. The guardian checks the private replay’s identity and stops its process group when the node reports an applied entry between the snapshot and the target epoch. File growth, an input cursor and stderr alone cannot trigger this stop. The seven-day maximum and the 30-minute inactivity guard still apply on a standard Agave lane.

Expect the deliberate stop to produce a non-success diagnostic with SIGKILL. Review the stop reason, the applied trace and the physical drain together. This observation establishes neither a rooted slot nor a verified archive. It cannot authorize a production retry.

Once the guardian and scope have drained, check the retained evidence from the same boot with the original binding. This command reads the current repair ticket, both orders and their drain receipts. It checks the recorded snapshot custody and the applied trace. It can run after the three-hour admission window closes.

```sh
generation-supervisor --state "$STATE" inspect-restore --config "$CONFIG" --sha256 "$SHA" --ticket "$TICKET"
```

To also check proposed inputs, add `--replacement "$NEXT_CONFIG" --replacement-sha256 "$NEXT_SHA"`. Use a new per-epoch Agave executable and source revision under the same release authority. Keep the same versioned snapshot. Acquire it normally from GCS or provide an independent staged copy pinned to the next attempt. The command checks the handoff metadata. Acquisition still has to verify the full file. Inspection leaves the binding, ticket and artifacts untouched and always reports `retry_authorized=false`.

The controller respects pause and drain. Confirm sole ownership before any authorized resume. It checks live inventory, status, placement and release coverage again. It may reserve one private replay and reconcile ordinary status. It cannot dispatch production work, start repair agents, take over orphan statuses, publish an archive or run storage maintenance. It stays in this mode after the run. Check the diagnostic result and physical drain, then pause before switching controllers. An interrupted reservation must be reconciled by the controller with its existing operation ID. Reissuing the ticket cannot launch a second diagnostic. A passing private diagnostic confers no production retry authority.

When both orders match the same repair ticket and attempt, the repair thread can compare the selected parent, worker and guardian digests and the memory limits in the orders. It compares snapshot SHA-256 and length from the drained acquisition receipt and the diagnostic order. Missing or invalid snapshot evidence leaves the comparison unknown. Matching inputs alone cannot establish the cause of a failure or authorize a retry.

#### Return a paused E1000 diagnostic to the normal controller

This two-step handoff is limited to the historical E1000 assignment of a
1000-tip campaign. It queues a fresh attempt after a failed private
diagnostic. A missing applied slot or restore stop still blocks restore
approval. The new attempt must acquire and verify its own inputs.

1. After the diagnostic has failed and drained, pause the existing
   `--diagnose-ticket --stop-after-restore` controller. While it still owns
   the writer lock, run the following command from the reviewed binary.

```sh
generation-supervisor --state "$STATE" prepare-diagnostic-handoff \
  --config "$CONFIG" --sha256 "$SHA" --ticket "$TICKET"
```

2. Review the private `diagnostic-follow-v2-<generation>.json` and its SHA-256.
   The `generation-supervisor-diagnostic-follow-v2` request pins the campaign,
   epoch, controller generation, boot, PID, start ticks, executable hash, bound
   config, runtime hash, ticket, original operation and drain, diagnostic
   operation, drain and result hash. Check `fresh_replay=true`, failed attempt
   1, fresh attempt 2, all three old artifact IDs and the fresh config digest.
   If the old config used a staged snapshot, the generated
   `diagnostic-replay-<generation>.json` removes only that spent E1000 handoff.
   The fresh attempt will acquire the same versioned snapshot through GCS.
   An active neighbor, pending status, changed release, live capture, missing
   failure proof or mismatched controller blocks the handoff.
3. After approval, drain that same controller with `control drain`. Confirm
   a clean shutdown and prevent automatic restart of the diagnostic service.
   A listener stays resident after drain and needs a graceful stop. Keep the
   same boot and avoid any intervening writer generation.
4. Start the replacement once with the approved request digest.

```sh
generation-supervisor --state "$STATE" run --headless --listen --campaign "$UUID" \
  --follow --accept-diagnostic-handoff "$HANDOFF_SHA"
```

The new writer checks the stopped controller, leases, retained evidence and
release before consuming the request in a single SQLite transaction. It
records the old ticket's supersession, preserves the failure and diagnostic
receipts, and moves E1000 from `Repair` to `Reconcile`. The durable attempt
counter advances when the coordinator assigns fresh artifact IDs. Keep
the old files until verified landing and normal retirement. The campaign
stays paused. Check the fresh binding and available capacity before resuming.
If interrupted after consumption and before the config switch, restart with
`--follow` and bind the request's exact `fresh_config` pin. For later restarts use
`--follow` without the one-time argument. Until E1000 lands, binding stays
limited to that epoch. A different reviewed runtime still requires the
ordinary repair approval.

#### Repair a consumed v1 handoff

If an older v1 handoff was already consumed before it wrote the fresh ordinary
GCS binding, do not repeat the handoff. First run the read-only migration check
against the original v1 handoff digest while the current controller is still
running:

```sh
generation-supervisor --state "$STATE" check-diagnostic-migration \
  --campaign "$UUID" --sha256 "$V1_HANDOFF_SHA"
```

After the existing controller is paused, drained, and stopped, run exactly one
replacement with the same source revision:

```sh
generation-supervisor --state "$STATE" run --headless --listen \
  --campaign "$UUID" --follow \
  --migrate-diagnostic-follow "$V1_HANDOFF_SHA"
```

This migration requires the original failed receipt, physical drain, immutable
supersession evidence, an empty E1000 owner/effect state, and the exact current
binding. It writes a new config with only the spent E1000 bootstrap handoff
removed, records a separate migration receipt, and rebinds ordinary GCS for
attempt 2. It never retries the diagnostic, fabricates restore evidence, or
allocates the new attempt by itself.

#### First restore observation after local repair expires

A stopped singleton may have missed its initial three-hour window. The normal ticket stays expired. For an independently authorized private observation, first confirm the original attempt is untouched, the controller owns no active work, and the campaign has no pause or drain request. This path accepts only a first pre-slot Warm up SIGABRT with an unknown cause, a verified acquisition, the original local artifacts and no previous diagnostic, transfer or replacement. Keep the original controller running while reviewing the read-only proposal.

```sh
umask 077
REQUEST=$(mktemp "$PRIVATE/restore-request.XXXXXXXX")
generation-supervisor --state "$STATE" plan-restore --config "$CONFIG" --sha256 "$SHA" --ticket "$TICKET" > "$REQUEST"
sha256sum "$REQUEST"
```

Check the proposal against the active service, current generation, boot, incident journal, failure and drain receipts, controller executable, snapshot and custody. Use a private directory outside the campaign for `PRIVATE`. Pin the exact approved bytes in `REQUEST_SHA`. A proposal alone grants no execution. Its one-hour admission window must fit within the remaining ownership period with room for the whole replay limit and drain margin. The existing restart delay still applies.

```sh
generation-supervisor --state "$STATE" plan-restore --config "$CONFIG" --sha256 "$SHA" --ticket "$TICKET" --restore-request "$REQUEST" --restore-sha256 "$REQUEST_SHA"
```

Only after authorization, stop the idle controller, prevent reactivation and verify release of its lock, listener and control group. Start a single replacement under the same account and service protections with the following arguments.

```sh
generation-supervisor --state "$STATE" run --campaign "$UUID" --headless --listen --execute "$CONFIG" --sha256 "$SHA" --diagnose-ticket "$TICKET" --stop-after-restore --restore-request "$REQUEST" --restore-sha256 "$REQUEST_SHA"
```

Only the next writer generation can spend the request. The controller rechecks the release, custody, backoff, fit and expiration. It records the request and diagnostic reservation together. If interrupted, reconcile the recorded operation and generation before any further action. Preserve the original ticket, evidence, workspace and diagnostic inputs through review. The controller continues ordinary inventory and status reconciliation. It cannot publish an archive, offload these inputs or dispatch a production retry. Use the same drain and `inspect-restore` checks above.

#### Separate operator approval after a restore probe

Only use this route for the first unexpected pre-slot Warm up SIGABRT on a single historical, system-scoped Agave assignment. Keep every original attempt artifact. A human operator reviews the diagnostic outcome and a **changed** qualified replay image independently. The operator must have authority for the replacement release. Never give the repair agent the approval command or the authority to issue a review.

1. Confirm the private replay reached a post-snapshot applied entry, stopped intentionally and drained physically. Pause and drain the controller. Resolve pending status writes before stopping it. Preserve its binding and rule out automatic restart and competing writers.
2. Prepare a separately qualified release and run `inspect-restore` with both replacement options. Retain the entire JSON result as the observation. Keep the original release valid. The replacement must cover a full Warm up budget plus 125 seconds. Use another staging inode with an attempt-2 proof or the same generation from GCS.
3. Independently verify the test transcript and scoped launch limits. Pin an operator-authored qualification record with schema `generation-supervisor-restore-qualification-v1`, the replacement's `source_revision` and `node_sha256`, `transcript` file pin, `tests_passed` true, positive integer `tests_run`, integer `exit` zero, `physically_drained` true and `command_nofile_max` equal to the tested kernel maximum. The operator attests to these facts. The tool checks the fields and digest without executing the transcript.
4. The operator supplies a private JSON review with schema `generation-supervisor-restore-approval-v1`, `campaign` UUID, `boot` ID, current stopped `generation`, `epoch`, `ticket`, file pins `original`, `replacement` and `qualification`, full `observation` object, `one_time_handback` true, and Unix seconds `issued_at` and `valid_until` at most one hour apart. File pins contain only canonical absolute `path` and lowercase `sha256`. Authenticate the exact review digest separately.

```sh
generation-supervisor --state "$STATE" approve-restore --review "$REVIEW" --sha256 "$REVIEW_SHA"
```

The command leaves the campaign paused. Verify the approved configuration and new binding, then start one compatible follower. Verify ownership, status reconciliation and placement before an authorized resume. The next production attempt still requires normal acquisition, verification, conditional publication and authenticated readback.

If interrupted, check the durable decision before doing anything else. A committed `restore-binding-pending` blocks execution. Use the same command with `--finish-binding` only for that exact review to finish the rename and readback. It cannot grant another attempt. A refusal after taking a writer generation can invalidate the original review. If there is no committed decision, recheck all evidence and have the operator review the fresh generation. Never edit a ticket or the binding by hand.

For one-shot advice on stopped local replays, add `--investigate-replay` to the `run --repair-source` command above. This separate opt-in permits paid, advisory model calls for pending failures with valid receipts. It leaves retry and approval decisions unchanged. See [Investigate a stopped replay](README-replay.md#investigate-a-stopped-replay) for evidence and privacy limits.

### Closing a legacy claim

After collecting the actual terminal and physical drain evidence, run a shadow check to record that the original invocation no longer matches. With the campaign paused and controller stopped, use the following command to release only that resource claim.

```sh
"$GS" record-drain --epoch "$EPOCH" --handoff "$HANDOFF" --sha256 "$HANDOFF_SHA256"
```

The handoff is a reviewed JSON record with `schema` equal to `generation-supervisor-legacy-handoff-v1`, numeric `epoch`, `campaign` UUID, normalized `cut`, `physically_drained: true`, `approved_action` equal to `retire-observer` and a bound `drain`. Include the original `boot`, `unit`, `invocation_id`, numeric `pid` and numeric `ticks`. The bound drain repeats epoch, boot, unit and invocation. It must assert `physically_drained`, `no_staged_users` and `no_future_writer` as true and provide a bound `terminal`. These are operator attestations. Independently establish the underlying facts before issuing them.

A second identical receipt is harmless. An active or mismatched owner, a surviving same-boot cgroup or conflicting receipt blocks retirement. This step grants no writer rights. A later authenticated ready pair with absent status can be recognized separately. To retry held, missing work from scratch, supply a separately reviewed `fresh-private-replay` handoff in the execution release's `transfers` map using the same evidence contract. No legacy paths are reused. An unresolved status, a staged archive or conflicting remote evidence still blocks that start.

On takeover the executing controller [cleans up orphaned R2 status JSONs](README-publishing.md#what-the-controller-writes) within its active, exclusive assignment. It checks again at each scheduled inventory. A legacy hold with a known publication or a pending transfer stays protected. Observing an epoch outside the assignment grants no permission to remove its status.


## Execution and restart

The default invocation never launches a job. Execution requires a separate bounded release and all supporting artifacts. Use the [replay enrollment guide](README-replay.md), [publication contract](README-publishing.md) and [storage guide](README-storage.md) to prepare an isolated qualification first. The release is an operator authorization, not a substitute for physical checks.

1. Generate an enrollment scaffold with `template`. Bind the exact reviewed source manifests, snapshot generations, node, historical workers, reader, uploader and rules. Build and qualify the separate supervised `jetstreamer-r2` binary and the read-only process census helper before deployment.
2. Use `release-template --config "$CONFIG" --revision "$FULL_COMMIT"` with the same state path to print a **disabled** release. Set the reviewed expiry, prior-writer disposition and conditional-write evidence only after independent checks. Pin the finished release in the config. Run `check --config "$CONFIG" --sha256 "$CONFIG_SHA256"`.
3. Check the [Agave open-file limits](README-replay.md#open-files-for-agave-replay) on modern campaigns. Use `setup` as the personal gcloud login owner to test a metadata read of the pinned generation. The controller requests renewal after 45 minutes while needed. A rejected login invalidates cached success. Work requiring GCS waits indefinitely while the controller checks for renewed credentials once a minute. After sign-in or MFA, a successful check releases the wait. Replays using retained local snapshots continue independently.
4. Only after exclusive handoff, use `"$GS" bind --config "$CONFIG" --sha256 "$CONFIG_SHA256"` with the existing `--follow` controller. This queues an atomic pin for the campaign. Watch `routes` for the expected release digest and `execution_release_current`. The saved pause remains in effect until `"$GS" control resume`. A previously unpaused campaign can start immediately. For a fixed release, start with `run --execute "$CONFIG" --sha256 "$CONFIG_SHA256" --resume` instead.

The controller checks the pin every five seconds between storage batches and reloads it on restart. At least one assignment must pass offline enrollment for `bind`, including the separate [live preview qualification](TIP.md#verification-early-data-and-independent-replay) where applicable. Each lane must still pass its own checks. Renew with a new config file and digest. Keep the same destination and scratch scope. To change the runtime, drain outstanding work first. A rejected or expired binding prevents new external actions while the controller continues checking worker receipts. A malformed worker receipt keeps that claim and blocks new mutations until the next successful check. Other worker receipts still advance. Never edit a bound file in place.

While workers run, a new reviewed release may extend the assignment with unclaimed, missing singleton epochs. Keep every existing assignment and source pin. Add the new per-epoch readers, CAR sizes, slot ranges and manifest selections as needed. Use `manifest_for` to resolve an overlapping report without changing any previous plan. Keep the same source revision, binaries, scratch and transfer permissions, and an expiry at least as late as the current release. Every added epoch must pass full offline enrollment. Both `bind` and the running controller check compatibility. Use matching supervisor builds for both commands. The normal intake range, inventory, owner and capacity checks still govern dispatch.

Pausing admissions still permits reporting and eligible cleanup under a valid release. To inspect without external writes, omit `--follow`, `--execute` and `--offload`.

| Lane state | Evidence needed to proceed |
| --- | --- |
| Reconcile → planned | Exclusive assignment, accepted full inventory, absent pair and clear status history. |
| Preflight → acquire | Exact GCS generation, capacity reservation and credentials. Check snapshot size and checksums before installing. |
| Warm up → generate | Verified snapshot, compatible worker and an isolated attempt. Warm up to the epoch boundary, then produce the archive and checkpoint receipts. |
| Local checks → upload | Original sealed output, full verification and current Jetstreamer playback. Never replace an existing object. |
| Readback → playback → commit | Authenticated byte verification, public playback, final source compatibility, conditional marker creation and readback. |
| Landed | Durable proof, original result and physical drain. Cleanup and status retirement remain independent. |
| Repair → validate fix | Failure evidence, scoped diagnosis, proposed patch and sandbox results. Retry transient failures only after independent checks. A source change requires a qualified release and `approve`. |
| Ready pair | An authenticated archive and valid checksum complete delivery. A changed or missing identity requires reconciliation. |
| External, attention | Observe foreign ownership or explain the missing authorization. Neither grants automatic regeneration. |

A controller lock, durable SQLite transactions and operation UUIDs prevent duplicate starts. Each independently supervised worker writes receipts. After interruption, restart against the original state, config and root. Preserve `ops/`, `status/`, scratch manifests, reader evidence, keys and artifact identities. A SQLite backup alone cannot recover files. A lost response or unmatched process requires reconciliation. Avoid deleting a lock, receipt, staging file or state directory to force progress.

### Restart only the controller

Send SIGTERM to the confirmed controller PID or press Ctrl+C in its pane. Wait for the current storage batch and controller exit. Leave the worker scopes, release executables and monitor running. Restart one controller with the original state directory and execution options. For a bound campaign the minimal restart is

```sh
"$GS" run --state "$GENERATION_SUPERVISOR_STATE" --headless --follow
```

Retain the original import, repair and probe flags where applicable. For fixed configuration use the original `--execute` and digest instead. Plain `run` is a shadow controller. A restart retains the pause and drain settings. The execution controller checks operation IDs, live owners and durable receipts before admitting work. Check the Lanes view to confirm the same worker PIDs and advancing samples.

### Planner and statistics

After verified cleanup, the controller keeps the final CAR, JET and snapshot sizes, warmup length, runtime profile and earlier playback count. It also keeps each measured run’s sizes, peaks, stage durations and success flag. File paths, worker IDs, failure text, diagnostic traces and status journals expire. The disk bar measures actual local allocations, so historical sizes do not count as current usage.

The planner counts each completed epoch once in JET:CAR and each successful epoch once per stage. The `stats` output lists individual measurements in `points` and successful duration distributions in `stage_seconds`. Failed runs still inform failure rates and conservative disk estimates. An unmeasured stage stays absent.

For a campaign that previously discarded statistics, stop only the controller and use a trusted, private backup taken after delivery but before metadata cleanup. Keep the workers running. Run `generation-supervisor --state "$STATE" restore-stats --epoch "$EPOCH" --backup "$BACKUP"` and restart the controller with its original options. Recovery checks the campaign, landing ID, time and archive and checksum identity. Repeating the command with matching measurements leaves them unchanged. It refuses to replace conflicting statistics.

The planner rebuilds the remaining schedule on events and at least once per minute while the controller is responsive. If measurements and nearby estimates are unavailable, it falls back to 250 GB for output, 850 GB for cache and the configured cold snapshot size. It models the remaining stages separately. Admission reserves the current stage, simultaneous writers, staging and free-space floors. Future growth informs the spill target. The forecast can use a snapshot prior until its generation is known. Admission requires measured inputs. Limits also account for RAM and CPU siblings.

For a reviewed parallel campaign from E1000 to tip, the planner models new assignments in epoch order. It can schedule the next review while earlier workers replay, after their snapshot checks. If an earlier worker is delivering, the estimate waits for its commit. The forecast uses commit time to approximate local retirement. Actual expansion still requires the retained workers or completed cleanup to pass review. The finish estimate covers the current tip and assumes future runtimes and inputs become available.

`stats` groups observations by runtime, 50 GB Old Faithful CAR bands and warmup length. It reports minimum, maximum, mean, median and P95 for successful output and peak cache sizes, ratios and failed attempts. Failures supply lower bounds. Repeated attempts at one epoch cannot establish enough history for a reduction. Forecasts use measured stage durations, current progress, recent rates and calibrated size projections. With no observations the controller uses three prior scenarios. With data it runs 21 simulations. The range finish and P10–P90 band are conditional when work is paused, blocked or requires unproven resources. Open an epoch to see assumptions and planned stages.

### Throughput under contention

Read `routes` for the durable `lane_policy` by epoch, the last `admission_intent`, and storage decisions. The controller first protects live owners and unresolved claims. Without a dedicated repair goal, a likely code fault gives repair work with local inputs priority for up to three hours from the original incident. Provider retries, repeated planning and process restarts preserve that deadline. First verified repair milestones can extend it. Resource requests enter planning only after a corresponding disk or RAM failure. Capacity, access and transport failures bypass the code-repair delay. A patch still requires tests and approval. Repair may continue after expiry.

Blocked, restartable inputs enter the offload queue by default. Active consumers, missing evidence, an imminent use or insufficient staging can prevent a move. A parking decision never releases an owner. Only measured free space after verified eviction funds another operation.

After delivery, refill openings with eligible previously offloaded epochs first. Start verified returns and request fitting restores ahead of untouched local snapshots, new diagnostics and fresh intake. When several lanes open during a healthy restore, the controller also protects the openings, cores, memory and disk needed by additional eligible returns that fit. It recalculates these costs after each transfer batch and skips returns that would require another eviction. New work can use spare capacity during repairs and transfers, or proceed when the earlier job cannot fit. The scheduler charges the current writers, repair staging and pending transfer overlap before each admission. Read [Storage operations](README-storage.md) for the independent storage-only mode and its evidence requirements.

### Deployment boundaries

* The [optional repair broker](README-replay.md#optional-repair-broker) has its own configuration and manual approval process. Its model has no upload, replay, verification, shell or cleanup authority. The controller's [direct merge workflow](README-replay.md#direct-repair-merges) is enabled separately by `--repair-lanes`. Neither workflow deploys a binary.
* Automatic local retirement is limited to registered, provably unused artifacts. With the default production scratch setting and approved directory, the controller proactively parks idle inputs under `generation-supervisor-scratch/epoch-<n>/` in the production R2 bucket using the existing login and campaign encryption key and protects imminent work. It favors delivery and resuming work over fresh intake. The replay integration currently supplies parking evidence for eligible snapshots. Live caches stay protected. Imported directories require a separate, exact portable-input release. Cleanup follows verified restoration and deletes only the exact owned versions. See [storage and enrollment](README-storage.md).
* Authenticated reporting in execute mode uses the accepted predecessor's 1,800-second minimum, including idle cycles. The optional dashboard publisher requires a separately enrolled board, revision and grant. No schedule is installed or retired by setup. Historical playback audits alone cannot establish full promotion.
* Shadow operation and local tests do not qualify cloud behavior, an end-to-end production lane, an agent deployment or cross-host exclusion. Prove those independently before enabling live publication.

## Checks

```sh
cd generation-supervisor
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```

The ignored `scope_drain` test uses an isolated systemd user scope to exercise a deliberately rejected order. Run it explicitly with `cargo test --locked --test restart scope_drain -- --ignored` where the user manager is available. The [original design](../docs/generation-supervisor.md) and [status and promotion specification](../docs/generation-supervisor-r2.md) include target behavior and qualification requirements beyond this release.
