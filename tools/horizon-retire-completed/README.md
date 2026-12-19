# Retire obsolete files from completed Horizon epochs

This standalone Rust tool removes selected partial archives, failed attempts and
disposable caches for epochs 201–300 after verifying the complete canonical
archive in R2. Obsolete files can differ from the canonical archive. The tool
never writes to R2. Use `jetstreamer-r2 retire-local` for canonical local pairs.

## Plan requirements

Targets must be regular files larger than 1 MiB under
`/home/ubuntu/.jetstreamer-private`. The tool excludes the `r2-receipts`
subtree and rejects symlinks. Keep provenance and verification evidence
outside the selection.

For each target, establish the epoch association, check staged dependencies
and record the exact path, filesystem identity and reason. Set
`obsolete_local_files_authorized` and `no_staged_consumers_confirmed` to
`true` and `remote_mutations` to `false`. Include one SHA-256-bound whole-object
readback receipt per distinct epoch, a SHA-256-bound qualified R2 inventory
executable, the inactive consumer units and a fresh audit filename.
The `Plan` and `Target` structures in `src/main.rs` reject unknown fields.

- `horizon-retire-completed-v1` accepts singly linked files.
- `horizon-retire-completed-hardlink-group-v1` accepts all names of one
  multiply linked private inode. Every name must have the same filesystem
  identity and the number of distinct targets must match the link count.
  The tool checks for scheduled consumers and rechecks the remaining names
  at each unlink. It counts allocation once, after the last link is removed.

## Check and execute

Build and test using this crate's manifest and locked dependencies. Seal the
binary and root-owned plan with `jetstreamer-seal-deployment`. Supply credentials
through the existing Horizon environment. Keep them out of plans and arguments.
Run the check first, then execute the verified plan as root.

```text
horizon-retire-completed PLAN PLAN_SHA256 SELF_SHA256 --check-only
horizon-retire-completed PLAN PLAN_SHA256 SELF_SHA256
```

Both invocations acquire the local mutation lock, inspect consumers and
obtain fresh authenticated inventory. Execution repeats identity and consumer
checks and fsyncs intent and completion records around each unlink.

The tool refuses to overwrite an existing audit. If a run is interrupted,
retain the audit, verify which files remain and prepare a new plan with their
current identities and a fresh audit filename.
