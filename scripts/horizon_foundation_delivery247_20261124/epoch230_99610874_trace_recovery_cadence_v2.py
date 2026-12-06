"""Use the qualified trace-schema fix in the existing observation cycle."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch230-99610874-trace-v1.py"
PREVIOUS_CYCLE_SHA = "20291e07cd84ff7ee012764b8cb58796b3166bcba952646bd1efb4b6342fa4b1"
PREVIOUS_BINDING = CONTROL / "epoch230_99610874_trace_cadence.py"
PREVIOUS_BINDING_SHA = "a8b1e37532105e3b48bc3e244f1b1a05f0b5696ff3ac3dcdb2c19dd05fc5d23d"
CYCLE = CONTROL / "cycle-epoch230-99610874-trace-recovery-v2.py"
KIT = BASE / "horizon230-trace-fleet-schema-recovery-v1"
RELEASE = KIT / "acceptance-v2.json"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch230_99610874_trace_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-trace-schema-cadence-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    prior = previous.checked_release()
    assert release["previous_fleet"] == prior["fleet"] and release["roster"] == prior["roster"]
    assert release["admission_authorized"] is release["publication_authorized"] is False
    proof = bound(release["recovery"])
    assert proof["schema"] == "foundation-epoch230-trace-fleet-schema-recovery-check-v1"
    assert proof["replay_admission_issued"] is proof["publication_authorized"] is False
    assert release["build"] == proof["build"]
    compiled = bound(release["build"])
    assert compiled["revision"] == "25cbf9866485e1840b6977dbef416d4ab5897692"
    assert release["fleet"] == compiled["image"] == sealed(Path(compiled["image"]["path"]))
    rejected = bound(proof["rejected_plan"])
    recovered = bound(proof["same_observation_recovery_plan"])
    fleet_raw = Path(proof["fleet"]["path"]).read_bytes()
    assert sha256(fleet_raw).hexdigest() == proof["fleet"]["sha256"]
    fleet = json.loads(fleet_raw)
    assert rejected["output"] != recovered["output"] == proof["fleet"]["path"]
    assert {**rejected, "output": recovered["output"]} == recovered
    assert fleet["plan"] == proof["same_observation_recovery_plan"]["path"]
    assert fleet["plan_sha256"] == proof["same_observation_recovery_plan"]["sha256"]
    assert fleet["observer_sha256"] == recovered["observer"]["sha256"]
    assert (fleet["first_epoch"], fleet["last_epoch"]) == (201, 300)
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    inject = '''    import epoch230_99610874_trace_recovery_cadence_v2 as trace230_recovery
    trace_schema_release = trace230_recovery.checked_release()
    assert publication_handoff.checked_image(trace_schema_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(trace_schema_release["fleet"]))
    cohort += "-230trace-schema-recovery"
'''
    assert source.count(anchor) == 1
    source = source.replace(anchor, inject + anchor)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and sys.argv[1:] == ["run"]
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_release()
    import epoch230_99579782_retry_status_cadence as active230
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import seven_status

    active230.install()
    earlier230.install(seven_status)
    latest230.install(seven_status)
    runpy.run_path(str(CYCLE), run_name="__main__")
