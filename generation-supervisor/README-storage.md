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

## Private R2 scratch

Leave `scratch` set to `null` until the host’s scratch authorization, recovery procedure and destination have been reviewed. Use the approved stable per-node mapping. Historical holding grants remain subject to their own policies. This subsystem cannot delete canonical archives, sidecars, live status keys, other nodes’ data or historical holding objects.

1. Provision a **dedicated private bucket** for this host or an equivalently isolated role. Check public access, other writers, retention, billing and restoration rights. Enforce access in the storage policy. A string prefix alone provides no isolation. Disable expiry and rewriting of outstanding sets.
2. Restrict the scratch identity to reading the node marker and reading and creating this node’s immutable scratch objects. Require create-if-absent and exclusive ownership of never-reused object names. Deny modification of the marker. Grant conditional deletion of the supervisor’s own scratch keys only with separate explicit authority. If the provider cannot enforce this isolation, leave cleanup disabled.
3. Have the administrator provision the exact read-only marker `generation-supervisor-dev-temp06-scratch/owner.json` for the example node. Replace all placeholders. Digests are 64 lowercase hex characters. Use the SHA-256 of the **actual marker bytes**, including any newline. Omit `cleanup_authority` for an append-only grant.

```json
{
  "account": "<32 lowercase hex account id>",
  "bucket": "campaign-dev-temp06-private",
  "node": "dev-temp06",
  "prefix": "generation-supervisor-dev-temp06-scratch/",
  "cleanup_authority": "<separate signed cleanup authorization digest>"
}
```

4. Prepare an operator-controlled local `scratch-scope.json`. The same object goes in the approved execution config’s `scratch` field. Bind `private_scope_receipt` to the independent policy review. The operator verifies those external grants. The client checks their digests and marker binding. A different mapping is refused once enrolled. Review future credential and marker changes before deployment.

```json
{
  "account": "<same account id>",
  "bucket": "campaign-dev-temp06-private",
  "node": "dev-temp06",
  "owner_sha256": "<sha256 of owner.json>",
  "private_scope_receipt": "<private scope review digest>"
}
```

5. Supply only the controller or probe with the dedicated `GS_SCRATCH_ACCESS_KEY_ID` and `GS_SCRATCH_SECRET_ACCESS_KEY` through a protected environment. Keep values out of config files, command arguments, logs, tickets and repair workers. The client signs HTTPS requests to the account’s R2 S3 endpoint. It has no public, canonical credential or generic AWS fallback.

### Qualify conditional cleanup

**This probe writes and deletes a real disposable object.** Run it only with explicit permission, while the campaign controller is stopped and its lock is available. It uses the same operator, state, scope, credentials and deployment as the intended execution controller. Supply the independent cleanup authority digest from the protected marker.

```sh
generation-supervisor --state /srv/campaign/state probe-scratch --scope /srv/campaign/scratch-scope.json --authority "$CLEANUP_AUTHORITY_SHA256"
```

The probe journals one random key and verifies its authenticated readback and durable local restoration. It tests a mismatched ETag, requires HTTP 412 and unchanged bytes, then tests the matching ETag and confirms authenticated absence. A returned digest records a successful test for that credential identity and marker for 24 hours. Reuse the identical command after interruption.

Automatic parking requires a previously tested cleanup grant for the same role. An append-only grant cannot complete the automatic restore cycle. For a controller-owned restore that has been accepted and is still pinned for deletion, the controller can repeat the disposable probe after expiry. It requires the original successful probe journal, event, credential identity and cleanup grant. A marker alone never authorizes the first probe. A changed role requires explicit qualification. If the probe fails, the restored data stays pinned.

Before authorizing production parking, test the whole upload, interruption, restore, conditional conflict and cleanup cycle on disposable data in an isolated scope. The capability probe covers the conditional primitive only. It cannot establish access isolation, future bandwidth, actual restore capacity or replay equivalence.

## Making room for more lanes

In an active campaign with qualified scratch, the controller sweeps eligible obsolete files and parks idle restartable inputs even when disk is plentiful. It protects the next wave that CPU, RAM and disk can support. A transfer must fit alongside existing writers and leave time for upload, readback, restoration, cleanup and a two-minute margin before next use. With spare space it picks the input with the most time to spare, breaking ties by actual allocation. Under pressure it targets the smallest sufficient spill or the largest useful contribution and measures again. It repeats until only working sets and ineligible artifacts remain.

Ready deliveries and installed warmups take priority. A parked warmup that fits gets an immediate restore request before another acquisition or new start. The planner serializes restores and can prefetch for a future slot. Admission reserves the missing bytes, the remaining replay budget and one producer slot during a healthy restore. An oversized or unavailable restore permits smaller independent work to proceed. An unresolved install or an unverifiable writer blocks unsafe admissions. A controller restart reuses existing intents. Pausing stops new transfers while pending intents retain their original reconciliation rules. Inspect `routes` for the last storage decision, the reserved overlap and current constraints. A decision records intent only. Use `explain-storage` to confirm custody.

Only closed, supervisor-owned snapshots, caches and ledgers with proven drain, no users, a restart recipe and permission for the contents to leave the machine can qualify. The current replay adapter issues parking proofs for exact snapshot-only trees. A cache or ledger needs equivalent evidence from its owner. A name filter provides extra protection. The parent must establish that no credentials, sensitive logs or private keys are present. Live writable state, imported files and unlanded archives are excluded. `routes` reports candidate bytes before the final process census. A pressure forecast gives no credit for those bytes.

Each spill uses a new random set. The client creates digest-addressed chunks of up to 32 MiB, writes the manifest last and reads every object back before local eviction. It credits only measured filesystem relief. Automatic maintenance limits data work to four objects per batch. Local full-tree verification and individual network requests can still take time. The manifest itself must fit in 32 MiB.

Between upload, restore and cleanup batches, independent work may proceed only after a fresh capacity check covers the current writers, transfer staging, repair work and disk floor. The same rule applies after failures. A restored snapshot waiting for cleanup remains pinned. Sequential publications share a single staging allowance. The scheduler remeasures after each eviction.

Restore requires room for the full local copy plus staging and retained growth. A private staging directory is synced, checked, installed without overwriting an existing path and verified again. Required consumers must accept that installation. While the restored tree remains pinned, the cleaner journals each exact ETag and delete intent, deletes conditionally, checks authenticated absence and removes the manifest last. No age-based cleanup or prefix sweep exists.

After interruption, restart the approved controller using the **same** state and roots. Inspect `explain-storage`, the Storage tab, `status` and `doctor`. Missing evidence, expired permissions, a conflicting object or changed inode is a reconciliation issue. Preserve both copies and the journal. A missing object without prior deletion intent cannot count as cleanup. A host loss cannot count as verified restoration.

Git worktrees use their own registration and Git removal. Archive cleanup separately requires proof of canonical landing, full verification, plugin playback, both adjacent boundaries, a closed and unused local copy, and confirmed recovery or obsolescence. An unresolved archive boundary holds that archive independently of its input cache.
