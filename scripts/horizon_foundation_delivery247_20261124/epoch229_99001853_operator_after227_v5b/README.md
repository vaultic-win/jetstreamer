# E229 V5b additive operator

This source-only repair selects the replacement `horizon229-99001853-joint-controls-after227-dec13-v5b-{native,collector,fleet}` kits. It preserves the original V5 runtime, all 14 members under seal `550adb46…`, the profile, preflight, actors, producer, guards, verifier, controller paths and public qualified-controls entry. Nothing here has been deployed, sealed or run by the preparing agent.

The public entry remains:

`/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-joint-controls-after227-dec13-v5/qualified-controls.json`

Contract, source policy, prepared/sealed kits and other compiler evidence belong under the new `…-v5b` audit directory. The parent owns `joint_qualification.py`, `materialize_gate.py`, the generated gate, the compiler kits and all operations. Its `Q["BASE"]` must be V5b and `Q["ENTRY"]` V5. The generated public gate keeps V5 as its entry base.

## Exact scope of the change

`render.py` requires the exact original source hashes and proves a byte-for-byte inverse for all four generated files. It returns source bytes; it never runs or seals anything.

- `placement.py`: only `CURRENT` changes to the V5b native kit. Every function is identical. All three actual compiler successes/drains, current source proof, live owners, E227 controller, E231 peer, E256 delivery, RAM/disk/CPU accounting and freshness checks remain.
- `startup.py`: a separate real entrypoint at `/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b/startup.py`. It checks that actual path, imports the separate placement, and binds the new operator authority before the original standing checks. It does not substitute `__file__` or claim to be the original sealed launcher. Original `main`, `launch`, guard, watcher, registration and failure handling are unchanged.
- `strict_prefix.py`: a separate entrypoint at the same new operator directory. Its only change to original preconditions binds the new operator authority. The complete independent-PoH/strict-prefix prerequisites, capacity admission, exact PID 1 collection and drain remain unchanged.
- `prepare_verification.py`: an additive source-tree operator. It continues to use original `prepare_runtime.runtime_members()` and requires equality with the original 14-member runtime seal. Its public `QUALIFIED` is explicitly V5 and checked against `Q["ENTRY"]`; contract/source-policy references use V5b. It verifies the new operator source files at the published operator revision, rechecks the separate operator seal, and adds `startup_operator` to the new release **before** deriving downstream hashes.

`binding.py` verifies the independently supplied operator-seal digest, every new member, and the exact original runtime seal and all fourteen small members. `scope.json` pins that preservation contract. Neither file authenticates a new build by merely naming it: original source/build/test/PID 1/drain gates still run in full. Wrong old/new kit mixing and a qualified-controls entry relocated to V5b are rejected.

The new release retains `retained229_99001853_v5.launcher` as the reference to the preserved original runtime artifact. Its separate `startup_operator` section identifies the **actual new startup and strict entrypoints**, placement and binding, their seal and scope, the retained launcher/runtime seal, and operator revision. `proof_sha256` hashes canonical sorted, indented JSON plus newline of that section before adding `proof_sha256`. The source scope SHA is `ac07e87762550219fd26e99dd6b8f7a49ae9c098098ddffbc642be9fa75dc1b0`. The actual operator-seal SHA and resulting authority digest do not exist until root performs the normal seal and release preparation.

## Parent integration

First merge/publish this additive source together with the parent's corrected Q/gate into the chosen operator revision. Preserve the original compiled verifier actor and all 14 runtime members. Do not run the old `prepare_runtime.py` to replace that existing runtime.

Use `render.plan(published_source_directory, five_member_bytes)` to produce the normal Rust deployment plan for exactly:

`binding.py`, `placement.py`, `scope.json`, `startup.py`, `strict_prefix.py`.

The destination is only `/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b`. A prospective plan is in this package; regenerate its source paths for the actual published checkout if different. Root owns source authentication, the normal Rust sealer and the resulting verified receipt. Pass its actual SHA as `OPERATOR_SEAL_SHA` below. No service or existing runtime member is installed or changed by this source preparation.

After all three corrected builds actually pass and drain, use the new source-tree preparer (same stage and lifecycle rules as the original):

```text
prepare_verification.py prepare --revision PUBLISHED_OPERATOR_REVISION \
  --qualified-sha ACTUAL_QUALIFIED_SHA --stage NEW_STAGE \
  --operator-seal-sha OPERATOR_SEAL_SHA
```

Root performs the returned verification deployment seal, then:

```text
prepare_verification.py install --stage NEW_STAGE \
  --prepared-sha ACTUAL_PREPARED_SHA --operator-seal-sha OPERATOR_SEAL_SHA
```

The normal original absence checks and current source gates still apply. This returns the actual release SHA. The new entrypoints require the operator-seal SHA as an additional final positional argument:

```text
/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b/startup.py check RELEASE_SHA OPERATOR_SEAL_SHA
/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b/startup.py quote RELEASE_SHA OPERATOR_SEAL_SHA
/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b/startup.py launch RELEASE_SHA OPERATOR_SEAL_SHA
```

Use root isolated Python (`sudo -n /usr/bin/python3 -IB`) and the unchanged original startup scope/512 MiB/no-swap placement for quote or launch. These are future parent commands, not execution authorization from this preparation. Fresh complete admission and original startup guards remain mandatory.

Only after the original terminal and independent full-PoH receipts close:

```text
/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b/strict_prefix.py launch RELEASE_SHA OPERATOR_SEAL_SHA
/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b/strict_prefix.py collect RELEASE_SHA OPERATOR_SEAL_SHA
```

The strict operator still requires its own fresh fit. No build, deployment, observation, admission, release or service action has been performed by this child.

## Offline validation

`test_operator.py` passed 17 tests: nine additive preservation/authority/material checks and eight unchanged pure placement regressions. Tests rehash only the explicitly authorized original 14 source/JSON members and seal; all prospective compiled builds/controls are visibly synthetic. The full release→verification-release→dispatch-scope→handler hash chain includes the new authority and passes. Reordered/failed compiler lifetimes, changed controller/timer/handler/capacity evidence, stale paths, wrong operator scope and altered original source bytes are rejected. The original runtime and verifier actor source remain unchanged.
