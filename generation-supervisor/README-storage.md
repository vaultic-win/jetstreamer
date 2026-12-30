# Storage operations

The supervisor tracks each artifact by UUID. New attempts use the campaign’s private artifact root. A separately released input from an imported lane stays at its original path until verified eviction. Keep the SQLite journal, proofs and backups on durable storage **outside** both trees. Losing the journal can make scratch data unrecoverable. Keep an independently restorable copy of state using `backup` and protect it like the original.

## Inspect allocations and cleanup

Open **Storage** in the monitor or read the latest persisted scan. To scan immediately, add `--scan` to the command below.

```sh
generation-supervisor --state "$HOME/.jetstreamer-private/generation-supervisor/foundation" disk-inventory
```

The running controller refreshes the scan every five minutes. A scan walks the campaign state and artifact roots, including hidden files, operation receipts, agent homes, restore staging, repair repositories and every diagnostic in the effect journal. It counts allocated blocks once per inode, skips symlink targets and refuses mount crossings. An unreadable or changing tree can produce a partial report. The monitor warns after 15 minutes. The scan is observational. Available space comes from the filesystem. For imported lanes at external paths use `explain-storage`. Other campaigns, operator backups and external builds are outside the two scanned roots.

The dashboard groups registered cache, JET files, snapshots, diagnostics, ledger files, and remaining state and jobs under **Coordinator**. Active JET files are counted separately even while inside the cache. Diagnostic runs include their own private ledger, state and snapshot copies. **Other** is the residual used space, including unassigned trees, unrelated files and filesystem overhead. **Free** is space available to the current user. The chart excludes campaign state on another filesystem. These categories describe space usage and grant no cleanup authority.

| Entry | Cleanup rule |
| --- | --- |
| Agent workspace | Clear idle contents under the epoch lock, preserve leased jobs, chat, resume metadata and one handover. |
| Repair repository | Create one independent depth-one checkout for the trial. Keep its diff and test evidence in SQLite. Retire the checkout after its scope drains and the host census clears. |
| New diagnostic | Admit only with an empty epoch slot. Bind the new directory to the operation before copying. After drain, verify the result, journal, creation record, ownership, mount and no-consumer census. |
| Pending removal | Record intent in SQLite before unlinking. Retry against the same directory identity, sync the parent, confirm absence, then record retirement. A crash after removal resumes at the absence check. |
| Superseded flat diagnostic | Remove the whole retired copy once a recorded replacement has started or the original attempt has been superseded and its ticket closed. Verify the original drain, directory lifetime, private snapshot and lack of users first. |
| Other legacy hold, unconfirmed, orphan or reappeared | Keep visible for investigation. A filename, age or lack of a matching record cannot authorize deletion. |
| Storage artifact or restore staging | Resolve through the existing storage journal and its verification and consumer gates. |
| Closed operations and agent sessions | Keep them across rounds until the epoch lands. Move required receipts to SQLite, retire drained operation directories and clear the private agent home once no repair can still use it. |
| Delivered epoch | Recheck the exact marker, remote archive and boundaries, then remove the registered output and superseded local attempts. Confirm physical cleanup separately from delivery. |

### After a verified landing

The first available maintenance turn handles the archive. The controller requires a committed delivery, authenticated whole-object readback, full and plugin verification, both boundary proofs, the matching R2 marker and retirement of the owned status object. It checks the current R2 identity again under the local mutation lock. A peer conflict, unreadable evidence, live owner or changed output blocks deletion.

The controller follows the storage journal through removal of snapshots, caches and superseded attempts. It temporarily stages the signed status history, guardian receipts, delivery receipt and five reader documents in the private database during physical cleanup. The original path and byte digest remain binding when a neighbor checks the delivery. Any surviving loose copy must match. Shared reader binaries, plans and independent boundary inputs remain in use. Earlier delivery journals with unresolved multipart ownership stay protected.

The controller releases its storage locks after each successful superseded attempt. It rebuilds the queue from surviving records and checks the landing again on the next pass. A blocked attempt still allows one later attempt to finish in that pass. The controller records the first refusal and retries after a minute.

A long scan can leave the pending inventory too old for a status audit. After recording the refusal the controller reserves up to two turns before more maintenance, one to refresh the inventory and another if it needs fresh worker samples to audit it. Failed inventory requests keep their normal retry interval.

The physical cleanup pass retires disposable operation files, reader output, agent history, diagnostics and empty epoch directories. It only removes registered trees and never recursively clears unknown files in the artifact parent. A crash resumes from the recorded identities. A successful `local_cleanup_complete` event records physical completion for that landing. Inspect `gate:retirement:<epoch>` for a refusal.

After physical cleanup the controller checks the marker, object identity, boundaries and status absence again. A single transaction replaces the landing proof with a completion record and discards its per-epoch events, agent conversations, attempts, measurements, status documents and storage journals. Compact fingerprints of the verified pair and both boundary links detect replacement and conflicting neighbors. They confer no permission to publish or delete. Any interruption leaves either the original records for retry or the completed entry. A live consumer, unresolved transfer, corruption alert or unconfirmed removal prevents compaction.

The latest campaign inventory and plan still cover the whole assigned range. A successful reporting cycle expires superseded inventory snapshots. Each new plan keeps the preceding forecast totals and drops the lane details. The controller converts older forecasts in batches of up to 256. SQLite reuses freed pages. Shared locks, execution configuration and operator-created backups have separate lifetimes.

The executing repair controller reconciles eligible scratch on startup and every minute. Pause, drain, expired authority and disputed ownership prevent new cleanup. A refusal stays visible until a successful pass. A blocked scoped diagnostic prevents another disposable copy in that epoch. Old flat diagnostic paths remain bound to their original orders and lack the new creation receipt. The sweep can release them only with the separate supersession evidence above. It preserves the original failed attempt, inputs and operation records. A manual deletion without a retirement record shows up as missing.

## Local setup

Run the controller as the operator who owns the campaign and the personal gcloud login. Use a Linux host with local locking, SQLite WAL and full sync support, `/proc`, `openat2` and no-replace rename. Use absolute paths without symlinks. Keep the state and artifact roots separate, operator-owned and mode 0700. Keep other writers, nested mount points and unrelated files out of the artifact root. Retain the same node name, directory, device and mount identity across restarts.

For example, initialize a paused campaign and inspect its recorded storage without connecting to R2.

```sh
generation-supervisor --state /srv/campaign/state init --range 201-300 --node dev-temp06 --artifacts /srv/campaign/work
generation-supervisor --state /srv/campaign/state explain-storage
generation-supervisor --state /srv/campaign/state status
```

The **Storage** tab in `tui` also includes the separate repair repository registry. Select a row and press Enter to see its ID, blockers, dependence on other jobs, and any linked scratch set. Use `explain-storage --node gs-repair-<campaign-uuid>` with the actual node name for the repair registry alone. `doctor` shows controller gates. The storage collector runs in execution mode or under a storage-only release. Opening the TUI or running the read-only controller does not start a transfer or retirement.

### Process census

For an unprivileged operator, `setup`, `check` and `run` warn on stderr when the fixed helper is missing or its installation fails the ownership, link or permission checks. This local metadata check leaves replay admission unchanged. Verify the installed build and the service's sudo policy separately. Each retirement still requires a fresh process census.

The collector checks open descriptors, executable and working directories, memory maps, command lines and mount references before retiring files. An unprivileged operator needs a separately installed read-only census helper with visibility into **all** host processes. Use the host PID and mount namespaces. A container with a partial process view cannot establish host-wide safety.

Build and review the helper from the same pinned checkout. An administrator can install the reviewed binary as follows. Confirm the binary digest against the reviewed build and ensure every directory in its installed path is owned by root and protected from group and other writes.

```sh
cargo build --locked --release --bin generation-supervisor-census
install -o root -g root -m 0555 target/release/generation-supervisor-census /usr/local/libexec/generation-supervisor-census
```

Use the actual Cargo target directory if overridden. Install a fresh, single-link regular file. With `visudo`, grant only this exact no-argument command to the local operator. Replace `operator` with the local account name.

```sudoers
operator ALL=(root) NOPASSWD: /usr/local/libexec/generation-supervisor-census ""
```

The supervisor invokes `/usr/bin/sudo -n` with this fixed path. The helper accepts one bounded JSON request over stdin. It verifies the caller’s ownership from `SUDO_UID`, derives the inode set itself, and returns only `unreferenced-v1` or a failure. It cannot remove files. An unreadable process, changed tree, missing helper or denied command protects the copy. Resolve the blocker and let the collector retry. Do not grant the supervisor or the repair worker a general root shell.

**Upgrade the installed helper with the controller.** Older helpers only understand managed artifact UUIDs. Portable inputs use a separate `lane_v1` request with a canonical parent, child name and expected directory identity. An older helper will refuse it even when the controller builds successfully. Reinstall the reviewed helper at the same fixed path with the ownership and mode above. The sudoers grant stays unchanged. The controller's `--sudo-read` option for imported process identity checks does not install or replace the helper.

### Agave replay caches

Agave restores a snapshot using hardlinks between the unpacked account files, the snapshot directory and the run directory. It also creates a single directory symlink and may link the snapshot metadata. After a successful managed replay, the supervisor checks the producing order, physical drain and the saved archive receipt before reducing these aliases. A separate `agave_v1` census request binds the private cache UUID, directory identity, exact bootstrap name and slot. Use the matching census helper for this request.

The controller keeps one regular file per inode and leaves independent copies alone. A foreign link, changed member, extra consumer or failed census blocks the reduction. The ordinary storage checks still apply to the resulting tree. A crash during reduction leaves the survivor in place and requires a fresh review of the remaining names. This path never operates on live capture, failed attempts, input snapshots or output archives.

Two recovery paths use separate evidence. The [E1000 restore procedure](E1000-restore.md)
allows an operator to retire the account files and indexes from a spent private
diagnostic while the campaign is paused and stopped. This requires the matching
`diagnostic_agave_v1` census helper. Both failed production attempts keep their
original storage claims. After a verified landing the controller checks each
superseded Agave order, its own drain and cache layout before retiring its files.
The same landing check protects the remaining private workspace.

## R2 scratch in the production bucket

The execution template selects `"scratch": "production"`. The supervisor uses the existing authenticated R2 destination and login. New sets use one shared epoch namespace. For example, a parked snapshot for epoch 259 uses

```
s3://solana-archive-with-accounts-data/generation-supervisor-scratch/epoch-259/<set-uuid>/
```

Use `generation-supervisor-scratch/` as the shared release prefix. Older node-scoped releases and sets retain their original paths until restored and cleaned up. Check `routes` for `scratch_bucket`, `scratch_prefix` and `scratch_path`. The target is visible before activation. `scratch` and `execution_release_current` distinguish configuration from authority. The approved release must explicitly include the derived `scratch_cleanup_prefix`, including its trailing slash. The disabled scaffold from `release-template` fills this field automatically. Approving it allows parking, testing conditional cleanup on a disposable key, and removing this campaign's exact restored versions. To disable scratch, use `"scratch": null` and omit the release field. Older configs without scratch remain disabled.

The controller signs HTTPS requests with the same `HORIZON_S3_ENDPOINT`, `HORIZON_ACCESS_KEY_ID` and `HORIZON_SECRET_ACCESS_KEY` used for the enrolled destination. It needs no additional credentials, marker object, mount or bucket. An object key must be under the exact epoch directory or disposable probe directory, followed by a random set UUID and an immutable blob or manifest name with its SHA-256. Scratch requests cannot address a canonical archive, checksum, status or legacy holding key. No list-and-delete operation exists.

The production bucket has a public reader. The controller encrypts each chunk and manifest using AES-256-GCM with a fresh random nonce. Each epoch set has its own derived key. Authentication binds the account, bucket, codec, exact object key and plaintext length. Legacy encrypted sets also bind their original node and campaign. Object names and sizes can still be visible. The random campaign key is independent of login rotation. **Protect and back up the private campaign database.** A backup made before the first transfer lacks the key. Preserve a current backup with the key, journal and other campaign evidence, including the attempt directories. Missing or mismatched key material stops the operation.

Before the first automatic spill the active controller journals one disposable key. It tests create-if-absent, authenticated readback and durable local restoration. A mismatched ETag must return HTTP 412 and leave the bytes intact. The matching ETag must permit removal, followed by authenticated absence. The controller checks the complete receipt and event for this role and key, repeating the test on demand after 24 hours or a role change. Interrupted tests resume from the journal. Failure keeps the source or restored copy pinned.

Previously enrolled private stores retain their existing mapping, marker and `probe-scratch` procedure so outstanding sets can be restored. Never redirect those credentials or manifests to the production bucket. An existing legacy holding grant stays separate.

## Move a parked snapshot between controllers

Use separate campaign databases. Prepare the recipient with the matching replay plan, shared prefix and disjoint execution rights. Leave its execution paused during assignment. Get its campaign UUID from `"$GS" range`. On the source, preview and then apply the new range with the recipient specified.

```sh
"$GS" range 261-300 --handoff-to "$TARGET_UUID" --preview
"$GS" range 261-300 --handoff-to "$TARGET_UUID"
"$GS" range
```

A running worker can finish. The source automatically yields a removed epoch when its managed snapshot is fully verified, evicted and awaiting replay with unused cache and output directories. The source records its exclusion before exposing a ticket. The `transferred` map records the recipient UUID and SHA-256. This source cannot reclaim the epoch by widening. The original node still handles node-keyed sets, unresolved operations and path-bound legacy trees. Never give the recipient overlapping work from `continuing`.

Copy only the relevant `handoffs/epoch-<n>-<digest>.json` through a private authenticated channel. It contains a key for that set alone. Protect it like the private database, keep mode 0600 and verify its digest independently. Never put it in the public bucket, Git, logs or a chat. Queue it on the recipient before resuming that controller.

```sh
"$GS" accept-handoff --file "$TICKET" --sha256 "$DIGEST"
```

The receiving controller checks the live assignment, exact GCS generation, source proof, quiescent predecessor and remote status before adoption. A queued ticket reserves the epoch against new work. Repeating the same import is safe. The normal planner schedules a restore, verifies all members and confirms the local install before conditionally removing only those scratch versions. No ticket authorizes canonical delivery. Check `explain --epoch "$EPOCH"` and `routes` before opening further assignments. Preserve both state directories and the ticket while the operation is pending.

## Parking inputs from imported lanes

Import alone grants no file authority. An owner can release a **complete, closed directory** whose consumers accept a content-verified restore at the original path with new inodes and timestamps. If a consumer pins old inode identities or the directory also contains receipts, logs, credentials, executables, a `.jet` archive or unrelated data, leave it in place. A successful process exit alone does not establish portability.

### Inspect the original directory

Use the original campaign state. Inspect only a known candidate. This reads and hashes the full tree locally, so allow for disk I/O. The private output includes member names and identity records. It always says `"authorized": false`.

```sh
generation-supervisor --state "$STATE" inspect-lane --epoch 296 --kind cache --directory "$DIRECTORY"
```

For enrollment, the epoch must be imported and idle in `ready_pair` or `reconcile`, with no hold, owner, operation, status or managed replay artifacts. Check `idle` in the inspection result. A status in the saved inventory, a pending status update or a failed status check also blocks enrollment. The controller rechecks these conditions during parking and return. A separate live process census still applies.

Use a canonical absolute path outside the state and artifact trees. The directory and its immediate parent must be operator-owned, mode 0700 and on the same mount as the managed root. Keep the parent in place throughout parking and return. The directory name must start with an ASCII letter or digit and contain at most 160 ASCII letters, digits, dots, hyphens or underscores. Use private 0700 subdirectories, single-link nonempty regular files with mode 0400 or 0600, and the controller's effective user and group. Never change ownership or modes just to pass inspection.

| CLI kind | JSON kind | Expected contents |
| --- | --- | --- |
| `snapshot` | `Snapshot` | Top-level `snapshot-<slot>-<base58 hash>.tar.zst` files. The hash must decode to 32 bytes. |
| `cache` | `Cache` | A matching pair of `epoch-<epoch>-<CID>-mainnet-slot-to-cid.index` and `epoch-<epoch>-<CID>-mainnet-cid-to-offset-and-size.index`, or numeric `<slot>.<index>` leaves under `accounts` with only numeric or `accounts` directory components. |
| `ledger` | `Ledger` | Exactly `epoch-<epoch>.car` at the top level. |

Use canonical decimal numbers without padding. The compact indexes must have the same epoch and CID. The CID starts with `bafy` and contains 32 to 128 lowercase base32 characters. A directory with an adjacent epoch's index or a snapshot's restore receipt is ineligible as a whole.

### Bind the evidence

Use new, private, single-link receipt files outside the candidate. Each bound reference has exactly `{"path":"/absolute/canonical/file","sha256":"<64 lowercase hex characters>"}` and pins the exact file bytes. Keep all originals through return. The following release shows the shape only. Replace the placeholders with reviewed values from inspection and the enrolled destination. Set `valid_until` to a future UTC Unix timestamp in seconds. The example is deliberately expired.

```json
{
  "schema": "generation-supervisor-offload-v1",
  "node": "horizon-vaultic",
  "campaign": "<campaign UUID>",
  "boot": "<current boot ID>",
  "cut": "<import cut>",
  "destination": {
    "account": "<32 lowercase hex characters>",
    "bucket": "solana-archive-with-accounts-data",
    "public_origin": "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/"
  },
  "scratch_cleanup_prefix": "generation-supervisor-scratch/",
  "valid_until": 0,
  "lanes": {
    "<new nonzero UUID>": {
      "input": {
        "epoch": 296,
        "kind": "Cache",
        "directory": "/srv/legacy/compact-indexes/296",
        "manifest_sha256": "<digest returned by inspect-lane>",
        "handoff": {"path": "/srv/evidence/handoff.json", "sha256": "<handoff digest>"}
      },
      "next_use": null
    }
  }
}
```

Give each directory its own UUID. Never overlap or nest released paths. In both the handoff and restart recipe, `input` is the **same seven-field object**. Copy `epoch`, `kind`, `directory` and `manifest_sha256` from the release input. Add `id` with the lane UUID, plus `campaign` and `cut` from the release. Omit the `handoff` reference to avoid a circular digest.

1. Collect the original terminal evidence. The drain record needs `epoch`, a bound `terminal`, and true values for `physically_drained`, `no_staged_users` and `no_future_writer`. For a retired owner, retain the original `boot`, `unit` and `invocation_id` in the drain and handoff, plus numeric `pid` and `ticks` in the handoff. See [Closing a legacy claim](README.md#closing-a-legacy-claim).
2. Qualify a restore with the intended consumers. The restart recipe needs `schema` set to `generation-supervisor-portable-restart-v1`, the shared `input`, a bound `qualification` and true values for `verified_by_content`, `new_inodes_accepted`, `restore_to_original_directory` and `exclusive_until_return`.
3. The owner handoff needs `schema` set to `generation-supervisor-legacy-handoff-v1`, `approved_action` set to `park-portable-inputs`, the shared `input`, top-level `epoch`, `campaign` and `cut`, bound `drain` and `restart` records and true values for `physically_drained`, `safe_for_scratch` and `retire_after_authenticated_readback`. Independently verify those facts and review the contents for export before issuing the handoff.

### Run storage alone and request a return

Use an existing paused campaign with no outstanding managed operations, repairs or unresolved effects. Stop the prior controller first. Storage-only mode requires a registry containing only portable inputs and blocks transfers while an imported local owner remains unresolved. It takes the campaign and destination locks. It cannot start replay or publish an archive.

```sh
generation-supervisor --state "$STATE" run --headless --offload "$RELEASE" --sha256 "$RELEASE_SHA256"
```

This starts with storage paused. After checking the release and destination, use `control resume` in another terminal with the same state, or start with `--resume` for immediate activation. In this mode `control pause` and `control drain` affect storage only. Drain waits for the current maintenance pass and stops the controller. The execution pause stays in force. Never combine `--offload` with `--execute`, `--follow`, `--range` or `--repair-source`. To include the same portable inputs during separately authorized execution, put a bound `offload` reference in the execution release with the same destination and production scratch prefix.

Check `routes` for `binding_valid` and `storage_mode`. In storage-only mode, `storage_mode.only` is true and `execution_release_current` stays false. Verify the release digest in `storage_mode.offload_release`, its expiry and the storage pause state. Look in `storage_mode.blockers` for a rejected UUID, even if no artifact was registered.

`lane_policy` shows the current plan for each epoch and the reason for each artifact's state. With `--repair-lanes`, a local agent keeps its inputs until handback or a pressure-confirmed offload request. Otherwise a `repair_local` decision protects the input for a three-hour repair window counted from the first recorded turn for the same basis or the original repair ticket. Retrying or restarting the controller does not reset that clock. The usual ownership, release, capacity and census checks still apply when the window closes. Independent work can use spare capacity during repair. After approval of a repair before the first replay, the coordinator reuses the same verified download and attempt, including a snapshot in transit or already parked. The replacement must preserve the snapshot, cohort and outstanding scratch route. A replay that actually ran still requires its own failure disposition.

Use `explain-storage` to check the UUID and scratch set. `RemoteOnly` confirms local eviction. In storage-only mode, `next_use: null` keeps that set remote until requested. Separately authorized execution can request the return automatically when it needs the assigned missing epoch.

To schedule return, drain the storage-only controller and issue a fresh release with the same UUID, input and evidence. Set `next_use` to the UTC Unix second of the next use, or `0` to request the earliest fitting return. Restart with the new digest and resume storage. Preserve outstanding entries across renewals. Never recreate a missing directory yourself. The controller refuses to overwrite a replacement.

Keep consumers stopped through `Restored` and conditional cleanup. Wait for `Cleared` and an empty consumer list before handing the directory back. Restoring invalidates the original physical proofs. To park the returned directory again, inspect it afresh and issue a new handoff and release with a new UUID. A held epoch, changed parent, changed member, missing release or expired approval can block progress. Preserve the local copy, remote set, journal and supporting evidence while resolving the blocker.

## Unusable lane files

The managed downloader isolates a known short write after matching the pinned generation, original intent, directory, inode, ownership and locks. For a full staging file just produced by the drained downloader, a checksum rejection must reproduce on the isolated inode with the same digest before removal. The integrity failure remains visible. Recovery finishes interrupted removals and keeps receipts in the attempt evidence directory. An installed snapshot, unknown file, oversize write or ambiguous previous checksum failure is preserved.

A failed replay can release its unusable numeric account cache and empty output only after the parent matches the exact failed attempt, physical drain, repair records, and a final disposition without a retry, pending patch or landing. A zero-byte `epoch-N.jet` placeholder must belong to that attempt. Nonempty archives, diagnostics, unknown files and verified snapshot inputs stay protected. The normal consumer, metadata and process checks still apply before unlink. An idle lane alone never establishes that its files are unusable.

## Making room for more lanes

In an active campaign with qualified scratch, the controller sweeps eligible obsolete files and parks idle restartable inputs even when disk is plentiful. It protects the next wave that CPU, RAM and disk can support. Even at full occupancy it keeps up to one replacement wave of runnable local snapshots if measured writer growth and the rolling wave fit. A transfer must fit alongside existing writers and leave time for upload, readback, restoration, cleanup and a two-minute margin before next use. With spare space it picks the input with the most time to spare, breaking ties by actual allocation. Under pressure it targets the smallest sufficient spill or the largest useful contribution and measures again. It repeats until only working sets and ineligible artifacts remain.

After ready deliveries, the coordinator and calendar prefer verified returns, then eligible parked inputs, then fresh work. A matching snapshot keeps its return priority through verified installation and scratch cleanup. Pending uploads, unrelated attempts and completed archives do not give a new replay priority. If an installed warmup cannot fit even after parking every other eligible input, the planner keeps looking for smaller lanes. That warmup's own snapshot can make room for another lane only if it meets the usual parking and timing checks. A parked warmup that fits gets an immediate restore request before another acquisition or new start. The planner serializes restores and can prefetch for a future slot. Admission reserves the missing bytes, the remaining replay budget and one producer slot during a healthy restore. An oversized or unavailable restore permits smaller independent work to proceed. An unresolved install or an unverifiable writer blocks unsafe admissions. A controller restart reuses existing intents. Pausing stops new transfers while pending intents retain their original reconciliation rules. Inspect `routes` for the last storage decision, the reserved overlap and current constraints. A decision records intent only. Use `explain-storage` to confirm custody.

A fitting snapshot return also takes priority over hashing a new cold archive. The coordinator still checks all registered sets and outstanding intents. After a storage error it rechecks the existing journal and capacity before scanning more archives.

The controller can upload scratch data for **up to four different epochs in parallel**. The epochs share four request slots in total. Each active set gets a turn before a set takes another slot, and the first turn rotates between batches. A single epoch can use all four slots. The controller books staging for each set and budgets the combined transfer time against the shared link, the next restore and each set’s return deadline. When a shortfall needs multiple inputs, the controller can park them together if their staging fits. It counts freed bytes only after local eviction and a new disk measurement. Check `routes` for the artifact IDs in `last_storage_choice.spill_group` and `explain-storage` for each set’s current phase.

Between batches the coordinator can pause all automatic uploads and readbacks to restore a different epoch’s snapshot. This requires a fresh fit for a runnable warmup, including every outstanding transfer reservation, current writers and the free-space floor. A forecast alone cannot interrupt a transfer. The snapshot must pass install, acceptance and scratch cleanup before replay can start. Paused spills keep their local files and remote acknowledgments and resume on the same keys. Restarting the controller during readback repeats verification under the new generation before any local removal.

Under critical disk pressure a repair agent can request an encrypted offload of its original downloaded snapshot. The coordinator checks the current ticket, drained replay, any completed diagnostic, acquisition receipt and exclusive replay pin. It keeps the pin with the scratch set through restart and restore. The cache, replay output and diagnostic evidence stay local. A stale request, an active owner or another consumer prevents a new offload.

When a fresh repair offload is eligible, the controller first removes idle Cargo `target/` directories from that epoch’s agent home, workspace and scratch jobs. Session locks and job leases protect active builds. The controller checks pressure again before it reserves the snapshot. If removing build output resolved the shortfall, the snapshot stays local.

Build directories never enter new scratch uploads. A sealed input containing a `target/` directory blocks the entire transfer, including a resumed upload. The supervisor cannot silently change an authenticated manifest. Older completed sets remain restorable. The transfer ticket carries the repair conversation. Disposable Git checkouts, build products and agent credentials are excluded.

When the ordinary writer reserve already exceeds available space, this path streams one repair snapshot at a time. A batch starts with up to two volumes and can grow to four, all sharing a 60-second network deadline. Slow or failed batches reduce concurrency. Each slot requires 1.5 GiB of available memory above the RAM floor. The controller checks capacity again before local retirement. It keeps the full disk floor, staging and an extra growth allowance of at least one guard margin or twice the measured writer growth over the window, whichever is larger. Each batch needs fresh matched writer samples. The usual capacity checks still apply to admission and restoration. After complete readback and measured local relief, the snapshot waits for room for both its return and a diagnostic copy. A verified restore reattaches the same replay pin and binds the new file identity to the original receipt.

The managed replay adapter issues parking proofs for exact snapshot-only trees. The automatic offload release also covers closed imports migrated with `migrate-lanes --offload "$RELEASE" --sha256 "$RELEASE_SHA256" --sudo-read`. Preview before adding `--apply` on the stopped campaign. The move uses same-device renames into `epoch-N`. Enrollment checks the full file contents before transfer. The controller leaves live, conflicting and unrecognized directories in place.

On a measured disk or RAM breach the guardian can yield a managed replay. Among lanes that cover the shortfall it prefers the least elapsed replay time. Otherwise it selects the greatest fraction of relief. The journal binds the precise stop request, drain and superseded attempt. Only these abandoned partial outputs and their sibling data may enter encrypted scratch through that route. They retain their original artifact IDs and cannot be published or treated as ordinary disposable files. A yielded attempt restarts from source after a cooldown. It cannot continue from partial output. For recovery, retain the superseded attempt, scratch set, encryption key and state database. The controller automatically restores reusable inputs, not superseded output. A host without writers may spend part of its disk reserve on outbound spill staging only. `routes` reports candidate bytes before the final process census. A pressure forecast gives no credit for those bytes.

Each spill uses a new random set. The supervisor packs closed files into indexed archive volumes of up to 256 MiB. A volume can contain thousands of small files. A large file can span several volumes. The supervisor hashes each block of up to 32 MiB and binds the ordered blocks to the volume key. The final index contains the paths, directory structure, file metadata and hashes. Its uncompressed size must fit in 256 MiB. No second local tarball is needed.

Production scratch uses AES-256-GCM for the volumes and the index. The client samples the data and uses fast Zstandard compression before encryption when it saves space. Only the controller updates the journal. It writes each set’s index after acknowledging all of that set’s volumes and reads the complete set back before evicting its local files. If one PUT loses its reply, the controller keeps the other acknowledgments and checks the original key on retry. Only measured filesystem relief counts. Progress tracks original bytes, including the index, so the transfer total can exceed the compressed bytes sent over the network. The monitor estimates time remaining separately for upload, readback, restore and cleanup from recent completions in that stage.

After a successful batch with more volumes to transfer, the next controller tick checks the release and capacity again without waiting for the five-second idle scan. The execution controller still polls owners and runs admission before more storage work. Scratch transfers reuse up to four idle HTTPS connections per origin across batches. Only the connection pool persists. Each batch loads its credentials, encryption keys and release again, and signs each request separately. Scratch readback and restore require authenticated R2 requests. Public playback uses the archive reader's own parallel HTTPS ranges with pinned ETags. Changing transfer scheduling does not require new object keys or a change to the 64 MiB multipart layout for public archives.

**Upgrade and recovery.** Completed older sets remain readable. During a serial upload upgrade the supervisor keeps every acknowledged object and the next key in case a PUT succeeded without a reply. It packs the untouched remainder in a single journal transaction. If the old index may already have been uploaded, the old layout is preserved. Keep the private campaign database, encryption key and roots together. Once an indexed set exists, use an archive-aware build to resume. Never discard an older set just because the writer format changed.

Between upload, restore and cleanup batches, independent work may proceed only after a fresh capacity check covers the current writers, transfer staging, repair work and disk floor. The same rule applies after failures. A restored snapshot waiting for cleanup remains pinned. The capacity check includes staging for every active publication. The scheduler remeasures after each eviction.

Restore requires room for the full local copy plus staging and retained growth. A private staging directory is synced, checked, installed without overwriting an existing path and verified again. Required consumers must accept that installation. While the restored tree remains pinned, the cleaner journals each exact ETag and delete intent, deletes conditionally, checks authenticated absence and removes the manifest last. No age-based cleanup or prefix sweep exists.

After interruption, restart the approved controller using the **same** state and roots. Inspect `explain-storage`, the Storage tab, `status` and `doctor`. Missing evidence, expired permissions, a conflicting object or changed inode is a reconciliation issue. Preserve both copies and the journal. A missing object without prior deletion intent cannot count as cleanup. A host loss cannot count as verified restoration.

### Repair repository lifetime

[Direct repair merges](README-replay.md#direct-repair-merges) use a disposable bare repository in `<state>/lane-agents/epoch-N/scratch/pr-*`. The controller copies the pinned revision, fetches `account-updates` and exports the proposed tree without Git metadata. The isolated runner reads the export and sparse R2 samples and writes build output to temporary memory. A job lease protects the scratch directory. The controller retains the tested commits and evidence in its journal so reconciliation can resume after scratch cleanup.

The [optional repair broker](README-replay.md#optional-repair-broker) gives each isolated patch test `<artifact-root>/.repair/epoch-N/<uuid>` and a single local branch `repair/epoch-N` at the approved revision. The controller records the candidate diff, ticket, generation and directory identity before Git writes files. The depth-one fetch copies the objects locally without tags, remotes, hard links or shared object directories. The sealed test mount hides Git metadata and puts build output on temporary storage.

After each trial and during storage maintenance the controller checks the repair lock, scope, directory identity, sealed contents, consumer pins and host census. An interrupted checkout can be retired once its writers have stopped. An interrupted removal resumes against the saved manifest. A cleanup receipt never counts as a successful test. An active user, unexpected file in a sealed checkout or missing evidence keeps the checkout and blocks another trial for that epoch.

The registry retains the `Worktree` kind for compatibility. Older enrolled linked worktrees still require their original Git registration and retirement proofs. The supervisor removes those individually through Git without force. It never prunes unrelated operator checkouts.

### Local cleanup after delivery

Once the supervisor has recorded a verified landing and cleared its owned status, the first available storage turn goes to the local archive before new admissions. The controller keeps polling existing workers during the disk scan. It uses the durable landing and output registration to resume cleanup after a restart. This scheduling priority applies regardless of available capacity.

The controller rechecks whole-object R2 readback, full verification and matching local and remote plugin playback. It proves each adjacent boundary from the reader's pinned finalized block census and linked headers, including skipped slots, or from two verified deliveries. An unresolved link holds the output.

Under the storage and local mutation locks, the controller checks the producer inode, hashes the archive and checksum, and makes a fresh authenticated R2 observation for the same epoch. That observation leaves the campaign inventory timestamp unchanged. It checks for other consumers and journals the intent before removing the sidecar, archive, and recognized local replay inputs. Removal ends with a synced parent and confirmed absence. Recovery rechecks the remaining files and remote evidence. A blocker appears under storage and is retried after a minute while execution remains authorized. An imported ready pair alone never enrolls a local file for deletion.

A controller crash can leave a partial receipt or status write in a guardian directory. Once delivery and status retirement are confirmed, cleanup compares the temporary file with the corresponding committed evidence. Its bytes must match a prefix of a drain receipt, the producer batch, or an archived status operation ID for that epoch. The cleanup manifest keeps the inode and digest across restarts. A live `status-pending` barrier, a replaced inode or an unknown file still blocks removal.

### Retire the private epoch 260 copy

Epoch 259 shares its registered output directory with a verification-only copy of 260. Once 259 has landed and its status has cleared, inspect the cohort on the producer host.

```sh
generation-supervisor --state /srv/campaign/state explain-private-tail --epoch 259
```

This read-only command compares the committed batch with saved authenticated inventory and delivery evidence. It makes no R2 requests and grants no publication or removal rights. Read `assessment.blockers` even when `assessment.comparison` reports a match. Missing registration or inconsistent evidence can stop the command before it prints a report.

Both cleanup routes require complete archive and status inventories with the same timestamp, less than 30 minutes old. Epochs 259, 260 and 261 must have verified archive and marker pairs at the same destination. Holds, active claims, outstanding status writes, status failures or a visible status object block retirement. Keep [earlier delivery proofs enrolled](README-replay.md#private-verification-in-epoch-260). The controller checks the terminal slot and blockhash against the successor's parent at both 259/260 and 260/261. The private terminal must also match the 260/261 boundary.

| `assessment.comparison` | Action |
| --- | --- |
| `no_ready_pair` | Await independent delivery of 260. Reconcile an archive without a marker with its owner. Preserve disputed keys. Never upload the private copy. |
| `identical` | Length and SHA-256 match. The collector records recovery proof and retires the local directory automatically. |
| `different` | The increase in the private `next_write_version` must equal the sum of transaction, orphan and epoch updates in the original verified playback of 260. Missing or conflicting counters block removal. |

When the counts and boundaries agree and no claims remain, the collector automatically retires the differing private member as `Obsolete`. This disposition makes no claim that the two copies are interchangeable. The size ordering has no effect. The collector binds the decision to the exact producer, local files, canonical identities and both links. It retains a compact `private_tail_retired` record after the operation history is pruned. The owner release can optionally restrict retirement to a specific digest.

For the two original imports with no campaign landings or active proof enrollment, deploy `private-tail-259-peers.json` beside the supervisor as a read-only member of the same sealed package. The file must match `TailPeers::SHA256` and contain all 36 original documents, the exact destination and pairs, and both Git comparisons per reader across all 13 inputs. The 260 comparison permits only the reviewed standalone example addition. The 261 comparison includes the PoH backend missing from the original 12 inputs. The collector validates the underlying readback, full verification, both plugin reports and finalized block captures. Missing evidence, a changed marker or a competing registration stops this route. The file cannot grant a landing, release imported resources or authorize publication.

The executing collector rechecks the local manifest, consumers, current release and all three R2 pairs and statuses. After interruption, retry only through the controller with the same disposition and fresh authority. Cached hashes apply only to the unchanged remainder of the recorded removal. Inspect `gate:retirement:259` for a refusal.

## Import held JET files

Use this offline procedure for recovery material from idle imported epochs with incomplete remote pairs. It preserves every existing hold and records **physical custody only**. It grants no replay, verification, upload, offload, retirement or claim release. Keep the original receipts and sidecars. A historical consumer may require its old paths or refreshed file identities before any retry.

Prepare a reviewed private JSON plan with schema `generation-supervisor-held-jets-v1`, the `campaign` UUID, the import `cut` digest and an ordered `files` array. Each entry contains the numeric `epoch`, absolute `original` path and a `stamp` from a single-link regular file. Include `device`, `inode`, logical `bytes`, `allocated` bytes (512 times the block count), `uid`, `gid`, permission `mode` as an integer, and `modified` and `changed` as Unix [seconds, nanoseconds] pairs. Reject any live use including services, open descriptors, mappings and mount references. Preserve the plan and its SHA-256 outside both managed trees.

Stop only the controller for maintenance, keep its workers supervised by their existing units, and exclude competing writers for the full window. Back up the campaign. Invoke the following as the campaign owner. Add `--sudo-read` to both steps if required to recheck the historical owner receipts.

```sh
generation-supervisor --state "$STATE" import-held-jets --plan "$PLAN" --sha256 "$SHA" --step prepare
```

The command reserves an archive UUID per epoch and journals the exact move list. Review each returned `mapping`. Move each original to its key in `mapping.files` under `mapping.directory`. The numeric prefix distinguishes identical basenames. This step belongs to the host operator. Recheck the old and new directory identities, exact source stamps and absence of users under local mutation locks. Use same-mount no-replace renames, sync both parent directories and verify the original names are absent. Preserve ownership, permissions and every inode. Keep a durable move receipt. On interruption reuse the exact plan and reconcile both sides before continuing.

```sh
generation-supervisor --state "$STATE" import-held-jets --plan "$PLAN" --sha256 "$SHA" --step confirm
```

Confirmation checks the entire directory against the planned identities, allowing the rename to advance ctime. It records metadata without opening the contents and pins each archive for legacy recovery. Repeating confirmation checks the sealed metadata including the new ctime. Inspect `explain --epoch N --evidence` for the original-to-managed mapping, `explain-storage` for the retained archive, and `disk-inventory --scan` for allocated JET bytes. Restart the controller after verifying the import.

## Import held snapshots and compact indexes

Use the same offline procedure and stamp format as held JETs with a separate
`generation-supervisor-held-inputs-v1` plan. Run `import-held-inputs` in place
of `import-held-jets` for both steps. Submit all reviewed inputs for each
held epoch together. Preparation reserves a separate Snapshot or Ledger
directory per epoch and type. Match each file by its numbered key in the
returned mapping. A sealed recovery archive can coexist with these inputs.
Changed sibling manifests, other allocations and partial imports from a
different plan block the operation.

Only include complete snapshots from the epoch or its preceding 1,024 slots
and the epoch's compact indexes. The `slot-N.index` form also accepts the
immediate predecessor needed for continuity. Review membership and provenance
before preparing the plan. Keep shared inputs at their original paths if
another epoch still depends on them. The filename checks and inode manifests
establish custody only. They do not verify the snapshot or authorize replay.
Inspect `held_input_import` evidence for the mapping and revalidate any old
path or file identity before using the data. These imports remain ineligible
for scratch transfer.

## Retirement of held recovery files

In execute mode, the controller can retire an assigned epoch's imported JETs,
snapshots and indexes once it verifies a replacement. A new local replay must
finish its own verified landing and local output retirement first. For an
earlier delivery, enroll the receipt bundle in `existing_proofs`. The
controller checks full verification, local and remote playback, both adjacent
boundaries, the current authenticated inventory and a fresh R2 observation.
An archive and checksum alone cannot release a recovery pin.

The controller checks the original import journal, exact remaining file
identities, active consumers, related private tails and host process census.
Use the matching version of the read-only census helper for root-owned
recovery files. An interrupted removal keeps the `legacy-recovery` pin until
the controller rechecks the evidence, syncs the parent directory and confirms
absence. Inspect `held_import_retired` evidence for the replacement and
artifact IDs. This operation preserves the epoch's hold history and never
adds a landing.

### Compact an idle import

Use `compact-held` offline while the controller is stopped. Keep all other
users and scheduled jobs away from the selected directories. The command
locks the campaign and local mutations, checks host processes, and requires
the original import journal, evidence and exact file identities. It can
remove duplicate indexes only when a different file in the same artifact
has the same SHA-256 and remains in place. It also recognizes the exact
2 MiB test vector from the two tmpfs projection fixtures. Incomplete JETs
may contain useful buckets and stay protected.

The private plan uses schema `generation-supervisor-compact-held-v1`, the
same `campaign` and `cut` as the import and an `artifacts` object keyed by
artifact UUID. Each value maps a numbered filename to an object with
`sha256` and `keep`. Set `keep` to the surviving numbered filename, or
`null` for a known fixture. Review the full selection for each artifact
together. Run a check before applying it. Use `--sudo-read` on both
commands when a retired external owner needs a privileged status check.

```sh
generation-supervisor --state "$STATE" compact-held --plan "$PLAN" --sha256 "$SHA"
generation-supervisor --state "$STATE" compact-held --plan "$PLAN" --sha256 "$SHA" --apply
```

The journal keeps the original manifest and the removal intent. Repeating
the same plan reconciles interrupted unlinks and confirms the remaining
members. A different plan cannot replace a recorded selection. The
`held_import_compacted` receipt binds the old and new manifests, file
digests and survivor names. Repeating the original import confirmation
lists only the current files. The recovery pin stays in place until the
verified replacement passes the separate retirement checks above.
