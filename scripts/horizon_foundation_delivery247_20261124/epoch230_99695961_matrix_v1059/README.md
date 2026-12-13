# E230 native comparison at 99695961

This operator qualifies the signed five-test Rust 1.51.0 overlay from a58b6e326
against stock 46b4b4ad5, vendored f5046001f, and that same vendored revision
with the existing demotion feature. The expected synthetic write counts are
10, 10 and 9. The third result must invert the stock leaf delta. No production
worker or historical cause is established. The unresolved historical comparison
and the precise signed inputs are in ../epoch230_99695961_native_review.

## Source review

Use the exact operator revision in a clean checkout. Review reads Git objects
only. The last optional test also checks the immutable V1059 proof and
registration references. It uses synthetic guard fields for mutation tests.

```sh
set -eu
M=scripts/horizon_foundation_delivery247_20261124/epoch230_99695961_matrix_v1059
REV=$(git rev-parse HEAD)
/usr/bin/python3 -IB "$M/test_matrix.py"
/usr/bin/python3 -IB "$M/prepare.py" review --revision "$REV"
sudo -n env APPROVED_V1059=1 /usr/bin/python3 -IB "$M/test_matrix.py" TestMatrix.test_genuine_report_and_owner
```

## Coordinator actions

After publishing the operator revision and both ancestors, verify the branch
and the existing V5b controls. Use a clean root-controlled checkout at REV.
The following seal is single use. It checks all source paths and exact tool
hashes. It neither invokes Cargo nor starts a unit.

```sh
D=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
sudo -n /usr/bin/python3 -IB "$M/prepare.py" seal --revision "$REV" --stage "$D/230-99695961-matrix-v1059-dec13-v1"
```

Choose one role at a time in order. The second requires the first's real
acceptance. The third requires both. Supply the actual compatible completion
path and SHA-256 each time. V1059 is a historical schema fixture and its
admission window has elapsed. The first 420 seconds of each compatible fresh
sample are eligible. A 1,200 second service ceiling plus 180 seconds for drain
and evidence must still fit when issuing the start receipt. Serialize other
fresh admissions while the compiler is live. Keep every running replay.

```sh
K=/var/lib/jetstreamer/horizon230-99695961-matrix-v1059-dec13-v1/controls
ROLE=original  # then vendored-control, then existing-rule-test
sudo -n /usr/bin/python3 -IB "$K/admit.py" check "$ROLE" "$COMPLETION" "$COMPLETION_SHA"
sudo -n /usr/bin/python3 -IB "$K/admit.py" run "$ROLE" "$COMPLETION" "$COMPLETION_SHA"
```

Check validates prerequisites only. Run acquires a new V5b census, checks
the shared cycle lock, and uses the full unchanged V7 controller projection
and qualified fitter. E227, E229, E231 and E256 must match the same report
and the pinned registrations. Earlier membership checks use reversible views.
Pricing keeps the entire original capacity and adds 26 GiB retained memory.
The proposed CPUs are 12–15 with siblings 76–79 excluded. Each role requires
24 GiB without swap including 20 GiB private work space and 128 MiB persistent
evidence. Cargo uses two jobs, locked offline dependencies under read-only
mounts, a private empty target and no network. Actual cache availability has
not been probed. If any prerequisite fails, preserve evidence and resolve
the failed condition before considering a new generation.

Run waits for exit and authenticates PID 1 success and physical drain.
Only if a successful exit receipt exists but acceptance was interrupted,
use the following recovery before moving to the next role.

```sh
sudo -n /usr/bin/python3 -IB "$K/admit.py" finish "$ROLE"
```

After all three actual acceptances, reconstruct the comparison and the
separate paired parent and worker source digest plan.

```sh
sudo -n /usr/bin/python3 -IB "$K/admit.py" compare
sudo -n /usr/bin/python3 -IB "$K/diagnostic.py"
```

The resulting plan binds seven original worker edits, two original parent
edits and all ten fields of four historical checkpoints. Their separate
builds, namespace and guard, cold replay, exact failure evidence and 13
authenticated trace parts remain pending. Do not promote a policy on the
basis of the synthetic store. Require the original prior Bank and exact
child failure, the signed parent Bank after removing the attributed Token
leaf alone, and independent sibling, terminal, full and strict evidence.
