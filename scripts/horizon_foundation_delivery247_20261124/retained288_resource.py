"""Track the admitted read-only epoch 288 stream in the existing fleet cycle."""

import re
from pathlib import Path

from ordinary249.delivery248 import V, bound, props, ref

UNIT = "foundation-288-retained-stream-v1.service"
RUN = V / "horizon288-retained-stream-run-v1"
RELEASE = V / "horizon288-retained-stream-cadence-v1"
GROUP = Path("/sys/fs/cgroup/system.slice") / UNIT
FIELDS = [
    "Id", "ActiveState", "SubState", "InvocationID", "MainPID",
    "ControlGroup", "AllowedCPUs", "MemoryMax", "MemorySwapMax", "NRestarts",
]


def verify_release(controller, predecessor):
    release = bound(ref(RELEASE / "acceptance.json"))
    assert release["schema"] == "foundation-epoch288-retained-stream-cadence-release-v1"
    assert release["previous_cycle"] == predecessor
    assert release["cycle"] == ref(RELEASE / "cycle.py")
    assert release["configuration"] == ref(RELEASE / "retained288_resource.py")
    assert release["configuration"]["sha256"] == ref(Path(__file__))["sha256"]
    assert release["controller"] == controller
    assert controller["sha256"] == release["cycle"]["sha256"]
    assert release["publication_authorized"] is False


def register(plan, out, observer, record):
    live = props(UNIT, FIELDS)
    invocation = live["InvocationID"]
    running = live["ActiveState"] == "active"
    if running:
        assert re.fullmatch(r"[a-f0-9]{32}", invocation)
        registrations = [RUN / f"registration-{invocation}.json"]
    else:
        assert live["ActiveState"] in ("inactive", "failed") and live["MainPID"] == "0"
        registrations = sorted(RUN.glob("registration-*.json"), key=lambda p: p.stat().st_mtime_ns)
        if not registrations:
            return
    reference = ref(registrations[-1])
    launch = bound(reference)
    assert launch["schema"] == "foundation-epoch288-retained-stream-registration-v1"
    assert launch["unit"] == UNIT and launch["publication_authorized"] is False
    invocation = launch["invocation_id"]
    assert re.fullmatch(r"[a-f0-9]{32}", invocation)
    assert registrations[-1].name == f"registration-{invocation}.json"
    assert launch["local_archive_copy_bytes"] == 0
    quote = bound(launch["admission"])
    assert quote["schema"] == "foundation-epoch288-retained-stream-roster-v1"
    assert quote["capacity"]["fits"] and quote["capacity"]["candidate_total_memory_bytes"] == 8 << 30
    if UNIT not in plan["tracked_units"]:
        plan["tracked_units"].append(UNIT)
    gate = plan["gates"]["288"]
    evidence = [reference, launch["admission"]]
    completion = RUN / f"completion-{invocation}.json"
    if running:
        assert live["Id"] == UNIT and live["ControlGroup"] == f"/system.slice/{UNIT}"
        assert live["SubState"] == "running" and live["NRestarts"] == "0"
        assert live["AllowedCPUs"] == "12-13" and live["MemoryMax"] == str(8 << 30)
        assert live["MemorySwapMax"] == "0" and int(live["MainPID"]) == launch["main_pid"]
        assert live["InvocationID"] == invocation
        assert (Path("/proc") / live["MainPID"] / "exe").samefile(launch["executable"]["path"])
        resources = {counter: (GROUP / counter).read_text().strip() for counter in
                     ("memory.current", "memory.peak", "cpu.stat", "io.stat")}
        assert props(UNIT, FIELDS) == live
        evidence.append(record(out / "retained288-stream-resource.json", dict(
            schema="foundation-epoch288-retained-stream-resource-v1", epoch=288,
            observer=observer, registration=reference, manager=live, resources=resources,
            archive_staging_bytes=0, publication_authorized=False)))
        gate["next_action"] = "Finish the authenticated read-only verification of epoch 288's retained buckets."
    elif completion.is_file():
        terminal = ref(completion)
        result = bound(terminal)
        assert result["schema"] == "foundation-epoch288-retained-stream-completion-v1"
        assert result["invocation_id"] == invocation and result["admission"] == launch["admission"]
        assert result["openpgp_authenticated"] and result["ciphertext_sha256_verified"]
        assert result["verification"]["retained_slots"] == 382208
        evidence.append(terminal)
        gate["next_action"] = "Admit the independently rooted epoch 288 tail and compare the 6,693 overlapping slots."
    else:
        gate["next_action"] = "Reconcile the stopped epoch 288 verification against its exact invocation."
    gate["evidence"].extend(item for item in evidence if item not in gate["evidence"])


def check_fleet(fleet, out):
    sample = out / "retained288-stream-resource.json"
    if not sample.is_file():
        return
    observed = bound(ref(sample))
    live = observed["manager"]
    census = fleet["unit_census"][UNIT]
    assert observed["observer"] == {"path": fleet["observer_receipt"], "sha256": fleet["observer_sha256"]}
    assert all(census[key] == live[key] for key in ("Id", "InvocationID", "MainPID", "ControlGroup"))
