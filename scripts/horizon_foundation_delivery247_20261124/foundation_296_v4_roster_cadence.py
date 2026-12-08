"""Use the qualified assembly-capable roster in the existing epoch 230 cadence."""
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon230-99633916-disk-fleet-v1/acceptance.json"
RELEASE = BASE / "horizon296-v4-native-roster-release-v1/acceptance.json"
SCHEMA = "foundation-epoch296-v4-native-roster-release-v1"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch230_99633916_disk_cadence as prior_cadence

    prior = prior_cadence.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA and release["previous_release"] == sealed(PREVIOUS)
    assert release["previous_binding"] == prior["binding"] and release["previous_roster"] == prior["roster"]
    assert release["binding"] == release["cadence_entry"] == sealed(Path(__file__).resolve())
    assert release["admission_authorized"] is release["publication_authorized"] is False
    for key in ("fleet", "cycle", "collector", "file_cache"):
        assert release[key] == prior[key] == sealed(Path(prior[key]["path"])), key
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-epoch296-v4-native-roster-qualification-v1"
    assert proof["previous_release"] == release["previous_release"]
    assert proof["same_cutoff_protected_owners_preserved"] is True
    assert proof["assembly_admitted"] is proof["publication_authorized"] is False
    for key in ("roster", "build_drain", "fleet", "cycle"):
        assert release[key] == proof[key] == sealed(Path(proof[key]["path"])), key
    return release


def main():
    assert __debug__ and sys.argv[1:] == ["run"]
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    import cadence_file_cache
    import epoch230_99579782_retry_status_cadence as active230
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import epoch296_128287189_direct_split_cadence as prior
    import seven_status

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
