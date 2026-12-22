# Tend delivery and storage with generation-supervisor

Let the coordinator own inventory, public progress, delivery retries and storage.
Keep one writer for each epoch across all hosts. Leave healthy guardians running.
A second uploader, status timer or cleanup script can race the coordinator's journal.

## Read the existing campaign first

Set `GS` to the installed binary, `STATE` to the original state directory and `N` to the
numeric epoch. Use the service account. Source paths below start at `generation-supervisor/`.
Keep the evidence output private. These commands read the coordinator's records.

```sh
"$GS" --state "$STATE" doctor
"$GS" --state "$STATE" routes
"$GS" --state "$STATE" explain --epoch "$N" --evidence
"$GS" --state "$STATE" explain-storage
"$GS" --state "$STATE" disk-inventory
```

- Check campaign, node, controller generation, `binding_valid`, `execution_release_current`,
  expiry, `assigned`, pause and drain. Verify external writer handoff and credential fencing.
  The signed-in service needs the enrolled account and bucket in `HORIZON_S3_ENDPOINT`,
  plus `HORIZON_ACCESS_KEY_ID` and `HORIZON_SECRET_ACCESS_KEY`. Match the exact URL from
  `Destination::endpoint` in `src/r2.rs`. Keep values out of logs, commands and handoffs.
  Use `PUBLIC_ORIGIN` for anonymous playback of `epoch-N.jet`.
- Record the epoch's inventory, phase, reason, held flag, attempt, operation UUID, owner
  invocation and artifact IDs. Match these to `explain-storage` by ID and creator.
  Record which gate failed and what observation or repair can clear it.
- Read `inventory_at`, `next_report`, `gate:publication`, `gate:statuses` and
  `status_failures` together. In `src/engine.rs`, `refresh` brackets
  signed inventory of the whole campaign with an owner census. `finish_cycle` coordinates
  its status audit. Admission needs both on the same observation, under 1,800 seconds old.
  Let the controller handle phase changes between observations. `control recheck`
  targets lane agents. The next routine R2 check stays on its existing schedule.

## Decide what the remote observation proves

`src/r2/live.rs` uses signed archive HEAD, checksum GET and repeat HEAD, then reads
status separately. Treat denied, timed-out, partial or changing observations as unresolved.
For access failures, check the service's credential source, enrolled endpoint and operation
permissions. Successful reads alone cannot establish multipart or conditional write access.

| Authenticated inventory | Coordinator action |
| --- | --- |
| `missing` | Allow normal planning only with a clear claim, status and upload history. A lost previously verified pair requires investigation. |
| `archive-only` | Preserve the staged object. Recheck its length, SHA metadata, ETag and original multipart proof before supervised continuation. |
| `sidecar-only`, `invalid-sidecar`, `metadata-mismatch` | Hold the epoch. Preserve both observations and compare original receipts and identities. |
| `ready-pair` | An idle, unheld `ReadyPair` or `Reconcile` row can satisfy existing inventory. A new local landing and local removal each require separate evidence. |

See `src/state.rs` (`Epoch::delivery_complete`) and `src/r2/inventory.rs` (`Pair::classify`).
Never overwrite or delete canonical archives or checksums during tending. For a confirmed
bucket or index checksum alert, use `r2-handoff --epoch "$N"` on the affected archive to
obtain a read-only investigation brief. Preserve the listed ranges, ETag and evidence.

## Trace a delivery through acceptance

1. Confirm the sealed producer archive, current-reader plan and qualification, executable
   digests, features and compared source paths against `origin/account-updates`. Repair
   SSH fetch or evidence access and requalify changed inputs. Keep private reader scratch
   and staging capacity for each active delivery. Distinct exclusive epochs can run in parallel.
2. Follow `$STATE/ops/<uuid>/delivery/plan.json`. The coordinator binds the attempt,
   generation, uploader, reader, destination, local length and digest, and any staged ETag.
   The guardian runs the approved single-epoch `sync` or `verify` recipe under locks.
3. Check local full PoH verification and full plugin playback before upload. For new uploads
   follow `create-intent`, `upload-id`, numbered part acknowledgements and `complete-intent`.
   `staged` records the remote identity. `bytes-verified` records authenticated whole-object
   readback. `playback-verified` requires playback from the public origin with the same
   counters and stream digest across all 432,000 slots, including skips.
4. After local source revalidation, the final publication write creates
   `epoch-N.jet.sha256` conditionally. Its body is the lowercase archive SHA-256,
   two spaces, `epoch-N.jet` and one LF. Check `marker-observed.json` and
   `$STATE/ops/<uuid>/receipts/epoch-N.r2.json` with the linked reader reports.
5. The guardian rechecks the local hash, multipart identity and reader evidence between
   matching signed pair observations. Confirm `delivery/landing.json`, successful
   `result.json`, physical `drain.json` and the controller's `Landed` row. A visible
   checksum or a finished progress bar alone leaves acceptance open.

After interruption retain all operation directories for this attempt. Reattach the same
campaign. See `src/engine.rs` (`author`, `finished`), `src/r2/journal.rs` (`SupervisorPlan`)
and `src/r2/promotion.rs` (`verify_with_composite`). Check every predecessor.
A retry gets a fresh UUID. Staged retries preserve part boundaries. A matching ready pair
with proven upload and commit intent can take the verification-only path. For ambiguous
creates, changed parts, missing events or competing intents, preserve the original upload
and fence for review. Never clear or replay requests by hand.
See [publishing and recovery](../../../../generation-supervisor/README-publishing.md).

## Resolve public status failures

- `epoch-N.epoch-status.json` carries measured JET bytes, elapsed and remaining
  milliseconds, UTC sample time and phase. `src/r2/report.rs` derives `verification`,
  `replay`, `upload` or `readback` from a matched worker, forecast and delivery events.
  A private diagnostic needs actual slot progress. Its status grants no production credit.
- For amber `R2!`, check the affected epoch in `status_failures`. Match
  `$STATE/status/<uuid>/request.json` to the intent, prior owned receipt and readback.
  Preserve `delivery/status-pending`. It prevents marker commit across an uncertain write.
  Creation uses `If-None-Match: *`. Replacement and retirement bind prior bytes and
  strong ETag via `If-Match`. Check authenticated readback. On conflict, identify the writer.
- Let `src/r2/mutation.rs` reconcile lost replies. A qualifying uncertain replacement
  permits one retry. Only confirmed HTTP 429 on a conditional replacement permits repeated
  retries with backoff from 30 to 900 seconds. Preserve retry records. A reviewed upgrade
  may supply `run --follow --review-status-request <request.json SHA-256>` to the immediate
  successor under the same binding. Check `retry_source` and `retry_evidence` first.
- Normal retirement needs a verified landing and a fresh matching pair. Confirm removal
  through authenticated absence. Pausing admissions still permits ordinary reconciliation.
  `src/engine/takeover.rs` separately restricts orphan removal to fresh inventory and idle,
  exclusively assigned active intake with pause and drain clear. Check pending writes,
  repair tickets and handoffs before treating a status as abandoned.

## Distinguish landing, physical cleanup and compaction

1. If cleanup stalls, check `gate:retirement:N`, storage `reason`, outstanding consumers,
   pending effects and status retirement. Verify the matching privileged census helper
   `/usr/local/libexec/generation-supervisor-census` can inspect all host processes and
   mounts. Restore helper access or resolve the specific open reference.
   The controller gives eligible output priority and backs off a refusal for 60 seconds.
2. Prove **both** edges. `src/engine/landing_links.rs` checks the reader's pinned finalized
   `getBlocks` and `getBlock` request/response pairs. Check the opening 1,024 slots and
   the 1,024 slots on each side of the next boundary. Link produced blocks across skips by
   parent slot, previous hash and consecutive height. A skipped tail needs the v2 successor.
   For a missing edge, `src/engine/landed.rs` (`verified_links_with`) can use a matching
   qualified peer with fresh inventory. Compare the earlier terminal slot and hash to
   the next parent slot and hash. A conflicting qualified neighbor vetoes cleanup.
   Use `explain-private-tail --epoch "$N"` for the separately bound private cohort.
3. Under lock, the controller rechecks the registered producer and manifest, signed pair,
   absent status and no consumers. `src/storage.rs` journals `Removing`, syncs the parent
   and confirms absence before `Removed`. An interrupted removal must revalidate the
   remainder. Keep unexpected files and reappearing paths for investigation.
4. Track **each earlier attempt** by its original artifact IDs, failed order, drain and
   supersession proof. A verified replay retry can release a drained numeric cache while
   preserving snapshot and output. A pressure yield preserves partial output for recovery
   and restarts from source. See `src/engine/retirement.rs` for the distinct failure rules.
   Once the replacement output is `Removed`, `src/engine/landed/superseded.rs` checks
   old orders and outstanding users. Look for `superseded_retired` for each removal.
   Never sweep by epoch name.
5. `src/engine/landed/finish.rs` records `local_cleanup_complete` after registered storage,
   eligible operation files, diagnostics, reader run and agent home clear. Earlier delivery
   journals can still protect multipart history. For `unretired operation`, preserve the
   UUID and report the blocker. `src/engine/landed/compact.rs` rechecks absence and identity,
   keeps pair and edge fingerprints and statistics, and expires detailed evidence.
   Look for `Verified on R2 and retired locally` after compaction.

For each verified landing, reconcile every registered root and known earlier workspace
with an actual filesystem check. Include hidden files, failed attempts and still-open
deleted files. Account for shared inodes once by device and inode. Record the exact
paths, allocated bytes before removal (`st_blocks * 512` on Linux), confirmed absences,
later free-space sample and exceptions for retained dependencies or compact proofs.
Separate logical growth and concurrent writes from reclaimed allocation. When a before
measurement is missing, report unknown. A positive free-space delta does not identify
the files responsible. Fix a recurring cleanup omission in the coordinator with a
regression test. Do not bypass an unresolved owner or remove unregistered data by hand.

## Rotate closed inputs through managed scratch

Use `routes` to check `scratch`, `scratch_path`, `execution_release_current` and
`storage_mode.blockers`. Production scratch requires the approved `scratch_cleanup_prefix`.
New shared sets use `generation-supervisor-scratch/epoch-N/<set-uuid>/` in the production
bucket. Keep prior mappings intact. Back up state privately with `backup --out` to a
fresh absolute path outside both roots. Retain a current backup containing the encryption
key after first use, and preserve operation files separately. Protect all handoff tickets.
An earlier backup can lack the key.

- Review `storage_plan`, `last_storage_choice`, `storage_overlap_bytes` and
  `after_reserves_bytes`. Protect imminent inputs. Budget active writer growth, staging,
  the full restored copy and time for transfers and cleanup. `candidate_bytes_before_census`
  is an estimate. Count relief only after eviction and a fresh filesystem measurement.
  `measured_free` is the available space observed after removal. Use the current free
  space for the next admission, without adding those bytes again.
- Follow the artifact ID and `scratch_set` through `explain-storage`. Require a closed,
  restartable tree with no live users. The coordinator tests conditional cleanup on a
  disposable key, uploads encrypted volumes and the manifest, and verifies full readback.
  `Parked` still holds local bytes. `RemoteOnly` follows confirmed local eviction.
  Preserve the same keys, state, roots and journal across interruptions.
- For a return, verify `Restoring`, private staging, no-replace installation and
  `Restored`. Keep the installation pinned through consumer acceptance. Only then may
  the coordinator journal deletion of each exact restored version, check its ETag,
  delete conditionally, confirm authenticated absence and clear the manifest last.
  Wait for `Cleared` and the consumer handoff before reuse.
- If a key is absent without prior delete intent, the identity changed, or a restore
  conflicts with an existing path, preserve both sides and resolve the specific blocker.
  Never recreate the target or sweep a prefix. See `src/storage/manage.rs` (`rotate`),
  `src/storage/scratch.rs` (`accept_restore`, `cleanup`) and the
  [storage guide](../../../../generation-supervisor/README-storage.md).
