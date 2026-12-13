# E266 namespace qualification through 115174703

This source-only addition prepares two independent guarded fixtures. Actual
namespace checks, deployment, and replay remain separate operator decisions.

The plan validates V3 source acceptance `6e5795f4`, candidate `d5409a21`,
and invocation `374bd040591f4647ad2a1e03b87745b6`. It requires all five
recorded compiler phases, the exact 13 normal selectors, separate execution
of `tests::actual_source_metadata`, real validation output, and the original
twenty-member source package and admission. The original source packet and
closure are workspace files. Their exact accepted paths and digests are checked
against the operator and published revisions. Closed root receipts retain their
original read-only custody.

The prior 115167580 closed producer, verifier, negative fixture and EOF fixture
remain historical. The new range 115133734–115174703 contains 40,970 positions,
34,000 blocks and 6,970 skips. The extension adds 7,123 positions, 6,400 blocks
and 723 skips. Strict overlap remains 33,847 positions. All seven ten-field Bank
records, eight snapshot names and raw cursor bounds [188195934302, 188318781042)
are bound. No cursor translation or new snapshot transfer is authorized.

## Root operator sequence

Use a clean checkout containing the published additive source. Set TREE to its
absolute path, REV to the published revision, REPORT and REPORT_SHA to the actual
completion reference, and STAGE to a fresh private directory. If E253 genuinely
finished, pass its exact completion digest with `--completion253`. The ordinary
live case omits this option. The report must be v1040 or later with the same
qualified controls, failed E212 startup and E264 replay. Select the next report
before staging if the two phases cannot finish before the current cutoff.

```sh
PACKAGE="$TREE/scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_namespace"
sudo -n /usr/bin/python3 -IB "$PACKAGE/prepare.py" --tree "$TREE" --revision "$REV" \
  --report "$REPORT" "$REPORT_SHA" --stage "$STAGE"
```

Inspect the returned `prepared.json` and its two deployment plan references.
For each phase use the exact SHA from that record with the qualified sealer.

```sh
SEALER=/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment
SEALER_SHA=2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n "$SEALER" "$STAGE/workerless/deployment-plan.json" --plan-sha256 "$NEGATIVE_PLAN_SHA" --self-sha256 "$SEALER_SHA"
sudo -n "$SEALER" "$STAGE/eof/deployment-plan.json" --plan-sha256 "$EOF_PLAN_SHA" --self-sha256 "$SEALER_SHA"
```

Run the denial phase first. Use its exact `verified-drain.json` digest as the
last argument of the EOF command only after actual guard and producer drain.

```sh
NEGATIVE=/var/lib/jetstreamer/horizon266-115174703-retained-workerless-dec13-v1
POSITIVE=/var/lib/jetstreamer/horizon266-115174703-retained-worker-eof-dec13-v1
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$NEGATIVE/fixture.py" qualify
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$POSITIVE/fixture.py" qualify "$NEGATIVE_DRAIN_SHA"
```

The V3 joint and staged E253 operators are unchanged. The only pricing source
change is the CPU constant from 56–57 to 60–61. Each phase separately verifies
current source containment, genuine controls, E212 failure and drain, E253
staged delivery including the exact two reviewed command digests, and E264.
It performs a fresh native census, rechecks controls under the cycle lock,
and uses the original full fitter and projection. CPU 60 is for the actor,
61 for its guard, with siblings 124 and 125 excluded. The candidate uses
2 GiB plus 1 GiB for the guard, zero swap, 144 MiB disk, and 90 seconds.
Admission requires more than 180 seconds until the next report and a census
under 90 seconds old. No reservation or standing fit is implied. A changed
control generation or E212 production registration requires a new review.

The root controller records the actual boot and host mount namespace.
The restricted bootstrap checks its own namespace against that reference before
making the tree private. Six exact bind mounts require ro, nosuid, nodev and
noexec. The actor then drops to UID and GID 1000 with no supplementary groups,
no capabilities and no new privileges. It waits for an authentic guarded
release. The denial phase requires a single failed kernel execve of the
private worker copy with EACCES. The positive phase permits execution only
in the named proof directory. It checks a distinct SHA-matched mode 0550 copy,
sends zero frames and requires an empty, successful, reaped EOF exit. Both
phases retain original guard evidence, PID1 success cursors and physical drain
proofs. Neither phase starts production or grants publication authority.

## Offline validation

The following tests use source and approved small closed metadata only. They
simulate flat package imports in memory and create no deployment plans or units.

```sh
sudo -n /usr/bin/python3 -IB "$PACKAGE/test_namespace.py"
sudo -n /usr/bin/python3 -IB "$PACKAGE/test_controls.py"
```
