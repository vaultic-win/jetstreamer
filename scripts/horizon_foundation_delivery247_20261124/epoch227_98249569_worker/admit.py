"""Price and launch only the isolated native collector build against a live fleet census."""
import fcntl,runpy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

V = Path("/var/lib/jetstreamer")
KIT = V/"horizon227-98249569-worker-build-dec11-v1"
UNIT = "qa-foundation-227-98249569-worker-build-dec11-v1.service"
RELEASE = V/"horizon231-99941839-retained-controls-native-build-dec11-v4/native-roster-release.json"
LOCK=V/"horizon-seven-publication-controller-v222/cycle.lock"
CPUS={12,13,28,29}
DURATION=500
RAM=28<<30
DISK=320<<20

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
    terminal_reader=runpy.run_path(str(KIT/"terminal231.py"))["observe"]
    terminals=terminal_reader(census)
    assert running-guards == set(census["owners"]) | aux | set(terminals), (running-guards, set(census["owners"]), aux, set(terminals))
    for row in terminals.values():
        assert reserved.isdisjoint(mask(row["systemd"]["AllowedCPUs"]))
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
    assert terminal_reader(census)==terminals
    return dict(registered_terminal_231=terminals,margins=margins,owners=sorted(census["owners"]),guards=sorted(guards),cpus=sorted(cpu),siblings=sorted(reserved-cpu),
                ram_bytes=ram,persistent_bytes=disk,auxiliary=aux_envelopes,held_mounts=held,held_and_auxiliary_ram_bytes=aux_charge,extra_266_disk=direct_disk)

def main():
    assert Path(__file__).resolve()==KIT/'admit.py' and os.geteuid()==0
    c=runpy.run_path(str(KIT/'contract.py'))
    assert (KIT,UNIT,CPUS,RAM,DISK,DURATION)==tuple(c[n] for n in ('KIT','UNIT','CPUS','RAM','DISK','DURATION'))
    source_gate=runpy.run_path(str(KIT/'source_gate.py'))['source_gate'];source_gate(KIT)
    assert ref(RELEASE)['sha256']=='bb76c85fe81e6e35148befb62504bdaa31deebd5191869474e9f304c08768dd3'
    release=json.loads(RELEASE.read_bytes());assert ref(release['roster']['path'])==release['roster']
    census_dir=V/('horizon262-foundation-roster-227-98249569-worker-'+str(time.time_ns()))
    binding=json.loads(run(release['roster']['path'],str(census_dir),'--active-census-ready-226'))
    assert ref(binding['path'])==binding;basis=json.loads(Path(binding['path']).read_bytes())
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        source_gate(KIT);fit=live(basis,KIT,CPUS,RAM,DISK)
        assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert not (KIT/'admission.json').exists() and not (KIT/'output').exists()
        (KIT/'output').mkdir(mode=0o700)
        admission=write(KIT/'admission.json',dict(unit=UNIT,actor=ref(KIT/'build.py'),source=ref(KIT/'sources.json'),roster_release=ref(RELEASE),
            census=binding,fit=fit,duration_seconds=DURATION,private_tmpfs_bytes=c['TMPFS'],publication_authorized=False))
        opts=[f"AllowedCPUs={c['CPU_TEXT']}",f"CPUAffinity={c['CPU_TEXT']}",'MemoryMax=28G','MemorySwapMax=0','TasksMax=256',
              f'RuntimeMaxSec={DURATION}','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict',
              'ProtectHome=read-only','CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill',
              'UMask=0077','TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'ReadWritePaths={KIT}/output',
              'LimitFSIZE=536870912','StandardOutput=journal','StandardError=journal']
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*('--property='+v for v in opts),'--','/usr/bin/python3','-IB',str(KIT/'build.py'))
        own=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
        assert own['InvocationID'] and mask(own['AllowedCPUs'])==CPUS and own['MemoryMax']==str(RAM) and own['MemorySwapMax']=='0' and int(own['MainPID'])>0
        print(json.dumps(write(KIT/'launch.json',dict(admission=admission,owner=own))))

if __name__=='__main__':main()

