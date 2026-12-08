"""Run the installed epoch 227 cadence with its qualified assembly-retry roster."""

from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon227-98241655-retained-fleet-v1/acceptance.json"
RELEASE = BASE / "horizon296-v4-native-roster-release-v2/acceptance.json"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch227_98241655_cadence as preceding

    previous = preceding.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-v4-native-roster-release-v2"
    assert release["previous_release"] == sealed(PREVIOUS)
    assert release["previous_binding"] == previous["cadence_entry"]
    assert release["previous_roster"] == previous["roster"]
    assert release["binding"] == release["cadence_entry"] == sealed(Path(__file__).resolve())
    assert release["admission_authorized"] is release["publication_authorized"] is False
    for key in ("cycle", "fleet", "collector", "file_cache"):
        assert release[key] == previous[key] == sealed(Path(previous[key]["path"])), key
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch296-v4-retry-cadence-same-cutoff-v1"
    assert qualification["previous_release"] == release["previous_release"]
    assert qualification["same_cutoff_equivalent"] is True
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for key in ("roster", "build_drain"):
        assert release[key] == qualification[key] == sealed(Path(release[key]["path"])), key
    return release


def main():
    assert __debug__ and sys.argv[1:] == ["run"]
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import cadence_file_cache
    import epoch230_99579782_retry_status_cadence as active230
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import epoch296_128287189_direct_split_cadence as prior
    import seven_status

    release = checked_release()
    assert Path(cadence_file_cache.__file__).resolve() == Path(release["file_cache"]["path"])
    cadence_file_cache.install()
    incumbent = prior.previous.previous.incumbent_module()
    existing = runpy.run_path(str(incumbent.ENTRY))
    baseline = existing["checked_release"]()
    existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
    active230.install()
    earlier230.install(seven_status)
    latest230.install(seven_status)
    runpy.run_path(release["cycle"]["path"], run_name="__main__")


if __name__ == "__main__":
    main()
