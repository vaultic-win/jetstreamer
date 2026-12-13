# E264 dispatch compiler pair with staged E253

The operator targets E264 checkpoint 114156709. Its two builds keep the
E253 staged uploader on the exact accepted V3 release dddb637c, the original
E264 collector on 6f773fc0 and the original V4 verification worker unchanged.
The new dispatch control can recognize the E253 owner. The qualified pair
cannot admit a future E212 or E227 replay without further enrollment.

Preserve the clean E253 and E264 private checkouts on 3059499c and 14a09b4d.
Publish the restored operator descendant, including the six-field owner fix
a0ee06c71 and this package. The review reconstructs both E253 compiler
recipes and checks them against the actual receipts. It retains all old
aliases through both stages, including failed staged E253 V2. Among old
compiled inputs only verification_handoff.rs changes. Only dependency files
that already included this module gain dispatch.py. The 900 compiled inputs
resolve to 973 retained and current public paths.

## Review and preparation

Run from the published checkout under coordinator sequencing.

```sh
OPS=scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_after253_compilers_v1
TRANSITION=scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_after253_dispatch_v1
BASE=df6406b8fac687198ea5ea296e106d4e97572c56
PRIVATE=14a09b4da38fbcfcb41b207c401e09756ddd914a
RESTORED=90a224a26295b601eac539326500838a7d9b54b1
CLAIM=1d905f0e948dfeca89d082e7a967fef848d8d32b6dc96c2469cf8353ae9c3044
PAIR=(
d4f99d80f089c8279713703996f6599afc5b3ea64dd44b6236b68c7c33f84465
c4d7d419ddb0298d387382c39f53a1e3b30d02858be1cb69cad3045cac708678
dddb637c836bbb3b7155134e554539e23ea484c44c00c2148a10794ce714cdc5
aa5628f5c442ac132a0e88b7681356bbb0b499ff07a2b932d8c010c83edab1f4
57e65b486406d3fae46aae408af1c152ea698a22056c8a36f588e1c1426ac02a
8d04541548436c7582dc31921de514b4ac6489a7a8798c4087aecc10b5e495c0
)
ARGS=(--base "$BASE" --private "$PRIVATE" --restored "$RESTORED" --claim253 "$CLAIM" --staged253 "${PAIR[@]}")
sudo -n /usr/bin/python3 -IB "$OPS/test_compilers.py"
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" review "${ARGS[@]}"
```

Review must produce prepared SHA-256
`16e6845a5957ae506a9d8f52ee18d3eaf17a9a042430960b12006dde6e42910c`.
Use the aggregate_sha256 for the actual reviewed public tip as AGGREGATE.
Each new kit has nine read-only files and its own empty root 0700 output.

```sh
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" prepare "${ARGS[@]}" --aggregate-sha "$AGGREGATE"
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" seal
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" native
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" fleet
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" finish
```

Keep both roles serial. Each requires a fresh census under the accepted V3
native, the unchanged e38a73d5 fitter and c64eeb5a projector, full owner
and guard pricing and a cycle lock. The protected E264 registration must
still be active. The earlier five interrupted owners must be absent. The
E253 claim is pinned to the new upload and retains its entire reservation.
Once the upload has completed, append `--completion253 SHA` to each
remaining compiler command, using the genuine immutable completion digest.
A missing live owner without that evidence fails before admission. The
observed report may predate staged activation. A post-activation report
must match the paired E253 controls and the sampled owner.

Both builds use CPUs 8–11 with 72–75 excluded, 6 GiB with swap disabled,
1 GiB private tmpfs inside memory and 128 MiB evidence. Native requires
180 seconds plus 90 seconds of remaining reporting time. Fleet requires
240 seconds plus 90 seconds. The native role preserves 256 exact selectors
including the ignored E253 sealed metadata fixture, and adds two nonignored
E264 selectors. The fleet role preserves 75 and checks the extended
219-selector registry against the successful native build.

## Dispatcher handoff

The finish command checks both actual PID 1 successes and physical drains,
the source maps, both original and new receipt chains, and the exact registry.
It emits the ten bindings consumed by transition.py. Set CONTROLS_SHA from
its result. Keep the same new stage across prepare and install.

```sh
CONTROLS=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-114156709-after253-controls-dec13-v1/qualified-controls.json
STAGE=/home/ubuntu/.jetstreamer-private/264-114156709-after253-dispatch-stage-dec13-v1
BIND=(--controls "$CONTROLS" --controls-sha "$CONTROLS_SHA" --stage "$STAGE" --revision "$PRIVATE" --published "$RESTORED")
sudo -n /usr/bin/python3 -IB "$TRANSITION/transition.py" prepare "${BIND[@]}"
```

Run the exact sealer command from preparation, then use the genuine prepared
receipt digest for install. Follow the transition operator's checks on the
unchanged producer, watcher, guard and unused verification handoff.

```sh
sudo -n /usr/bin/python3 -IB "$TRANSITION/transition.py" install "${BIND[@]}" --prepared-sha "$PREPARED_SHA"
sudo -n /usr/bin/python3 -IB "$TRANSITION/transition.py" evidence --installation-sha "$INSTALLATION_SHA"
```

No preparation or compiler receipt authorizes a delivery, replay, verification
or publication. The current watcher continues to own terminal dispatch.
