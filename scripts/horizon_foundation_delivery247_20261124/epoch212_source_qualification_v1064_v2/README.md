# Epoch 212 source through slot 91,720,454, second build

The first build failed during test compilation with Rust E0618. Its
local capture value shadowed the function needed for authenticated
metadata. V2 names both function calls explicitly and uses the original
offline value throughout. The new regression checks the exact join
between the offline and authenticated captures.

Keep the failed V1 unit, checkout and all receipts intact. The new
controller verifies the immutable failure receipt `85480bdf` and the
six exact admissions, launch, exit, command and log records it identifies.
It requires the original test compiler arguments after accounting for
the new source and output paths, both PID 1 failure records and both
physical drain checks. V2 uses separate service names and directories.
The checks run during preparation, before service release, inside the
actor and during collection. No V1 acceptance can authorize V2.

This package proposes a reader rule for exactly 84,913 positions beginning
at 91,635,542. The verified bootstrap stays at 91,635,541. The last
verified position is 91,692,166. No held input or historical receipt is
replaced. The prior acceptance `7b54ea62`, drain `35c83486` and comparison
`4dc2112b` establish the evidence for this work. They grant no permission
to start a successor.

## What the comparison proves

The offline service repeats the failed four-exclusion comparison, its
three-candidate diagnostic and the independently verified alternate
comparison. It preserves the original 432,000-query search, positions,
descriptors, distinct full hashes, matching low 24 bits, lookup steps,
CID and extent for every pair. The old packet must reproduce in full.
Only the checkout path of the identical basis file may change. The service
compares the original bitmap, checkpoint names and 24,701 keyed rows
byte for byte and retains their original paths.

The reader checks the SHA-256 of the original 14,609,503-byte slot index
and requires index epoch 212, target epoch 212 and the exact full interval.
Each of the seven exceptions must still be a legacy hit and a finalized
absence. The reader requires identical observations everywhere else.

| Gap query | Required evidence |
|---|---|
| 91,638,123, 91,647,491, 91,659,980, 91,686,820 | Original verified prefix and all earlier proofs |
| 91,699,447 | Alternate 91,691,175 remains present in the verified prefix |
| 91,700,826 | Alternate 91,862,028 has independent finalized ancestry |
| 91,712,944 | Alternate 91,804,409 has independent finalized ancestry |

There are 74,107 legacy hits within the requested interval. The reader
must return 74,100 blocks and 10,813 skips. The new interval has 28,288
positions, 24,700 blocks and 3,588 skips. Its indexed span starts at
61,151,135,096 and ends just before 77,228,057,912. The full indexed span
covers 48,238,353,652 bytes. The CID index is read by key. No whole-CID
hash, CAR decode, archive scan or index mutation is claimed.

## Offline review

The following tests use the approved closed controls, the original
metadata rows and synthetic authenticated captures. They create no stage,
request no census and read no held index or archive. With the environment
variable omitted, the tests that require the original controls are skipped.

```sh
base=scripts/horizon_foundation_delivery247_20261124
pkg="$base/epoch212_source_qualification_v1064_v2"
policy="$base/epoch212_after91692166_source"
sudo -n env E212_APPROVED_V1_FAILURE=1 /usr/bin/python3 -IB "$pkg/test_failed_v1.py"
sudo -n env E212_APPROVED_POLICY=1 /usr/bin/python3 -IB "$pkg/test_policy.py"
sudo -n env E229_APPROVED_POLICY=1 /usr/bin/python3 -IB "$pkg/test_role229.py"
rustfmt --edition 2024 --check tools/horizon257-source-profile/src/bin/epoch212_source_qualification_v1064_v2.rs
```

## Admission after the epoch 229 exit

The routine V1063 observation at 22:02:58 UTC on December 13 captured
the epoch 229 producer and terminal watcher. PID 1 recorded exit status 1
at 22:07:49.629067 UTC. The terminal receipt `51c8e3c4` and captured
exit `df32a20c` bind this failure to invocation
`2402d10cd5884ddcb55eb3f7ce3473d3`. The terminal gives no replay or
verification credit. Its endpoint describes the requested range.

The original reader and all earlier evidence remain unchanged. The
additional sealed member `role229.py` checks nine immutable receipts,
including the exact registration, watcher, guard plan, installation and
verification controls. The operator verifies their owner, group, mode,
size and SHA-256. Its source is pinned by `runtime.py`, which reconstructs
the complete pricing module from the original V5b donor and the reviewed
changes. The deployment plan has 15 members including `failed_v1.py` and `sources.json`.

Use a current compatible routine completion. The V1064 window expired
before V2 review. Use V1065 or a later compatible report with no active
epoch 229 owner. Only
the V1063 report may contain the original epoch 229 producer and watcher.
The fresh census must follow the recorded failure and have no epoch 229
registration, owner, guard or verification handoff. The controller also
checks all seven services, cgroups and the timer, and requires the absence
of new verifier or strict-comparison admissions. A different owner, a
partial drain or renewed work blocks admission. Every check of the live
state in this package belongs to the operator at actual admission.

The original report stays intact. Only the exact historical producer
pin is retired during reconciliation. The native capacity ledger,
including all owners, the two remaining guarded replays, the epoch 227
controller, epoch 256 delivery and 26 GiB of held RAM, is never reduced.
The prior checks of epoch 231 and epoch 227 membership still apply.
Before authorizing the inert service, the controller checks the current
role again. At collection, it rebinds the historical proof and the
original admission ledger. No subsequent live status is inferred.

## Owner execution after publication

Use a published checkout containing this package and the unchanged donors.
Keep the same checkout and original published `revision` for both stages.
Each stage independently checks the current remote source, a compatible
routine completion, a new full V5b census, exact owners and guards, the
E227 controller, E256 delivery and the 26 GiB held RAM charge. Changes to
those bindings require review. Keep the cycle clear of unregistered work
and automatic verifier admissions. The controller requires more than 210
seconds until the next scheduled cut. It checks the fresh fit again under
the cycle lock before releasing the private service.

| Stage | Physical CPUs | RAM including private temporary files | Swap | Persistent growth | Maximum |
|---|---|---:|---:|---:|---:|
| Build and compare | 20–21 with siblings 84–85 free | 1 GiB | 0 | 128 MiB | 120 s |
| Qualify from authenticated metadata | Same | 512 MiB | 0 | 128 MiB | 120 s |

The budgets reserve no resources. Use the actual current `report` path,
`report_sha` and published `revision`. Run review and preparation separately.
Require identical plan digests from both commands and the Rust sealer.
Use that actual `plan_sha` for the final command.

```sh
audit=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
stage="$audit/212-91720454-source-policy-build-dec13-v2"
kit=/var/lib/jetstreamer/horizon212-91720454-source-policy-build-dec13-v2
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" review build --revision "$revision" --report "$report" "$report_sha" --stage "$stage"
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" prepare build --revision "$revision" --report "$report" "$report_sha" --stage "$stage"
sudo -n /usr/bin/python3 -IB "$stage/seal.py"
sudo -n /usr/bin/python3 -IB "$kit/qualify.py" --deployment-plan-sha "$plan_sha"
```

This stage works without GCS access. It retains the original Rust compiler,
flags, three dependencies and all 27 ordinary plus four explicitly selected
tests from V1. It adds the authenticated capture regression.
Verify all 28 ordinary and all four
selected results, PID 1 success, physical drain and namespace closure.
Use the SHA-256 of this kit's `accepted-build.json` as `build_sha`. Its
`output/offline-comparison.json` has 226 exact input references. All
source qualification, correction, normalization, replay and publication
permissions remain false.

## Separate authenticated metadata window

After authenticated access is restored, use the existing separately
admitted UID 1000 capture service and its private header directory as
described in [the original request plan](../epoch212_after91692166_source/README.md).
Permit only the six generation-qualified metadata descriptions. There is
no snapshot transfer. Preserve the original 127 RPC files and evidence
from every prior attempt. The capture actor stores the new descriptions
only after all six queries succeed and refuses to overwrite partial files.

Record the owner’s actual UTC Unix second immediately before the GCS
phase as `gcs_not_before_unix`. The first command below is the payload of
that separately bounded metadata service. Require a real successful exit
and physical drain. Use the actual `retrieval.json` digest in the second
command. Never use the digest of the older RPC-only receipt in its place.

```sh
rpc_sha=45a6fb0fb5bc0361dbff809e7d764496d1f1a171c105e00041336a45fb74a867
/usr/bin/python3 -IB "$policy/capture_headers.py" --through 91720454 --phase gcs --rpc-sha "$rpc_sha"
sudo -n /usr/bin/python3 -IB "$policy/review_capture.py" --through 91720454 "$retrieval_sha"
```

## Qualification with the accepted V2 binary

Supply a current compatible report and the same source revision used for
the offline build. Use a new stage directory, a fresh fit and the actual
new `plan_sha`. The report path and digest may advance independently of the accepted
build. The same source revision, checkout, member digests, proven prior
controls and recipes are required. Each stage uses its own fresh fit.
The second task executes only the accepted binary. It
repeats the full evidence comparison, checks the accepted build and output
digests, and reuses the authenticated result without network access.

```sh
stage="$audit/212-91720454-source-policy-qualify-dec13-v2"
kit=/var/lib/jetstreamer/horizon212-91720454-source-policy-qualify-dec13-v2
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" review qualify --revision "$revision" --report "$report" "$report_sha" --stage "$stage" --compiler-sha "$build_sha" --retrieval-sha "$retrieval_sha" --gcs-not-before-unix "$gcs_not_before_unix"
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" prepare qualify --revision "$revision" --report "$report" "$report_sha" --stage "$stage" --compiler-sha "$build_sha" --retrieval-sha "$retrieval_sha" --gcs-not-before-unix "$gcs_not_before_unix"
sudo -n /usr/bin/python3 -IB "$stage/seal.py"
sudo -n /usr/bin/python3 -IB "$kit/qualify.py" --deployment-plan-sha "$plan_sha"
```

The six descriptions cover the bootstrap, seam and four new checkpoints.
They must match the exact names, versions, sizes, CRC32C, MD5, every
provided identity alias and the same saved RPC evidence. The oldest
description may be at most 1,800 seconds old at final validation. Each
timestamp must follow the recorded owner start and precede completion.
A stale or partial generation requires a separate reviewed recovery.
If collection alone is interrupted after a successful service exit,
append `--collect-exit-sha "$exit_sha"` to the corresponding final command
using the actual `exit.json` digest. This collects the original exit once
without starting another worker.

Require the final acceptance, matching service identity, PID 1 success,
complete drain, namespace closure and exact readback of the 237-reference
`output/source-candidate.json`. Only this authenticated path can report
`source_qualified=true`. Its scope is source metadata. The parent reader,
worker probe, production admission, full PoH and strict comparison still
need separate qualification. Preserve all nine prior ten-field checkpoints
and the raw write range [92,024,232,604, 92,150,856,689). Require strict
comparison over all 56,625 earlier positions, including 49,400 blocks and
7,225 skips. No normalization or raw write translation is authorized.
