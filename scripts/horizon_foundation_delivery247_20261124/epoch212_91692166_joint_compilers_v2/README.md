# E212 checkpoint 91692166 with E264 dispatch and staged E253

Use a clean published operator checkout descended from the restored revision
below. Keep the private compiler checkout at the exact private revision.
The predecessor E264 verifier retains its original worker, collector,
collection service, reader and installation. Only its unused dispatch link
is exchanged. The earlier after253 compiler receipts are required even
though that dispatcher is never installed.

The independent E212 v2 namespace and successful EOF fixture are already
bound. Keep the failed first startup and every earlier control directory
in place. The compile-only checkout is
`/home/ubuntu/.jetstreamer-private/foundation212-91692166-production-retry-private-dec13-v2`.
Publish only a head descended from the restored revision. The private
revision is the immediate parent of that restoration.

## Source review and inert metadata

The offline tests below inspect Git and closed control metadata.
Synthetic future records stay in memory. They confer no authority. The
E212 deployment renderer writes two new plans. Run each exact sealer vector
from its output, runtime first and assets second. The resulting 13 runtime
members and six assets are checked before any compiler is admitted.

```bash
W=/home/ubuntu/.jetstreamer-private
A="$W/queue-audit-20261210.vrXfEf6g"
D=scripts/horizon_foundation_delivery247_20261124
DONOR_SHA=d61e435c657f5e401d17c63ccd50aa9764eafa5c601c292fc81ea1f7e42bce5b
OPS="$D/epoch212_91692166_joint_compilers_v2"
TR="$D/epoch264_114156709_after212_dispatch_v2"
E="$D/epoch212_91692166_retained_retry_v2"
V=/var/lib/jetstreamer
OPERATOR=$(git rev-parse HEAD)
BASE=c2afeb100fc24ff89c89975760e6475a85f0b426
PRIVATE=179b28a3591c21442e273c7aae15e14e0b5d82cb
RESTORED=473d07d417cc0bced88bbd88f734cbc1c786dc14
CLAIM=1d905f0e948dfeca89d082e7a967fef848d8d32b6dc96c2469cf8353ae9c3044
PAIR=(
d4f99d80f089c8279713703996f6599afc5b3ea64dd44b6236b68c7c33f84465
c4d7d419ddb0298d387382c39f53a1e3b30d02858be1cb69cad3045cac708678
dddb637c836bbb3b7155134e554539e23ea484c44c00c2148a10794ce714cdc5
aa5628f5c442ac132a0e88b7681356bbb0b499ff07a2b932d8c010c83edab1f4
57e65b486406d3fae46aae408af1c152ea698a22056c8a36f588e1c1426ac02a
8d04541548436c7582dc31921de514b4ac6489a7a8798c4087aecc10b5e495c0
)
/usr/bin/python3 -IB "$E/test_assets.py"
/usr/bin/python3 -IB "$E/test_production.py"
/usr/bin/python3 -IB "$OPS/test_flat.py"
/usr/bin/python3 -IB "$TR/test_overlay.py"
/usr/bin/python3 -IB "$TR/test_transition.py"
sudo -n /usr/bin/python3 -IB "$OPS/test_compilers.py"
sudo -n /usr/bin/python3 -IB "$E/prepare_deployment.py" --revision "$OPERATOR" \
  --profile-dir "$W/212-91692166-profile-dec13-v2" \
  --stage "$W/212-91692166-joint-runtime-stage-dec13-v2"
```

The authenticated source policy is
`6bcfc7c40dce4477864260eb70481da7c2c994d50d9ec13af183d22273abbe62`.
It binds all 989 earlier public paths, 1,005 total published paths, 918 unique
compiled inputs, 18 private aliases and five measured profile documents.

## Coordinator-owned qualification

The original immutable V1 acceptance is pinned in the gate. The compiler
admission uses the completed report path and digest supplied by the owner.
Its roster must show the failed E212 startup drained, the original E264
registration active and the staged E253 owner or its genuine completion.
Additional E227 or E266 production requires a separately qualified route.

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
commands. Do not supply it to seal or finish. The original E264 registration
must remain active through qualification. All roles retain the staged
E253 fit and the current E227 projection. Each uses CPUs 8–11 excluding
72–75, 6 GiB without swap including 1 GiB private temporary storage, and
128 MiB persistent evidence. The per-role deadline includes an additional
90 seconds of report headroom.

| Role | Maximum seconds | Commands | Dependencies | Compiled inputs | Exact selectors | New ignored selectors run explicitly |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 180 | 3 | 34 | 365 | 268 | 1 |
| Collector | 180 | 5 | 56 | 169 | 399 | 2 |
| Fleet | 240 | 3 | 34 | 735 | 79 | 1 |

The successful native registry has 229 selectors. The original collector
uses a different proof format. Its 159-input acceptance and original
worker stay pinned for E264. E212 uses the new 169-input collector. Finish
requires actual PID 1 success and a physical drain for each compiler,
the deployment receipts, raw build proofs, all retained exact tests,
the matching shared library and the published source maps.

## Direct transition of the unused E264 dispatcher

Set CONTROLS_SHA from the new finish result. Preserve the same stage name
and controls across both calls. Execute the exact seal_command returned by
prepare before installing. Set PREPARED_SHA from the prepared reference
and INSTALLATION_SHA from the verified installation returned by install.

```bash
CONTROLS="$A/212-91692166-joint-controls-dec13-v2/qualified-controls.json"
STAGE="$W/264-114156709-after212-dispatch-stage-dec13-v2"
BIND=(--controls "$CONTROLS" --controls-sha "${CONTROLS_SHA:?}" --stage "$STAGE" --revision "$PRIVATE" --published "$RESTORED")
sudo -n /usr/bin/python3 -IB "$TR/transition_runner.py" prepare "${BIND[@]}"
# Run the returned seal_command here.
sudo -n /usr/bin/python3 -IB "$TR/transition_runner.py" install "${BIND[@]}" --prepared-sha "${PREPARED_SHA:?}"
sudo -n /usr/bin/python3 -IB "$TR/transition_runner.py" evidence --installation-sha "${INSTALLATION_SHA:?}"
```

The transition checks the original producer, watcher, timer, guard, eleven
compiler drains and unused V1 state. It keeps both predecessor dispatcher links,
all original files and the original collection command. No replay or
verifier is started by installation. Reporting may invoke
`evidence(h, digest)` from the authenticated operator after installation
using only bound and reference callbacks. The recorded manager view is
historical. It carries no claim about current progress.

## E212 activation handoff

After confirming the dispatch installation and reporting bindings, finish
E212 against the same accepted builds. Keep the new registration separate
from the installation and the original E264 registration.

```bash
KIT="$V/horizon212-91692166-joint-controls-dec13-v2"
sudo -n /usr/bin/python3 -IB "$E/finish_controls.py" \
  --roster "$KIT-native/accepted-build.json" --collector "$KIT-collector/accepted-build.json" \
  --fleet "$KIT-fleet/accepted-build.json" --revision "$OPERATOR" --qualified-controls "$CONTROLS" \
  --verification-stage "$W/212-91692166-joint-verification-stage-dec13-v2"
```

Only the coordinator may run the returned startup command under a fresh
full admission. Every receipt here is private. Publication requires separate authority.
