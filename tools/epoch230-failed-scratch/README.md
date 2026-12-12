# Epoch 230 failed replay scratch, ending at slot 99689371

This local Rust binary addresses the original retained-disk-v1 failure, producer invocation `1d77cf51874f4131bfee8d78491abc84`. The qualified worker received SIGTERM when its guard measured 206,803,169,280 bytes against a 206,158,430,208-byte ceiling. The producer's recorded systemd Result is success, with ExecMainCode 2 and ExecMainStatus 15. The terminal receipt records failure, drained producer and guard, and null private output. Production success, checkpoint verification and publication require other evidence.

## Eligible directories

Each call takes exactly one of these relative scopes. The last column is the coordinator's earlier allocated-byte measurement, including directory allocation. Retirement receipts count only the file blocks actually disposed.

| Scope | Exact inode on device 66305 | Earlier allocated bytes |
| --- | ---: | ---: |
| accounts-state/0 | 58204261 | 49,547,063,296 |
| accounts-state/1 | 58204264 | 49,550,897,152 |
| accounts-state/2 | 58204265 | 49,998,684,160 |
| accounts-state/3 | 58204267 | 48,965,062,656 |
| unpacked/accounts | 57709246 | 2,630,541,312 |

All scopes lie beneath the exact private failed run, `scratch/.historical-runtime/jetstreamer-historical-parent-ty268r/jetstreamer-historical-v1.6.20-XMazJ8`. The binary binds all five supplied ancestor inode identities and all directory owner/mode/device identities. It accepts flat regular, single-link numeric `slot.id` members. A foreign file, subtree, symlink, hardlink, device transition, writable-by-others file or changing target refuses that scope. Other scopes can qualify independently. No path argument accepts the retry generation.

The exact worker's `historical-runtime/v1_6_20/worker/src/snapshot.rs` creates four ephemeral account paths and regenerates its unpacked account files from the retained bootstrap. For the optional unpacked scope, the operator must also supply an independently qualified exact byte-comparison receipt covering the classifier's ledger. Until then leave that scope in place. Preserve the run root, empty shard directories, bound worker, snapshots, genesis, source, indexes, ledger, partial output and every receipt. The tool cannot remove those paths.

## Qualification and modes

The standalone Cargo.lock derives from tools/horizon275-scratch-retire. Use an isolated admitted compiler with the pinned offline cache. Capture artifact hashes and actual PID 1 success and drain. Root owns fit, compiler launch, review and any disposition. From this package run:

```text
cargo test --offline --locked
cargo test --offline --locked evidence::genuine_failed_evidence -- --exact --ignored
cargo test --offline --locked retire::disposable_batch_recovery -- --exact --ignored
cargo build --release --offline --locked
```

The ignored evidence test reads the original failure, terminal and linked small control receipts on the Foundation host. Pure tests use tempdirs and synthetic evidence. Before production qualify the target host's systemd properties, ext4 O_TMPFILE/linkat and renameat2 support, mount namespace census and interruption behavior in a disposable same-filesystem fixture. An admitted root process must see the original host PID 1 and relevant filesystem; allow the required read-only procfs and systemd access. No network or R2 credentials are required. Run in an exclusive reporting-compatible window under hard resource bounds. A starting proposal is 2 GiB RAM, zero swap, two actually free physical cores and 512 MiB filesystem evidence **per scope**. Allow 20,859,659,246 bytes of original bootstrap/index/genesis reads plus binary and receipt hashes for each check or retirement execution. The classifier inspects metadata only and uses no evidence directory. Maximum one million leaves per scope, 384 MiB serialized ledger and 1,024 files per durable batch. The target host's scan throughput and free headroom must determine duration. Budget the cycle locks across both consumer checks and all remaining work.

```text
epoch230-failed-scratch classify accounts-state/2
epoch230-failed-scratch check accounts-state/2 CHECK_REVIEW_SHA256
epoch230-failed-scratch retire accounts-state/2 APPLY_REVIEW_SHA256 CHECKED_LEDGER_SHA256
```

1. Classify a selected scope under the existing cycle and local-mutation locks. Record its file count, reproducible ledger digest and physical leaf bytes. Classification reads the exact failure evidence and cannot authorize unlink.
2. Supply an independently reviewed, root-owned, nonwritable `review-<sha256>.json` under `/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-dec12-v1`. Pre-create only this dedicated root:root 0700 directory on the target device. At check, the binary rehashes the four original source inodes against the genuine readonly bindings, including device, inode, mode, ownership, size and timestamps. It also rehashes source/fixture/predecessor evidence, checkpoint names, node, guard, original worker and the bound worker. Fresh live/staged checks run before the second capture. At stable equality, check writes an immutable scope ledger and check receipt.
3. For an authorized exact disposition, use a separate fresh review that binds the earlier check review and the exact checked ledger. The binary revalidates all retained inputs, direct/staged evidence and owners under both locks. It moves selected original leaves using descriptor-relative RENAME_NOREPLACE into a private root-owned same-device quarantine. Every exact file/parent identity is checked. It fsyncs both directories and immutable intent/parked records. After *all* original names are parked it repeats the full consumer checks before unlinking any quarantined file. Root-owned quarantine prevents reopening parked files through the original UID's directories. Unknown replacements stay retained. A separate fsynced unlink-intent after the second census permits recovery of an interrupted unlink. Missing originals before an intent, or without their parked inode during an interrupted move, stop the operation. A wrong inode observed following rename remains in quarantine for manual custody review.
4. On interruption preserve the entire evidence directory, including quarantine. Reissue the same ledger under a newly validated current review after diagnosing any gate. Completion requires empty old shard and quarantine, exact batch evidence, measured removed bytes and filesystem available bytes before/after. Disk activity by other jobs can affect that free-space difference. Partial operations supply zero completed reclaim credit until reconciled.

## Review contract

Required fields are `schema=foundation-230-original-failed-scratch-review-v1`, current host `boot_id` (hyphenated), `recorded_unix_seconds`, original IID in `original_iid`, exact `run_root`, `run_inode=57709206`, `work_inode=57709242`, one `scope` and its `target_inode`, and `qualified_binary_sha256`. The review is valid for 1,800 seconds. Supply hash-bound JSON references under `accepted_owner_roster`, `staged_launch_review` and `reproduction_review`. Each reference has absolute path and SHA-256. These must be independently produced and reviewed by the coordinator. Their assertions cover indirect dispatch, pending work and schedules, which cannot be inferred solely from a process scan.

Set the following fields only after positive independent evidence: `no_staged_or_indirect_reader`, `private_failed_generation_obsolete`, `retained_inputs_sufficient_for_reproduction`, `replay_owner_will_not_resume_failed_generation`, `all_activation_sources_reviewed`. The owner must also serialize any new launch or retirement through the same two locks. For prior inactive definitions explicitly reviewed as unqueued and untriggered, optional rows in `inactive_original_definitions` bind exact original unit, canonical path and digest, plus `no_queued_or_indirect_activation=true`. A wants/requires/upholds activation link to an allowed definition refuses the review.

The optional unpacked scope requires `unpacked_ledger_sha256` plus `unpacked_reproduction` pointing to the genuine per-leaf comparison summary. Its schema is `foundation-230-original-unpacked-leaf-byte-comparison-v1`. It must bind `original_iid`, `target_inode=57709246`, `snapshot_sha256` from the original readonly binding, `ledger_sha256`, `all_files_match=true`, and empty `different` and `missing` arrays. The coordinator must authenticate that the exact comparator checked all ledger entries against the retained snapshot. The classification digest can be obtained ahead of that comparison.

A disposition review additionally supplies `checked_review_sha256` and `retirement_authorized_ledger_sha256`. The program never generates its own operator review. It checks exact PID1 states and system cgroups, system/user/cron definitions, actual process/thread references, mapped device/inode pairs, namespace bind roots and targets, held namespace descriptors and loop backing files. Unresolved or inaccessible state refuses disposal. Conservative checks may require a documented narrower dependency classification. Preserve the failed run and all unrelated lanes while resolving any such gate.

## Source lineage

The existing tools/horizon275-scratch-retire profiles for E229 parking and E230 snapshot disposal have different evidence contracts. This package takes its descriptor and identity rules from scripts/horizon_standard_backfill_scratch_retirement_20261110_v1/source/stopped_tree.rs and scripts/horizon_epoch145_guarded_export_20261121_v1/stable.rs. The staged/indirect review model follows the same retirement donor's common.rs. The reference checks extend tools/epoch251-duplicate-index-retire/src/process_references.rs with per-thread namespace and device/inode comparisons. No existing operator binary or registry is modified.
