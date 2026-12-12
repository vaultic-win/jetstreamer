# Epoch 256 periodic ready-status qualification

This packet describes a **fleet-only** Rust build for the current E256
delivery. Keep the delivery native roster, operational fleet, uploader and
all prior receipts in place. No build, launch, remote action, deletion,
reservation or delivery success is implied by this source packet.

## Source and metadata checks

Publish only the **final restored descendant** that includes this directory
and the private build revision in its ancestry. The private revision must
never be the published branch tip.

* Base `b5fd56094b681c47890fe541ced0861fbdd6b151`
* Private build `ce7967de9ddc27dbaf1355ff844450fc80d5131f`
* Restored ancestor `b74d0fb494480831d4b111d9c2bfb97feae306b3`

Both modified modules in the private build have literal copies at the
restored tip. The roster `foundation_roster.rs` must equal
`foundation_roster_delivery256.rs` there, and `status_fallback_ready.rs`
must equal `status_fallback_ready_periodic256.rs` there. Each comparison
uses the build's canonical file on the left and the published copy on
the right. The published canonical files retain their older bytes. The
new `status_fallback_ready/periodic256.rs` has one digest in both revisions.
The original `periodic296.rs` remains unchanged.

The controls are the accepted E256 native build `c23e5702`, its release
`c0e732dd`, and fleet build `08df3cb8`. Full paths, digests, prior exact
selectors, three compiler vectors, 34 dependencies, and the two existing
environment additions are in `qualification.json`. This packet preserves
the 88 native test prerequisites without rebuilding native.

From a clean checkout of the final source, the following commands only
read local Git and the pinned, small compiler metadata. Set `TIP` to
the actual containing revision. The parent independently verifies the
published branch before preparing the kit. Use a separate fresh private
checkout for the frozen compiler inputs.

```sh
U=scripts/horizon_foundation_delivery247_20261124/epoch256_periodic_ready
sudo -n /usr/bin/python3 -IB "$U/test_metadata.py" -v
sudo -n /usr/bin/python3 -IB "$U/review.py" --tip "$TIP"
git worktree add --detach "$PRIVATE_TREE" ce7967de9ddc27dbaf1355ff844450fc80d5131f
sudo -n /usr/bin/python3 -IB "$U/review.py" --tip "$TIP" --private-tree "$PRIVATE_TREE"
```

The review checks 710 distinct prior control inputs, the 77 compiled
reader paths and the 28 published reader comparison scopes. The build
checkout must be clean. The metadata tests use an in-memory synthetic
path and plan digest only. No generated controller is imported or run.

## Required later evidence

Wait for the actual uploader completion from the qualified Rust collector
and the latest successful periodic status update for epoch 256. Select
one original periodic publication folder ending in `/256`. Its authenticated
readback and exact payload must agree. The previous status must be older.
The status owner must be the exact uploader invocation, with its launch,
admission and pipeline claim. Only a live verification, upload or readback
sample can qualify. A replay or a status from an earlier invocation does
not qualify. Preserve the original quoted ETags, evidence and byte streams.

The owner supplies one root-owned, single-link, mode 0400 file at
`/var/lib/jetstreamer/horizon256-periodic-ready-cleanup-v1/plan.json`.
The plan uses these fields, with all references expressed as objects
containing only `path` and `sha256`. Use absolute canonical paths and
SHA-256 digests of the actual original bytes. Never invent a reference.

| Field | Required value |
| --- | --- |
| `schema` | `jetstreamer-r2-foundation256-periodic-ready-status-plan-v1` |
| `bucket` | `solana-archive-with-accounts-data` |
| `epoch` | `256` |
| `status_delete_authorized` | `true` only with separate authorization |
| `archive_or_sidecar_mutations` | `false` |
| `fallback_completion` | Periodic folder's `completion.json` reference |
| `raw_status` | Same folder's `readback.json` reference |
| `operator_intent` | Same folder's `intent.json` reference, which binds `payload.json` |
| `operator_before` | Same folder's `before.json` reference |
| `delivery256` | `/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/completion.json` reference |
| `archive_receipt` | `/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/receipts/epoch-256.r2.json` reference |
| `deletion_intent` | `/home/ubuntu/.jetstreamer-private/horizon256-periodic-ready-cleanup-v1/epoch-256.fallback-ready-status-delete-intent.json` |
| `deletion_receipt` | `/home/ubuntu/.jetstreamer-private/horizon256-periodic-ready-cleanup-v1/epoch-256.fallback-ready-status-deletion.json` |

Before the real-input test, the evidence destination parent must exist as
a root-private 0700 directory. The original archive receipt is root 0600.
The periodic receipt chain, pipeline claim, launch, admission, handoff,
Rust completion and reader proofs are original root 0400 files. The
common reader limits the plan, status, prior status, completion of the
status update, payload, archive receipt and playback acceptance to 16 KiB
each. Other observer documents are bounded at 4 MiB. The handler checks
the actual committed cohort, exact PID 1 success and physical drain, the
whole-object SHA-256 readback, local full verification with both edges,
and equal local and direct public playback covering 432,000 positions.

## Later qualification by the parent

After the actual plan exists, set `PLAN_SHA256` to its digest, `TIP` to
the verified local tracking revision of `origin/account-updates`, and
`STAGE` to an unused absolute metadata directory outside any active kit.
The next command renders inert files and does not execute the builder.

```sh
sudo -n /usr/bin/python3 -IB "$U/prepare.py" --private-tree "$PRIVATE_TREE" \
  --tip "$TIP" --stage "$STAGE" --plan-sha256 "$PLAN_SHA256"
```

Review `prepared.json` and `deployment-plan.json` and the five proposed
members. The proposal names the new destination
`/var/lib/jetstreamer/horizon256-periodic-ready-fleet-build-v1`.
The owner separately seals those files using the established Rust sealer,
provides an empty private output directory and verifies the sealed
metadata. The proposed `admit.py` retains the original locked fit using
the accepted E256 release, projector `2755ff6a` and fitter `e38a73d5`.
The proposal uses CPUs 0 through 3 with siblings 64 through 67, 6 GiB
without swap, a 1 GiB private temporary filesystem, 128 MiB persistent
allowance and 240 seconds maximum. Require a fresh full fit and adequate
report headroom at actual admission.

The builder checks the plan and registry digests before compilation and
after the tests. Require all original suites and all 51 explicit tests,
including the ignored real E296 case. The six extra E256 selectors
include five normal cases and the mandatory ignored real-input test
`status_fallback_ready::periodic256::tests::actual_periodic256_ready_plan_binds_original_receipts`.
The expected input counts are 353 for the fleet binary, 275 for the
singleton library and 409 for reader tests, with 681 distinct paths.
The unchanged native source map has 307 entries.

The owner must independently verify the launch, admission, artifact,
actual PID 1 success and physical drain. The next comparison checks the
accepted test transcripts and source maps only after that acceptance.

```sh
sudo -n /usr/bin/python3 -IB "$U/review.py" --tip "$TIP" --private-tree "$PRIVATE_TREE" \
  --accepted-build "$ACTUAL_ACCEPTANCE" "$ACTUAL_ACCEPTANCE_SHA256"
```

## Status lifecycle

The existing Rust `status-delete-fallback-ready` handler consumes the
actual plan, plan SHA-256 and accepted executable SHA-256. Its optional
`--check-only` mode already makes authenticated remote requests. Neither
mode belongs to source review. The handler first validates the ready
archive and checksum, checks the original raw status and ETag, and
persists a durable intent. It rechecks the whole binding before the
single conditional request on `epoch-256.epoch-status.json`. It verifies
absence and the ready pair again, then persists the completion. Recovery
from absence requires the exact matching prior durable intent. If a
different status appeared, stop and reconcile the actual latest receipt.

E256 creates both evidence files as root-private 0400 while other
handlers retain their original modes. Reporting must retain the incident
until the actual intent, completion and authenticated status absence are
all verified. No archive, sidecar or local retirement is part of this
operation.
