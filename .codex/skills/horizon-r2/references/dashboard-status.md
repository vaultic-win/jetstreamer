# Dashboard status accuracy and cleanup

> For generation-supervisor, follow [public status reconciliation](delivery-and-storage.md#resolve-public-status-failures). Never start a second publisher or apply a legacy status fallback to a managed epoch.

The operator owns the correctness of `epoch-N.epoch-status.json`: these objects feed a live
dashboard. An object must represent actual in-flight work with an evidence-backed estimate to the
verified R2 sidecar commit, not a historical attempt, staging plan or promise to retry later.
Absence means no published live estimate; it never means the epoch is storage-complete.

## Per-server Gent dashboard

Use the Gent board title for the host and assigned epoch range. Start the HTML body with the range metrics. Gent supplies the page header. Place the sample time beside Advancing epochs. Display observation times, starts, arrivals and ETAs in New York local time using a 12-hour clock with AM/PM and the date-specific EST or EDT abbreviation. Convert with `America/New_York` at display time. Keep offset-aware instants in inputs, receipts and HTML `datetime` attributes.
Render one scriptless UTF-8 HTML document from the accepted fleet observation, authenticated
ready-pair inventory and reconciled status reports. Filter every count, event and ETA to the
assigned range. Use a local capacity sample for the filesystem holding the epoch working data.

Use the [shared template](../assets/dashboard-template.html) for the page and its inline CSS.
The [renderer](../scripts/render_dashboard.py) fills the template and draws the graph, arrival
ticks, disk chart and lane cards. Each publishing agent runs it with the latest accepted local
projection. The [standalone layout example](../assets/dashboard-example.html) illustrates
the resulting markup with symbolic epoch labels.

```sh
python3 scripts/render_dashboard.py < accepted-dashboard.json > dashboard.html
```

The renderer accepts one UTF-8 JSON object on stdin and writes standalone UTF-8 HTML on stdout.

| Input | Values to supply |
| --- | --- |
| `host`, `first_epoch`, `last_epoch`, `expected_lanes` | Local display name, inclusive assignment bounds and the operating target for advancing epochs. |
| `sampled_at`, `epochs_per_day` | Accepted observation instant with UTC offset, and measured landing rate or `null`. |
| `inventory_accepted_at` | Optional cutoff from the sealed authenticated inventory when recovery incorporates a verified landing after the replay observation. Preserve the original `sampled_at` and the object's actual landing time. |
| `r2_pairs` | Records with integer `epoch` and verified `landed_at` instant. |
| `forecast_epochs` | Records with integer `epoch` and estimated `eta` instant, or `null` when unavailable. Include overdue arrivals so the renderer can recalculate them. An optional `eta_basis` explains the estimate. |
| `lanes` | Each tracked epoch’s `epoch`, `state`, `work`, `executing_replay` (boolean), current `slot`, measured `slot_delta` or `verification_delta`, `through`, admitted `progress_first` and `progress_last`, `started_at`, and `eta`. Supply observed `epoch_age_seconds`, `lane_occupied_seconds`, and `lane_occupied_partial` for its time accounting. |
| `lanes[].epoch_progress` | Separate `replay` and `verification` objects with `completed`, `total` and calibrated `weight_seconds`; use `typical_total_seconds` for pace comparisons. |
| `lanes[].phase_started_at`, `lanes[].phase_expected_seconds` | Observed start and optional planned duration of the current replay or verification check when its coverage counter is unavailable. During public playback this duration also serves as the fallback landing allowance and includes final publication. |
| `disk` | Integer byte counts for `used`, `available` and filesystem `reserved`. |

Supply all verified pairs, including those before the visible window. Each array contains
unique epoch numbers in the inclusive range. Supply forecast times from the reconciled
status reports, and the measured range landing rate when available. All timestamps include
a UTC offset. For a lane, `through` is the terminal slot reported by the worker and
`progress_last` is the admitted terminal slot. Use `work` values `Interval replay` and
`Full epoch replay` for those two replay scopes. Use `null` for a missing source value. The
renderer supplies labeled estimates for missing landing times and progress.
Keep tracked lanes in the projection when their first counter is missing. Supply the admitted
start and terminal when known so the renderer can estimate startup progress and landing time.
For a phase that has started, supply `phase_started_at` from the current invocation and
`phase_expected_seconds` from comparable runs or the current plan. Supply its admitted
scope using replay bounds, `total_slots`, or `overlap_positions` as applicable.
For a byte-based phase, supply `completed_bytes` and `total_bytes`. For archive overlap verification,
also supply the admitted `overlap_positions` so the renderer can estimate the phase's share of the
epoch from its byte cursor. Display the cursor in bytes. Disk values are bytes
from the same filesystem observation. Publish the document rendered from the server’s latest accepted sample.

- **Landings.** Plot cumulative completed epochs from 30 days before the sample through 30 days
  after it. Start the curve at the number already landed by the left edge, including earlier
  history. Step up once at each distinct epoch’s verified R2 ready-pair time. Carry the verified
  total through quiet periods and mark it at the observation. From that height, draw a distinct
  forecast step for each still-unlanded epoch with a future ETA through the right edge. The
  height at any timestamp gives the running total. Give actual and projected landings different
  colors and accessible labels. Show individual epochs as dots on the curve and use a horizontal
  rail of ETA ticks with hover or keyboard details for the epoch and time remaining at the sample.
  Use the shared, scriptless floating tooltip markup for both charts. The tooltip overlays the
  dashboard on hover and keyboard focus, fits within the chart width, and leaves the card height
  and surrounding content in place. Keep each marker's accessible description linked to its
  tooltip. For a cluster of more than three events, show three in the tooltip and offer an
  explicit disclosure for the full list. Keep chart and lane content free of nested scroll areas.
  Base chart dimensions and responsive layout on width so an embedded host can resize
  the viewport to the document height without changing the document layout.
  Keep pending epochs visible on the rail. Reestimate overdue, due-now or missing ETAs from
  the best available evidence, even between lane invocations. Use the revised arrival in the
  forecast curve. Multiple epochs at one timestamp each contribute one step.
- **Advancing epochs.** Count each epoch with measured replay or verification progress once.
  Show that count against the host’s operating target, alongside the replay and verification
  breakdown and the total number of tracked epochs. Keep the denominator visible during idle
  or capacity-constrained periods.
  If current target calculation fails, carry forward the last valid target from authenticated
  fleet history and label it **Last valid target**. Show its sample time and the current
  calculation blocker. This display value carries no admission authority. For Foundation
  (201–300), the operating target is at least three distinct epochs with measured replay or
  verification progress.
  Give every tracked epoch one state, using the shared badge markup and colors.
  - **Progressing** (green) means a generating or verifying worker is doing measured work.
    Use the positive `slot_delta` for replay or `verification_delta` in comparable work
    units for verification. Bind both observations to the same live invocation inside the
    accepted sampling interval, with the last within five minutes of the cutoff. Check
    that the measured slot delta equals the difference between the sampled slots. Use
    the slot counter to assess replay when transaction or account counters reset. Display
    the slot delta with the current slot. If playback emits decoded coverage only at
    completion, use two fresh readings from the exact live playback child to assess
    activity. Show the read-byte delta, or CPU time used while the reader processes buffered
    data, and separately estimate decoded coverage. Set `executing_replay` to true for
    productive generation or replay and false for verification. For an R2 upload,
    report a positive `delivery_delta` from newly acknowledged bytes on the same
    invocation before marking the card Progressing. Upload counts toward the tracked
    total. Authenticated SHA-256 readback with advancing verified-byte counters
    counts toward verification.
  - **Stalled** (red) means work is waiting on a prerequisite such as disk space, input,
    admission, or a handoff. Name the blocker in `attention`. When an executing worker
    lacks recent measured progress, identify missing evidence or zero advance and investigate
    at the same check-in. Set `executing_replay` to false.
  - **Repairing** (yellow) means development work is actively underway to let the epoch
    resume. Describe the repair in `attention` and set `executing_replay` to false.
  Use current worker evidence and the execution plan to assign states. Keep waiting and
  repairing epochs visible when they are part of the current plan. Count them in the tracked
  total. Treat a pending prerequisite as **Stalled** and name the
  prerequisite or measurement finding. This includes a queued launch, a snapshot restore before
  the first slot advances, and a completed replay awaiting verification. Re-evaluate the phase
  and the worker binding after a handoff so a previous run's advance cannot carry the new phase.
  For an interval handoff, show the specific step the automatic controller is waiting on,
  such as archive verification, snapshot restore, a fresh capacity receipt, or guard admission.
  Keep the card and its forecast visible after the preceding worker or verifier exits if the
  successor remains in the execution plan. Carry forward the last verified coverage and use the
  available wait estimate for the next admission.
  **Archive ETA** measures time to a verified landing. On every observation, give each
  tracked lane and forecast a labeled best estimate for progress and landing. Use the current
  phase, the latest evidence, and comparable timing or the planning baseline to fill gaps.
  Render these estimates even when a partial handoff or failure record omits the slot field.
  Give a forecast-only arrival a landing basis even when its accepted ETA is still current.
  When a phase starts before its first counter, estimate from that phase's start and scope.
  For sequential archive comparison, use the current archive's identity-bound cursor and its
  position in the ordered passes to estimate progress. Count comparable reads or measured
  worker activity when assigning the badge. The read position estimates decoded coverage.
  Between phases, carry forward verified coverage and estimate the wait and remaining work.
  A projected percentage or landing time supplies no evidence of current advance. For stalled or
  repairing work, include the estimated wait or repair time and the phases still to run. Supply
  `estimated_wait_seconds` if the lane has no accepted landing ETA and the plan supports an
  estimate of the delay before work resumes. With no such estimate, the renderer adds one
  30-minute check-in to its planning fallback and labels when it assumes work can resume.
  Replace that assumption when input, repair, or handoff timing becomes available.
  Prefer a current accepted landing ETA, then a measured rate with allowances for the
  remaining phases, then a planning estimate based on recorded progress or a comparable run.
  When the observed phase changes, replace the earlier phase's forecast with an estimate
  for the remaining work using the new phase's start and available counters. If the
  invocation reports time remaining for its current check, add an allowance for the
  downstream checks and date the estimate from that report. A cursor can stop at a
  phase transition while work continues on another file. When possible, bind the new
  cursor to the same invocation and use its pace for the estimate. For example,
  after authenticated readback, use the observed public playback start and the playback
  and publication allowance to estimate both progress and landing while playback counters
  are unavailable. Recompute at each check-in, keep estimated progress below completion,
  and reestimate any elapsed landing allowance. Use observed counters when they become available.
  Use the documented baseline when the lane has no usable rate or comparable run.
  Show the same estimated progress and landing time, with their bases, on the lane
  card and arrival rail. Every arrival forecast shows a progress estimate, including
  forecasts without calibrated coverage. Keep accepted whole-epoch coverage in the
  forecast when a successor starts without counters. Use that coverage to estimate
  the new lane's progress until current coverage is available. Fill missing phase coverage
  from retained evidence when the new sample has only partial coverage or calibration.
  The new lane's badge, slot advance and runtime still come from its own invocation. For a running singleton
  cohort with no marker yet, use its accepted command to identify the epoch bounds.
  Carry the last accepted replay slot position forward when it is the only retained progress
  evidence. Use it to estimate epoch coverage between invocations and while a successor
  replays overlapping slots. Use the successor's own slot and delta for its slot display
  and its admitted interval. Replace the retained position with newer coverage when the
  successor passes it. Drop invalidated coverage from the projection.
  When a tracked epoch's forecast is missing
  or its estimated landing time has elapsed, recalculate from the best available
  evidence. Between invocations, use retained coverage and time accounting from its
  forecast record. Use the later of the fleet sample and the lane's phase observation
  to decide whether the estimate has elapsed and to date a replacement estimate.
  Keep the estimate separate from the evidence for the badge. When the current slot is missing,
  estimate the position within the admitted replay bounds from the observed phase start and
  expected duration. With an observed producer start but no phase duration, use the comparable
  epoch duration or the 72-hour baseline to estimate replay pace. Cap that estimate below
  the admitted terminal. Use the bootstrap position when timing is unavailable. Omit the slot
  row when the admitted start is unknown. Label the source of any approximate slot.
  Include running verification and
  readback with comparable counters and their observation time when it differs from the fleet
  sample. Estimate the range finish from the latest sample and remaining verified inventory.
  When there is no measured range landing rate, use the 72-hour per-epoch baseline and the
  replay-lane target. Label the resulting planning rate.
  Show **Epoch progress** as a headline number. Under it, show two labeled progress bars,
  **Replay** and **Verification**. Each bar uses that phase’s own completed units and
  total when available. Always show a labeled best estimate when a measured percentage
  is unavailable. An evidenced unstarted phase reads 0%.
  When whole-epoch replay coverage is unavailable, show a measured bounded replay as
  **Replay interval**. Use its admitted slot bounds and sampled slot for the bar. Keep this
  interval fraction separate from the whole-epoch estimate. Display the measured bars even
  when the overall percentage is rough. Supply an optional `epoch_progress` object
  with `replay` and `verification` records. In each record, `completed` and `total` are
  comparable integer work units and `weight_seconds` is the positive measured phase
  duration from comparable historical work. Show the weighted mean of the two measured
  fractions as an estimate. For replay, measure accepted coverage across the full epoch
  without double-counting overlapping work. Use a zero fraction where evidence establishes
  that a phase has yet to start. With incomplete coverage or calibration, display a labeled
  approximation from the best phase counters, latest recorded slot or admitted replay start
  and a documented weighting assumption. A replay-start estimate uses the bootstrap position
  and does not establish that earlier slots have been replayed for the archive. With no usable
  phase evidence, show a labeled zero-credit estimate. For a live replay with a verified start
  time and missing slot bounds, use the epoch start or end for the missing bound and label the
  assumption. Show an estimated interval percentage from the admitted bounds while the worker's
  slot or terminal marker is missing. Prefer a reported slot when available and keep the estimate
  below 100%. For verification with an observed
  start, use the planned duration or estimate it from comparable runs or the 72-hour epoch
  baseline. The default allocates 10% of that duration to verification, apportioned by admitted
  slots for a bounded check or by the four ordinary delivery checks for a full archive.
  For a verification phase with an observed start and unknown scope, estimate from
  epoch-wide timing and label the assumption. For a checkpoint or overlap check with
  missing bounds, use the comparable or baseline epoch-wide verification rate. Apply
  the check's own planned duration once its scope is known.
  Use current verification substage counters
  and credit completed checks even during a handoff with no live counter. Limit time-based
  estimates to less than completion within the measured or admitted scope.
  Keep a verified live phase visible when its progress counter is temporarily unavailable.
  Use its invocation-bound start or sampled runtime and admitted scope to estimate progress.
  Use a worker's runtime only when it belongs to the phase being estimated. When a
  worker spans multiple delivery stages, use the current stage's own start or counters.
  A missing counter with no other evidence of recent advance gives the phase a Stalled badge.
  The shared renderer defaults to 90% replay and 10% verification. For ordinary archive
  delivery it gives equal provisional weight to the local archive byte check, local PoH
  and decode checks, authenticated R2 readback, and public playback. Use that fallback
  for a stage only when its prerequisites are evidenced in the delivery route.
  Keep measured counters visible in their actual units. Extrapolate from occupancy only
  when it covers the full lane history and epoch progress is calibrated. A recent interval's
  runtime can account for only a small part of the visible epoch progress. Use a comparable
  full-epoch duration or the 72-hour planning baseline when that history is incomplete.
  These defaults are estimates for the Gent display. Update them
  from comparable evidence when available and keep canonical landing and active replay counts
  based on verified records.
  Calibrate on comparable completed epochs. For each one, measure successful generation/replay
  and verification against the same archive. Take the union of concurrent verifier intervals.
  Compute the median replay share across epochs and give verification the remaining share.
  For pace comparisons, supply `typical_total_seconds` as the median combined active duration
  of those epochs. Record epochs, intervals, exclusions and receipt identities alongside the
  private calibration. Revisit it as comparable runs finish or the replay or verification
  method changes. Keep partial intervals, failed attempts and admission waits out of the
  active-time calibration. Include waits and retries in the age shown to the operator.
  Show the current checkpoint or byte counter in a secondary row when its scope differs
  from the whole-phase measurement. For replay, confirm the measured terminal equals the admitted last slot.
  With inclusive admitted bounds `[first, last]` and a measured slot `s` between `first - 1`
  and `last`, use `(s - first + 1) / (last - first + 1)`. Show the measured counts or bounds
  in the detail. Omit the secondary row when the phase has no separate measured counter.
  Show **Total lane time** as a primary per-epoch stat. Sum the union of the host’s occupied
  replay-lane intervals across checkpoint handoffs, retries and the current run, clipped at
  the observation. Include bootstrap/hold time while the producer owns a lane and exclude
  unoccupied gaps, build queues and separate verification. Supply `lane_occupied_seconds`
  and `lane_occupied_partial` (false only with complete history). Show a lower bound when only some intervals are evidenced,
  and omit the time when there is no measurement.
  Bind `started_at` to the producer invocation executing at `sampled_at`. The card displays
  its New York local start and calculates **This run** from those timestamps. A new checkpoint worker
  gets its own start. Clear the previous run’s runtime when it finishes and update the card
  from the current phase or blocker.
  Older collectors can supply `elapsed_seconds` measured at that same sample. Optionally supply
  `epoch_age_seconds` from the first evidenced work on the epoch and a short `attention`
  string describing an actionable status. **Archive ETA** still refers to a verified landing.
- **Review slow lanes at each update.** Compare whole-epoch progress and wall age across
  restarts. The renderer flags a week at 2% or less, and less than halfway after twice the
  typical combined active duration. A week without usable coverage gets a measurement
  warning. Include the warning in the publisher receipt or log. Check the last advancing
  slot or verifier counter, accepted checkpoint coverage, retries and time spent waiting.
  Record the specific finding and next action. Keep an advancing worker's state accurate
  while investigating the delay. Check the corresponding ETA against the findings.
  Between replay invocations, carry forward the latest evidenced coverage and epoch age
  on the corresponding `forecast_epochs` record using the same fields. The arrival tick
  then shows overall progress on hover or focus, and a pace warning stays visible beside
  the rail. Count the epoch toward Advancing epochs only with recent measured replay or verification advance.
  Mark estimates that include private checkpoint coverage with `epoch_progress.checkpoint_based`.
  Full archive replay may repeat those slots. Archive completion requires its verified landing.
- **Disk space.** Render a pie with labeled used, available and filesystem-reserved bytes. Use
  one measurement of the actual working filesystem. With `statvfs`, multiply block counts by
  `f_frsize`. Used is `f_blocks - f_bfree`, available is `f_bavail`, and the reserve is
  `f_bfree - f_bavail`. These three slices add up to the filesystem total. Count a bind mount
  and its backing filesystem once.
- **Layout review.** Check the operator’s small desktop pane and a narrow layout, in light and
  dark modes. Exercise empty and full lane capacity, clustered forecasts and overdue estimates.
  Check that the curve meets the authenticated ready count at the observation. Hover and focus
  markers at both edges of each chart in the narrow pane at 150% text size. Check that tooltips
  identify the epochs, fit horizontally and leave the card height, scroll range and lane positions
  unchanged. Check that lane labels and disk values remain readable.

At every new observation, rebuild all fields from its inputs, including lane membership, phase,
slot, both progress bars, runtime, epoch age, ETA, arrivals and disk space. Recalculate relative
times against that observation. Use field-specific labels for unavailable measurements. A presentation
edit of the same observation keeps its original clock. Check two successive samples of one
invocation and a checkpoint handoff: the start stays fixed as its runtime advances, then changes
when the successor takes over. Check that the published sample time and bytes match the render.

On startup or resume, locate the board owned by the range’s publishing chat. Give it a title
that identifies the host and its assigned bounds. If this is its first HTML publication,
import the rendered UTF-8 document as `text/html` and call
`gent_dashboard_publish({expected_revision, title, file_id})` using the revision of the
existing board, or the initial revision for a new board. Retain the returned publisher
identity, revision and SHA-256. The configuration owner can issue the unattended collector
a grant scoped to this board. Issuing the grant advances its revision.

```sh
gent --json dashboard grant "$BOARD" --expected-revision "$REVISION" --out "$GRANT_FILE"
```

If an existing board still uses the native layout and its publisher cannot yet call the HTML
tool, the owner can seed it with the same accepted document using `--initial-html "$ACCEPTED_HTML"`
on the grant command. Keep the grant local with owner-only permissions. Use the existing
30-minute fleet collector to publish every accepted sample, including an idle sample.
On a scoped read, compare the current HTML to the new render. If the bytes differ, update
using that read’s revision and read back the result.

```sh
gent --json dashboard get "$BOARD" --grant "$GRANT_FILE"
gent --json dashboard update "$BOARD" --grant "$GRANT_FILE" --expected-revision "$REVISION" --html-file "$ACCEPTED_HTML"
gent --json dashboard get "$BOARD" --grant "$GRANT_FILE"
```

Compare the readback’s board identity, revision, SHA-256 and exact HTML bytes with the intended
publication. Save these identifiers and the sample time in the private receipt. A lost response
or revision conflict calls for a fresh scoped read and reconciliation with the latest accepted
document. On a Gent Refresh, publish any newer accepted sample or reply with the current sample
time. Keep the scheduled observer and production workers running throughout.

## Correct known stale estimates immediately

As soon as existing evidence shows an active epoch's ETA is wrong, overdue or tied to an old
owner/phase, correct the R2 JSON in the same work cycle, before continuing lengthy build, repair
or admission work. Recording an incident or telling the user that the ETA is stale is not the
correction. Do not wait for the next scheduled poll, a producer restart, a production build or
archive qualification. Status metadata must remain maintainable independently of those gates.

An observed missed arrival, failed attempt, newly discovered blocker or changed delivery plan
requires immediate reassessment of the published ETA. Before replying that the estimate is stale
or resuming the blocked epoch's work, publish the corrected estimate and authenticate its readback.
If publication fails, record and report the exact failure and make correction the next action.
Do not claim success from a local payload or leave the old countdown described as current.

Publish a fresh `sampled_at_utc` and a definite integer `estimated_remaining_millis` representing
the current reasonable best guess until the verified `.sha256` sidecar appears. Include remaining
repair, build, qualification, queueing, replay, import, verification, upload and readback time as
applicable. If measured rates are missing or a previous model fails, use a reviewed planning
estimate and record its assumptions and uncertainty privately. Never reset the old countdown,
clamp an unfinished epoch to zero or leave an elapsed estimate unchanged.

Bind the real active repair/task owner and honest phase (`verification` for preparation/repair),
including operator or sub-agent work while zero replay lanes run. Never impersonate the terminated
producer or delete active work's report to hide a bad estimate. If the publisher cannot represent
that owner, fixing the narrow metadata path takes priority over the production build; it must not
remain dependent on the archive tool's next release. Preserve conditional ownership checks and
verify the corrected bytes through authenticated R2 readback before reporting success.

This immediate correction is mandatory even inside the 30-minute interval. Use available evidence
and the targeted authenticated status read/write/readback; do not wait for or trigger another routine
replay/resource poll. It does not reset or replace the next scheduled full-range audit. For example,
if an epoch's advertised arrival has passed and a known import repair still blocks delivery, publish
a new best guess including that repair and all remaining delivery stages before resuming the repair.

Routine full-range audits and refreshes remain every 30 minutes; user-requested status polls remain
allowed out of band. Genuinely inactive work still follows the separate cleanup lifecycle below.

### Status-only fallback

When the qualified Rust publisher cannot represent the actual active repair owner or is waiting
on a production build, use an existing authenticated S3 client for this metadata-only correction.
Do not make status accuracy depend on that build. This fallback may replace only the exact
assigned `epoch-N.epoch-status.json` keys; it cannot create, modify or remove archives, sidecars,
verification evidence or replay claims.

Read the current object and ETag, confirm the known stale publication and exclusive current repair
ownership, and validate all six wire fields. Record the actual operator/task owner, original start
evidence, current repair activity and estimate assumptions privately; never invent a live producer
IID. Issue one conditional PUT with that exact ETag, then GET and compare the complete corrected
bytes. Save durable private before/after hashes, ETags, timestamps and the authenticated readback
result. Stop and reconcile an ownership change, HTTP precondition failure or readback mismatch;
never retry unconditionally. These receipts document a status correction and confer no archive
publication authority. Normal qualified publishing can take over after the actual phase handoff.

## Range-wide audit every 30 minutes

The operator is responsible for every `epoch-N.epoch-status.json` in the assigned range, not only
reports belonging to currently running lanes. At each coordinated 30-minute observation:

1. Use authenticated R2 inventory to discover every canonical status key in the full range and
   read its current payload and ETag. Compare remote bytes with the exact publication receipt;
   do not substitute local receipts, the dashboard cache or an active-only list for this audit.
2. Reconcile every discovered report against the complete fleet and ready-pair inventory. Check
   its actual owner, phase, sample time, definite integer fields and estimate through verified
   sidecar commit. Also identify active epochs missing a report. An overdue ETA must be diagnosed
   against actual progress or terminal evidence, rather than left counting down or set to zero.
3. Refresh all active reports from the same accepted observation and current estimate model,
   including repair, qualification and delivery phases. Verify the published bytes through
   authenticated readback. Retire obsolete reports only through the qualified completion or
   confirmed-inactive lifecycle; protect newer owners and other-host handoffs.
4. Record the per-epoch outcome in the cycle evidence: refreshed, already complete and cleaned,
   inactive and cleaned, or a specific unresolved publication/cleanup incident. Keep unresolved
   incidents in the authoritative backlog and prioritize their repair before lengthy unrelated
   work. Audit them again next cycle; acknowledging a stale report does not make it current.

Run this audit and status maintenance before lengthy repair, build or admission work, even when
zero replay lanes are running. Handle known failure and handoff events promptly between cycles.
User-requested status updates authorize the same audit out of band. Keep one observation cadence;
this requirement does not authorize additional autonomous polling inside the 30-minute minimum.

## Maintain useful estimates

For deployed guard-history readers that query `journalctl --until @NOW` with whole-second
`NOW`, a guard completed during that same second is absent from the query even though its
receipt already exists. After a genuine normal guard completion, let that second pass before
using its authenticated history; preserve the active timer and every ownership check. Diagnose
the exact cutoff before retrying a latest-completion mismatch. A status-only retry must use the
same sealed request and unchanged frozen estimate, remain within the original freshness window,
and authenticate readback. Changed ownership, candidate size, policy or request requires a fresh
qualified request rather than rewriting the old estimate. For admission, prepare static inputs
first and require enough actual monotonic timer budget for sealing and the native command;
selecting a receipt near the next guard fire is not a usable admission window.

- Always show an ETA for active work, including active recovery after a failed producer. When
  measured progress is insufficient, use a reviewed planning estimate with explicit repair,
  restart/qualification, replay and delivery allowances, bound to the current active repair owner.
  Explain the assumptions and uncertainty in private receipts and human updates. Repair missing
  model/tool support promptly; do not substitute "ETA unavailable", hide the countdown, reuse a
  terminal replay identity, or claim an unmeasured allowance is a guaranteed upper bound. This
  requirement does not turn an unowned backlog entry into active work or bypass publication gates.
- The current consumer (`apps/web/src/horizon.rs` in the Vaultic dashboard repository) requires
  all six wire fields and accepts only the phases `replay`, `verification`, `upload`, `readback`.
  An unknown phase rejects the entire report. Native-input/qualification checks and assembly are
  coarse `verification`; actual transaction execution is `replay` even when its internal route is
  still unqualified. Keep detailed stage names and qualification authority separate in private
  receipts. A new wire phase requires reader support and parser coverage before publication.
  ETA is `sampled_at_utc + estimated_remaining_millis`, so republishing a newer sample must use
  a newly calculated estimate, not restart an old countdown.
- Publish `sampled_at_utc` as whole-second UTC: `YYYY-MM-DDTHH:MM:SSZ`. The deployed Rust
  publisher rejects fractional seconds and UTC offset spellings even though the dashboard accepts
  them. Use this canonical form in operator fallback publications too, so a later native publisher
  can accept the existing report. Preserve higher-resolution timing in private evidence; keep
  elapsed time and ETA in integer milliseconds.
- Refresh at the existing coordinated 30-minute cadence and handle authenticated failure,
  completion and phase-handoff events promptly. Do not create another routine polling loop or
  restart healthy producers to improve the display.
  After accepting the coordinated fleet, refresh its existing live reports before lengthy
  admission or repair work; publish newly admitted owners through their separate initial event.
- Bind every estimate to the actual invocation, sample time, current progress and phase. Recompute
  remaining replay from measured rates and the real publication gate, including queued members of
  a legacy cohort. Include archive close/import, independent full/current-plugin checks, upload,
  whole-object readback and sidecar commit. A replay terminal is not a landing time.
- Revise rate assumptions and downstream allowances from observed phase durations and queue
  contention. Do not mechanically count down an old estimate, clamp an overdue job to zero, insist
  that ETAs decrease monotonically, or conceal a slowdown to keep the dashboard looking stable.
  Keep the required JSON integers and use `sampled_at_utc` and `phase` honestly.
- A running producer with temporarily missing rates is not inactive. A failed rate model requires
  a reviewed planning estimate; a failed identity check requires binding the actual current owner.
  Treat a stale or invalid projection, failed status
  publication, unsupported downstream phase or missing authenticated readback as an operational
  incident: record it, repair the model/tooling promptly, and do not present the last known ETA as
  current. Leaving misleading metadata indefinitely is not a completed repair.
- Carry genuinely active verification/upload/readback forward with an evidence-bound phase and
  remaining-time estimate. If the deployed publisher only supports replay identities, qualify the
  required pipeline binding rather than pretending a terminated producer is still replaying.
  Queued epochs within a live legacy cohort remain claimed even before their own replay begins.
- Preserve the producer's real manager start and authenticated launch receipt across delivery
  phases. A private continuation's launch schema may differ from a legacy controller's; qualify
  its exact native receipt binding instead of rewriting it into a legacy shape. Never backdate a
  new phase to an observation taken before it started. Use a supported authenticated handoff-event
  publisher, or the next scheduled observation, while delivery continues independently.
- Estimate readback from its own measured progress, separately from upload throughput. Bind the
  progress journal to the exact delivery invocation and the coordinated sample cutoff; include
  time since the last marker so a stall can increase the estimate. Retain a measured allowance
  for final source revalidation and sidecar commit. Check whether reads already run concurrently
  before proposing more connections, and keep bounded transport probes distinct from full-object
  verification evidence.

## Remove confirmed inactive status objects

A failed, stopped, abandoned or qualification/admission-blocked epoch with no live replacement,
downstream work or active operator/sub-agent repair must not keep a live countdown. A stopped
producer with an active repair owner needs an updated repair estimate, not inactive cleanup.
This status-only cleanup does **not** require a
ready archive or sidecar and does not authorize removing any archive, sidecar or retained work.

Use a reviewed, sealed Rust cleanup path with the following gates:

1. Bind the exact epoch/key, previous owner's controller/producer invocation IDs and latest durable
   status-publication receipt. Preserve authenticated current status bytes and ETag, terminal
   service/journal evidence and the fleet transition. Verify that the current object is precisely
   the owned publication being retired, not a newer sample or another server's object.
2. Positively prove that the owner is terminal or its disappearance is established by durable
   terminal evidence. Check the full claim census for a replacement replay, queued/activating
   replacement, active operator/sub-agent repair, active verifier/uploader/readback and authenticated
   other-host handoff. A timeout,
   stale sample, expired ETA, missing rate or one failed `systemctl` request is not proof of
   inactivity. Protect any newer active owner and repair that owner's status instead.
3. Recheck ownership and absence of replacement/downstream claims immediately before mutation.
   Fsync a private no-clobber intent binding the evidence and exact object. Issue only a conditional
   delete for `epoch-N.epoch-status.json` using the observed ETag/version. A precondition failure
   means stop and reconcile; never retry with an unconditional delete.
4. Verify authenticated absence and recheck the claim census, then fsync a private completion
   receipt. If a new live claim appeared, publish its valid fresh status through the normal gated
   path and report the race. An interrupted cleanup may resume only from its exact intent and
   matching evidence; unexplained absence is not a successful cleanup receipt.

Keep all publication and deletion receipts as history. Classify the epoch honestly in the fleet
ledger after cleanup (`failed-needs-repair`, `blocked-qualification`, etc.), not `remote-ready`.
Diagnosis, preservation, backfill and eventual replay remain separate obligations.
Retain an open repair entry with its failure evidence and next action even after authenticated
status deletion succeeds. Prioritize safe diagnosis/qualified recovery, carry that entry across
controller or chat restarts, and close it only when the recovered epoch reaches a verified ready
pair. Status cleanup fixes the dashboard; it does not fix or erase the failed epoch.

The documented `jetstreamer-r2 status-delete` completion path requires a verified ready pair; it
does not automatically implement inactive cleanup. Never fake its archive evidence or use a raw
S3/CLI delete as a shortcut. If an inactive-cleanup implementation is missing, implement, test and
seal that narrow Rust path promptly; explicitly report the still-visible stale objects until
cleanup has actually passed authenticated readback. Tests must cover live replacements, active
downstream work, changed payload/ETag, ambiguous ownership, conditional-delete races and durable
intent/completion recovery. Skill text alone is not proof that remote metadata was removed.
