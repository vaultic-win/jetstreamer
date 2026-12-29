# Coordinator state machine audit

The largest avoidable cost was replaying an epoch after a full diagnostic had already generated a complete ledger. The coordinator now reserves that ledger for verification and transfers it into the regular publisher. A failed or partial comparison stays in repair. An epoch already swept by an older controller still needs a new producer.

## What can run again

| State or path | Evidence to retain | Rule on restart or retry |
| --- | --- | --- |
| Reconcile, External, ReadyPair | Authenticated pair and status inventory, assignment, boundary records | Recheck ownership and freshness. An observed remote pair does not prove a local delivery. |
| Planned, Preflight, Acquire | Chosen source, object generation, completed ranges, snapshot, storage consumers | Park ordinary work when the canonical destination is occupied. Keep local claims. Recheck the plan, release and budget at reservation. |
| Warmup, Generate | Original order, scope, progress, output identity, terminal and drain | Do not duplicate a running owner. Once replay exits cleanly and drains, a late request to yield cannot turn successful generation into a new replay. |
| Repair, ValidateFix | Original failed attempt, ticket, comparison, workspace claim and drain | Reserve a complete diagnostic before sweeping. Keep the last checked archive digest across transfer retries. Do not dispatch new repair turns for a transfer in progress. |
| Reconcile to LocalChecks | Checked batch, file identities, transfer journal and disjoint delivery allocation | Resume either side of the directory rename. Release empty input claims. Do not synthesize a producer, copy a large file or acquire another snapshot. |
| LocalChecks, Upload | Pinned reader, source, local acceptance, conditional upload intent and parts | Retain separate checks for local integrity and decode. Only resume a provably owned upload. Keep the old status until a checked handoff. |
| Readback, Playback, Commit | Exact object, authenticated readback, public plugin result, source check, marker | A local hash cannot verify the remote bytes. Require both readback and playback. Publish the matching checksum last. |
| Landed | Durable delivery proof, boundary and status retirement, held-reader checks, removal journal | Retire exact obsolete files and old attempts. Keep shared inputs until their last consumer releases them. Reconcile interrupted deletion before compaction. |
| Attention and interrupted work | Last proved owner, effect, fault and physical custody | Do not treat a missing process, ETA or ambiguous response as successful completion. |
| Capture and historical backfill | Coverage, slots, source handoff and paid resource reservations | Keep live and historical ownership disjoint. Preserve independent audit obligations. |

## Changes in this upgrade

The [diagnostic collector](../../src/engine/diagnostic/promote.rs) records four durable steps before committing the delivery attempt. Recovery checks an existing result before starting new work. The [storage transfer](../../src/storage/promote.rs) preserves archive inodes and fails on an occupied destination or a foreign member. The [reservation checks](../../src/engine/dispatch.rs) and late-yield fix address scheduling findings 1, 2 and 4. The reporter handles a definitive throttle on the first promoted delivery handoff. That narrow retry does not resolve every status error during playback.

## Remaining work, in priority order

1. Fix the repair loan deadline and the retirement of earlier entered delivery failures. Both can repeat indefinitely without a new fact. Preserve the exact authority and physical checks at the irreversible step.
2. Save completed investigation turns through transient database errors. Isolate malformed per-ticket projections and surface unresolved reviews before offering related worker upgrades.
3. Reuse verified upload and playback checkpoints where the same bytes, reader, version and custody can be proved. Resolve pending writes before starting another reader.
4. Measure time spent on repeated status writes, inventories, storage scans and idle repair polling. Keep owner changes, stale estimate corrections and mandatory inventory refreshes immediate.
5. Exercise the live-capture and handoff faults separately from ordinary archive generation.

The three reviews below describe the paths examined and proposed fault tests. Their line numbers refer to the source at review time. Function names and linked modules identify the paths after edits. These are potential failure modes. The review did not measure incident frequency or predict a percentage speedup.

- [Scheduling, replay and live capture](scheduling.md) covers 17 findings.
- [Repair and recovery](repairs.md) covers 8 findings.
- [Delivery, storage and landing](delivery.md) covers 16 findings.

Regression tests for the changes run with `cargo test --locked --offline -- --test-threads=1` in `generation-supervisor`. They use fixtures for the diagnostic and archive, interrupted transfers, stale ownership, storage conflicts, cooperative yields and conditional publication. They never publish a real object. A live landing and physical cleanup require independent evidence.
