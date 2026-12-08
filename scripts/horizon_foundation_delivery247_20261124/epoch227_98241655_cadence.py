"""Enroll the retained 98,241,655 checkpoint in the standing Foundation cycle."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon227-98241655-retained-fleet-v1/acceptance.json"
CYCLE = CONTROL / "cycle-epoch227-98241655-retained-v1.py"
STATE = BASE / "horizon227-checkpoint-98241655-retained-production-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98241655-v1")
UNIT = "horizon-qualify-227-v1625-checkpoint-retained-98241655-v1.service"
FIRST, END = 98_217_356, 98_241_655


def install_route(following):
    previous = following.route

    def route(end):
        return (STATE, UNIT, ROOT) if end == END else previous(end)

    following.route = route


def owns(row, fleet):
    producer = row.get("producer", {})
    if producer.get("Id") != UNIT:
        return False
    assert row["epoch"] == 227 and row["phase"] == "diagnostic-qualification"
    assert row["bounds"] == [FIRST, END] and row["ordinary_replay_claim"] is False
    assert producer == fleet["unit_census"][UNIT]
    active, = (item for item in fleet["diagnostics"] if item["unit"]["Id"] == UNIT)
    assert active["live"] and active["launch_invocation_id"] == producer["InvocationID"]
    assert active["launch_receipt_sha256"] == row["launch_receipt_sha256"]
    return True


def render_cycle(previous, raw):
    assert sha256(raw).hexdigest() == previous["cycle"]["sha256"]
    source = raw.decode()
    register = """    successor227_release = retained227_next.checked_release()
    assert publication_handoff.checked_image(successor227_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(successor227_release["fleet"]))
    next227_registration = following227.register(plan, retained227_next.END)
    if next227_registration is not None:
        if next227_registration == following227.closed_reference(retained227_next.END):
            if bound(next227_registration)["terminal_checkpoint_verified"]:
                plan["gates"]["227"]["next_action"] = "Verify the private archive and compare the retained overlap through slot 98,233,224."
        cohort += "-22798241655-" + next227_registration["sha256"]
"""
    for before, after in (
        ("import epoch227_98233224_retained_cadence_v3 as retained227_observer\n",
         "import epoch227_98233224_retained_cadence_v3 as retained227_observer\n"
         "import epoch227_98241655_cadence as retained227_next\n"),
        ("retained227_observer.install_route(following227)\n",
         "retained227_observer.install_route(following227)\nretained227_next.install_route(following227)\n"),
        ("cfg['diagnostic_replays'] += following227.configuration(retained227_observer.END)\n",
         "cfg['diagnostic_replays'] += following227.configuration(retained227_observer.END)\n"
         "cfg['diagnostic_replays'] += following227.configuration(retained227_next.END)\n"),
        ("    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n",
         register + "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"),
        ("or retained227_observer.owns(r, f)]",
         "or retained227_observer.owns(r, f) or retained227_next.owns(r, f)]"),
        ("            current_227_before = following227.closed_reference(retained227_observer.END)\n",
         "            current_227_before = following227.closed_reference(retained227_observer.END)\n"
         "            next_227_before = following227.closed_reference(retained227_next.END)\n"),
        ("or (current_227_before is None and following227.await_closed_reference(retained227_observer.END))\n",
         "or (current_227_before is None and following227.await_closed_reference(retained227_observer.END))\n"
         "                    or (next_227_before is None and following227.await_closed_reference(retained227_next.END))\n"),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    release = bound(sealed(RELEASE))
    previous = bound(release["previous_release"])
    assert release["schema"] == "foundation-epoch227-98241655-retained-fleet-release-v1"
    assert release["admission_authorized"] is release["publication_authorized"] is False
    assert release["previous_binding"] == previous["binding"]
    assert release["previous_fleet"] == previous["fleet"] and release["previous_roster"] == previous["roster"]
    assert release["binding"] == release["cadence_entry"] == sealed(Path(__file__).resolve())
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["cycle"] == sealed(CYCLE)
    assert CYCLE.read_bytes() == render_cycle(previous, Path(previous["cycle"]["path"]).read_bytes())
    assert release["file_cache"] == previous["file_cache"] == sealed(Path(previous["file_cache"]["path"]))
    proof = bound(release["qualification"])
    assert proof["same_cutoff_equivalent"] and proof["previous_release"] == release["previous_release"]
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    for key in ("roster", "fleet", "profile", "launcher", "build_drain"):
        assert release[key] == proof[key] == sealed(Path(release[key]["path"])), key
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
    assert str(Path(cadence_file_cache.__file__).resolve()) == release["file_cache"]["path"]
    cadence_file_cache.install()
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
