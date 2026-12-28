# Recover the E1000 historical snapshot load

These procedures cover successive failures of a single E1000 assignment
after the original diagnostic handoff and the v1 migration. Use only the
section for the current attempt. Each stopped review requires the
same boot, original approved config, valid release and existing campaign. The
old ticket, operation files and diagnostic stay evidence of failure. The
operator authorizes space recovery and a replacement image separately.

## What can be discarded

| Material | Earliest release |
| --- | --- |
| Spent private diagnostic account pairs and index files | Separate offline retirement below |
| Diagnostic Bank, status cache, empty link targets, snapshot and workspace | Cleanup after verified landing |
| Disposable production accounts and indexes | Separate A5 or A6 approval, or eligible future replay cleanup below |
| Interrupted A6 partial JET | Separate output approval after A6 cache retirement |
| Later nonresumable partial JET | Eligible automatic cleanup after account removal |
| Other production inputs, caches and outputs | Superseded attempt cleanup after verified landing |
| Compact delivery evidence and shared inputs | Retain according to their own dependencies |

An extracted accounts directory can have several names for each inode. Count
allocated blocks once per device and inode. Measure free space again after
removal. The original allocation in a receipt is an inventory measurement.
Never add it to free space or count the previous attempt toward a fresh one.

## Retire just the diagnostic account files

The original command supports the second repair. It also supports a separate
maintenance window on the exact fourth Vote failure. No other attempt
can use this route. The fourth repair requires all twelve production claims,
four original drains, both previous operator reviews and the spent diagnostic
`f6217337-ec55-4f3d-bfa6-727fe4a7d9fd`. It rechecks the same failure and
predecessor as Vote inspection without constructing a retry proposal.

For that fourth repair, first preserve a verified private backup of the
account pairs and index files on separate storage. Check the backup against
the originals after durable write and reopen, including contents, paths,
hardlinks, sparse ranges, ownership and modes. Verify reconstruction outside
the campaign. Leave the Bank, snapshot, status cache, link targets and
all other evidence in place. A reconstruction cannot stand in for the
original inode identities. Close all backup handles and get separate
retirement authorization. Stop if either storage budget or verification fails.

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
pairs and 8193 index files before the first removal. The fourth repair
also requires 601952649216 allocated bytes in that inventory. It keeps the farm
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
The fourth repair checks the matching start and completion events in order.
An unfinished cursor blocks Vote approval. Always inspect the stopped
generation again after maintenance.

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

## Review the third attempt warmup mismatch

This is a separate procedure for the authenticated E1000 attempt 3 failure
in entry 45 of slot 431984064. The earlier handoff, migration and rooted
review have been consumed. Never repeat them. Keep the diagnostic, all nine
production artifact claims, operation records and the single mismatch dump
intact. Reserve a fresh GCS acquisition plus replay, delivery and guards.
Verify the current boot, sole owner, generation, prior physical drains,
personal GCS access, incident count, disk, watchdog and remaining authority
before maintenance. The old release and replacement must both validate.

1. Follow the [sBPF qualification](../jetstreamer-node/snapshot-compat/sbpf/README.md).
   Verify the committed source and independently built release on the target.
   Run `--probe-rooted-snapshot` with that image as the owner of the original
   **third attempt** archive. Check the acquired inode and exact observation.
   A different copy with the same SHA-256 is insufficient.
2. Use the [car-rooted-sbpf recipe](../tools/compare-tip/PROVENANCE.md)
   to derive the new E1000 provenance. Retain every reader, boundary and
   successor proof. Change only the E1000 reader expectation's provenance
   and references to that new file and plan. Set the E1000 node override
   to the new executable and bind a fresh ownership document for its exact
   revision with the same authority and no shorter validity. Keep the sole
   assignment, disabled automatic repairs and all unrelated fields unchanged.
   Leave bootstrap handoffs absent.
3. With operator authority pause, settle and cleanly stop the sole controller.
   Prevent automatic restart during this work. Confirm registration and
   physical owners are absent, all effects and status writes are settled
   and the ticket can be dispatched. Inspect under the original account.

```sh
(umask 077 && set -C && "$GS" --state "$STATE" inspect-sbpf-restore \
  --config "$A3_CONFIG" --sha256 "$A3_CONFIG_SHA" \
  --ticket E1000-A3-93746613-563d-4633-95aa-bb6be8eaf41d \
  --replacement "$NEXT_CONFIG" --replacement-sha256 "$NEXT_SHA" > "$OBSERVATION")
```

Review the full observation, including `retry_authorized` false, three
disjoint assignments, the protected dump, replay failure and STATUS
predecessor with the matching drain. Its `observed_at` is the failure exit
time. Record the actual inspection time separately. Use the exact
[typed documents](src/engine/diagnostic/approval/sbpf.rs) with new file pins.

* Use `generation-supervisor-sbpf-restore-qualification-v1` for the
  qualification. Populate the common fields from the rooted qualification
  above using the new build, actual header, tests, limits and fresh transcript.
  Add distinct pins for `old_loader`, `new_loader` and `independent`. Both
  loader receipts must use `jetstreamer-sbpf-loader-v2` and cover the raw
  upgrade buffer and padded cold image. The independent record must verify
  the deployment, extension, upgrade and feature history. Require
  `old_error` equal to `UnsupportedSBPFVersion`, `new_loader_verified`
  and `independent_agreement` true, `sbpf_version` 3, `activation_slot`
  428976000, `deployment_slot` 431362169 and both `program_sha256` and
  `transaction_sha256` from the independent reconstruction.
* Use `generation-supervisor-sbpf-restore-approval-v1` with the same review
  field names as above, the exact new observation and the stopped generation.
  Authenticate this one-time decision separately. Issue only after review,
  for at most one hour. Require an independently approved review digest.

```sh
"$GS" --state "$STATE" approve-sbpf-restore --review "$REVIEW" --sha256 "$REVIEW_SHA"
```

The writer rechecks custody and commits a single attempt 4 disposition.
The campaign remains paused. If the binding was interrupted after commit,
verify that exact pending decision before adding `--finish-binding` to the
same command. Never rerun the decision. A generation change before commit
requires a new inspection and approval. Verify the binding and start only
one compatible paused follower on the same campaign before considering
resume. Preserve the live capture hold. Require fresh download, full Bank
and accounts checks, exact transaction outcomes, both boundary checks,
authenticated readback, publication playback and the matching marker.
After durable landing and retirement, the normal cleanup can retire the
one approved dump under the storage fences. Verify physical cleanup and
retain its compact digest. Never remove failed-attempt files by hand.

## Review the fourth attempt Vote mismatch

The E1000 warmup crossed slot 431984064 on attempt 4. It stopped at the
first transaction of slot 431988464. Mainnet accepted the signed Vote
authorization. The old program returned `InvalidInstructionData`.
The last applied slot was 431988463. Preserve the four production
assignments, both mismatch files, the diagnostic evidence and all original
operation and approval records. A consumed earlier decision cannot
authorize this transition.

1. Require independent operator authority and a fresh physical capacity
   check before stopping the controller. If the attempt cannot fit, only
   separately authorized [diagnostic maintenance](#retire-just-the-diagnostic-account-files)
   can proceed under its own capacity check. Measure again after maintenance.
   Charge a full new acquisition.
   The failed lane's resident bytes give no credit to a disjoint attempt.
   On the original storage plan the simultaneous requirements in bytes
   are 824633720832 floor, 32000000000 guard, 10000000000 staging,
   108260267354 snapshot, 850000000000 cache, 11258356941 indexes
   and 644245094400 output. This totals 2480397439527 bytes, before
   concurrent growth or higher forecasts. Check available blocks as the
   service user on the enrolled volume. A green stage forecast alone
   cannot establish this capacity. Check RAM, topology, IO limits, the
   watchdog and the remaining replay and delivery lease as well.
2. Follow the [Vote qualification](../jetstreamer-node/snapshot-compat/vote/README.md)
   on an isolated build volume. Independently check the signed transaction,
   feature accounts and both Vote probe results. Repeat the loader checks
   against the replacement. Verify the original fourth acquisition's
   identity, header and complete digest. Leave the live capture hold intact.
3. Use the [Vote provenance recipe](../tools/compare-tip/PROVENANCE.md)
   and one new E1000 node override. Preserve every other reader and
   boundary, including the successor. Renew ownership for the new revision
   with no change in authority or reduction in validity. Leave automatic
   repairs disabled and bootstrap handoffs absent.
4. Check GCS enrollment and access, current boot, prior drains, qualified
   limits, ticket budget, protected STATUS predecessor and conditional
   destination before maintenance. With explicit authority, pause, settle
   and cleanly stop the sole follower. Confirm controller registration,
   physical owners and unsettled operations are absent. Keep the campaign
   paused and prevent automatic restart during inspection and review.

```sh
(umask 077 && set -C && "$GS" --state "$STATE" inspect-vote-restore \
  --config "$A4_CONFIG" --sha256 "$A4_CONFIG_SHA" \
  --ticket E1000-A4-d00f437c-46cf-41a1-b368-a450832612fa \
  --replacement "$NEXT_CONFIG" --replacement-sha256 "$NEXT_SHA" > "$OBSERVATION")
```

Review the exact [typed records](src/engine/diagnostic/approval/vote.rs).
Confirm `retry_authorized` is false, the twelve claims are disjoint, the
empty output and both dumps match, and the previous grants are spent.
Do not preallocate attempt 5. Record the separate time of inspection.

* For `generation-supervisor-vote-restore-qualification-v1`, supply the
  common rooted fields from the actual replacement. Include distinct
  `old_vote`, `new_vote`, `independent`, `header` and `transcript` file pins.
  Require `old_error` equal to `InvalidInstructionData`, `new_vote_verified`
  and `independent_agreement` true, `bls_activation_slot` 431568000,
  `vote_v4_activation_slot` 409968000, `compute_units` 36600, and the
  independently verified `transaction_sha256` and `instruction_sha256`.
  Verify the delayed commission activation at 428112000 and Bank test
  results, the prefunding activation at 422928004 and its System Program
  tests, and the pending feature and Bank transition checks for 432000000.
  The header probe alone cannot certify Bank restoration.
* Use `generation-supervisor-vote-restore-approval-v1` with the exact
  observation, stopped generation, original and replacement config pins,
  qualification and same review fields as above. Independently authenticate
  its digest and limit validity to one hour.

```sh
"$GS" --state "$STATE" approve-vote-restore --review "$REVIEW" --sha256 "$REVIEW_SHA"
```

A committed decision stays paused. For an interrupted export, recheck
the exact durable pending decision before using `--finish-binding` on
that same review. A writer generation spent before commit requires a fresh
inspection. Recheck binding, capacity, authentication, ownership and
destination with one compatible paused follower before a separately
authorized resume. A confirmed pressure yield on an operator-reviewed
replay consumes the decision, retains the attempt and enters Attention.
Review it separately before any further attempt. Stop on any ambiguity.
Check applied replay, Bank,
boundaries, readback, public playback, marker, status retirement and durable
landing. Verify physical retirement afterwards, including both distinct
mismatch files and their retained digests. Never manually remove prior
attempt files.

## Review the fifth attempt proof program mismatch

Attempt 5 crossed the Vote failure and stopped in warmup at slot
431998931, entry 1082, transaction 1021. The previous entry applied.
The input counter reached 431998947. No archive data was generated.
The four generic warmup failures exhausted the automatic repair budget.
Keep the closed ticket, its decision against retrying, and the limit of
three. The following procedure requires a separate operator decision.

1. Follow the [proof program qualification](../jetstreamer-node/snapshot-compat/proof/README.md).
   Independently compare the signed transaction with the ledger, the
   historical feature accounts with the restored feature checks, and both
   probe transcripts. Recheck the Vote and loader regressions. Qualify
   the replacement producer, its provenance and reader plan. Preserve
   the E1000-only assignment, all other readers, the existing lease or
   a compatible extension, conditional writes and the live capture hold.
2. Check GCS, the authenticated STATUS predecessor, disk budgets, all
   five attempts and physical drains. With maintenance authority pause
   and cleanly stop the sole follower. Exclude restart and competing
   readers. Preserve all fifteen storage claims and the original evidence.
   Independently verify the complete A5 acquisition digest and run the
   replacement header probe on that same inode. Keep the campaign paused.
3. Capture the observation once into a fresh private file. Its
   `observed_at` is the exit time. Record the inspection time separately.

```sh
(umask 077 && set -C && "$GS" --state "$STATE" inspect-proof-restore \
  --config "$A5_CONFIG" --sha256 "$A5_CONFIG_SHA" \
  --ticket E1000-A5-d8df0644-00ad-4f12-9ca8-77631131979b \
  --replacement "$NEXT_CONFIG" --replacement-sha256 "$NEXT_SHA" > "$OBSERVATION")
```

Review the [exact typed fields](src/engine/diagnostic/approval/proof.rs).
Require `retry_authorized=false`, the same stopped generation and boot,
the original failed ticket and status, and a disjoint GCS attempt 6.

* Use `generation-supervisor-proof-restore-qualification-v1` with distinct
  file pins for the header, test transcript, independent evidence and both
  probes. Verify the old InvalidInstructionData result, successful new
  execution at 2600 compute units, disable slot 347760000 and reactivation
  slot 424224000. Require at least 440 passing tests, clean exit and full
  drain. Only a fresh replay can verify the restored Bank.
* Bind the original and replacement configurations, exact observation,
  qualification, campaign, boot, generation, epoch and ticket in a
  `generation-supervisor-proof-restore-approval-v1` review. Require
  `one_time_handback=true`, independently authenticate the review digest
  and limit its validity to one hour.

```sh
"$GS" --state "$STATE" approve-proof-restore --review "$REVIEW" --sha256 "$REVIEW_SHA"
```

This records a separate disposition, preserves the failed attempt and
prepares one replacement. It leaves the follower stopped. Use
`--finish-binding` only after confirming an interrupted export of that
exact committed decision. A writer generation spent before commit
requires a fresh inspection.

### Retire disposable A5 account files if needed

The replacement must acquire and restore its own snapshot. Verify that
nothing depends on the old accounts or indexes before authorizing any
removal. Hold exclusive maintenance custody across inventory and review.
The inventory takes the writer lease and advances the generation.

```sh
(umask 077 && set -C && "$GS" --state "$STATE" plan-proof-cache \
  --review "$REVIEW" --sha256 "$REVIEW_SHA" > "$PLAN")
```

Independently check the [inventory and cursor](src/engine/diagnostic/approval/proof/accounts.rs).
Count each inode once. Check all hard links, mounts, users and open
descriptors, including privileged readers. Only the A5 account files in
`scratch/accounts-run`, its `run` and bootstrap snapshot directories, and
numeric indexes and `accounts_index_restart` in `scratch/accounts-index`
are eligible. Keep all directories, snapshot inputs, Bank metadata, links
to the account directory, loader markers, output, compact indexes,
STATUS and diagnostic evidence. No storage claim is released.

The separate `generation-supervisor-proof-cache-approval-v1` document
must contain the complete `plan`, `issued_at` and `valid_until` in Unix
seconds at most one hour apart, and both
`remove_only_disposable_accounts_and_indexes` and
`retain_snapshot_bank_output_and_evidence` set to true. Verify its digest
independently. No other writer may advance the reviewed generation.

```sh
"$GS" --state "$STATE" retire-proof-cache \
  --approval "$CACHE_APPROVAL" --sha256 "$CACHE_APPROVAL_SHA"
```

On interruption keep the controller stopped. Inspect the durable cursor
and original inventory before requesting a new plan and approval under
the same boot and current ownership. Recovery checks the surviving files
against the recorded removal order. Never clear the cursor manually.

Verify the final event, zero remaining names, unchanged retained files,
actual free blocks and process drain. Require at least 2480397439527 bytes
free on the original plan for a cold start, plus any concurrent growth or
higher forecast. Give no credit for planned removals. Recheck GCS, lease,
binding, resources and authenticated inventory with a single paused
follower before separately authorizing resume. Check replay through the
failed transaction and epoch boundary, then require full verification,
authenticated readback, playback, canonical marker, status retirement,
durable landing and physical cleanup.

## Recover the sixth attempt after a missing guardian receipt

This procedure applies only to generation 24 operation
`89e76161-9118-4537-a51e-b5f8e7b025ee`. The last progress record shows
slot 432005087 applied, input 432005093 and 6405262 transactions. The kernel
killed producer PID 1653665 in the 196 GiB scope. PID 1 recorded `oom-kill`.
The guardian exit is unknown. Keep the lost effect and held Attention state
for inspection. Never create a result, drain or ticket to fill the gap.
The partial JET cannot resume or enter delivery.

### Check the stopped campaign and proposed replacement

With maintenance authority, pause the sole follower, settle all effects and
STATUS writes, stop it cleanly and prevent restart. Use the original account
(UID 1000, GID 1001), campaign and boot. Confirm the controller registration,
A6 processes and cgroup are gone. Exclude open tickets, live capture and
competing readers.
Keep the original pending replay grant, all 18 claims and the authenticated
A6 STATUS. Check personal GCS access, zero failures and expired backoff.
Preserve the exact [operation files and output](src/engine/interruption/incident.rs),
including the empty `run.lock`. Check the installed process census helper.

Prepare a separate config for revision
`4684f7dd2b3e1486f1e124da8c9b31e72011ebcc`. Update the E1000 node
and reader overrides and the ownership pin. Set `limits.ram_per_lane` to
309237645312 bytes (288 GiB). Leave all other fields unchanged.
Preserve every reader boundary. Change only
`provenance_sha256` in the E1000 expectation and update its plan reference.
Keep ordinary GCS acquisition, automatic repairs disabled and the live
capture hold. Renew the same authority without shortening its validity.
Allow at least Warmup plus LocalChecks plus 14900 seconds at approval.

Run these read-only checks in order. Stop on any refusal. Require one
qualified assignment, no preview and `retry_authorized=false` in the
complete observation. Use a fresh private file for each inspection.

```sh
"$GS" --state "$STATE" check-inputs --template "$NEXT_CONFIG" --epoch 1000
"$GS" --state "$STATE" check --config "$A6_CONFIG" --sha256 "$A6_CONFIG_SHA"
"$GS" --state "$STATE" check --config "$NEXT_CONFIG" --sha256 "$NEXT_SHA"
(umask 077 && set -C && "$GS" --state "$STATE" inspect-interruption \
  --config "$A6_CONFIG" --sha256 "$A6_CONFIG_SHA" \
  --replacement "$NEXT_CONFIG" --replacement-sha256 "$NEXT_SHA" > "$OBSERVATION")
```

### Approve one fresh A7 attempt

Use the [typed review and exact hashes](src/engine/interruption/decision.rs).
Each file pin has `path` and `sha256`. Use canonical absolute paths, single
links, no group or other write access, lowercase digests and documents at
most 16 MiB. Independently authenticate each approval digest. Each review
or removal approval needs Unix seconds `issued_at` and `valid_until`, with
at most one hour of validity.

* For `kernel_and_pid1`, pin a `generation-supervisor-a6-kernel-review-v1`
  record. Match `boot`, `operation`, `invocation`, `victim`, `memory_max_bytes`,
  `kernel_oom_unix_ms`, `pid1_result` and `pid1_failed_unix_ms` to
  `check_cause`. Set `guardian_exit_known=false`. Verify the underlying
  kernel and PID 1 records independently and include their `journal` pin.
* For `qualification`, pin a `generation-supervisor-a7-qualification-v1`
  record with the observation's exact `replacement`, `epoch=1000`,
  `runtime_revision` above and the original `snapshot_sha256`,
  `snapshot_slot=431981560`, `snapshot_bytes=108260267354` and string
  `snapshot_generation` of `1783867713260395`. Require `flush_slots=1024`,
  `clean_slots=4096`, `test_count` at least 449, `maintenance_tests=5`,
  `memory_tests=3`, `exit=0`, `production=false` and true values for
  `tests_passed`, `heap_stats`, `rooted_runtime_verified` and `physically_drained`.
  Pin the build JSON as `transcript` (448 unit tests and one archive test)
  and the 516-byte `a7-reader-in.json` recipe separately as `provenance`.
  Set `replacement.provenance_sha256` to the digest printed by
  `tip-provenance`. The transcript also pins the output file including
  its final newline. Check these three values separately.

  | Value | SHA-256 |
  | --- | --- |
  | `provenance.sha256` for `a7-reader-in.json` | `3fbc8ffdd15c1604b4d3e8a0f4c47d04f4b19bd8279f1844f25913d500863515` |
  | `replacement.provenance_sha256` for the encoded provenance | `25d481549ad4bad90d2825067a95a0d98a8a4b94c90cefc1d50a526476f04328` |
  | `logs["a7-reader-out"]` for the one-line file | `714ad9cd0c49c03a3d71fa4045823a94882bc39aca7737a9408e5eefab163180` |

* Set `schema` to `generation-supervisor-e1000-interruption-review-v1`.
  Include both pins above, the `original` and `replacement` config pins,
  full `observation`, validity window, `one_time_handback=true` and
  `retain_all_artifacts=true`.

```sh
"$GS" --state "$STATE" approve-interruption --review "$REVIEW" --sha256 "$REVIEW_SHA"
```

Verify `interruption_reviewed` followed by `restore_binding_complete`.
The campaign stays paused in Reconcile. The decision preserves the original
failure and permits one disjoint A7 acquisition. If a writer advanced the
generation before commit, inspect again and get a fresh review. After
commit, use the same command with `--finish-binding` only for that exact
pending binding. Never repeat the decision.

### Retire A6 account files before the partial JET

Keep the follower stopped and A7 unallocated. Place each plan in a fresh
private file. Both planning commands take the writer lease, advance the
generation and record an event without deleting files. Allow Warmup plus
3725 seconds of remaining ownership before each initial plan and removal.
Keep other writers out until the corresponding retirement finishes.

```sh
(umask 077 && set -C && "$GS" --state "$STATE" plan-interrupted-cache \
  --review "$REVIEW" --sha256 "$REVIEW_SHA" > "$CACHE_PLAN")
```

Check every inode, alias, mount and reader. Limit the plan to A6 account
files in `scratch/accounts-run`, `run` and `snapshot/431981560` beneath it,
plus numeric indexes and `accounts_index_restart` in `scratch/accounts-index`.
Preserve all directories including the empty `.tmpvcDGYq`, Bank, loader
records, snapshot and output. Use schema
`generation-supervisor-interrupted-cache-approval-v1`, the entire `plan`,
validity window, `remove_only_disposable_accounts_and_indexes=true` and
`retain_snapshot_bank_output_and_evidence=true`.

```sh
"$GS" --state "$STATE" retire-interrupted-cache \
  --approval "$CACHE_APPROVAL" --sha256 "$CACHE_APPROVAL_SHA"
```

Require `interrupted_accounts_removed`, zero remaining target names and
unchanged retained files. Check actual free blocks. Only then plan the JET
removal using the original interruption review.

```sh
(umask 077 && set -C && "$GS" --state "$STATE" plan-interrupted-output \
  --review "$REVIEW" --sha256 "$REVIEW_SHA" > "$OUTPUT_PLAN")
```

Check `epoch-1000.jet`, inode 191046183, length 2391808853 and allocation
2391814144 bytes. The earlier STATUS reports 2203045649 bytes. Keep it
intact. Verify `genesis.bin` and all three compact indexes. Use schema
`generation-supervisor-interrupted-output-approval-v1`, the complete
`plan`, validity window and true values for `no_safe_resume`,
`remove_only_interrupted_partial_jet` and
`retain_genesis_directories_snapshot_cache_and_evidence`.

```sh
"$GS" --state "$STATE" retire-interrupted-output \
  --approval "$OUTPUT_APPROVAL" --sha256 "$OUTPUT_APPROVAL_SHA"
```

Require `interrupted_output_removed`, `verified_absent=true`,
`directory_synced=true` and the exact remaining tree. Neither removal
releases an artifact claim, retires STATUS or starts replay.

If either removal stops, keep the controller down. Check the cursor in
`interrupted-cache:1000:6` or intent in `interrupted-output:1000:6` against
the events. Replan only the unfinished step under valid ownership and
obtain a new approval. Recovery verifies the surviving account files in
removal order. Only a matching prior output intent can explain a missing
JET after unlink. Never edit the journals or remove files manually.

Measure available blocks again as the service user. Require the full
2480397439527-byte cold start budget above, plus concurrent growth and
any higher forecast. Check the 288 GiB lane plus host reserve, CPU, IO,
watchdog, GCS and remaining lease. Verify one paused follower on the same
campaign before separately authorizing resume. Check the conditional
A6 to A7 STATUS transition, full replay, authenticated readback, public
playback, marker, STATUS retirement, landing and physical cleanup.

### Conditional A4 production scratch retirement

If the measured free blocks after both A6 cleanups still fall short of
the cold budget, keep the controller stopped. Use this procedure only
with separate maintenance authority for the A4 production cache. Keep
the same campaign, pending A7 grant, live ownership, original A6 review
and 18 protected claims. The historical A4 vote review is spent.

```sh
(umask 077 && set -C && "$GS" --state "$STATE" plan-vote-cache \
  --review "$REVIEW" --sha256 "$REVIEW_SHA" > "$VOTE_PLAN")
```

This inventory advances the writer generation. Verify production operation
`91660a75-b983-4acb-9d1d-ea62278a937b`, its failed guardian result, drain
and vote mismatch. Check the original empty JET, snapshot, Bank and compact
indexes. Require the exact cache `a04a27b2-60a9-4826-86a7-e321bd4f58c2`,
inode 177471513. Keep the diagnostic workspace outside this procedure.

Independently check the inventory under the same account and index rules
as A6. Require a new `generation-supervisor-vote-cache-approval-v1`
document with its entire `generation-supervisor-vote-cache-plan-v1` plan,
the one-hour maximum window and both account-only approval flags.

```sh
"$GS" --state "$STATE" retire-vote-cache \
  --approval "$VOTE_APPROVAL" --sha256 "$VOTE_APPROVAL_SHA"
```

Check `vote_accounts_removed`, the terminal cursor at `vote-cache:1000:4`,
zero remaining target names, physical drain and measured free bytes. On
interruption, keep the service down and use the same controller version
to replan the surviving suffix under new approval. Never start a release
that cannot check this journal. Recheck the full cold budget and every
other admission condition before considering a paused start.

### Later failures and memory diagnostics

[Automatic cleanup](src/engine/retirement/automatic.rs) requires a local,
managed, system-scoped modern replay enrolled as `nonresumable_replay`.
For this E1000 campaign it starts at A7 and generation 25. It excludes
diagnostics, imports, audits, bootstrap handoffs, trace senders, private
tails and delivery. Require an applied slot in Generate before the epoch's
last slot, a nonempty partial JET and physical drain of all three processes
and their cgroup. A closed guardian must confirm a nonzero engine exit,
memory safety stop or memory-limit failure with an OOM kill. Without a
receipt, the controller must capture PID 1's `oom-kill` for the exact
invocation while the failed unit is still loaded. That lane stays held.

The running, unpaused controller rechecks exclusive ownership, intake,
publication, the original claims and reader absence. It records
`failed_replay_cleanup_queued`, `failed_replay_removing` and
`failed_replay_cleaned`. Check `discard-replay:<epoch>:<attempt>` and
`gate:replay_cleanup:<epoch>` on refusal. The sweep removes disposable
accounts and indexes first, then only the partial JET. It grants no retry
or space credit. Measure actual free space after completion.

For E1000 and E1001 inspect local `replay_memory` events by operation,
invocation and child. Compare cgroup counters with `ROOTED_MEMORY_V1`
samples around root, flush, clean and shrink. The rolling history holds
16 points. Check `missing` for gaps. Producer samples are diagnostic only.
The [guardian](src/executor/memory_guard.rs) checks `memory.max` and stops
the replay group when `anon + shmem + kernel` reaches the limit minus
8 GiB (280 GiB for A7). Ordinary file cache alone cannot trigger this
threshold. Confirm a guardian stop with `memory_stop`, matching child,
SIGKILL and zero cgroup OOM kills. Missing counters cannot prove that stop.
