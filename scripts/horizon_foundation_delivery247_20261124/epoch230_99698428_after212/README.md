# E230 verification dispatch with E212 and E253 active

The E230 watcher for checkpoint 99,698,428 still triggers the original dispatch service. This transition changes its handler once, while the producer and watcher are running and the verification chain is unused. The new dispatcher uses a roster that recognizes E212 production and E253 publication. The original verifier, collector, replay registration, guard and watcher retain their identities.

## Source lineage

Preserve the dedicated private checkout at `2673bd68dc1cfee20e3746b69d92e83c748755e4`, directly based on the E212 private revision `ddefcbe91f9987f8fbe0a0a6ea7aa18786264712`. Build only the native and fleet controls from that checkout. Merge this operator descendant into the public line with its complete history. The resulting tip must contain the E212 restored revision `985ced9abacd882aa8fc4c256f1cefef150ba65a`, the E253 delivery revision `07acf786e60b46e32edc11dde81a2fd270dcbd55` and the E230 restored revision `02bef22951c00085f2106286f0b4a2aecb2d6da5`. Do not publish the private revision as a branch tip.

The restored E230 revision preserves every file in the restored E212 tree. It adds the new dispatcher, a byte-for-byte copy of its verification registry, and the relocation record. All eight canonical E212 paths, the E212 copies and their donor copies retain the digests in the E212 alias manifest. The installer and dispatch recheck the actual compiled inputs against the private and published representations.

## Qualification

Use the coordinated compiler wrapper at `230-99698428-after212-controls-v1019-dec12-v1` with the E212 native release `dd81c4e8f23efc46c282c14edd3755a62d6f82453709eda74fd1d047dae0a21a`. Both compilers use CPUs 8–11, exclude siblings 72–75, and require a fresh fit for 6 GiB without swap, 128 MiB of storage and a 1 GiB private tmpfs within the memory cap. The maximum times are 180 seconds for native and 240 seconds for fleet. Wait for the first compiler to drain before admitting the second.

| Control | Compiled paths | Required individual test results |
| --- | ---: | ---: |
| Native | 330 | 186 |
| Fleet | 703 | 64 |

Retain the donor suites and all 146 native registry entries. The sole added registry test is `native262::foundation_roster::verification_handoff::tests::retained230_after212_dispatch_preserves_both_dispatchers_and_original_worker`. It runs normally and brings the registry to 147 entries. The installer checks actual launches, admission records, sealed files, linked compiler outputs, PID 1 success and physical drain. The original E230 collector has 138 recorded source paths. The independent reader retains 77 compiled paths and 28 comparison paths.

## Operator sequence

Use the independently verified hashes of the prepared pair and both accepted builds. Use a fresh absolute stage under the private audit folder. The parent directory must already exist. The following commands are for the coordinating operator after qualification.

```bash
OP="$PUBLIC_TREE/scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_after212"
BUILD_TREE=/home/ubuntu/.jetstreamer-private/foundation230-dispatch-after212-v1019-private-dec12
BUILD=2673bd68dc1cfee20e3746b69d92e83c748755e4
PUBLISHED=02bef22951c00085f2106286f0b4a2aecb2d6da5
STAGE=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-99698428-after212-controls-v1019-dec12-v1/install-stage-v1
sudo -n /usr/bin/python3 -IB "$OP/transition.py" prepare --build-tree "$BUILD_TREE" --revision "$BUILD" --published "$PUBLISHED" --kits-sha "$KITS_SHA" --native-sha "$NATIVE_SHA" --fleet-sha "$FLEET_SHA" --stage "$STAGE"
```

Use the returned `plan.sha256` and `prepared.sha256` values for the next two commands. Retain the stage in place.

```bash
sudo -n /var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment "$STAGE/deployment-plan.json" --plan-sha256 "$PLAN_SHA" --self-sha256 2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n /usr/bin/python3 -IB "$OP/transition.py" install --build-tree "$BUILD_TREE" --revision "$BUILD" --published "$PUBLISHED" --kits-sha "$KITS_SHA" --native-sha "$NATIVE_SHA" --fleet-sha "$FLEET_SHA" --stage "$STAGE" --prepared-sha "$PREPARED_SHA"
```

The installer requires the prior confirmation `41c4992209c3a785d32ef30f137dbab57a9c14b1603669dd573b0b654298d944`, the original backup link, the active joint link and the collector link. It preserves 23 files by identity and digest, including all seven original controls and all eight joint controls. It exchanges the direct dispatch link under the campaign lock, retains both predecessors and reloads the manager. It never starts or resets a service. If interrupted, preserve the intent and both links. The same installation can reconcile its intent only if the original owners remain active and the verification chain is still unused.

Use the SHA-256 of the returned `verified-installation.json` reference to authenticate installation. A pending `installation.json` records intent only.

```bash
sudo -n /usr/bin/python3 -IB "$OP/transition.py" evidence --installation-sha "$VERIFIED_INSTALL_SHA"
```

## Subsequent handoff

Serialize the brief dispatcher against any census using an older roster that cannot recognize the new handler. The dispatch and collection units use CPU 45 and 1 GiB each with a 180-second limit. The original worker retains CPUs 38–39 and sibling exclusion 102–103, 5 GiB without swap, 64 MiB of evidence and a 6,600-second limit. Dispatch requires genuine producer closure and a fresh owner and capacity check, including the original controller projection and held receiver memory. Its receipt lives in the new directory. The original `admission.json` retains the worker scope and records the new dispatch reference under `joint_scope`. The original verifier must still prove all 32,784 positions and 23,727 positions of strict overlap. Admission, progress and completion each require independent evidence.

## Offline tests

Run `/usr/bin/python3 -IB "$OP/test_transition.py"` as the repository user. The tests use only local source, explicitly named historical control JSON, and in-memory examples for future records. The Git tests check both original branches separately before integration. Actual publication ancestry is checked again by the operator. No test invokes a deployed actor or starts a service.
