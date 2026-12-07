"""Recover the standing observation with the authenticated carried-forward ETA."""
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
ENTRY = CONTROL / "epoch296_128301969_direct_split_cadence.py"
TOOLS = BASE / "horizon249-delivery-v214-tools"
sys.path[:0] = [str(CONTROL), str(TOOLS)]

import epoch296_128301969_direct_split_cadence as current


def checked_cycle():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    release = current.checked_release()
    original = current.CYCLE.read_bytes()
    assert sealed(current.CYCLE) == release["cycle"]
    old = b"if replay_status.is_file() and previous == ref(replay_status):"
    new = b"if replay_status.is_file() and bound(previous) == bound(ref(replay_status)):"
    assert original.count(old) == 1
    repaired = original.replace(old, new)
    return release, compile(repaired, str(current.CYCLE), "exec")


def main():
    assert __debug__
    release, code = checked_cycle()
    if sys.argv[1:] == ["check"]:
        return
    assert sys.argv[1:] == [str(ENTRY), "run"]
    import epoch296_128287189_direct_split_cadence as prior
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import epoch230_99579782_retry_status_cadence as active230
    import seven_status

    incumbent = prior.previous.previous.incumbent_module()
    existing = runpy.run_path(str(incumbent.ENTRY))
    baseline = existing["checked_release"]()
    existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
    active230.install()
    earlier230.install(seven_status)
    latest230.install(seven_status)
    sys.argv[:] = [str(current.CYCLE), "run"]
    exec(code, {"__name__": "__main__", "__file__": str(current.CYCLE), "__package__": ""})


if __name__ == "__main__":
    main()
