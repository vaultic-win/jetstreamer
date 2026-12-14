# Storage operations

The supervisor tracks each artifact by a random ID under the campaign’s private artifact root. The SQLite journal, proofs and backups belong on durable storage **outside** that root. Losing the journal can make scratch data unrecoverable. Keep an independently restorable copy of state using `backup` and protect it like the original.

## Local setup

Run the controller as the operator who owns the campaign and the personal gcloud login. Use a Linux host with local locking, SQLite WAL and full sync support, `/proc`, `openat2` and no-replace rename. Use absolute paths without symlinks. Keep the state and artifact roots separate, operator-owned and mode 0700. Keep other writers, nested mount points and unrelated files out of the artifact root. Retain the same node name, directory, device and mount identity across restarts.

For example, initialize a paused campaign and inspect its recorded storage without connecting to R2.

```sh
generation-supervisor --state /srv/campaign/state init --range 201-300 --node dev-temp06 --artifacts /srv/campaign/work
generation-supervisor --state /srv/campaign/state explain-storage
generation-supervisor --state /srv/campaign/state status
```

The **Storage** tab in `tui` also includes the separate repair worktree registry. Select a row and press Enter to see its ID, blockers, dependence on other jobs, and any linked scratch set. Use `explain-storage --node gs-repair-<campaign-uuid>` with the actual node name for the repair registry alone. `doctor` shows controller gates. The storage collector runs in execution mode. Opening the TUI or running the read-only controller does not start a transfer or retirement.

### Process census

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

The supervisor invokes `/usr/bin/sudo -n` with this fixed path. The helper accepts one bounded JSON request over stdin with the canonical root and a UUID. It verifies the caller’s ownership from `SUDO_UID`, derives the inode set itself, and returns only `unreferenced-v1` or a failure. It cannot remove files. An unreadable process, changed tree, missing helper or denied command protects the copy. Resolve the blocker and let the collector retry. Do not grant the supervisor or the repair worker a general root shell.

## R2 scratch in the production bucket

The execution template selects `"scratch": "production"`. The supervisor uses the existing authenticated R2 destination and login. Each node has one directory named `generation-supervisor-<node>-scratch/`. For example, Horizon Vaultic uses

```
s3://solana-archive-with-accounts-data/generation-supervisor-horizon-vaultic-scratch/
```

The supervisor derives the directory from the campaign's enrolled node. Check `routes` for `scratch_bucket`, `scratch_prefix` and `scratch_path`. The target is visible before activation. `scratch` and `execution_release_current` distinguish configuration from authority. The approved release must explicitly include the derived `scratch_cleanup_prefix`, including its trailing slash. The disabled scaffold from `release-template` fills this field automatically. Approving it allows parking, testing conditional cleanup on a disposable key, and removing this campaign's exact restored versions. To disable scratch, use `"scratch": null` and omit the release field. Older configs without scratch remain disabled.

The controller signs HTTPS requests with the same `HORIZON_S3_ENDPOINT`, `HORIZON_ACCESS_KEY_ID` and `HORIZON_SECRET_ACCESS_KEY` used for the enrolled destination. It needs no additional credentials, marker object, mount or bucket. An object key must be under the exact prefix, followed by a random set UUID and an immutable blob or manifest name with its SHA-256. Scratch requests cannot address a canonical archive, checksum, status, legacy holding key or another node's directory. No list-and-delete operation exists.

The production bucket has a public reader. The controller encrypts each chunk and manifest using AES-256-GCM with a fresh random nonce. Authentication binds the account, bucket, node, campaign, exact object key and plaintext length. Object names and sizes can still be visible. The random campaign key is independent of login rotation. **Protect and back up the private campaign database.** A backup made before the first transfer lacks the key. Preserve a current backup with the key, journal and other campaign evidence, including the attempt directories. Missing or mismatched key material stops the operation.

Before the first automatic spill the active controller journals one disposable key. It tests create-if-absent, authenticated readback and durable local restoration. A mismatched ETag must return HTTP 412 and leave the bytes intact. The matching ETag must permit removal, followed by authenticated absence. The controller checks the complete receipt and event for this role and key, repeating the test on demand after 24 hours or a role change. Interrupted tests resume from the journal. Failure keeps the source or restored copy pinned.

Previously enrolled private stores retain their existing mapping, marker and `probe-scratch` procedure so outstanding sets can be restored. Never redirect those credentials or manifests to the production bucket. An existing legacy holding grant stays separate.

## Unusable lane files

The managed downloader isolates a known short write after matching the pinned generation, original intent, directory, inode, ownership and locks. For a full staging file just produced by the drained downloader, a checksum rejection must reproduce on the isolated inode with the same digest before removal. The integrity failure remains visible. Recovery finishes interrupted removals and keeps receipts in the attempt evidence directory. An installed snapshot, unknown file, oversize write or ambiguous previous checksum failure is preserved.

A failed replay can release its unusable numeric account cache and empty output only after the parent matches the exact failed attempt, physical drain, repair records, and a final disposition without a retry, pending patch or landing. A zero-byte `epoch-N.jet` placeholder must belong to that attempt. Nonempty archives, diagnostics, unknown files and verified snapshot inputs stay protected. The normal consumer, metadata and process checks still apply before unlink. An idle lane alone never establishes that its files are unusable.

## Making room for more lanes

In an active campaign with qualified scratch, the controller sweeps eligible obsolete files and parks idle restartable inputs even when disk is plentiful. It protects the next wave that CPU, RAM and disk can support. A transfer must fit alongside existing writers and leave time for upload, readback, restoration, cleanup and a two-minute margin before next use. With spare space it picks the input with the most time to spare, breaking ties by actual allocation. Under pressure it targets the smallest sufficient spill or the largest useful contribution and measures again. It repeats until only working sets and ineligible artifacts remain.

Ready deliveries and installed warmups take priority. If an installed warmup cannot fit even after parking every other eligible input, the planner keeps looking for smaller lanes. That warmup's own snapshot can make room for another lane only if it meets the usual parking and timing checks. A parked warmup that fits gets an immediate restore request before another acquisition or new start. The planner serializes restores and can prefetch for a future slot. Admission reserves the missing bytes, the remaining replay budget and one producer slot during a healthy restore. An oversized or unavailable restore permits smaller independent work to proceed. An unresolved install or an unverifiable writer blocks unsafe admissions. A controller restart reuses existing intents. Pausing stops new transfers while pending intents retain their original reconciliation rules. Inspect `routes` for the last storage decision, the reserved overlap and current constraints. A decision records intent only. Use `explain-storage` to confirm custody.

Only closed, supervisor-owned snapshots, caches and ledgers with proven drain, no users, a restart recipe and permission for the contents to leave the machine can qualify. The current replay adapter issues parking proofs for exact snapshot-only trees. A cache or ledger needs equivalent evidence from its owner. A name filter provides extra protection. The parent must establish that no credentials, sensitive logs or private keys are present. Live writable state, imported files and unlanded archives are excluded. `routes` reports candidate bytes before the final process census. A pressure forecast gives no credit for those bytes.

Each spill uses a new random set. The client creates digest-addressed chunks of up to 32 MiB, writes the manifest last and reads every object back before local eviction. It credits only measured filesystem relief. Automatic maintenance limits data work to four objects per batch. Local full-tree verification and individual network requests can still take time. The manifest itself must fit in 32 MiB.

Between upload, restore and cleanup batches, independent work may proceed only after a fresh capacity check covers the current writers, transfer staging, repair work and disk floor. The same rule applies after failures. A restored snapshot waiting for cleanup remains pinned. Sequential publications share a single staging allowance. The scheduler remeasures after each eviction.

Restore requires room for the full local copy plus staging and retained growth. A private staging directory is synced, checked, installed without overwriting an existing path and verified again. Required consumers must accept that installation. While the restored tree remains pinned, the cleaner journals each exact ETag and delete intent, deletes conditionally, checks authenticated absence and removes the manifest last. No age-based cleanup or prefix sweep exists.

After interruption, restart the approved controller using the **same** state and roots. Inspect `explain-storage`, the Storage tab, `status` and `doctor`. Missing evidence, expired permissions, a conflicting object or changed inode is a reconciliation issue. Preserve both copies and the journal. A missing object without prior deletion intent cannot count as cleanup. A host loss cannot count as verified restoration.

Git worktrees use their own registration and Git removal. Archive cleanup separately requires proof of canonical landing, full verification, plugin playback, both adjacent boundaries, a closed and unused local copy, and confirmed recovery or obsolescence. An unresolved archive boundary holds that archive independently of its input cache.
