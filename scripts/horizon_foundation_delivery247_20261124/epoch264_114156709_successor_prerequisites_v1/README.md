# E264 114156709 successor prerequisite draft

This source-only review extends compiler wrapper commit `7b31cc087`. It reads
only explicitly named immutable metadata. It runs no operational helper, Rust
binary, service, census, payload scan, transfer or cleanup. All output uses a
separate draft schema and leaves production authority false.

## Completed predecessor and remaining gate

Actual strict receipt `9a1df719`, completion `c5060a43` and verifier drain
`b4f3f5e1` match terminal `70327626`, full PoH `ac0cd349`, launch `ef72b33d`
and V4 admission `79f0a434`. The metadata constraints in the corrected Rust
closure function agree with those real receipts. The existing 7b31 V4 wrapper
also accepts the authentic V1028 report and later E231 registration `7936ac98`
after E264 verification completed. This is an offline compatibility review;
the Rust `close` command has not run.

The terminal's exact ten-field checkpoint now gives raw write cursor
**183047151723** at slot **114149276**. The successor's strict comparison must
cover all 20,740 predecessor positions, 19,700 blocks and 1,040 skips, with raw
range **182944945730–183047151723** and every record field unchanged. Do not
reuse the earlier 13,316-position comparison ending at 183010474163.

Still required for actual close: successful bounded Rust source qualification,
the parent's physical closure export, the actual invocation-bound late guard
event and current held-input/output identity checks. The final terminal records
a failed guard after successful producer exit. Its receipt is retained as such;
no success label is substituted. All mounts and no-consumer checks remain
parent-owned runtime work.

## Exact parent and worker reuse

The existing parent `4e33c2fc` has the accepted feature map:
`jetstreamer-node/default`, `jetstreamer-firehose/default`, and no
`jetstreamer-horizon` feature. Parent build `cd71b6cf` and compiled manifest
`89f54099` identify it. In that manifest `historical.rs` is **e28b1381** and
`historical_replay.rs` is **ad294772**. These are different files; the donor
route's `parent_historical_source_sha256` correctly refers to the former.
There is no source-hash mismatch.

Reuse the exact stock v1.7.15 worker `88581898`. Its working copied-worker route
is independently evidenced by namespace drain `6736057a` and EOF drain
`f910a36d`. This review does not invent a worker Cargo feature map. A new
endpoint does not itself require recompiling either executable. Bind the exact
parent build/features, worker artifact and source lineage again when preparing
the new scoped fixtures. New native roster/collector/fleet routes for the
114156709 profile still need separate control qualification.

## Next concrete prerequisite

After actual source close, render the successor runtime at
`horizon264-114156709-retained-disk-v1` and the distinct run root named in
`draft-profile.json`. Preserve producer CPUs **28–33**, guard **34**, terminal
**35**, the seven exact source paths/inodes/hashes and the unchanged stock
executables. Only the seven destination roots change. There is no input copy,
new bootstrap download or terminal snapshot transfer.

The checkpoint list has five exact names. Four full ten-field checkpoints are
already proven (114128536, 114135306, 114141852 and 114149276). The final
114156709 account hash/blockhash come from the source packet; its future Bank
hash and raw cursor stay unknown until genuine replay evidence.

Prepare two sequential, separately admitted fixtures using the proven mount,
privilege-drop and readable guard-proof helpers:

1. Workerless namespace on CPU 28 plus guard 34: exact new destinations, all
   seven readonly inputs, noexec worker source, current loopback-only private
   network, and actual UID/GID/capability drop. No parent restore or worker
   protocol request. Prove direct worker execution remains denied.
2. Guarded hash-copy/EOF using the same worker: one bounded 6,511,712-byte
   copy in the execution-child directory, zero protocol frames, child identity
   and namespace checks, then real successful PID1 and complete drain.

Each fixture uses 2 GiB plus a 1 GiB guard, a 144 MiB evidence/workspace cap,
90-second maximum, and an independent fresh V4 full-roster fit containing the
actual E231 registration. Their source/target/profile and current source-close
receipts must be rebound; old fixture successes are donors, not successor
qualification. Only after those checks should the producer launcher be sealed
with the new native/collector/fleet route and automatic verification handoff.

## Conservative staging and retirement budget

The draft uses a **688 GiB** complete tree, **10 GiB** sampling allowance and
**128 MiB** evidence: **698.125 GiB** incremental candidate disk. It covers the
historical 673.03 GiB stress estimate with about 15 GiB tree headroom. The
597.27 GiB latest-slope forecast and 623.82 GiB maximum anchored estimate are
forecasts, not measurements of the closed tree. The prior 484 GiB cap is
unchanged. Alternatives remain 640, 672 and 704 GiB, subject to the fresh fit.

The conservative RAM candidate is **176 GiB** for replay, plus 1 GiB guard,
2 GiB terminal watcher and at most 512 MiB startup controller. The maximum
lifecycle subtotal is **179.5 GiB**. 144 GiB completed the last run but had
reclaim pressure; 160/176 GiB are throughput alternatives, not established
minimums. The complete host roster still determines admission.

The new archive's linear compressed-size estimate is below 16 GiB. A 16 GiB
archive component is already inside the 688 GiB tree; there is no separate
archive reservation. Keep the actual predecessor archive and manifest
(**9,467,465,579 bytes**) for the new full strict comparison. Keep the seven
shared inputs (**26,961,723,602 logical bytes**) once, including the cold
bootstrap and the historical source index files outside the current run root.

`staging-retirement.json` lists only the closed 114149276 run's `ledger`,
`scratch` and `state` as prospective retirement roots. They are not deletion
commands. After current closure and no-consumer/mount proofs, the owner can
retire those exact roots while retaining the current archive, shared sources,
old runtime/verification receipts and source metadata. Do not remove the
114058310 root containing the still-held shared indexes. No reclaim is credited
before measured retirement. Closed occupancy is already in filesystem free
space; do not reserve the old 484 GiB cap again.

Known overlap is approximately **1185.79 GiB** before retirement using the
estimated old tree, or **732.18 GiB** after verified scratch retirement while
retaining the current archive, shared inputs and old metadata. Those subtotals
exclude other epochs, older shards, existing executables and caches; all remain
in the actual filesystem baseline. If a fresh fit needs rotation, use only the
owner's existing authorized holding lifecycle for closed, consumer-free data,
with full readback before local retirement. This source grants no transfer or
retirement authority.

## Offline review

Run `python3 -IB test_review.py` from this package to repeat the metadata and
negative checks. `python3 -IB review.py` prints the full inert review without
writing a campaign path. The checked-in JSON drafts are outputs of that review.
All runtime receipts, candidate source identity, actual capacity and admission
remain unbound or explicitly false until the root operator performs them.
