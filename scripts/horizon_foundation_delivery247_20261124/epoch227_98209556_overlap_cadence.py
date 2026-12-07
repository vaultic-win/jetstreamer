"""Enroll the retained epoch 227 overlap in the live Foundation census."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon227-98209556-overlap-fleet-v1/acceptance.json"
CYCLE = CONTROL / "cycle-epoch227-98209556-overlap-v1.py"


def checked_release():
    import epoch266_115107409_retry_cadence as previous
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch227-98209556-overlap-fleet-release-v1"
    assert release["cadence_entry"] == sealed(Path(__file__).resolve())
    assert release["cycle"] == sealed(CYCLE) and not release["publication_authorized"]
    assert release["baseline_release"] == sealed(previous.RELEASE)
    prior = previous.checked_release()
    qualification = bound(release["qualification"])
    assert qualification["baseline_release"] == release["baseline_release"]
    assert qualification["same_cutoff_equivalent"] and not qualification["admission_issued"]
    assert release["previous_fleet"] == prior["fleet"]
    for name in ("fleet", "roster", "build"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    return release


def render_cycle(raw, previous_sha):
    assert sha256(raw).hexdigest() == previous_sha
    source = raw.decode()
    anchor = '    cohort += "-266115107409retry"\n'
    addition = """    import epoch227_98209556_overlap_cadence as retained227
    overlap227_release = retained227.checked_release()
    assert publication_handoff.checked_image(overlap227_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(overlap227_release["fleet"]))
    cohort += "-227strict-overlap-98209556"
"""
    assert source.count(anchor) == 1
    source = source.replace(anchor, anchor + addition)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def main():
    assert __debug__ and sys.argv[1:] == ["run"]
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import epoch296_128287189_direct_split_cadence as prior
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import epoch230_99579782_retry_status_cadence as active230
    import seven_status

    release = checked_release()
    incumbent = prior.previous.previous.incumbent_module()
    existing = runpy.run_path(str(incumbent.ENTRY))
    baseline = existing["checked_release"]()
    existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
    active230.install()
    earlier230.install(seven_status)
    latest230.install(seven_status)
    runpy.run_path(str(CYCLE), run_name="__main__")


if __name__ == "__main__":
    main()
