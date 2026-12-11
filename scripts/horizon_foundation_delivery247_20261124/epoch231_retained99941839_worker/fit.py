"""Price and launch only the isolated native collector build against a live fleet census."""
import fcntl,runpy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

V = Path("/var/lib/jetstreamer")
KIT = V/"horizon231-99941839-retained-worker-build-dec11-v1/controls"
UNIT = "qa-foundation-231-99941839-retained-worker-build-dec11-v1.service"
RELEASE = V/"horizon212-91649763-retained-controls-native-build-dec11-v1/native-roster-release.json"
LOCK=V/"horizon-seven-publication-controller-v222/cycle.lock"
CPUS={30,31}
DURATION=1000
RAM=(24<<30)+(64<<20)
DISK=64<<20

def run(*cmd):
    return subprocess.check_output(cmd,text=True,timeout=100).strip()

def ref(p):
    p=Path(p)
    with p.open("rb") as f:
        return {"path":str(p),"sha256":hashlib.file_digest(f,"sha256").hexdigest()}

def write(path,obj):
    with path.open("x") as f:
        os.fchmod(f.fileno(),0o400);json.dump(obj,f,indent=2,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
    return ref(path)

def props(name,keys):
    return dict(x.split("=",1) for x in run("systemctl","show","--property="+",".join(keys),name).splitlines())

def mask(value):
    out=set()
    for item in value.strip().replace(" ",",").split(","):
        if item:
            left,_,right=item.partition("-");out.update(range(int(left),int(right or left)+1))
    return out

def live(census,kit,cpu,ram,disk):
    assert census["schema"]=="foundation-active-capacity-census-v1"
    assert 0<=time.time()-census["recorded_unix_seconds"]<90
    cap=census["capacity"]
    assert cap["fits"] and cap["protected_226_suffix_state"]=="verified-closed"
    assert census["filesystem_device"]==kit.stat().st_dev
    reserved=set().union(*(mask(Path(f"/sys/devices/system/cpu/cpu{i}/topology/thread_siblings_list").read_text()) for i in cpu))
    assert reserved==cpu|{i+64 for i in cpu}
    guards=set()
    for g in census["periodic_guards"].values():
        assert props(g["timer"],["ActiveState","InvocationID","Unit"])==dict(ActiveState="active",InvocationID=g["timer_invocation_id"],Unit=g["unit"])
        assert reserved.isdisjoint(mask(props(g["unit"],["AllowedCPUs"])["AllowedCPUs"]))
        guards.add(g["unit"])
    services=run("systemctl","list-units","--type=service","--state=running,activating","--no-legend","--plain","--no-pager")
    prefixes=("horizon-","foundation-","qa-","jetstreamer-","archive-","epoch","checkpoint-","gent-foundation")
    running={l.split()[0] for l in services.splitlines() if l.startswith(prefixes)}
    helper = KIT/"auxiliary.py"
    assert ref(helper)["sha256"] == "4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c"
    held = runpy.run_path(str(helper))["receivers"]()
    direct_helper = KIT/"prepare-230.py"
    assert ref(direct_helper)["sha256"] == "3a1f7daf31e85c835652791035b5ddc6d2d540b2bf8a2ecfa580d17e3b7e6609"
    get_direct = runpy.run_path(str(direct_helper))["direct_266_owners"]
    direct = get_direct()
    for name, row in direct.items():
        assert name not in held
        held[name] = {"active": True, "application_ram_bytes":row["ram"], **row}
    direct_disk = sum(row["disk"] for name,row in direct.items() if name not in census["owners"])
    aux = {name for name, info in held.items() if info["active"]}
    aux_charge = sum(row["application_ram_bytes"] for name,row in held.items()
                     if not row["active"] or name not in census["owners"])
    assert running-guards == set(census["owners"]) | aux, (running-guards, set(census["owners"]), aux)
    aux_envelopes = {name: props(name, ["ActiveState", "MainPID", "InvocationID", "AllowedCPUs", "MemoryMax", "MemorySwapMax"]) for name in aux}
    for row in aux_envelopes.values():
        assert reserved.isdisjoint(mask(row["AllowedCPUs"]))
    keys=["ActiveState","MainPID","InvocationID","AllowedCPUs","MemoryMax","ControlGroup","MemorySwapMax"]
    for name,saved in census["owners"].items():
        actual=props(name,keys)
        assert actual=={key:saved["systemd"][key] for key in keys} and actual["ActiveState"]=="active",name
        assert reserved.isdisjoint(mask(actual["AllowedCPUs"])),name
    for p in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            pinned=os.sched_getaffinity(int(p.name))
            assert len(pinned)==os.cpu_count() or reserved.isdisjoint(pinned) or not (p/"cmdline").read_bytes(),p
        except (FileNotFoundError,ProcessLookupError):
            continue
    fs=os.statvfs(kit);mem=int(next(l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:")))*1024
    margins=dict(disk=min(fs.f_bavail*fs.f_frsize,cap["available_disk_bytes"])-cap["required_disk_bytes"]-disk-direct_disk,
                 hard_ram=cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-ram-aux_charge,
                 available_ram=min(mem,cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-ram-aux_charge)
    assert min(margins.values())>=0,margins
    assert runpy.run_path(str(helper))['receivers']() == {n: i for n,i in held.items() if n not in direct}
    assert get_direct()==direct
    for name,saved in aux_envelopes.items():
        assert props(name,list(saved))==saved,name
    return dict(margins=margins,owners=sorted(census["owners"]),guards=sorted(guards),cpus=sorted(cpu),siblings=sorted(reserved-cpu),
                ram_bytes=ram,persistent_bytes=disk,auxiliary=aux_envelopes,held_mounts=held,held_and_auxiliary_ram_bytes=aux_charge,extra_266_disk=direct_disk)
