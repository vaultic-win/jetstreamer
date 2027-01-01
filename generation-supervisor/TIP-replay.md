# Replay and verify epochs from 1000 to tip

**A closed rooted epoch can land before Old Faithful publishes its CAR.**
Capture reads a local validator. The supervisor can deliver the closed pair
after independent verification, then replay the CAR separately when available.
The current delivery configuration still needs a reviewed **local** snapshot
manifest for each assignment. Missing snapshot metadata can delay enrollment
even though live delivery never downloads that snapshot.

## 1. Start capture or select a backfill

**Check transaction support before assigning work.** Mainnet activated
[SIMD-0385](https://github.com/anza-xyz/agave/blob/889c59a6add6f8f9ee10aa604d8efd93cd788353/feature-set/src/lib.rs#L1493-L1495)
at slot 447120000 (E1035). The opening block of E1035 contained only
legacy and v0 messages, but its closing block at 447551999 contained 97
v1 messages. The current Agave 3.1.12 replay and Horizon codec cannot
process that epoch losslessly. `tip` and `check-inputs` report
`transaction_warning` for ranges reaching the activation. A CAR marked
ready means the archive and slot index were observed. It does not establish
runtime compatibility. Use the [wire diagnostic](../tools/live-wire-check/README.md)
to check individual blocks. A sample without v1 cannot clear an epoch.

Initialize a paused campaign with `init --range 1000-tip` and a private
artifact volume as in the [replay guide](README-replay.md). Choose a first
epoch from 1000 through 1000000. For backfill alone, omit the live flags.

For live input, follow the [validator and node guide](../jetstreamer-node/LIVE_ROOTED.md).
Attach capture before any worker claims a covered epoch. In the commands
below, `CAPTURE` is a supervisor JSON file with schema
`generation-supervisor-capture-v1`. Set `campaign` and `host` from `doctor`,
`node` to the qualified executable binding and `plan` to the binding of the
node's `jetstreamer-live-rooted-v1` JSON. A binding is
`{"path":"/absolute/file","sha256":"<64 lowercase hex digits>"}` over exact
file bytes. Give `reserve` a sorted unique `cpus` array and `memory` and
`disk` budgets in bytes (at least 1 GiB each). Set positive `ram_floor` and
`disk_floor` alongside `reserve`. For early access set
`spool` to a dedicated empty private directory on the artifact volume.
For corroboration bind the qualified `compare_tip` executable as `comparator`.

```sh
generation-supervisor --state "$STATE" run --follow --live-plan "$CAPTURE" --live-sha256 "$CAPTURE_SHA"
```

Use one persistent controller. Keep its capture binding across restarts.
Assign only epochs within the observed campaign range.

## 2. Prepare the replay inputs

Use the [template](README-replay.md#bind-the-inputs) with a private `root`,
the same `node` as capture, canonical mainnet `genesis`, and `threads` from 1
through the smaller of 256 and `limits.cpu_per_lane`. Agave runs in process.
Omit `workers` and the release's `trace_sender`. An `agave-v3` worker entry is
rejected. Omit `car_bytes` when unknown.

For each epoch N, use the [Agave preflight](../scripts/preflight_agave_snapshots.py)
to prepare a reviewed report from generation-specific GCS metadata. The
following example reads only inventory metadata using the operator's own
GCS login. Use a fresh private directory. Add the relevant billing project
if the bucket requires it.

```sh
umask 077
D=$(mktemp -d)
B=gs://mainnet-beta-ledger-us-ny5
gcloud storage ls --json "$B/431*/snapshot-*" > "$D/roots-431.json"
gcloud storage ls --json "$B/432*/snapshot-*" > "$D/roots-432.json"
gcloud storage ls --json "$B/431*/hourly/snapshot-*" > "$D/hourly.json"
python3 -IB scripts/preflight_agave_snapshots.py --epoch 1000 \
  --inventory-root-json "$D/roots-431.json" --inventory-root-json "$D/roots-432.json" \
  --inventory-hourly-json "$D/hourly.json" --output "$D/epoch-1000.json"
```

Check that the listings succeeded. If hourly snapshots are unavailable,
omit the hourly listing and its argument. For other epochs change the
prefixes to cover the previous and requested epoch. Review the selected
bootstrap generation and root checkpoints against the [supervisor
parser](src/replay/source.rs) before pinning the report.

* Set `manifest.schema` to `jetstreamer-gcs-snapshot-preflight-v4`,
  `epoch_slots` to 432000, `first_epoch` and `last_epoch` to N and `bucket`
  to `gs://mainnet-beta-ledger-us-ny5`, `gs://mainnet-beta-ledger-europe-fr2`
  or `gs://mainnet-beta-ledger-asia-sg1`.
* Give `manifest.verification_cohorts` one entry with `first_epoch` and
  `last_epoch` equal to N, `runtime` set to `agave-v3`, `accepted_extensions`
  set to `[".tar.zst",".tar.lz4"]` and `publication_gate` set to
  `all-archives-validated-and-final-root-verified`. Include a `bootstrap`
  from epoch N−1 at or before the first block's parent and strictly increasing
  `root_checkpoints` after it, ending inside N by the last produced block.
* Every record requires `source`, `anchor_slot`, `slot`, base58 `accounts_hash`,
  `extension`, positive integer `generation` and `size`, base64 `crc32c`,
  and base64 `md5_hash` or explicit null when absent. A `root` uses
  `anchor_slot = slot` and `uri` of `BUCKET/SLOT/snapshot-SLOT-HASH.tar.zst`
  (or the corresponding `.tar.lz4` name). Only the bootstrap can use
  `hourly` with `BUCKET/ANCHOR/hourly/snapshot-SLOT-HASH.tar.zst`
  and anchor at or before its slot. Append `#GENERATION` to form `versioned_uri`.
* Recursively sort object keys and serialize `manifest` alone as compact
  ASCII JSON with integer numbers and no trailing newline. Set the report's
  sibling `manifest_fingerprint` to `sha256:<digest>` of those bytes. Map the
  absolute report path to that reviewed fingerprint in `replay.manifests`.
  Resolve overlapping reports explicitly with `replay.manifest_for[N]`.

## 3. Establish independent reader expectations

Use the [offline provenance tool](../tools/compare-tip/PROVENANCE.md)
to independently reconstruct the expected [V1 provenance](../jetstreamer-horizon/src/archive/provenance.rs)
from the approved build, mainnet genesis, bootstrap kind, slot and hash,
epoch interval and observed metadata policy. Hash the exact bytes returned
by `encode_archive_provenance`. Use `jetstreamer-node/VERSION/ROUTE@REVISION`
with `rooted-blockstore-v1` for capture. For CAR replay, the ordinary build
uses `old-faithful-to-horizon-v2`. A build with `JETSTREAMER_ROOTED_SNAPSHOT=1`
uses `old-faithful-to-horizon-v2-rooted-snapshot-v1` even when the new
bootstrap uses the ordinary loader. Check the approved binary's build
record before choosing the provenance recipe.
Match [Agave's runtime descriptor](../jetstreamer-node/src/compatibility.rs)
and [node encoding](../jetstreamer-node/src/main.rs). Later live epochs use
the carried parent Bank. Never derive the approval
from the candidate's receipt. Finalized RPC establishes chain edges only.

Once the first produced block of the next epoch is finalized, prepare a
root-owned mode-0444 [boundary plan](../tools/horizon_epoch_boundaries.rs)
and a fresh root-owned mode-0700 output directory for each source.

```json
{
  "schema": "horizon-independent-epoch-boundary-plan-v4",
  "epoch": 1000,
  "output_directory": "/srv/campaign/evidence/1000-live",
  "provenance_sha256": "<independently approved nonzero SHA-256>"
}
```

```sh
horizon-epoch-boundaries "$PLAN" --plan-sha256 "$PLAN_SHA" --self-sha256 "$TOOL_SHA"
```

Run the sealed collector as root. Preserve its [RPC evidence](../docs/horizon-independent-epoch-boundaries.md)
and `epoch-N.json` at the recorded paths. Seal them read-only and grant the
service user read and directory traversal access. The expectation is v1 for
an exact terminal and v2 for a proven skipped tail. A v4 collection also
pins both cross-epoch links for local retirement even when the terminal
slot was produced. Existing v3 plans still work, but a missing link needs
independent evidence from the adjacent epoch before cleanup.

Build a root-owned immutable `horizon-current-reader-plan-v1` for each
provenance. Include the operator-owned `repository`, SSH `origin_url`,
40-hex `reader_commit`, private `scratch_directory`, `threads` (1–32),
positive `maximum_archive_bytes` and `minimum_free_bytes`, and bindings for
`pipeline`, `full_verifier`, `qualification` and `epoch_expectations[N]`.
The last points to `epoch-N.json`. The [qualification](src/replay/checks.rs)
uses schema `horizon-current-reader-main-acceptance-v1`, the same commit and
binaries, `rustc_flags`, `cargo_features`, nonempty `source_build_evidence`
and optional `minimum_thread_stack_bytes`. Require approved
`source_artifact_correspondence_accepted` and `full_and_plugin_capabilities_accepted`.
Follow the [reader custody and branch requirements](README-publishing.md).

## 4. Authorize, verify and retain

Set `replay.readers[N]` to the primary reader binding for each assignment.
Use the live expectation for a rooted candidate and the CAR expectation for
ordinary replay. Complete the [owner release](README-replay.md#authorize-a-release).
For capture, add `tip.capture_sha256` equal to `CAPTURE_SHA` and enable only
the approved `tip.live_delivery`, `tip.early_access` and `tip.retire` actions.
Set `tip.audit_readers[N]` to the separate CAR reader binding for each
authorized post-landing audit.

```sh
generation-supervisor --state "$STATE" check-inputs --template "$CONFIG" --epoch "$N"
generation-supervisor --state "$STATE" check --config "$CONFIG" --sha256 "$CONFIG_SHA"
generation-supervisor --state "$STATE" bind --config "$CONFIG" --sha256 "$CONFIG_SHA"
generation-supervisor --state "$STATE" control resume
generation-supervisor --state "$STATE" tip
```

For a preview-only reservation, omit the epoch reader and any fallback
reader. Skip `check-inputs` for that epoch. Use `check` to validate the
capture and spool bindings. It lists preview epochs separately. Run the
full sequence once independent reader expectations are available.

`bind` requires a running `--follow` controller. Use `setup --template "$CONFIG" --epoch "$N"`
for GCS access before snapshot acquisition. Under tip tracking, CAR replay
waits for a completed epoch, CAR and slot index. The supervisor probes and
downloads the pinned snapshot, runs verified Agave replay, checks the
bootstrap and every root, and validates `agave-receipt.json`.

During a long storage scan, the controller continues checking finalized
mainnet and Old Faithful within the enrolled range. The `tip` report shows
the current CAR and index observations. Planner sizes wait until the scan
finishes. If the head moves beyond the enrolled range, discovery waits for
the controller to reserve the new epochs between batches. Growth still
requires a fresh inventory before admission. It never adds an assignment.

Preserve `epoch-N.jet`, `epoch-N.jet.sha256`, the producer receipt and
verification evidence. A rooted close produces `live-N.json`. The supervisor
checks its plan, file identities, full digest and independent boundaries,
then stages a private copy for ordinary full PoH, plugin and delivery checks.
A successful live landing permits a separately authorized replay under
`tip-audits/N/attempt-UUID`. Its orders and drain evidence stay in
`tip-audit-ops` under state. This replay cannot publish. A lost order keeps
its reservation. A mismatch freezes retirement. Let the supervisor issue
`live-N.retired.json` after corroboration and all retirement checks pass.

## 5. Extend a reviewed historical follower by one epoch

Pause the single-lane E1000 historical campaign and verify that the
coordinator has recorded its runtime approval. A change to a reader
or manifest changes the approved runtime hash. Ordinary lease renewal
cannot authorize it. Each extension requires a new review. The transition
keeps the UUID, requires a system scope and stops before E1035.

Earlier epochs remain assigned after the extension. When every earlier
landing is compact, its files are retired and its pair still matches the
inventory, the coordinator can defer expensive input scans for the last
epoch through delivery. It still checks free space and competing owners.
If tip discovery adds unassigned epochs, the last complete inventory
can still guide scan timing while admission waits for a fresh inventory.
Disk pressure, landing or an existing removal intent allows normal cleanup.

Choose the review that matches the producer. V1 reuses an executable
already qualified for the next epoch. The sBPF, Vote and both Proof
images used on E1000 attempts 4 through 7 accept only E1000. The
supervisor rejects these images for later epochs, including when
finishing an interrupted binding. Use [V2](#qualify-the-e1001-producer)
to qualify a distinct E1001 image. Use [V3](#qualify-the-e1002-producer)
for E1002 and [V4](#qualify-the-e1003-producer) for E1003. V3 and V4
allow specific earlier production replays to keep running during review.

1. Keep the current assignment in force through delivery, authenticated R2
   readback, public playback, marker confirmation and status retirement.
   Wait for the supervisor to remove obsolete attempts and compact every
   prior landing. Verify the physical cleanup and retain the required proofs.
2. Prepare the next adjacent epoch in the active intake range. Check
   exclusive ownership, a missing remote pair with no status, finalized
   Old Faithful CAR and index availability, and the enrolled GCS identity.
   Leave time for a new inventory, acquisition, replay, publication and
   retirement. The dispatcher checks the remaining lease at each step.
3. Create a separate owner release that preserves all fields except for
   adding this epoch to `exclusive` and optionally extending `valid_until`.
   For V2 through V5, also set `source_revision` to the new qualified commit.
   In a copy of the current config, bind this release, add the epoch to
   `assigned` and pin its new singleton report in `replay.manifests` and
   `replay.manifest_for[N]`. Set `replay.nodes[N]` explicitly to the
   predecessor's effective executable for V1 or the separate, qualified
   executable for V2 through V5. Preserve all older inputs.
4. Independently qualify the new snapshot against the actual executable.
   The [E1000 compatibility change](E1000-restore.md) applies only to its
   pinned Bank. Each new retired-field layout needs independent
   qualification before approval. Check
   the [build profile](../tools/compare-tip/PROVENANCE.md), compute the new
   provenance independently and collect both finalized links as described
   in section 3. Set `replay.readers[N]` to a new plan with the same qualification
   and exactly one expectation for N. Its parent and first produced block
   must match the previous terminal and successor, including heights.
5. With maintenance authority, use `control pause`, confirm all work has
   settled, and cleanly stop the sole follower. Check that no service will
   auto-restart it. Keep the current binding and its files in place.

Inspect while the paired inventory and status observations are under 30
minutes old. After a lease-only renewal, also pass `--approved-config PATH`
to name the previous approved config. The stored digest and original
release must still match.

```sh
generation-supervisor --state "$STATE" inspect-backfill-extension \
  --config "$CURRENT" --sha256 "$CURRENT_SHA" \
  --replacement "$NEXT" --replacement-sha256 "$NEXT_SHA"
```

Have the operator check the complete observation, including the campaign,
generation, runtime hashes, inventory, compact predecessor and independent
reader link. Put the exact output object under `extension` in a private
JSON file with schema `generation-supervisor-backfill-extension-v1` for
an unchanged image or `generation-supervisor-backfill-extension-v2` for
the qualified E1001 producer. For E1002 and E1003 use the corresponding
schema below. Include `approve_one_epoch` set to true and integer Unix seconds `issued_at`
and `valid_until` no more than 1800 seconds apart. Independently pin the
file SHA-256. The command rechecks the evidence under the writer and
destination locks before committing the change.

```sh
generation-supervisor --state "$STATE" approve-backfill-extension \
  --review "$REVIEW" --sha256 "$REVIEW_SHA"
```

If interrupted after the database commit, keep the controller stopped.
While the binding is pending, the controller refuses ordinary writer
startup and new scratch handoffs. Read-only status remains available.
Use the original review path and digest with
`--finish-binding` to reconcile that decision on either side of the rename.
Never clear a pending fence manually. Before
any separate resume, restart the same approved follower paused, check its
sole ownership and bound release, and require a newer authenticated status
inventory. The extension does not allocate a replay or grant live capture.

### Qualify the E1001 producer

Use a clean, independently reviewed source commit and the
[E1001 build](../jetstreamer-node/snapshot-compat/successor.md).
Confirm the overlay sources and lockfile, compiler, binary digest and
launcher settings together. Run the isolated tests under the same
configuration. Keep the unit test stdout alone, including the nested
directory loader test. Run the archive field test separately.

```sh
JETSTREAMER_ROOTED_E1001=1 cargo +1.98.0 --config "$BUILD/after/overlay.toml" \
  test --locked --offline -p jetstreamer-node --bin jetstreamer-node \
  -- --test-threads=1 > "$UNIT_LOG"
```

Verify the last E1000 manifest root against the new bootstrap including
bucket, name, generation, size, CRC32C and MD5 presence and value. Collect
the enrolled SDK metadata independently. Require the finalized opening
link from 432431999 to 432432000 and closing link from 432863999 to
432864000. Run the independent
[provenance recipe](../tools/compare-tip/PROVENANCE.md) with origin
`car-rooted-e1001` and verify its digest against the new reader
expectation. The inspector checks the pinned inputs and output. The
reviewer must establish which binary produced each observation.

Create a private JSON object matching
[`Qualification`](src/engine/backfill/successor.rs). Use schema
`generation-supervisor-e1001-producer-v1`, epoch 1001, the exact new
`source_revision` and `generation_profile`, `node_sha256`,
`reader_plan_sha256`, `manifest_fingerprint`, `provenance_sha256` and
the normalized `bootstrap` from the plan. Pin each of the following by
absolute `path` and `sha256`.

| Field | Original bytes |
| --- | --- |
| `metadata` | Versioned object metadata from the enrolled SDK |
| `overlay_lock` | Private Proof overlay Cargo.lock |
| `provenance_input` | Independently approved tip-provenance-v1 input |
| `provenance_output` | Matching lowercase digest and final newline |
| `transcript` | Complete passing unit stdout from the isolated node tests |

Require `exit` zero, `physically_drained` true and `production` false.
Add both `--producer-qualification PATH` and
`--producer-qualification-sha256 SHA256` to the inspection command.
Retain all files through binding recovery. Use the same stopped review
and approval procedure above. A passing review leaves the campaign
paused. The actual run still has to verify the downloaded bytes, restore
the Bank, check the feature accounts and validate every committed result.

### Qualify the E1002 producer

Use the [E1002 overlay](../jetstreamer-node/snapshot-compat/extend/README.md)
and `car-rooted-e1002` provenance. Check the previous terminal snapshot,
fresh SDK metadata and both finalized links, 432863999 to 432864000 and
433295999 to 433296000. Pin manifest
`sha256:27f0ed074f4520f279e46977d76275104d7c8aa666e0635f077ad25763100b85`.
Use the qualification fields above with schema
`generation-supervisor-e1002-producer-v1`, epoch 1002, the new revision,
profile ending in `-e1002@<revision>` and the new bindings. Add
`loader_transcript` with the absolute path and SHA-256 of the six-test
loader stdout. Pass both producer qualification flags to inspection.

Use review schema `generation-supervisor-backfill-extension-v3`. Preserve
the E1000 compact proof, the original E1001 approval, its evidence and
the prior executable. The inspector checks `previous_review` against the
persisted V2 decision and completed binding. Require an independent review
of the new producer, assignment and capacity before approval.

The normal procedure waits for E1001 retirement. To add E1002 during
E1001 replay, apply the following exceptions to steps 1, 3 and 5.

* Keep the first production replay of E1001 running. Require a matched
  local guardian in warmup or generation and a published, authenticated
  STATUS. E1000 must already be compact and E1002 vacant. All other
  work and pending status writes must have settled. Pause and cleanly
  stop only the follower. Confirm the guardian can survive the stop.
* Set `limits.max_lanes` to 2. Starting from a single lane without an
  aggregate budget, set `limits.system_scope_budget` to a copy of
  `limits.system_scope` with twice the CPU quota and twice each device's
  read and write rates. Preserve all per-lane limits. Check the combined
  load against actual host capacity. The budget permits at most two
  lanes and leaves normal admission checks in force.
* Require the inspected `retained_replay` digest. It binds the original
  issuer, replay order, guardian, snapshot, cache, output and STATUS.
  Approval reads both remote epochs again under the campaign locks.
  The previous STATUS must still match, and E1002 must still be empty.
  An E1001 replay in progress carries no delivery credit.

After a failed attempt before commit, inspect again before review.
For an interrupted committed binding use the original review and
`--finish-binding`. The guardian may have advanced or exited. The
controller must reconcile its actual result on adoption. Verify the
same campaign and owner, a newer matched inventory and host capacity
before resuming. This review adds only E1002 and leaves live capture off.

During a paced local hash for one of these first attempts, the controller
can still publish the other lane's STATUS. It requires the bound V3
review, one matched active operation, disjoint managed directories and
a fresh sample. The source may be waiting for replay or delivery, or
landed with its STATUS retired. The usual full inventory audit still
checks any earlier STATUS. A pending write for the source blocks this path.

The maintenance thread retains its exclusive storage lock while it reads.
It waits for the report before committing a manifest or beginning removal.
The controller rechecks storage identity around the measurement and the
execution release before publication. Admission, takeover and cleanup
still wait for the usual maintenance turns. Interrupted removal, offload
and concurrent active writers get no extra reporting permission.

### Qualify the E1003 producer

Start with the two-lane V3 release. Build the independent E1003
[overlay](../jetstreamer-node/snapshot-compat/extend/README.md)
with `--vote --proof --e1003`. Verify the E1002 terminal root at slot
433284232, generation 1784401069322364, size 108284812129 bytes. Check
the current SDK metadata against the signed release inputs. Require the
singleton manifest fingerprint
`sha256:c5bd63c7de22811dc337a299e1651426f024e9fb91f79a769fff397732befe05`.
Capture the finalized links from 433295999 to 433296000 and from
433727999 to 433728000. Check the first link against E1002.

Use qualification schema `generation-supervisor-e1003-producer-v1`,
epoch 1003 and the generation profile ending in `-e1003@<revision>`.
Keep all the E1002 qualification fields with fresh pins. Include
`vote_transcript` and `rewards_transcript` in addition to
`loader_transcript`. Save each complete test stdout separately.
The supervisor requires all six loader, eight Vote and nine rewards
tests from the qualified build along with the node suite.

Use review schema `generation-supervisor-backfill-extension-v4`. Apply
the V3 pause and recovery procedure with these additional checks.

* Preserve the V2 and V3 reviews, original bindings, executables,
  qualifications and receipts. The supervisor reopens both decisions
  in order. The original controller generation identifies each replay
  order and its artifacts. The most recent follower owns the current
  publication and storage lock.
* Require compact E1000 and vacant E1003. E1001 and E1002 each need a
  retired landing or their original first replay in warmup or generation
  with an authenticated STATUS. For active producers the inspector
  binds both predecessor states in `retained_replay`. Recheck disjoint
  CPUs, process identities and artifact claims. Approval checks the
  live remote state of all four epochs under lease.
* Set `limits.max_lanes` to 3. Require exactly three copies of the
  original CPU quota and device rates in the aggregate budget. Keep
  the per-lane memory limit, host reserve and I/O pause policy unchanged.
  Check host capacity before the upgrade and again before resuming.
  Normal admission decides when another job fits.
* After adoption verify both retained workers against the original
  orders and a fresh matched inventory. During an eligible local hash,
  up to two other owners can refresh STATUS. A pending source write,
  overlapping assignment or unrelated effect blocks that exception.
  Live capture stays disabled. Only verified delivery counts as a landing.

### Qualify the E1004 producer

Build from a clean revision with the E1003 overlay options, replacing
`--e1003` with `--e1004`. The E1003 terminal snapshot at slot 433688166
has generation 1784581536008652 and length 107786131830 bytes.
Check the versioned object and the E1004 terminal archive against the SDK.
Require the E1004 manifest fingerprint
`sha256:16fc9871c5a20926532d17fd280da4da065a0caee60c509a13b52f35aeacc2d0`.
Compare finalized headers across 433727999 to 433728000 and 434159999 to
434160000. The two terminal heights differ by 431106 blocks.

Use [the E1004 provenance recipe](../tools/compare-tip/PROVENANCE.md)
and `generation-supervisor-e1004-producer-v1`. Supply the same four
complete transcripts as E1003. The node suite must also cover refusal
of a pending commission or a new feature on the frozen parent. During
replay the restored Bank and the first E1004 Bank must agree that
commission in basis points has been active since slot 433296000.

Use `generation-supervisor-backfill-extension-v5` to extend the V4
assignment. Follow the same pause, inspection, approval and recovery
procedure. Each extension adds one vacant epoch. The supervisor checks
every earlier review against its original binding and qualification,
then checks all current owners and remote pairs. Preserve the original
files after each upgrade. A replay in progress must have started under
its own release and have a current authenticated STATUS. Otherwise the
epoch needs a verified landing with cleanup complete.

For E1004, keep three lanes or authorize a fourth. Multiply the original
per-lane CPU quota and device rates by the chosen count. Keep the individual
limits unchanged. Admission still checks host resources. After adoption,
check each original worker and its fresh authenticated publication before
resuming.

During a V5 delivery, a paced hash of the same attempt's replay inputs
can overlap STATUS reporting. The controller verifies the successful
producer, physical drain and sealed archive against the delivery order.
It checks every live owner and counts that delivery once against the
lane limit. A changed input claim, shared output or unrelated operation
prevents concurrent reporting. A pending write for this delivery must
match the same live owner, operation, generation and sealed file before
the normal publication journal can reconcile it.

The storage worker keeps its exclusive lock. Only the separate archive
can be measured for this delivery while the worker hashes the normalized
cache or rechecks an obsolete input. The report must finish before the
worker can commit the manifest or start removal. Admission still waits
for maintenance to finish.

### Qualify the E1005 producer

Use the same build procedure with `--e1005` and the
[E1005 provenance recipe](../tools/compare-tip/PROVENANCE.md).
Verify the E1004 terminal snapshot at slot 434139094, generation
1784765304668982, length 107948746293 bytes. Check both versioned
objects and require the E1005 manifest fingerprint
`sha256:7e405d49e6a165e9b6149114d757bdcd6ef7ba0efcee907da19c99414ab9f474`.
Compare the finalized links at 434159999 to 434160000 and 434591999
to 434592000. The terminal heights differ by 431403 blocks.

Use `generation-supervisor-e1005-producer-v1` with the four full
transcripts. Include the node tests for a missing or pending SIMD-0337
request at restore and the single canonical request on the frozen
parent. Preserve the original E1004 producer and review.

Repeat the V5 extension procedure for E1005. Check that the existing
exclusive assignments cover E1000 through E1004 without gaps. Add
only E1005. A four-lane limit can admit E1005 when a lane opens.

### Qualify the E1006 producer

Build the [validator admission overlay](../jetstreamer-node/snapshot-compat/admission/README.md)
with `--e1006` and use the [E1006 provenance recipe](../tools/compare-tip/PROVENANCE.md).
Verify the E1005 terminal snapshot at slot 434589727, generation
1784945508367231, size 108069852306 bytes. Compare each versioned
checkpoint with current SDK metadata and require the manifest fingerprint
`sha256:c3330d1139f4fb5e3b0dbdb196c7cce05a705cb5849017b0d3c48e4c6a950041`.
Confirm the finalized links at 434591999 to
434592000 and 435023999 to 435024000. The terminal heights differ
by 431032 blocks.

Use `generation-supervisor-e1006-producer-v1`. Preserve the four
transcripts required for E1005, running each suite against the E1006
build. Include the new `admission_transcript` with its own file and
SHA-256. The node must check the prior activations, the pending request
on the frozen parent and the exact activation in the first E1006 Bank.

Follow the V5 procedure. Verify all earlier assignments through E1005
and extend exclusive ownership by E1006 alone. Keep each retained
producer and its original review.

### Qualify the E1007 producer

Select `--e1007` with the [admission overlay](../jetstreamer-node/snapshot-compat/admission/README.md#verify-the-e1007-boundary)
and the [E1007 provenance recipe](../tools/compare-tip/PROVENANCE.md#e1007-with-validator-admission-already-active).
Check that the E1006 terminal snapshot at slot 434990666 has generation
1785128434331578 and length 108201030476 bytes. Verify both that snapshot
and the checkpoint at 435441013 against authenticated SDK metadata.
Require manifest fingerprint
`sha256:a6b4f4a80494073f96865cc15d77f31172e3bd8ed5c240b1fd8de8874c9ceeb7`.
Confirm the finalized links from 435023999 to 435024000 and from
435455999 to 435456000. The parent heights must be 413083304 and
413514974 respectively, a difference of 431670 blocks.

Use `generation-supervisor-e1007-producer-v1`. Run all five suites
against this build and retain each transcript separately. Check that the
producer preserves validator admission across the opening boundary.
It must also check the pending LTDS request on the frozen terminal Bank
after processing the final transactions.

Follow the V5 procedure, retaining the assignments and producer reviews
through E1006. Add E1007 alone. The E1008 header proves continuity but
does not qualify the next runtime.

### Qualify the E1008 producer

Use `--e1008` with the [LTDS overlay](../jetstreamer-node/snapshot-compat/ltds/README.md)
and the [E1008 recipe](../tools/compare-tip/PROVENANCE.md#e1008-and-fees-only-transactions).
Verify the E1007 terminal root at 435441013 (generation 1785310206786031,
108317951967 bytes) and the E1008 checkpoint at 435841528 (generation
1785493349213869, 108485662072 bytes) against authenticated SDK metadata.
The manifest fingerprint must be
`sha256:1fb508b35f7a07f68c04ec6f3f8fd64ad6f52580f9d638f9bd8fbd3ca5001779`.
Verify finalized parent and child links at 435455999 → 435456000 and
435887999 → 435888000. The parent heights are 413514974 and 413946422.
The difference covers 431448 blocks over 432000 positions.

Use `generation-supervisor-e1008-producer-v1`. Keep the five E1007 suite
requirements and add `ltds_transcript` from [both Bank tests](../jetstreamer-node/snapshot-compat/ltds/tests.rs).
Run all six suites against the new build. The producer checks the stored
LTDS activation at 435456000 and the pending block limit request on the
final frozen Bank. Preserve the V5 history through E1007 and add E1008
alone. E1009 requires its own runtime review.

### Qualify the E1009 producer

Use `--e1009` and the [E1009 recipe](../tools/compare-tip/PROVENANCE.md#e1009-block-limits).
Check both generations and their checksums against authenticated SDK metadata.

| Checkpoint | Slot | Generation | Bytes |
| --- | ---: | ---: | ---: |
| E1008 bootstrap for E1009 | 435841528 | 1785493349213869 | 108485662072 |
| E1009 terminal root | 436292889 | 1785675871768491 | 108675974215 |

Require manifest fingerprint
`sha256:7cca75a1832745addc34452642911555f7a734e19ee29385e1f88e5248189244`.
Verify the finalized links from 435887999 to 435888000 and 436319999
to 436320000. Parent heights 413946422 and 414376871 imply 430449
blocks and 1551 skipped slots.

Use `generation-supervisor-e1009-producer-v1`. Run all six E1008 suites
against this producer and check the E1009 [Bank transition](../jetstreamer-node/snapshot-compat/block_limit/README.md).
Keep the V5 history through E1008 and add only E1009. The closing link
does not authorize E1010.
