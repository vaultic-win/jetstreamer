"""Original retained231 full owner recheck, with the exact new envelope."""
from pathlib import Path
import os,runpy,hashlib,time
BASE=Path('/var/lib/jetstreamer')
ROOT=Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec12-v1')
UNIT='horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service'
PROJECTOR=BASE/'horizon212-91677935-controls-retained-v998-dec12-v1-native/account_controller.py'
PROJECTOR_SHA='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def receiver_charge(mounts,owners):
    return sum(r['application_ram_bytes'] for unit,r in mounts.items() if not r['active'] or unit not in owners)
def project_registered_controller(census):
    info=PROJECTOR.lstat()
    assert PROJECTOR.resolve()==PROJECTOR and info.st_uid==0 and info.st_nlink==1 and not info.st_mode&0o222
    assert digest(PROJECTOR)==PROJECTOR_SHA
    projected,owner=runpy.run_path(str(PROJECTOR))['projected'](census)
    assert projected['capacity']==census['capacity'] and projected['periodic_guards']==census['periodic_guards']
    return projected,owner

def check_fit(ops, roster, profile, release, held=False):
    props, run, cpus = ops["props"], ops["run"], ops["cpus"]
    original = roster
    roster, controller = project_registered_controller(original)
    capacity = roster["capacity"]
    assert not roster["admission_issued"] and not roster["candidate_held"]
    assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
    assert roster["focused_231_quote"]["preflight"] == release["preflight"]
    assert capacity["fits"] and capacity["candidate_disk_bytes"] == 26038239232
    assert capacity["candidate_total_memory_bytes"] == 209916526592
    stage = capacity["protected_226_suffix_state"]
    assert stage in ("verified-closed", "outside-quote")
    if stage == "outside-quote":
        fleet = ops["bound"](roster["fleet"], sealed=False)
        [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
        assert capacity["pending_suffix226_disk_bytes"] == capacity["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in ("active_delivery_226_claim", "active_suffix_226_registration",
            "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch"))
    selected = {16,17,18,19,26,27}
    physical = selected | {cpu + 64 for cpu in selected}
    assert cpus(capacity["cpus"]) == selected
    assert set(roster["focused_231_quote"]["candidate_cpus"]) == selected
    for cpu in selected:
        assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu, cpu + 64}
    owners = {unit: props(unit) for unit in roster["owners"]}
    for unit, owner in owners.items():
        assert owner == {key: roster["owners"][unit]["systemd"][key] for key in owner}
    guards = {}
    for guard in roster["periodic_guards"].values():
        assert props(guard["timer"], "ActiveState,InvocationID,Unit") == {
            "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"],
        }
        guards[guard["unit"]] = props(guard["unit"], "AllowedCPUs")
    if held:
        guards[profile["guard_unit"]] = props(profile["guard_unit"], "AllowedCPUs")
        assert guards[profile["guard_unit"]]["AllowedCPUs"] == str(profile["guard_cpu"])
    live = {row.split()[0] for row in run("systemctl", "list-units", "--type=service",
            "--state=running,activating", "--plain", "--no-pager", "--no-legend").splitlines()
            if row.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-", "jetstreamer-", "gent-foundation"))}
    if held:
        live.discard(UNIT)
    assert all(cpus(row["AllowedCPUs"]).isdisjoint(physical)
               for unit, row in (*owners.items(), *guards.items()) if unit != profile["guard_unit"])
    assert live <= set(owners)|set(guards)|({UNIT} if held else set()), ('unregistered live owner',live-set(owners)-set(guards))
    support={}
    held_groups = {f"0::/system.slice/{unit}" for unit in (UNIT, profile["guard_unit"])} if held else set()
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            if len(affinity) == os.cpu_count() or affinity.isdisjoint(physical) or not (task / "cmdline").read_bytes():
                continue
            cgroup = (task / "cgroup").read_text().strip()
            assert cgroup in held_groups, f"unbooked task on an epoch 231 CPU sibling: {task}"
        except (FileNotFoundError, ProcessLookupError):
            continue
    extra_disk = sum(row["disk_bytes"] for row in support.values())
    receiver=BASE/'horizon229-98979572-parent-compiler-controls-dec10-v2/price-aux.py'
    assert digest(receiver)=='4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c'
    mounts=runpy.run_path(str(receiver))['receivers']()
    held_ram=receiver_charge(mounts,owners)
    extra_ram=held_ram  # The candidate already includes the 512 MiB bounded startup controller.

    fs = os.statvfs(ROOT if ROOT.exists() else ROOT.parent)
    assert (ROOT if ROOT.exists() else ROOT.parent).stat().st_dev == roster["filesystem_device"]
    available = {line.split()[0]: int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
                 if line.startswith(("MemAvailable:", "MemTotal:"))}
    margins = {
        "home": min(fs.f_bavail * fs.f_frsize, capacity["available_disk_bytes"]) - capacity["required_disk_bytes"] - extra_disk,
        "hard_ram": available["MemTotal:"] - capacity["required_hard_memory_bytes"] - extra_ram,
        "live_ram": min(available["MemAvailable:"], capacity["available_memory_bytes"]) - capacity["required_remaining_memory_bytes"] - extra_ram,
    }
    assert min(margins.values()) >= 0, margins
    assert project_registered_controller(original)[1] == controller
    return {"registered_controller_227":controller,"margins":margins,"ram_custody":mounts,"held_receiver_ram_bytes":held_ram,"startup_memory_bytes":512<<20,"owners":owners,"guards":guards}
