"""Run the accepted Foundation cycle with the corrected epoch 227 import."""
import runpy
import sys
from pathlib import Path
from symtable import symtable

STANDING = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")
sys.path.insert(0, str(STANDING))
sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")

import epoch227_98209556_overlap_cadence as accepted
import epoch227_98209556_overlap_cadence_fixed as fixed
import epoch266_115107409_retry_cadence as previous


def checked_cycle():
    release = accepted.checked_release()
    baseline = previous.checked_release()
    raw = previous.CYCLE.read_bytes()
    corrected = fixed.render_cycle(raw, baseline["cycle"]["sha256"])
    old = accepted.CYCLE.read_bytes()
    uncorrected = corrected.replace(
        b"import epoch227_98209556_overlap_cadence as overlap227\n"
        b"    overlap227_release = overlap227.checked_release()",
        b"import epoch227_98209556_overlap_cadence as retained227\n"
        b"    overlap227_release = retained227.checked_release()",
    )
    assert old == uncorrected and corrected != old
    symbols = symtable(corrected.decode(), str(accepted.CYCLE), "exec")
    fleet, = (table for table in symbols.get_children() if table.get_name() == "fleet")
    assert fleet.lookup("retained227").is_global() and fleet.lookup("overlap227").is_local()
    return release, corrected


def main():
    assert __debug__
    release, corrected = checked_cycle()
    if sys.argv[1:] == ["check"]:
        return
    assert sys.argv[1:] == ["run"]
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
    cycle_path = str(accepted.CYCLE)
    sys.argv[0] = cycle_path
    exec(compile(corrected, cycle_path, "exec"), {
        "__name__": "__main__", "__file__": cycle_path, "__package__": "",
    })


if __name__ == "__main__":
    main()
