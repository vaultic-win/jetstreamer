# Publishing epochs to R2

The foreground controller inventories the entire campaign. It can publish
distinct assigned epochs in parallel with one qualified `jetstreamer-r2`
process per epoch. Each delivery needs a free lane, dedicated CPU placement,
RAM and its own staging space. The controller writes progress separately.
**A remote pair alone never earns landing credit.** Keep local bytes and
evidence until the original operation has passed acceptance.

## Install and enroll

Build both binaries from the same reviewed checkout. From the repository root,
run these commands with the locked dependencies available.

```text
cargo build --locked --release -p jetstreamer-r2 --bin jetstreamer-r2
cargo build --locked --release --manifest-path generation-supervisor/Cargo.toml --bin generation-supervisor
```

Install the resulting binaries in a trusted directory on the operator's PATH.
Use a nonwritable executable such as mode `0555` for the uploader. Record its
absolute path and SHA-256 in the config and release. Execution requires Linux,
a systemd user manager with delegated cgroup v2 resources, and private state,
artifact and reader scratch directories owned by the service user (`0700`).
Give that user read access to the root-owned immutable current-reader plan,
qualification, boundary evidence and verifier binaries (for example `0440`
for data and `0550` for executables). Use canonical paths and regular,
single-link files. The user must own the reader repository and be able to
fetch `origin/account-updates`. Use native SSH or the opt-in
[Git proxy through a connected coordinator](../tools/horizon-git-proxy/README.md).
The proxy requires a fresh signed exchange for each fetch and remote ref check
at both publication checkpoints. On clients without GitHub access, send staged
diffs through Gent for coordinator review and keep direct repair pushes disabled.
A supervised reader requires its qualified source paths to remain byte-identical.
Requalify changed inputs.

```text
generation-supervisor template
generation-supervisor --state /srv/campaign/state init --range 201-300
generation-supervisor --state /srv/campaign/state run --once
generation-supervisor --state /srv/campaign/state check --config /srv/campaign/config.json --sha256 <config-sha256>
```

`init` starts paused. A shadow run performs no R2 publishing. Fill the template
with approved pins before `check`. Use `setup --template <config> --epoch <N>` with the same state for personal GCS access when
acquiring new snapshots. Add `--billing-project <project>` only for Requester Pays. Planning accepts inclusive ranges of up to 1,000 epochs
within 1–1,000,000. Replay requires a supported Foundation runtime and singleton plan. The Foundation import uses 201–300. The
nonempty `assigned` subset must match the `exclusive` set in the
`generation-supervisor-owner-v1` release. It binds the campaign, node, boot,
expiry, destination, revision, rules and uploader. Prior-writer drain and
conditional-write qualification are independent operator attestations.
The host locks and journal alone cannot fence a writer on another host.
Arrange exclusive authorization and credential revocation externally.

Pin the 32-character lowercase hexadecimal account ID, bucket
`solana-archive-with-accounts-data` and public origin
`https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/`. Supply the controller
with `HORIZON_S3_ENDPOINT` matching
`https://<account>.r2.cloudflarestorage.com/solana-archive-with-accounts-data`,
`HORIZON_ACCESS_KEY_ID` and `HORIZON_SECRET_ACCESS_KEY` through a protected
environment. Optional `HORIZON_PUBLIC_BASE_URL` must match the origin. Keep
secrets out of arguments, config files, logs and evidence. The production scratch directory uses this same login. See [storage](README-storage.md) for the exact prefix, encryption key and conditional cleanup procedure.

**Execute mode can change production objects**, including during reconciliation
while admissions are paused. Only after the external gates and replay setup
pass, an authorized operator can start or reattach with the reviewed config.
Include `--resume` to enable new admissions.

```text
generation-supervisor --state /srv/campaign/state run --execute /srv/campaign/config.json --sha256 <config-sha256> --resume
generation-supervisor --state /srv/campaign/state doctor
generation-supervisor --state /srv/campaign/state explain --epoch 227 --evidence
```

## What the controller writes

| Key | Rule |
| --- | --- |
| `epoch-N.jet` | Immutable multipart archive. The controller chooses part boundaries from the sealed length. |
| `epoch-N.jet.sha256` | Immutable readiness marker. The exact body is the lowercase archive SHA-256, two spaces, the archive filename and one LF. |
| `epoch-N.epoch-status.json` | Mutable progress. Create only if absent. Replacements require a matching publication receipt. Every replacement and deletion requires exact prior bytes and a strong ETag. |

`r2::LiveR2::from_env` supplies signed `inspect` and `inventory` calls.
`r2::report` consumes the controller's coordinated 1,800-second inventory,
including idle epochs, and reconciles individual owner and phase changes
between cycles. Progress uses the measured archive size, elapsed execution,
forecast remaining milliseconds, sample time in UTC and phase
(`verification`, `replay`, `upload` or `readback`). Imported, held and
unowned jobs cannot publish. A live executor or an eligible open repair
ticket must have a fresh forecast.

Between inventories, the controller checks for changes in phase, owner
and predicted landing time. Each change in the accepted landing estimate
triggers a refresh at the next eligible status check. The public sample
time anchors the countdown, so elapsed time alone needs no extra write.
The countdown ends at the expected readiness commit. Finishing replay
still leaves local checks, upload, readback and public playback.

An executing controller automatically checks for **orphaned status files**
on each accepted inventory. It can also use the last audited inventory while
it is fresh after a restart or a change of assignment. Only epochs in both
the active intake range and the exclusive writer release qualify. An epoch
carried from a previous range, an active owner, a repair, a pending write
or an incoming transfer protects its status. Pausing or draining the
controller suspends this cleanup.

For an idle epoch with no claim or matching local publication, the controller
accepts older JSON formats with the correct numeric `epoch`. It rereads the
exact status and archive pair, journals the expected version in SQLite and
issues an `If-Match` DELETE for `epoch-N.epoch-status.json`. It confirms
absence and checks the pair again. The original inventory remains in evidence.
A lost reply can be reconciled from absence. A retry requires a later inventory
with the identical prior object and pair. A different version blocks the
request. No archive or checksum is modified, and status removal grants no
delivery credit or replay authority.

An imported status with a prior receipt stays protected until the appropriate
legacy handoff or drain is verified. Its bytes and ETag must still match.
A conflicting owned status or an invalid epoch stays unresolved.

`r2::StatusOperation` journals intent, conditional request and authenticated
readback in `STATE/status/<uuid>/`. An unresolved request blocks the next
owner. The uploader and reporter share a lock and a durable pending marker
around readiness commit. Normal retirement of an owned status requires a verified landing
and a fresh matching pair. The separate `retire_inactive` API requires
terminal and drain evidence plus a caller-supplied all-host inactivity check,
including on recovery. A missing local PID never authorizes removal.

### Repair and diagnostic status

After a failure, the exclusive controller can replace its own previous
countdown with `verification` while the ticket remains open. It checks the
original order, failed result, physical drain, any diagnostic drain and
the current production file. The repair clock starts when the ticket
opens. The size is the measured production JET length, including zero
before output exists. The controller defers the update if it cannot
establish custody, if a transfer or retry is pending, or while paused
or draining. A plan alone cannot create a status.

The planner books running jobs first, including workers outside the
current assignment. It schedules the executor's assigned work before
assuming any further handoffs. Idle epochs outside the assignment stay
in the campaign forecast and can fill gaps after the assumed handoff
time. They cannot reserve a starting slot or delay a repair in the
current assignment. A shadow plan without a valid executor still
simulates the full intake.

The forecast includes the wait for a fix, another run and delivery.
A sealed delivery retry skips production. The repair agent can estimate
the remaining investigation, testing and release work. Its estimate
expires after six hours or at the predicted retry time, whichever comes
first. With no current estimate the planner uses the remaining duration
of comparable repairs that lasted at least this long. If fewer than
three qualify, it uses ticket age and the configured unblock allowance.
An unresolved dependency can push the date out again. Estimates grant
no retry or publication authority.

Comparable repairs measure elapsed time through the retry decision,
including any diagnostic. The forecast uses the longer of that remaining
time and the current diagnostic. An agent estimates repair work separately,
so the forecast adds that work to the remaining diagnostic time.

When the active delivery order pins an existing archive for reuse, the
forecast skips upload and keeps local checks, readback, playback and commit.
An ETag recheck supplies no transfer rate. Replacing an archive still
requires a full upload estimate.

While a repair runs a private diagnostic, the controller reports `replay`
only after fresh slot progress from the live child. It checks the active
ticket, worker identity and private workspace and measures the epoch’s
actual JET bytes. The clock starts with that diagnostic invocation.
The estimate includes the rest of the diagnostic, repair, scheduling,
a fresh production run and delivery through checksum publication. A
diagnostic still copying its inputs or reporting stale progress cannot
take over the countdown. The controller retries a missed sample on the
next fresh tick.

Only progress metadata leaves the host. Diagnostic files remain in the
private workspace and never satisfy production or delivery gates. The
controller preserves the original production file identity separately.
When status ownership changes again, it verifies the diagnostic result
and physical drain, even if the scratch directory has already been retired.

## Delivery and recovery

Each guardian holds an exclusive epoch lock through verification, upload,
readback and commit. It also holds a shared lock on the destination account.
An older guardian holding that lock exclusively can finish before new
deliveries start. Restarting the controller preserves the running guardians,
their resource reservations and their separate operation journals.

Archives up to and including 625 GiB use 64 MiB parts and eight concurrent
requests. For larger archives, the controller chooses the smallest whole
MiB part size that fits within 10,000 parts. It reduces concurrency to keep
the combined payload within 512 MiB, allowing one larger part when needed.
The maximum archive size is 5 TiB minus 5 GiB. A reader plan can set a lower
ceiling. Staged retries must retain the original multipart boundaries.

Supervised readback requests 4 MiB ranges pinned to the staged ETag. With
eight concurrent GETs, up to 30 ranges can be in flight or waiting for an
earlier range. That leaves 8 MiB of the 128 MiB payload budget for timeout
recovery in 1 MiB pieces. A completed GET frees a connection immediately,
even when its bytes must wait. Only the ordered stream advances the SHA-256
and progress counter. Smaller ranges increase GET counts and reduce the
time other connections sit idle behind a slow request.

The release pins the uploader executable. Existing deliveries finish on
their original version. Enroll the new digest for future deliveries.

The executor binds a `r2::SupervisorPlan` to the UUID, attempt, generation,
destination, uploader hash, archive size and digest, reader plan and any owned
staging ETag. Its `prepare` or `prepare_verify` builds the exact single-epoch
`sync` or `verify` argv including `--supervisor-plan` and
`--supervisor-plan-sha256`. The uploader validates the recipe and records
multipart intent, its upload ID, part acknowledgements, readback, playback
and marker observations. It checks local full verification and plugin
playback, remote bytes and anonymous public plugin playback before creating
the checksum. Creating `epoch-N.jet.sha256` is the final publication write. The controller confirms that marker and records the result afterward.

When importing an existing range, an authenticated archive and valid canonical checksum count as verified. The planner removes the pair from the remaining workload without booking another playback. Missing or conflicting checksums, active operations and disputed identities still require reconciliation. Only the original operation and its receipts can establish a new local landing or authorize retirement of local files.

Keep these records together until cleanup finishes.

* `STATE/ops/<uuid>/delivery/` holds `plan.json`, the private event journal
  and `landing.json`.
* `STATE/ops/<uuid>/receipts/epoch-N.r2.json` binds the native receipt to
  the retained local and remote reports in the reader's scratch directory.
* The operation's `result.json` and `drain.json` establish the executor
  outcome and physical drain. SQLite holds the proofs through physical cleanup.

After interruption, preserve the original state directory, output and reader
scratch. Reconcile that UUID first. Never clear pending files, launch a
competing uploader or infer success from a public URL. With intact evidence
`SupervisorPlan::accept` can repeat verification without sending another
mutation. It rehashes the original archive and checksum, recomputes multipart
identity, checks both playback reports and the journal, and requires the
same authenticated pair before and after. A missing final journal
acknowledgement can be tolerated when the native receipt and earlier required
events exist. The parent separately requires a trusted result and drain.
After cleanup the controller discards the local proofs. A completed neighbor
can still veto a mismatched boundary through its saved fingerprint and fresh
pair identity. The completion entry cannot establish a new landing.

Lost status replies reconcile against the exact intended outcome first.
For a transport failure recorded during a status replacement, the same
controller can retry the original bytes once with the original If-Match
condition. Both authenticated observations must still show the owned object
and no marker. The worker, attempt, origin, output identity, phase and
forecast must still be valid. The next pass measures fresh progress.
Only a confirmed HTTP 429 on an owned conditional status replacement permits repeated attempts. The supervisor saves each refusal and backs off per request for 30, 60, 120, 240, 480 and then 900 seconds. Each retry consumes its authorization before sending and rechecks the same owner and remote version. Other lanes keep running during the wait. A throttled read, create, retirement or version conflict cannot authorize another status write. A running worker with fresh samples shows an amber `R2!` when status reporting fails.

When upgrading a controller with an unresolved replay status replacement,
review the original request, intent, prior receipt and send-time failure.
Only the immediate successor running with the same approved binding can use
`run --follow --review-status-request SHA256` with the digest of that exact
`STATE/status/<uuid>/request.json`. For older journals the supervisor also
requires a transport error or explicit HTTP 429 at send time followed by the unchanged-object
observation. A durable `retry.json` consumes the first retry before the
network call. Preserve all retry records even if the process exits. Never replace missing
evidence or clear the pending operation by hand.

Other unresolved sends, ambiguous multipart operations and unknown staged
objects require review. There is no automatic resume or abort of unknown uploads.
`disarm` blocks future mutation checks and cannot recall an in-flight request.
Preserve the writer fence until the executor has drained.

## Offline checks

```text
cargo test --locked --offline --manifest-path generation-supervisor/Cargo.toml --lib r2
cargo check --locked --offline -p jetstreamer-r2 --bin jetstreamer-r2
```

Tests exercise local evidence and a disposable conditional store. They do
not establish provider behavior, credential isolation, live throughput or
safe cross-host handoff. The [design and acceptance matrix](../docs/generation-supervisor-r2.md)
describe the additional deployment qualification.

### Retry a failed reader checkout on the original archive

A coordinator with automated repairs disabled can recover once from lost
reader access before upload. Keep the same campaign, boot, release, reader,
uploader, replay attempt, three storage assignments and original archive.
The failed sync must have a verified physical drain, a local-check exit of 1,
only its original start records, no upload intent and its own retained STATUS.
A fresh authenticated check must find both destination objects absent and
that exact STATUS version. Investigate the failure and prove the original
reader can reach and verify the intended source before approving anything.
A diagnosis alone cannot authorize publication.

Pause through the existing controller and wait for all owners to drain and
the inventory and status observations to agree. Stop the writer cleanly.
Use the original operator, private evidence paths and the same campaign
environment. Keep secrets out of the review and the terminal.

```sh
generation-supervisor --state "$STATE" inspect-delivery-retry \
  --epoch "$EPOCH" --ticket "$TICKET" --config "$CONFIG" --sha256 "$CONFIG_SHA"
generation-supervisor --state "$STATE" approve-delivery-retry \
  --review "$REVIEW" --sha256 "$REVIEW_SHA"
```

Retain the inspection's schema, ticket and entire subject in the review.
Set `reader_access_restored` to true only after checking the evidence. Include
`remedy` with its absolute `path` and `sha256`, plus integer Unix seconds
`issued` and `valid_until` spanning at most 1,800 seconds. Hash the final file
independently. Keep the remedy available through dispatch. A writer open
can advance generation even on refusal. Reconcile the ticket, journal,
controller and inventory before deciding whether another inspection applies.

After approval, restart the same service paused. Check its generation,
ownership, binding and pending grant before resuming. The next sync gets a
new operation and reruns local checks, conditional upload, authenticated
readback and plugin playback. Only the ordinary canonical marker and landing
count as delivery. Preserve both operations for cleanup after landing.

For a single assigned Agave epoch with room for delivery, defer closing the
writing replay cache while delivery or its repair is pending. If a previous turn already
released the snapshot and cache, delay starting their removal scan too.
The replay receipt must match both the attempt and the obsolete proof
for each deferred input.
Disk pressure, removal recovery and landed cleanup keep their existing checks.
