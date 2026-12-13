# Compare the E212 successor with both retained indexes

The operator has two actions. A build qualifies the exact Rust binary and tests.
A separate comparison checks the saved finalized pages against the retained
slot and CID indexes through **91,720,454**. Neither action authenticates new
GCS metadata, requests a snapshot, runs a replay or produces a qualified source
candidate. The prior source package remains unchanged.

The input is the RPC-only capture with digest
`45a6fb0fb5bc0361dbff809e7d764496d1f1a171c105e00041336a45fb74a867`.
The file plus 126 linked files total 620,273 bytes. The sorted filename-to-digest
map has SHA-256 `f5886877bd9205d7873e13e566b6138757f84a605b1abecf4bc85d8949366c9f`.
The expected new positions include 24,700 blocks and 3,588 skips. Across the
retained bootstrap window there are 84,913 positions, 74,100 blocks and
10,813 skips. A mismatch stops comparison. Keep the command failure evidence.

## Offline checks

The default tests use checked-in sources and synthetic evidence. Enable the
additional three tests only for the approved 127-file capture. They verify
the actual SHA index, calculate the independent bitmap and checkpoint list,
exercise receipt rejection and render both prospective plans in memory.

```sh
pkg=scripts/horizon_foundation_delivery247_20261124/epoch212_after91692166_compare
/usr/bin/python3 -IB "$pkg/test_compare.py"
E212_APPROVED_RPC=1 /usr/bin/python3 -IB "$pkg/test_compare.py"
```

## Resource accounting

Each invocation requires its own successful full fit and more than 210 seconds
remaining before the next routine observation. The transient units are
serialized with other unregistered work and must clear before a verifier fit.
No current room, CPU slot or activation is assumed.

| Action | CPUs | SMT siblings checked | Memory including private tmpfs | Swap | Persistent growth | Limit |
|---|---|---|---|---|---|---|
| Build | 20–21 | 84–85 | 1 GiB | 0 | 128 MiB | 120 s |
| Compare | 20–21 | 84–85 | 512 MiB | 0 | 128 MiB | 120 s |

The original E230 V5b pricing source has SHA-256
`c16e4869dbb9b80fe3d685ad82bca2e04717b7804df80b773683d3a818b10e62`.
The only difference in `fit.py` is the missing-inventory check for E212.
The E212 contract supplies the resource bounds. The E229 and E231 helper files
are copied verbatim into the seal. The report must use the same current V5b
controls and exact E227/E229/E231 registrations and E256 delivery. Validate
the current controller, all guards, auxiliary mounts and the 26 GiB held
memory charge. A changed owner or topology requires a compatible reviewed
generation. The historical V1059 cut establishes provenance only.

## Execution by the owner

Publish by retaining the ancestry of both `92c7cb52337c7437c24c2e2834a727320c1ceb0d`
and `999422288a529f8b22b7680fb9545eefede0de5f`. Use the same checkout and
published revision for both actions, including the exact E212 operator files.
The current remote tracking branch must be authenticated. Keep this checkout
and the published source stable through actual PID 1 drain and both readbacks.
Use a fresh compatible completed report for each action. The prepared
metadata binds that cut. Seal only when the admission window is available.
All output destinations are single use. Preserve any unsuccessful generation.

Set `revision` to the full published E212 operator commit, `report` to the
current accepted completion path and `report_sha` to its actual SHA-256.
Run from the checkout root.

```sh
pkg=scripts/horizon_foundation_delivery247_20261124/epoch212_after91692166_compare
audit=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
build_stage="$audit/212-after91692166-build-dec13-v1"
compare_stage="$audit/212-after91692166-compare-dec13-v1"
build=/var/lib/jetstreamer/horizon212-after91692166-source-build-dec13-v1
compare=/var/lib/jetstreamer/horizon212-after91692166-91720454-source-compare-dec13-v1
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" review build --revision "$revision" --report "$report" "$report_sha" --stage "$build_stage"
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" prepare build --revision "$revision" --report "$report" "$report_sha" --stage "$build_stage"
sudo -n /usr/bin/python3 -IB "$build_stage/seal.py"
```

Match the prepared and sealed `plan_sha256` values. Set `build_plan_sha` to
this value. The next command owns the fresh census, fit, bounded service,
startup authorization, logs, invocation checks, drain and acceptance.

```sh
sudo -n /usr/bin/python3 -IB "$build/qualify.py" --deployment-plan-sha "$build_plan_sha"
```

Require 14 ordinary tests and the explicit ignored test
`tests::actual_prior_closed_receipts_and_identity_negatives`, both depfiles,
the exact root-owned executable, PID 1 success and a physically empty unit.
Set `build_sha` to the returned SHA-256 of `accepted-build.json`. Update
`report` and `report_sha` if a newer routine cut is now in force.

```sh
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" review compare --revision "$revision" --report "$report" "$report_sha" --compiler-sha "$build_sha" --stage "$compare_stage"
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" prepare compare --revision "$revision" --report "$report" "$report_sha" --compiler-sha "$build_sha" --stage "$compare_stage"
sudo -n /usr/bin/python3 -IB "$compare_stage/seal.py"
```

Set `compare_plan_sha` to the matching comparison plan digest.

```sh
sudo -n /usr/bin/python3 -IB "$compare/qualify.py" --deployment-plan-sha "$compare_plan_sha"
```

## Interpretation

The owner independently rereads the exact four files plus the actor record
after execution. The 10,615-byte bitmap must hash to
`a2ec8ec282fb4bbe1cb82257d6e91465bbab416f8e49892c6327d8140ddf920c`.
The 923-byte names file must hash to
`9977cbfb0d652961e285eb9377ed7d5cf8edca005b881d7438e09f74157a18fe`.
Require 24,701 ordered keyed rows including the seam at CAR end
61,151,135,096. The original CID index is read by key. The old four compact
exceptions and the historical collision proof stay exact. The original
archive, genesis and bootstrap are identity-checked without scanning payloads.

`output/original-comparison.json` and the comparison `accepted-build.json`
must leave authenticated GCS, source qualification, replay admission and
publication false. A subsequent genuine authenticated qualification has
independent gates in the previous package's `NATIVE.md`. This operator
cannot issue that action. Prior strict overlap covers 49,616 positions.
A future successor must independently verify all 56,625 predecessor positions
and raw versions [92,024,232,604, 92,150,856,689) without translation.
