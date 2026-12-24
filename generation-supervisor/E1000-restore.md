# Recover the E1000 historical snapshot load

This procedure covers a single E1000 assignment after the original diagnostic
handoff, the v1 migration and the failed second GCS attempt. It requires the
same boot, original approved config, valid release and existing campaign. The
old ticket, operation files and diagnostic stay evidence of failure. The
operator authorizes space recovery and a replacement image separately.

## What can be discarded

| Material | Earliest release |
| --- | --- |
| Spent private diagnostic account pairs and index files | Separate offline retirement below |
| Diagnostic Bank, status cache, empty link targets, snapshot and workspace | Cleanup after verified landing |
| First and second production inputs, caches and outputs | Superseded attempt cleanup after verified landing |
| Compact delivery evidence and shared inputs | Retain according to their own dependencies |

An extracted accounts directory can have several names for each inode. Count
allocated blocks once per device and inode. Measure free space again after
removal. The original allocation in a receipt is an inventory measurement.
Never add it to free space or count the previous attempt toward a fresh one.

## Retire just the diagnostic account files

1. Verify the diagnostic operation UUID and digest of its exact
   `diagnostic-drain.json` against the spent handoff and creation records.
   Confirm the failed result and absence of the original process and cgroup.
   Install the matching [read-only census helper](README-storage.md#process-census)
   under the host administrator's policy. It must support `diagnostic_agave_v1`.
2. With maintenance authority, pause the sole controller. Wait for effects,
   owners and status writes to settle, preserve the current binding, prevent
   automatic restarts during maintenance and stop gracefully. A stale
   registration is a refusal. Keep all paths private to the local operator.
3. Run the exact bounded operation below as the original user. Use the active
   migrated config and its approved digest. Keep the result private.

```sh
"$GS" --state "$STATE" retire-diagnostic-accounts \
  --config "$CONFIG" --sha256 "$CONFIG_SHA" \
  --operation "$DIAGNOSTIC_ID" --drain-sha256 "$DIAGNOSTIC_DRAIN_SHA"
```

The command derives the workspace from the order. It checks all links,
mounts and references and requires the reviewed inventory of 421344 account
pairs and 8193 index files before the first removal. It keeps the farm
directory so the Bank's recorded
`account_path_0` still resolves. It preserves the epoch hashes, versions,
Bank, status cache and stage records. It cannot withdraw a production claim,
create an attempt or authorize a retry.

On interruption inspect `diagnostic_accounts:<operation UUID>` and the last
event. Only the same invocation with unchanged evidence may resume. Each
batch records its allowed remaining file lists before removal. A changed
entry, extra link, unreadable process or missing census blocks progress.
Never manually finish a partial batch. Confirm the terminal
`diagnostic_accounts_removed` event, original allocated bytes, remaining
paths and actual space on the campaign volume. Use a fresh full-lifetime
resource estimate, including reserve, before authorizing more work.

## Qualify the replacement before inspecting the stopped campaign

Use the [isolated historical build](../jetstreamer-node/snapshot-compat/README.md)
at a clean, reviewed revision. Pin the actual executable, build inputs, tests,
exit and physical drain. Run its read-only `--probe-rooted-snapshot` on the
retained second acquisition and keep the exact header JSON. Verify the
acquisition digest, length, generation and inode independently. Expect
`bank_verified` false. The test qualification covers the compatibility code.
Only the subsequent full load can prove the actual Bank.

Use the [rooted CAR recipe](../tools/compare-tip/PROVENANCE.md) for the new
generation profile. Keep the qualified reader executable and all independent
edges. Pin a new E1000 expectation differing only in `provenance_sha256`, then
a separate plan differing only in that expectation's reference. In the new
config set `replay.nodes["1000"]`, `replay.readers["1000"]` and the ownership
pin. Keep the default reader unchanged. The replacement ownership must use
the new full revision, have unchanged authority, never shorten the lease and
cover a full Warm up budget plus 125 seconds. Keep ordinary GCS acquisition,
transfer restrictions and disabled automatic repairs.

Complete any optional diagnostic retirement **before** inspection. Opening
a writer changes the generation. Keep the controller paused and stopped as
above. Use freshly reviewed private absolute paths and lowercase SHA-256
digests. Keep secrets and raw evidence out of logs and chat.

```sh
(umask 077 && set -C && "$GS" --state "$STATE" inspect-rooted-restore \
  --config "$CONFIG" --sha256 "$CONFIG_SHA" --ticket "$A2_TICKET" \
  --replacement "$NEXT_CONFIG" --replacement-sha256 "$NEXT_SHA" > "$OBSERVATION")
```

The inspection rechecks the second acquisition, both failures, the spent
handoff and migration, the open ticket, predecessor status and replacement.
A started retirement needs a completed journal. The original diagnostic may
also remain whole if the fresh attempt fits. Retain the complete observation
with `retry_authorized` false.

## Independently approve one production attempt

The release operator reviews the following two private JSON documents.
Each file pin has exactly `path` and `sha256`. Use the
[typed contract](src/engine/diagnostic/approval/rooted.rs) and authenticate the
review digest independently. The supervisor checks the transcript digest and
operator attestations. It never executes transcript text.

* `generation-supervisor-rooted-restore-qualification-v1` in `schema`.
  Bind `source_revision`, `node_sha256`, `reader_plan_sha256`,
  `provenance_sha256`, the `header` and `transcript` pins, `tests_passed` true,
  a positive `tests_run`, `exit` 0, `physically_drained` true and
  `command_nofile_max` equal to the tested kernel limit. Set `epoch` 1000,
  `snapshot_sha256`, `snapshot_slot`, `snapshot_bytes` and the string
  `snapshot_generation` from the reviewed acquisition. Require `runtime`
  `agave-v3`, `runtime_revision` equal to the new source revision,
  `rooted_runtime_verified` true, scheduled `bank_epoch` 999, legacy
  `rent_collector_epoch` 0, `rent_collector_all_zero` true and `production` false.
* `generation-supervisor-rooted-restore-approval-v1` in `schema`.
  Include `campaign`, `boot`, stopped `generation`, `epoch`, `ticket`, file pins
  `original`, `replacement` and `qualification`, the full `observation` object,
  `one_time_handback` true and Unix seconds `issued_at` and `valid_until` at
  most one hour apart.

```sh
"$GS" --state "$STATE" approve-rooted-restore --review "$REVIEW" --sha256 "$REVIEW_SHA"
```

Approval rechecks both production drains and the retained files under the
writer and storage locks. It commits a single attempt-3 decision, protects
both prior attempts and leaves the campaign paused in reconciliation. If
interrupted, inspect the durable decision. Use the same command with
`--finish-binding` only for the exact committed pending review. If a writer
took a generation without committing, obtain a fresh inspection and review.

Verify the installed binding before starting one compatible paused follower
on the same UUID. Check sole ownership, watchdog, GCS, status, full placement
and lease again before an authorized resume. Require fresh artifacts, full
accounts and Bank verification, rooted sysvars, feature and checkpoint checks,
and all independent replay and playback checks. Keep conditional publication
and authenticated readback. Confirm the matching marker, retired status and
durable landing before auditing the actual [post-delivery cleanup](README-storage.md#after-a-verified-landing).
