# Transition the unused E212, E264 and E266 dispatchers

The V4 native controller includes all three retained dispatchers and the E231 production owner. E231 must wait until every unused dispatcher and reporting support have been checked. The present build contains no new E227 or E229 production owner.

The original producers, watchers, verification directories, reader, verifier workers and collection services stay in place. Each existing dispatch name keeps its CPU, memory and 180-second limit. Only the service link for that dispatcher changes. The new actor uses the new census at terminal closure and records a separate `joint_scope` while keeping the original worker scope. Full and strict verification still use the original reader and collector.

| Epoch | Dispatcher and collector CPU | Verifier CPUs | Excluded siblings | Verifier seconds | Preserved files |
| --- | ---: | --- | --- | ---: | ---: |
| 212 | 25 | 20–21 | 84–85 | 8,100 | 15 |
| 264 | 35 | 28–29 | 92–93 | 3,600 | 24 |
| 266 | 63 | 56–57 | 120–121 | 4,800 | 15 |

E264 has a previous dispatch replacement. Its current dispatcher link must have the exact device and inode recorded in that replacement. The original archived link and unchanged collector link must still match their own recorded identities.

## Review before installation

Run from the coordinating shell after publishing the restored descendant. Never publish the private build directly.

```bash
P=/home/ubuntu/.jetstreamer-private
D=scripts/horizon_foundation_delivery247_20261124
OP="$P/foundation212-264-266-joint-dispatch-control-v4-dec13/$D/joint_dispatch_212_264_266_v4"
Q="$P/queue-audit-20261210.vrXfEf6g/231-99958116-controls-v1023-dec13-v4"
TREE="$P/foundation212-264-266-joint-dispatch-private-v4-dec13"
BUILD=cd11aaf27616d08e8a229750a4f1dc4b8e615c45
RESTORED=5cce23aff86ed5b86317be2e72e2ec9f7ad75a1f
sudo -n /usr/bin/python3 -IB "$OP/test_transition.py"
```

The offline tests use the original immutable installation and startup evidence, historical compiler acceptances and in-memory examples for future receipts. They perform no current checks or changes.

After the three genuine compiler successes and physical drains, obtain `KITS_SHA` from the approved `prepared-kits.json` and use the three actual `accepted-build.json` digests for `NATIVE_SHA`, `COLLECTOR_SHA` and `FLEET_SHA`. For each unused dispatcher separately, set `E` to 212, 264 or 266. Keep the stage and all receipts.

```bash
STAGE="$Q/install-$E-v4"
args=(--build-tree "$TREE" --stage "$STAGE" --revision "$BUILD" --published "$RESTORED" --kits-sha "$KITS_SHA" --native-sha "$NATIVE_SHA" --collector-sha "$COLLECTOR_SHA" --fleet-sha "$FLEET_SHA")
sudo -n /usr/bin/python3 -IB "$OP/transition.py" "$E" prepare "${args[@]}"
```

The preparation reconstructs the compiler controls from the real production preflight, verifies successful invocations and closed compiler groups, checks live owners and the fresh guard, and invokes the retained reader plan and source qualification. Preparation requires an unused dispatcher and no terminal. Use the returned `plan.sha256` and `prepared.sha256` as `PLAN_SHA` and `PREPARED_SHA`.

```bash
sudo -n /var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment "$STAGE/deployment-plan.json" --plan-sha256 "$PLAN_SHA" --self-sha256 2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n /usr/bin/python3 -IB "$OP/transition.py" "$E" install "${args[@]}" --prepared-sha "$PREPARED_SHA"
```

The installer exchanges the two exact links under the campaign lock, reloads manager configuration and rechecks the owners, timer, guard, service definitions and protected files. It starts and stops no services. Preserve all links and intent records on interruption. With the same prepared stage, installation can resume only while both owners remain active and the dispatch has never run. A changed link, changed owner, previous invocation or terminal blocks the switch. The intent alone does not prove completion.

## A verifier has already started

Preserve the earlier installation if an original verifier has already been admitted. Do not exchange any dispatcher after its terminal. Keep the launch receipt, admission and terminal together for the separate terminal qualification. The ordinary three-installation command below applies only if all three original dispatchers were unused.

## Evidence for the coordinating report

Use the digest of each actual `verified-installation.json` as `INSTALL_SHA`. Confirm the three records together using the corresponding values in epoch order.

```bash
sudo -n /usr/bin/python3 -IB "$OP/transition.py" "$E" evidence --installation-sha "$INSTALL_SHA"
sudo -n /usr/bin/python3 -IB "$OP/combined_evidence.py" "$INSTALL_212" "$INSTALL_264" "$INSTALL_266"
```

The evidence commands only check historical metadata. They confer no progress, completion, admission or publication authority. Keep all three original producer registrations and verification state paths. Attach the new dispatcher and old worker references separately. Genuine terminal, full proof of history, strict overlap, successful collection and physical drain remain independent requirements.
