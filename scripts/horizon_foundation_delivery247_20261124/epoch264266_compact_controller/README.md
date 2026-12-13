# E264/E266 private compact diagnostics

This package reuses the released E212 admission/collection controller and V5b
full-roster accounting. It compiles the existing E264/E266 diagnostic once, then
admits each comparison separately against its own fresh native census. It is
source preparation, not evidence that a build or comparison has run.

The native source and compiled `pins.json` from `1024e950b` are unchanged. Both
that ancestry and E212 `d5db19fa6` must be contained in the published revision.
The existing E212 directories and E264/E266 comparison-source package are not
modified. Python only adapts the existing controllers; native Rust owns compact
lookup, raw-table parsing, payload digests and disagreements. Deployment uses the
pinned Rust sealer `2c939dde`.

## Phases and exact bounds

| Mode | Purpose | Producer CPUs | Excluded SMT siblings | Hard RAM | Private no-swap tmpfs | Evidence | Max wall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| build | test compile, all 8 native tests, executable compile | 30–31 | 94–95 | 1 GiB | 128 MiB included | 128 MiB | 120 s |
| 264 | all positions 114128537–114163221, seam 114156709 | 30–31 | 94–95 | 1 GiB | 128 MiB included | 128 MiB | 120 s |
| 266 | all positions 115133734–115181040, seam 115174703 | 60–61 | 124–125 | 1 GiB | 128 MiB included | 128 MiB | 120 s |

Each phase requires over 210 seconds before the next routine observation:
120 seconds of runtime plus 90 seconds of reporting headroom. These bounds are
candidate charges, not reservations. Closed predecessors contribute their actual
occupied filesystem bytes, not unspent replay caps. This diagnostic changes no
replay cap. The original E227/E229/E231 guards and E256 delivery remain charged,
including E227 controller and all 26 GiB held RAM.

A real compatible V1059-or-later completion, all linked control evidence, current
source equality and a fresh unmodified V5b census are mandatory. An unregistered
E230 matrix phase or any other unregistered actor blocks admission. Root must
serialize these phases after actual closure of prior transient work. The source
report supports the actual four-owner V1059 and V1060 records; it makes no claim
that those owners are still live at a later launch.

## Operator commands

Run only after root publishes this commit by ancestry and updates the local
`origin/account-updates`. Use the same checkout and exact revision for the build
and both comparisons. Source/remote equality is checked again before a task is
released. The online Git command runs as ubuntu with a `safe.directory` exception
scoped to that exact canonical checkout, never a global wildcard.

Set these shell variables to actual values from the root's current schedule:

```sh
compact_tree=/home/ubuntu/.jetstreamer-private/foundation264266-compact-controller-dec13
compact_package="$compact_tree/scripts/horizon_foundation_delivery247_20261124/epoch264266_compact_controller"
compact_revision=ACTUAL_PUBLISHED_40_HEX_COMMIT
compact_report=/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-vACTUAL/completion.json
compact_report_sha=ACTUAL_COMPLETION_SHA256
compact_stage=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264266-compact-build-dec13-v1
```

For the single build:

```sh
sudo -n /usr/bin/python3 -IB "$compact_package/prepare.py" review build --revision "$compact_revision" --report "$compact_report" "$compact_report_sha" --stage "$compact_stage"
sudo -n /usr/bin/python3 -IB "$compact_package/prepare.py" prepare build --revision "$compact_revision" --report "$compact_report" "$compact_report_sha" --stage "$compact_stage"
sudo -n /usr/bin/python3 -IB "$compact_stage/seal.py"
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264266-pre-gcs-compact-build-dec13-v1/qualify.py --deployment-plan-sha ACTUAL_BUILD_PLAN_SHA256
```

`prepare review` performs only named source/receipt reads; `prepare prepare`
writes a new metadata staging directory. `seal.py` invokes the Rust sealer.
Only `qualify.py` admits an actor and starts commands. Its exact invocation waits
for a fresh PID/start-tick/invocation/mount-namespace-bound permit before compiling.
All eight native tests must pass with their exact selectors. There are no ignored
native tests. Both depfiles must contain exactly the Rust source and included
pins file. The actual compiler, three accepted rlibs, depfiles and final executable
are rehashed; the final artifact is root-owned 0555. No compact indexes are opened
by the build or tests.

Use the returned SHA-256 of
`/var/lib/jetstreamer/horizon264266-pre-gcs-compact-build-dec13-v1/accepted-build.json`
as `compact_compiler_sha`. This acceptance is valid only with actual PID 1 success,
zero task exit, absent cgroup and no remaining consumer or handle to the private
mount namespace. Each comparison revalidates that whole chain, artifact, depfiles,
source tree and source revision. A fabricated test transcript alone cannot qualify.

For E264, after a fresh compatible completion if necessary:

```sh
compact_compiler_sha=ACTUAL_ACCEPTED_BUILD_SHA256
compact_stage=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-compact-compare-dec13-v1
sudo -n /usr/bin/python3 -IB "$compact_package/prepare.py" review 264 --revision "$compact_revision" --report "$compact_report" "$compact_report_sha" --stage "$compact_stage" --compiler-sha "$compact_compiler_sha"
sudo -n /usr/bin/python3 -IB "$compact_package/prepare.py" prepare 264 --revision "$compact_revision" --report "$compact_report" "$compact_report_sha" --stage "$compact_stage" --compiler-sha "$compact_compiler_sha"
sudo -n /usr/bin/python3 -IB "$compact_stage/seal.py"
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114163221-compact-compare-dec13-v1/qualify.py --deployment-plan-sha ACTUAL_264_PLAN_SHA256
```

For E266, reuse that same `compact_compiler_sha`, change mode to `266`, stage to
`.../266-compact-compare-dec13-v1`, and qualify exactly:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon266-115181040-compact-compare-dec13-v1/qualify.py --deployment-plan-sha ACTUAL_266_PLAN_SHA256
```

The machine-readable handoff contains all four command vectors for all three
phases. The raw native comparison vectors are exactly:

```text
/var/lib/jetstreamer/horizon264266-pre-gcs-compact-build-dec13-v1/output/compare 264 /var/lib/jetstreamer/horizon264-114163221-compact-compare-dec13-v1/output/comparison.json
/var/lib/jetstreamer/horizon264266-pre-gcs-compact-build-dec13-v1/output/compare 266 /var/lib/jetstreamer/horizon266-115181040-compact-compare-dec13-v1/output/comparison.json
```

Do not invoke those directly outside the admitted actor. The root reader gets only
DAC-read/search and ptrace capabilities needed for existing private evidence;
existing user-owned E264 0600 and root-owned 0400 inputs remain unchanged.
The actor proves its 128 MiB noswap tmpfs and private network namespace, runs with
read-only home/system and only its output directory writable, then the controller
requires PID 1 success, cgroup closure, and private-namespace/consumer drain.

Each phase returns `accepted-build.json` as a lifecycle receipt. For comparison
phases it explicitly records `tests_passed=false` and the exact compiler acceptance;
it does not claim another build. The diagnostic is `output/comparison.json`.
Collection is automatic in the normal qualifier call. If the controller was
interrupted after writing `exit.json`, root can resume collection without starting
any service:

```sh
sudo -n /usr/bin/python3 -IB ACTUAL_SEALED_KIT/qualify.py --deployment-plan-sha ACTUAL_PLAN_SHA256 --collect-exit-sha ACTUAL_EXIT_SHA256
```

This rechecks the genuine original admission, launch, output, PID 1 event and
physical drain. A failed actor or absent exit record cannot be promoted. Kits and
outputs are exclusive-create; no retry overwrites a prior generation.

## Result interpretation

E264 reads 21,059,725 logical input bytes; E266 reads 19,760,860. Each operation
rehashes its exact raw table, compact index, original capture, closure and every
public RPC request/response. It never reads snapshot/archive payloads or the huge
CID-to-offset index. The complete prefix is checked raw-versus-compact; no prefix
RPC evidence was captured, so prefix finalized membership remains null. The whole
new suffix is also compared with the contiguous finalized RPC pages.

Every disagreement is retained, including compact-only exceptions. No expected
exception list suppresses or authorizes them. Each row has the slot, prefix/suffix
scope, raw extent, compact CID, each membership, `classification=unclassified` and
`correction_authorized=false`. A mismatch is valid diagnostic evidence, not
comparison failure or source qualification. Follow-up collision/ancestry/finality
proofs remain separate work. The wrapper never allows a result to assert GCS
validation, source qualification, normalization, replay admission or publication.

## Source validation performed

15 offline controller tests cover both actual historical four-owner joins, full
V5b charge preservation, stale permits/census, included-pin depfiles, shared build
receipt joins, in-memory seal plans, output identity mutations and diagnostic
authority. Native eight tests and the actual build/comparisons remain unrun until
root executes the commands above. No source-only test invokes host observation,
resource fitting, service commands, native executables, credentials or index reads.
