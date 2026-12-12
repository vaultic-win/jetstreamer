# Epoch 212 through 91,677,935

This checkout prepares a helper, a workerless private namespace and an inert replay profile. The exact parent completed in invocation `9d0f55b3fa68404fa74c79f81e2d3e9b`. Its drain `fd8e0806` binds the exported node `6ad456d9`, 19 exact test executions including five host fixtures, 3,633 source records, both Cargo manifests, the E212 recipe and the last E229 writer of the copied cache. Preserve the actual parent and the original four held inputs. The worker remains the qualified solana-v1.6.16 store8 executable `3f5e8efe`. Neither the cache nor the Bank needs another copy or restore.

| Range | Positions | Blocks | Skips |
| --- | ---: | ---: | ---: |
| Prior full PoH and next strict comparison, 91,635,542–91,671,049 | 35,508 | 31,000 | 4,508 |
| Added range, 91,671,050–91,677,935 | 6,886 | 6,000 | 886 |
| New full replay | 42,394 | 37,000 | 5,394 |

The earlier strict evidence covers 28,507 positions through 91,664,048. The next raw prefix runs from 92,024,232,604 inclusive to 92,103,290,853 exclusive. The earlier warm 92,000,597,123 cursor stays separate. Carry all six ten-field tuples. The seventh accounts hash and finalized blockhash are known. Only a future replay can establish the terminal Bank hash. The checked source is cached GCS inventory and finalized metadata, with zero new payload transfer.

## Root sequence

Use a clean, published checkout at this exact path. The campaign owner chooses the timing of each step. The current native and fleet acceptance pair must still match the published source. Use a fresh external stage for each preparation. Preserve all existing generations. The following commands are for the root operator and have no automatic trigger.

```bash
P=/home/ubuntu/.jetstreamer-private
W="$P/foundation212-91677935-postparent-v997-dec12"
D="$W/scripts/horizon_foundation_delivery247_20261124"
BUILD="$D/epoch212_91677935_helper_build_v1"
OPS="$D/epoch212_91677935_retained"
V=/var/lib/jetstreamer
KIT="$V/horizon212-91677935-runtime-build-dec12-v1"
FIX="$V/horizon212-91677935-workerless-dec12-v1"
STAGE="$P/epoch212-91677935-helper-stage-v997-dec12-v1"
REQUEST="$P/epoch212-91677935-helper-request-v997-dec12-v1"
PLANS="$P/epoch212-91677935-namespace-plans-v997-dec12-v1"
PROFILE="$P/epoch212-91677935-profile-v997-dec12-v1"
PARENT_SHA=fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784
PRIOR_SHA=e8d21661b5d661b77a21fa17e897170190b43e34ba80376d2d28341746ee9284
SEALER="$V/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment"
SEALER_SHA=2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
seal_epoch212_metadata_plan() {
    sudo -n "$SEALER" "$1" --plan-sha256 "$2" --self-sha256 "$SEALER_SHA"
}
sudo -n /usr/bin/python3 -IB "$BUILD/test_recipe.py" -q
sudo -n /usr/bin/python3 -IB "$OPS/test_namespace.py" -q
sudo -n /usr/bin/python3 -IB "$OPS/test_finalizer.py" -q
sudo -n /usr/bin/python3 -IB "$OPS/test_profile.py" -q
```

Select a current control pair before each preparation. The original 48e route is valid only while all of its compiled inputs still match the published branch.

```bash
ROUTE=("$V/horizon229-98989414-controls-fifth-v995-dec12-v2-native/native-roster-release.json" df8dc070cc9362775031b3649d801dcd6c64d3b3fed6432ac7e48d09fd6a96aa)
```

After the E231 update use its actual accepted pair. Provide the exact common build revision, the native release path and SHA, and the fleet acceptance path and SHA. The preparer authenticates the complete 301 and 674 input maps at the build and branch tip, both compiler drains, 112 and 49 tests, and 73 native registry prerequisites including `native262::foundation_roster::verification_handoff::tests::retained231_99950049_strict_timeout_recovery_is_exact`. A source revision alone cannot qualify a release.

```bash
E231_REV=34c471534839083b35c1d3f97d33b0af18bd6371
ROUTE=("${E231_NATIVE:?}" "${E231_NATIVE_SHA:?}" "${E231_REV:?}" "${E231_FLEET_ACCEPTANCE:?}" "${E231_FLEET_SHA:?}")
```

### Build the helper

The first command materializes a sealed-deployment plan and returns a reference to `preparation-review.json`. Use its `deployment_plan.sha256` as `BUILD_PLAN_SHA`. Preserve the isolated checkout unchanged until the helper is accepted. Before sealing, review all seven operators, two explicit compiler vectors, rustc 1.98.0, three rlibs, and both depfile-bound source files.

```bash
sudo -n /usr/bin/python3 -IB "$BUILD/prepare.py" "$STAGE" "$PARENT_SHA" "${ROUTE[@]}"
seal_epoch212_metadata_plan "$STAGE/deployment-plan.json" "${BUILD_PLAN_SHA:?}"
sudo -n /usr/bin/mkdir --mode=0700 "$KIT/output"
sudo -n /usr/bin/python3 -IB "$KIT/admit.py"
```

The fresh fit uses CPUs 20–21, physical siblings 84–85, 1 GiB noswap, 128 MiB persistent, and a 120-second ceiling. The original release and the upgrade use the same authenticated `2755ff6a` absent-controller projection, retaining every real owner, held allocation and guard through `e38a73d5`. Keep unregistered work clear of scheduled reports and other census-dependent starts. After clean PID 1 success and physical drain, independently verify 18 ordinary tests and all three explicitly selected real-input tests. Retain the returned acceptance SHA.

```bash
sudo -n /usr/bin/python3 -IB "$KIT/verify-drain.py"
```

### Prepare and qualify the workerless fixture

If the accepted control pair changed since the helper build, select the new `ROUTE` before this step. The historical compiler evidence remains bound to the earlier pair. The preparer calls the helper's metadata-only prospective mode. Review `posthelper-handoff.json` and use its `request.sha256` as `REQUEST_SHA`. The stage command runs the qualified helper and prints both plan references.

```bash
sudo -n /usr/bin/python3 -IB "$OPS/prepare-posthelper-request.py" "$KIT/accepted-build.json" "${HELPER_ACCEPTANCE_SHA:?}" "$PARENT_SHA" "$PLANS" "$REQUEST" "$PRIOR_SHA" "${ROUTE[@]}"
sudo -n /usr/bin/python3 -IB -c 'import hashlib, pathlib, subprocess, sys
data = pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(data).hexdigest() == sys.argv[2]
subprocess.run([sys.argv[3], "stage"], input=data, check=True)' "$REQUEST/request.json" "${REQUEST_SHA:?}" "$KIT/output/runtime-consumer"
seal_epoch212_metadata_plan "$PLANS/preparation-plan.json" "${PREPARATION_PLAN_SHA:?}"
seal_epoch212_metadata_plan "$PLANS/fixture-plan.json" "${FIXTURE_PLAN_SHA:?}"
sudo -n /usr/bin/python3 -IB "$FIX/fixture.py" qualify
```

The fixture requires a separate fresh fit on 20 and 24 with siblings 84 and 88, a 2 GiB workerless CLI plus 1 GiB guard, noswap, 144 MiB persistent, and a 90-second ceiling. UID 1000 opens the four exact read-only/noexec binds and the checkpoint alias. The CLI must recognize seven snapshots and six post-bootstrap checkpoints. The only bound worker exec in noexec scratch must fail in the kernel with EACCES. Preserve the trace, guard sample, actual invocation, success and drain. This proof does not start a replay worker.

### Stage the candidate profile

Use the SHA returned for the actual workerless `verified-drain.json`. The finalizer runs the qualified helper from the fixture package and checks all four staged documents and their cross-references.

```bash
sudo -n /usr/bin/python3 -IB "$OPS/finish-profile.py" "${NAMESPACE_DRAIN_SHA:?}" "$PROFILE"
```

The four candidates are `profile.json`, `preflight.json`, `recorded-extent.json` and `compiled-source.json`. Preserve the root-only parent packet alongside its byte-identical deployment copy in the preparation package. The `verified_prefix.rs` module and `verified-prefix-example.json` fixture support future native and collector enrollment. The fixture contains projections of genuine predecessor evidence only. New roster, collector, fleet, startup, full PoH, strict comparison, guarded production fit and publication remain separate. The candidate replay inherits a 144 GiB producer, 320 GiB tree, 10 GiB sampling allowance and 128 MiB evidence, with no reservation.
