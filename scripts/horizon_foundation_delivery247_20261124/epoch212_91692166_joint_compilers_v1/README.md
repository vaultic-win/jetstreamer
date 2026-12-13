# E212 checkpoint 91692166 with E264 dispatch and staged E253

Use a clean published operator checkout descended from the restored revision
below. Keep the private compiler checkout at the exact private revision.
The predecessor E264 verifier retains its original worker, collector,
collection service, reader and installation. Only its unused dispatch link
is exchanged. The earlier after253 compiler receipts are required even
though that dispatcher is never installed.

## Source review and inert metadata

The three offline tests below inspect Git and closed control metadata.
Synthetic future records stay in memory. They confer no authority. The
E212 deployment renderer writes two new plans. Run each exact sealer vector
from its output, runtime first and assets second. The resulting 12 runtime
members and six assets are checked before any compiler is admitted.

```bash
W=/home/ubuntu/.jetstreamer-private
A="$W/queue-audit-20261210.vrXfEf6g"
D=scripts/horizon_foundation_delivery247_20261124
OLD="$D/epoch264_114156709_after253_compilers_v1"
OPS="$D/epoch212_91692166_joint_compilers_v1"
TR="$D/epoch264_114156709_after212_dispatch_v1"
E="$D/epoch212_91692166_retained"
V=/var/lib/jetstreamer
OPERATOR=$(git rev-parse HEAD)
BASE=3f318d4e10eac40161b37c24cf7cbe0d3bdeb61a
PRIVATE=c96711c4c9c7372f0f43097ada11f3c6334fabb1
RESTORED=a55c2ee29b5f03c9b65cca917fd5e31aabe2d3cf
CLAIM=1d905f0e948dfeca89d082e7a967fef848d8d32b6dc96c2469cf8353ae9c3044
PAIR=(
d4f99d80f089c8279713703996f6599afc5b3ea64dd44b6236b68c7c33f84465
c4d7d419ddb0298d387382c39f53a1e3b30d02858be1cb69cad3045cac708678
dddb637c836bbb3b7155134e554539e23ea484c44c00c2148a10794ce714cdc5
aa5628f5c442ac132a0e88b7681356bbb0b499ff07a2b932d8c010c83edab1f4
57e65b486406d3fae46aae408af1c152ea698a22056c8a36f588e1c1426ac02a
8d04541548436c7582dc31921de514b4ac6489a7a8798c4087aecc10b5e495c0
)
/usr/bin/python3 -IB "$TR/test_overlay.py"
/usr/bin/python3 -IB "$TR/test_transition.py"
sudo -n /usr/bin/python3 -IB "$OPS/test_compilers.py"
sudo -n /usr/bin/python3 -IB "$E/prepare_deployment.py" --revision "$OPERATOR" \
  --profile-dir "$W/212-91692166-profile-from-namespace-dec13-v1" \
  --stage "$W/212-91692166-joint-runtime-stage-dec13-v1"
```

The authenticated source policy is
`391a5e0aff33bb8fd627aa8bd7e8555102bfa49797cf56eaaf667e34b655d43c`.
It binds all 973 earlier public paths, 989 total published paths, 909 unique
compiled inputs, 18 private aliases and five measured profile documents.

## Coordinator-owned qualification

The prior native acceptance is pinned to `6f60f1a3`. With the E253-aware
report current and the complete stage receipt available, finish the prior
fleet first. Skip that command if already accepted. Never repeat a completed
phase. Use its actual qualified-controls digest as DONOR_SHA. Complete any
E227 fixtures using the prior census before the new E212 owner appears.

```bash
sudo -n /usr/bin/python3 -IB "$OLD/qualify.py" fleet
sudo -n /usr/bin/python3 -IB "$OLD/qualify.py" finish
ARGS=(--base "$BASE" --private "$PRIVATE" --restored "$RESTORED" --staged253 "${PAIR[@]}" --claim253 "$CLAIM" --donor-controls-sha "${DONOR_SHA:?}")
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" review "${ARGS[@]}"
```

Use the exact aggregate_sha256 from that review. A change of reviewed tip
requires a fresh review. All actual outputs use fresh paths and immutable
digest bindings. The compiler admission and confirmed drains remain serial.

```bash
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" prepare "${ARGS[@]}" --aggregate-sha "${AGGREGATE:?}"
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" seal
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" native collector fleet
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
| Native | 180 | 3 | 34 | 360 | 263 | 1 |
| Collector | 180 | 5 | 56 | 164 | 390 | 2 |
| Fleet | 240 | 3 | 34 | 730 | 77 | 1 |

The successful native registry has 224 selectors. The original collector
uses a different proof format. Its 159-input acceptance and original
worker stay pinned for E264. E212 uses the new 164-input collector. Finish
requires actual PID 1 success and a physical drain for each compiler,
the deployment receipts, raw build proofs, all retained exact tests,
the matching shared library and the published source maps.

## Direct transition of the unused E264 dispatcher

Set CONTROLS_SHA from the new finish result. Preserve the same stage name
and controls across both calls. Execute the exact seal_command returned by
prepare before installing. Set PREPARED_SHA from the prepared reference
and INSTALLATION_SHA from the verified installation returned by install.

```bash
CONTROLS="$A/212-91692166-joint-controls-dec13-v1/qualified-controls.json"
STAGE="$W/264-114156709-after212-dispatch-stage-dec13-v1"
BIND=(--controls "$CONTROLS" --controls-sha "${CONTROLS_SHA:?}" --stage "$STAGE" --revision "$PRIVATE" --published "$RESTORED")
sudo -n /usr/bin/python3 -IB "$TR/transition.py" prepare "${BIND[@]}"
# Run the returned seal_command here.
sudo -n /usr/bin/python3 -IB "$TR/transition.py" install "${BIND[@]}" --prepared-sha "${PREPARED_SHA:?}"
sudo -n /usr/bin/python3 -IB "$TR/transition.py" evidence --installation-sha "${INSTALLATION_SHA:?}"
```

The transition checks the original producer, watcher, timer, guard, eight
compiler drains and unused V1 state. It keeps both original symlink inodes,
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
KIT="$V/horizon212-91692166-joint-controls-dec13-v1"
sudo -n /usr/bin/python3 -IB "$E/finish_controls.py" \
  --roster "$KIT-native/accepted-build.json" --collector "$KIT-collector/accepted-build.json" \
  --fleet "$KIT-fleet/accepted-build.json" --revision "$OPERATOR" --qualified-controls "$CONTROLS" \
  --verification-stage "$W/212-91692166-joint-verification-stage-dec13-v1"
```

Only the coordinator may run the returned startup command under a fresh
full admission. No source, compiler, fixture, installation or verification
receipt grants publication authority.
