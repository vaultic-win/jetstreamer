"""Enroll the private epoch 229 Bank repair in the existing Foundation cadence."""

from pathlib import Path
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon229-98965860-repair-fleet-v1/acceptance.json"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch231_99811168_cadence as hourly231

    row = bound(sealed(RELEASE))
    assert row["schema"] == "foundation-epoch229-bank98965860-fleet-release-v1"
    assert row["previous_cycle"] == sealed(
        CONTROL / "cycle-epoch231-99811168-native-status-v1.py",
        "50dae0658e6978da4c1327485866196a4f51b52208e22e22725c5ddcb34dd613",
    )
    assert row["previous_fleet"] == hourly231.checked_release()["fleet"]
    assert row["cycle"] == sealed(CONTROL / "cycle-epoch229-98965860-repair-v1.py")
    assert row["registration"] == sealed(CONTROL / "epoch229_bank98965860_registration.py")
    assert row["adapter"] == sealed(Path(__file__))
    assert row["scope"] == sealed(
        BASE / "horizon229-98965860-repair-scope-v1/scope.json",
        "f3515d7ec55c6e2e070eb422a3fa20a2df7ff69fd1d6a9569528fcab7c252b1d",
    )
    assert not row["publication_authorized"]
    return row


def run_native_binding(previous, version):
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import epoch229_bank98965860_registration as repair
    import epoch229_retained98970796_registration as retained
    import epoch231_hourly_native_status as predecessor

    checked_release()
    original = retained.owns
    try:
        retained.owns = lambda row: original(row) or repair.owns(row)
        predecessor.run_native_binding(previous, version)
    finally:
        retained.owns = original


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    run_native_binding(*sys.argv[2:])
