# E266 checkpoint 115174703 with E212 retry, E264 and staged E253

Use a clean published checkout descended from the restored revision.
Keep the private compiler worktree at
`/home/ubuntu/.jetstreamer-private/foundation266-115174703-production-private-dec13-v1`.
The private revision changes 18 paths. Its immediate child restores every
public byte. Publish only a descendant of that restoration.

E212 retains its original V2 release and prior fleet proof. E266 uses
the separately qualified V1042 fleet correction b3f29b9b directly. Its
81 exact checks and the full source map are required. The joint compiler
policy is bd312d965ea1c96682ce672b27ed2a45b259bf59852b3fdc74a7cf94fe1a9d3c.
The policy binds 926 compiled paths, 1,022 published paths, 242 native
registry selectors and the original peer verifiers.

## Offline checks and coordinator deployment

The test programs read source and completed control metadata only.
The two deployment commands require the published checkout. Run both
exact seal commands in the preparation result, runtime first then assets.
Neither seal starts a service. The five profile documents are regenerated
from the authentic fixtures. Retain the prior failed attempts.

```bash
W=/home/ubuntu/.jetstreamer-private
A="$W/queue-audit-20261210.vrXfEf6g"
D=scripts/horizon_foundation_delivery247_20261124
DONOR_SHA=d9b8b1670105dfead3d216efbbadc252d2da4b1333ee33f36f7baeccdeea2fd8
OPS="$D/epoch266_115174703_joint_compilers_v1"
TR="$D/epoch266_115174703_peer_dispatch_v1"
E="$D/epoch266_115174703_retained"
V=/var/lib/jetstreamer
OPERATOR=$(git rev-parse HEAD)
BASE=32e3b7832483f0e41c6ee93200c1e443b22d3f4a
PRIVATE=9965bb3dbdcbc18e1de4588af053a7327a6a9bda
RESTORED=84d7e833557c528f3d4d0b40e24b270c139531ab
CLAIM=1d905f0e948dfeca89d082e7a967fef848d8d32b6dc96c2469cf8353ae9c3044
PAIR=(
d4f99d80f089c8279713703996f6599afc5b3ea64dd44b6236b68c7c33f84465
c4d7d419ddb0298d387382c39f53a1e3b30d02858be1cb69cad3045cac708678
dddb637c836bbb3b7155134e554539e23ea484c44c00c2148a10794ce714cdc5
aa5628f5c442ac132a0e88b7681356bbb0b499ff07a2b932d8c010c83edab1f4
57e65b486406d3fae46aae408af1c152ea698a22056c8a36f588e1c1426ac02a
8d04541548436c7582dc31921de514b4ac6489a7a8798c4087aecc10b5e495c0
)
/usr/bin/python3 -IB "$E/test_render.py"
/usr/bin/python3 -IB "$E/test_source_controls.py"
/usr/bin/python3 -IB "$TR/test_overlay.py"
/usr/bin/python3 -IB "$TR/test_transition212.py"
/usr/bin/python3 -IB "$TR/test_transition264.py"
/usr/bin/python3 -IB "$OPS/test_flat.py"
sudo -n /usr/bin/python3 -IB "$OPS/test_compilers.py"
PROFILE="$W/266-115174703-profile-dec13-v1"
sudo -n /usr/bin/python3 -IB "$E/render_profile.py" --stage "$PROFILE"
sudo -n /usr/bin/python3 -IB "$E/prepare_deployment.py" --revision "$OPERATOR" \
  --profile-dir "$PROFILE" --stage "$W/266-115174703-joint-runtime-stage-dec13-v1"
```

## Coordinator qualification

The completed report must bind the E212 and E264 registrations and the
original E212 V2 controls. The independently validated supplemental
observer remains separate. Each compiler performs a new native census
and checks all owners and guards including E253 or its genuine completion.

```bash
ARGS=(--base "$BASE" --private "$PRIVATE" --restored "$RESTORED" --staged253 "${PAIR[@]}" --claim253 "$CLAIM" --donor-controls-sha "${DONOR_SHA:?}")
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" review "${ARGS[@]}"
```

Use the exact aggregate_sha256 from that review. A change of reviewed tip
requires a fresh review. All actual outputs use fresh paths and immutable
digest bindings. The compiler admission and confirmed drains remain serial.

```bash
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" prepare "${ARGS[@]}" --aggregate-sha "${AGGREGATE:?}"
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" seal
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" native collector fleet --completed-report "${REPORT:?}" "${REPORT_SHA:?}"
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" finish
```

A contiguous subset of compiler roles can run in a separate invocation.
Every role rechecks completed predecessors. Once the E253 upload has
genuinely finished, supply `--completion253 SHA` to the remaining compiler
commands. Do not supply it to seal or finish. Both E212 and E264 registrations
must remain active through compiler admission. All roles retain the staged
E253 fit and the current E227 projection. Each uses CPUs 8–11 excluding
72–75, 6 GiB without swap including 1 GiB private temporary storage, and
128 MiB persistent evidence. The per-role deadline includes an additional
90 seconds of report headroom.

| Role | Maximum seconds | Commands | Dependencies | Compiled inputs | Exact selectors | New ignored selectors run explicitly |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 180 | 3 | 34 | 371 | 281 | 2 |
| Collector | 180 | 5 | 56 | 173 | 405 | 1 |
| Fleet | 240 | 3 | 34 | 741 | 84 | 1 |

## Peer handoffs

Run the following sequence separately with PEER=264 and PEER=212 while
the corresponding producer is still active and its dispatcher is unused.
Set CONTROLS_SHA from finish. For each peer run the exact seal_command
from prepare, then set PREPARED_SHA and INSTALLATION_SHA from the actual
peer results. The existing worker, collector, receipt directory and
collection link stay in place. Installation exchanges only the dispatcher
link. It never starts a verifier.

```bash
CONTROLS="$A/266-115174703-joint-controls-dec13-v1/qualified-controls.json"
STAGE="$W/${PEER:?}-after266-115174703-dispatch-stage-dec13-v1"
BIND=(--controls "$CONTROLS" --controls-sha "${CONTROLS_SHA:?}" --stage "$STAGE" --revision "$PRIVATE" --published "$RESTORED")
sudo -n /usr/bin/python3 -IB "$TR/transition${PEER}.py" prepare "${BIND[@]}"
# Run the returned seal_command here.
sudo -n /usr/bin/python3 -IB "$TR/transition${PEER}.py" install "${BIND[@]}" --prepared-sha "${PREPARED_SHA:?}"
sudo -n /usr/bin/python3 -IB "$TR/transition${PEER}.py" evidence --installation-sha "${INSTALLATION_SHA:?}"
```

An already used peer handoff is ineligible for exchange. Preserve it.
If E264 closes first, allow the existing dispatcher to admit its verifier
and drain before E266 admission. The new native module recognizes both
dispatch generations and the original verifier on CPUs 28–29 with
controller 35. The fresh roster remains authoritative. Compilation that
extends beyond the E264 producer requires a separate admission route.

## E266 handoff

After peer handling and compiler completion, use the matching operator
revision and the same compiler receipts. The launch gate checks the
full placement and does not reserve resources in advance.

```bash
KIT="$V/horizon266-115174703-joint-controls-dec13-v1"
sudo -n /usr/bin/python3 -IB "$E/finish_controls.py" \
  --roster "$KIT-native/accepted-build.json" --collector "$KIT-collector/accepted-build.json" \
  --fleet "$KIT-fleet/accepted-build.json" --revision "$OPERATOR" --qualified-controls "$CONTROLS" \
  --verification-stage "$W/266-115174703-joint-verification-stage-dec13-v1"
```

Only the coordinator may run the returned startup command under a fresh
full admission. Every receipt here is private. Publication requires separate authority.
