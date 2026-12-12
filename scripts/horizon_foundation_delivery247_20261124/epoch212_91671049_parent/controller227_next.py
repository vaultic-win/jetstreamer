"""Post-launch shared compiler fit. The verification overlay binds the actual 227 launch."""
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
NEXT_RELEASE=BASE/"horizon227-98257605-replay-build-dec12-v1-native/native-roster-release.json"
CAPTURE=BASE/"horizon231-99941839-strict-controls-native-build-dec11-v1/controller227.py"
PROJECT=BASE/"horizon212-264-266-corrective-fleet-build-dec12-v1/account_controller.py"
BASE_FIT=PROJECT.with_name("admit.py")

def donor(path,digest):
    info=path.lstat()
    assert path.resolve()==path and path.is_file() and info.st_uid==0 and info.st_nlink==1 and not info.st_mode&0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    return runpy.run_path(str(path))

def config(census,helper,release_ref):
    bound=helper["bound"]
    lr=census["active_diagnostic_227_registration"]
    assert lr["path"]==str(STATE/"launch.json") and re.fullmatch("[a-f0-9]{64}",lr["sha256"])
    assert release_ref["path"]==str(NEXT_RELEASE)
    launch=bound(lr);assert launch["unit"]==PRODUCER
    assert launch["schema"]=="foundation-epoch227-checkpoint-98257605-launch-v1" and launch["publication_authorized"] is False
    assert launch["controller_launch"]["path"]==str(STATE/"controller-launch.json")
    ctl=bound(launch["controller_launch"]);assert ctl["unit"]==CONTROLLER
    plan=bound(launch["launch_plan"]);release=bound(plan["native_release"]);accepted=bound(release["build"])
    assert plan["native_release"]==release_ref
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


def live(census,kit,cpu,ram,disk,release_ref):
    fit=donor(BASE_FIT,"e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8")
    if not census["checkpoint_227_controllers"]:
        return fit["live"](census,kit,cpu,ram,disk)
    cap=census["capacity"]
    assert cap["checkpoint_227_controller_memory_bytes"]==512<<20
    helper=donor(CAPTURE,"4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf")
    cfg=config(census,helper,release_ref);before=helper["capture"](cfg);snapshot=project(census,cfg,before)
    assert snapshot["capacity"]==cap and cap["delivery_booking"]==cfg["delivery_booking"]
    # Guard reserve and controller charge are already part of the native hard floor.
    reserve=cap["combined_host_and_periodic_memory_reserve_bytes"]
    assert reserve >= cap["host_total_memory_bytes"]//10 + cfg["delivery_guard_memory_bytes"] + (len(census["periodic_guards"])<<30) + (512<<20)
    limits=[int(row["systemd"]["MemoryMax"]) for row in census["owners"].values()]
    consumed=[row["memory_current_bytes"] for row in census["owners"].values()]
    assert all(0<=used<=limit for used,limit in zip(consumed,limits,strict=True))
    assert cap["required_hard_memory_bytes"]>=reserve+sum(limits)
    assert cap["required_remaining_memory_bytes"]>=reserve+sum(limits)-sum(consumed)
    priced=fit["live"](snapshot,kit,cpu,ram,disk)
    assert config(census,helper,release_ref)==cfg and helper["capture"](cfg)==before
    return dict(priced,registered_controller_227=before,producer_launch=cfg["producer_launch"],already_reserved_bytes=512<<20)
