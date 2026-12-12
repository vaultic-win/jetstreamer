"""Bind the currently registered E227 controller without charging its reserved RAM twice."""
import copy
import hashlib
import json
import re
import runpy
from pathlib import Path

BASE=Path("/var/lib/jetstreamer")
STATE=BASE/"horizon227-checkpoint-98257605-retained-production-v1"
PRODUCER="horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service"
CONTROLLER="qa-227-checkpoint-98257605-retained-controller-v1.service"
PROFILE_SHA="bd7d33df9b267eddee6a355687de15c9627fc7c0c7cc8023baef45a8063d4bc0"
CAPTURE=BASE/"horizon231-99941839-strict-controls-native-build-dec11-v1/controller227.py"

def donor(path,digest):
    info=path.lstat()
    assert path.resolve()==path and path.is_file() and info.st_uid==0 and info.st_nlink==1 and not info.st_mode&0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    return runpy.run_path(str(path))

def config(census,helper):
    bound=helper["bound"]
    lr=census["active_diagnostic_227_registration"]
    assert lr["path"]==str(STATE/"launch.json") and re.fullmatch("[a-f0-9]{64}",lr["sha256"])
    launch=bound(lr);assert launch["unit"]==PRODUCER and launch["profile"]==dict(path=str(STATE/"profile.json"),sha256=PROFILE_SHA)
    assert launch["schema"]=="foundation-epoch227-checkpoint-98257605-launch-v1" and launch["publication_authorized"] is False
    assert launch["controller_launch"]["path"]==str(STATE/"controller-launch.json")
    ctl=bound(launch["controller_launch"]);assert ctl["unit"]==CONTROLLER
    plan=bound(launch["launch_plan"]);release=bound(plan["native_release"]);accepted=bound(release["build"])
    fields=["tools/singleton211-launch/src/native262/foundation_roster.rs","tools/singleton211-launch/src/native262/foundation_roster/checkpoint227.rs",
            "tools/singleton211-launch/src/native262/foundation_roster/checkpoint227/retained98257605.rs"]
    hashes={p:accepted["source_hashes"][p] for p in fields}
    assert accepted["artifact"]==release["roster"] and accepted["tests_passed"] is True
    assert all(re.fullmatch("[0-9a-f]{64}",v) for v in hashes.values())
    delivery=census["capacity"]["delivery_booking"]
    return dict(controller_unit=CONTROLLER,controller_owner=ctl["owner"],controller_start_ticks=ctl["process_start_ticks"],controller_launch=launch["controller_launch"],
        producer_unit=PRODUCER,producer_invocation=launch["invocation_id"],producer_pid=launch["main_pid"],producer_start_ticks=launch["process_start_ticks"],
        producer_launch=lr,launch_plan=launch["launch_plan"],launcher=plan["launcher"],native_release=plan["native_release"],native_acceptance=release["build"],
        roster=release["roster"],compiled_source_hashes=hashes,controller_memory_bytes=512<<20,delivery_booking=delivery,delivery_guard_memory_bytes=bound(delivery)["guard_memory_allowance"],
        argv=["/usr/bin/python3","-IB",plan["launcher"]["path"],"run",launch["launch_plan"]["sha256"]],
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-",""),
        interpreter=dict(path="/usr/bin/python3.14",sha256="be9a2a5eada8c89c1c399fdfb8397179e877c20d8db0739c802f726d4d0e69fd"))

def project(census, config, identity):
    rows = census["checkpoint_227_controllers"]
    assert len(rows) == 1
    row = rows[0]
    name = config["controller_unit"]
    assert name == CONTROLLER and config["producer_unit"] == PRODUCER
    assert row["Id"] == name and row["ActiveState"] == "active" and row["Job"] == ""
    assert row["ControlGroup"] == "/system.slice/" + name
    assert config["controller_owner"] == identity["owner"]
    assert all(row[key] == value for key, value in identity["owner"].items())
    assert identity["process_start_ticks"] == identity["end_start_ticks"] == config["controller_start_ticks"]
    assert identity["cpus"] == [27] and identity["uids"] == ["0"] * 4
    assert identity["argv"] == config["argv"] and identity["boot_id"] == config["boot_id"]
    assert identity["interpreter"] == config["interpreter"] and identity["invocations"] == [row["InvocationID"]]
    assert identity["cgroup"] == "0::/system.slice/" + name + "\n"
    assert row["MemorySwapMax"] == "0" and row["AllowedCPUs"] == "27"
    assert int(row["MemoryMax"]) == census["capacity"]["checkpoint_227_controller_memory_bytes"] == 512 << 20
    assert census["active_diagnostic_227_registration"] == config["producer_launch"]
    producer = census["owners"][config["producer_unit"]]
    assert producer["systemd"]["InvocationID"] == config["producer_invocation"]
    assert producer["systemd"]["MainPID"] == str(config["producer_pid"])
    assert producer["process_start_ticks"] == config["producer_start_ticks"] and name not in census["owners"]
    result = copy.deepcopy(census)
    result["owners"][name] = dict(systemd=row, process_start_ticks=identity["process_start_ticks"])
    return result


def projected(census):
    if not census["checkpoint_227_controllers"]:
        return census,None
    helper=donor(CAPTURE,"4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf")
    cfg=config(census,helper)
    identity=helper["capture"](cfg)
    snapshot=project(census,cfg,identity)
    assert snapshot["capacity"]==census["capacity"] and helper["capture"](cfg)==identity
    return snapshot,identity
