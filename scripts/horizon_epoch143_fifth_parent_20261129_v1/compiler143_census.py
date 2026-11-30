"""Authenticate the fifth-143 compiler using its sealed ticket, native invocation and kernel caps."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import select
import stat
import subprocess

BASE = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch143-fifth-hourly-20261129-v1")
STAGE = BASE/"parent-build-v1"
IMAGE = STAGE/"compiler.ext4"
SCOPE = Path(__file__).with_name("compiler143_registration.json")
PATTERN = re.compile(r"horizon-143-fifth-parent-([1-9][0-9]+)\.service")
REVISION = "f102442c36d16d8b828aacf0544bf391bb678acd"
PREC = "379ae43bb99f4d03bdd925547a831ab5"
RAM = 6 << 30
CPU = 1_000_000
LIMIT = 7200
WORKSPACE = 6 << 30
SERIAL = Path("/run/lock/horizon-epoch140-suffix-compiler.lock")
INPUTS = dict(bootstrap="4be50f49c0f6599bafa8ee436f174ede508673615c57364a29501a4a8f176f12",
              predecessor="d6b85b99688895600620310d031018c1843e897bfc1f5cb3ff1e3710251abc04",
              worker="2cca500106d274ebfbbc8c5bfa0e6e8343cd5e41003f9e82c93282800732d8c8")
PROPS = ("Id","InvocationID","MainPID","ExecMainPID","ExecMainStartTimestampMonotonic","ControlPID","ControlGroup",
         "ActiveState","SubState","Job","NRestarts","CPUQuotaPerSecUSec","MemoryMax","MemorySwapMax","TasksMax",
         "RuntimeMaxUSec","PrivateMounts","PrivateNetwork","NoNewPrivileges","KillMode","Restart")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def sealed(path):
    path=Path(path)
    with path.open("rb") as stream:
        s=os.fstat(stream.fileno())
        need(path.resolve()==path and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==0
             and not s.st_mode & 0o222 and s.st_size<=8<<20,"unsealed compiler member "+str(path))
        raw=stream.read()
        end=path.lstat()
        need(os.path.samestat(s,end) and (s.st_ctime_ns,s.st_size)==(end.st_ctime_ns,len(raw)),
             "compiler member changed "+str(path))
    return raw,dict(path=str(path),sha256=sha256(raw).hexdigest())


def read(pin):
    raw,ref=sealed(pin["path"])
    need(pin==ref,"compiler member digest mismatch")
    return json.loads(raw)


def run(*args):
    return subprocess.check_output(args,text=True,timeout=15)


def properties(unit):
    raw=run("/usr/bin/systemctl","show","--all","-p",",".join(PROPS),"--",unit)
    return dict(s.split("=",1) for s in raw.splitlines())


def candidates():
    rows=run("/usr/bin/systemctl","list-units","--plain","--no-legend","--all","--type=service",
             "--state=running,activating,deactivating,reloading","horizon-143-fifth-parent-*.service")
    live=[l.split()[0] for l in rows.splitlines() if l.strip()]
    need(len(live)<=1 and all(PATTERN.fullmatch(x) for x in live),"foreign or duplicated fifth compiler")
    return live


def unit_identity(unit, native, bound, ticket, scope):
    pid=int(native["MainPID"])
    iid=native["InvocationID"]
    saved=bound["native"]
    group="/system.slice/"+unit
    need(re.fullmatch("[0-9a-f]{32}",iid) and int(iid,16) and pid>1 and
         all(native[k]==saved[k] for k in ("Id","InvocationID","MainPID","ExecMainPID","ExecMainStartTimestampMonotonic",
                                          "ControlGroup","CPUQuotaPerSecUSec","MemoryMax","MemorySwapMax")) and
         native["Id"]==unit==ticket["unit"] and native["ControlGroup"]==group and
         native["ActiveState"]=="active" and native["SubState"]=="running" and native["ControlPID"]=="0" and
         native["ExecMainPID"]==str(pid) and not native["Job"] and native["NRestarts"]=="0" and
         (native["Restart"],native["KillMode"])==("no","control-group") and bound["pidfd_bound"] and bound["unit_reference_held"]
         and bound["operator_seal"]==ticket["operator_seal"]==scope["operator"],
         "unbound fifth compiler invocation")
    need(native["CPUQuotaPerSecUSec"]=="1s" and native["MemoryMax"]==str(RAM) and native["MemorySwapMax"]=="0"
         and native["TasksMax"]=="256" and native["PrivateMounts"]==native["PrivateNetwork"]==native["NoNewPrivileges"]=="yes",
         "compiler guard or native caps changed")
    args=ticket["argv"]
    prefix=["systemd-run","--quiet","--service-type=exec","--slice=system.slice","--unit="+unit]
    need(args[:len(prefix)]==prefix and args[len(prefix):-4]==["--property="+s for s in ticket["limits"]]
         and args[-4:]==["--","/bin/bash",scope["script"]["path"],bound["booking"]["path"]],
         "wrong native compiler launch")
    limits=dict(s.split("=",1) for s in ticket["limits"])
    need(len(limits)==len(ticket["limits"]) and 0<int(limits["RuntimeMaxSec"])==ticket["runtime_seconds"]<=LIMIT and
         limits["CPUQuota"]=="100%" and limits["MemoryMax"]=="6G" and limits["MemorySwapMax"]=="0"
         and limits["CPUQuotaPeriodSec"]=="100ms" and limits["TasksMax"]=="256","wrong compiler ticket limits")
    raw=int(run("/usr/bin/busctl","get-property","org.freedesktop.systemd1",
           "/org/freedesktop/systemd1/unit/"+unit.replace("-","_2d").replace(".","_2e"),
           "org.freedesktop.systemd1.Service","RuntimeMaxUSec").split()[1])
    need(raw==int(limits["RuntimeMaxSec"])*1_000_000,"different kernel service lifetime")
    return pid,iid,group


def current():
    live=candidates()
    if not live:
        return None
    unit,=live
    folder=STAGE/("attempt-"+PATTERN.fullmatch(unit)[1])
    scope=json.loads(sealed(SCOPE)[0])
    need(scope["schema"]=="horizon-143-private-fifth-compiler-census-v1" and
         Path(scope["script"]["path"]).parent==Path(scope["operator"]["path"]).parent and
         Path(scope["operator"]["path"]).parent.parent==BASE,"foreign compiler operator")
    op=read(scope["operator"])
    member,=[m for m in op["members"] if m["name"]=="build.sh"]
    need(op["destination"]==str(Path(scope["script"]["path"]).parent)
         and scope["script"]==sealed(Path(op["destination"])/"build.sh")[1]
         and member["sha256"]==scope["script"]["sha256"],"unsealed build script")
    bound_pin=sealed(folder/"NATIVE_BOUND.json")[1]
    bound=read(bound_pin)
    need(bound["booking"]==sealed(folder/"BOOKING.json")[1] and bound["script"]==scope["script"]
         and not os.path.lexists(folder/"NATIVE_EXIT.json"),"foreign or finished compiler ticket")
    ticket=read(bound["booking"])
    need(ticket["revision"]==REVISION and {k:p["sha256"] for k,p in ticket["inputs"].items()}==INPUTS,
         "compiler candidate inputs changed")
    native=properties(unit)
    pid,iid,group=unit_identity(unit,native,bound,ticket,scope)
    proc=Path("/proc")/str(pid)
    cg=Path("/sys/fs/cgroup")/group.lstrip("/")
    fd=os.pidfd_open(pid)
    try:
        def identity():
            need(not select.select([fd],[],[],0)[0] and proc.joinpath("exe").samefile("/bin/bash") and
                 proc.joinpath("cmdline").read_bytes().split(b"\0")==[
                     b"/bin/bash",os.fsencode(scope["script"]["path"]),os.fsencode(bound["booking"]["path"]),b""]
                 and proc.joinpath("cgroup").read_text().strip()=="0::"+group and
                 str(pid) in (cg/"cgroup.procs").read_text().split(), "compiler executable or cgroup changed")
            need(bound["compiler_lock_fd"]==8 and (proc/"fd/8").samefile(SERIAL) and
                 re.search(r"^lock:\s+\d+: FLOCK\s+ADVISORY\s+WRITE\s",(proc/"fdinfo/8").read_text(),re.M) and
                 (proc/"root"/scope["script"]["path"].lstrip("/")).samefile(scope["script"]["path"]) and
                 (proc/"fd/255").samefile(scope["script"]["path"]),"compiler lost its exclusive lock or sealed script")
            return int((proc/"stat").read_text().rsplit(") ",1)[1].split()[19])
        start=identity()
        boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        need(bound["boot_id"]==boot and bound["start_ticks"]==start and
             (cg/"cpu.max").read_text().strip()=="100000 100000" and (cg/"memory.max").read_text().strip()==str(RAM)
             and (cg/"memory.swap.max").read_text().strip()=="0" and (cg/"pids.max").read_text().strip()=="256",
             "different compiler process start or hard subtree limits")
        image=IMAGE
        st=image.lstat()
        identity_string=f"{st.st_dev}:{st.st_ino}:{st.st_size}:{st.st_uid}:{stat.S_IMODE(st.st_mode):o}:{st.st_nlink}"
        need(image.resolve()==image and stat.S_ISREG(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o600
             and st.st_nlink==1 and st.st_size==WORKSPACE and st.st_blocks*512>=WORKSPACE
             and st.st_dev==Path("/home/sol").stat().st_dev and ticket["image_identity"]==identity_string
             and not (proc/"ns/mnt").samefile("/proc/1/ns/mnt") and not (proc/"ns/net").samefile("/proc/1/ns/net")
             and properties(unit)==native and identity()==start and candidates()==live,"compiler reservation changed")
    finally:
        os.close(fd)
    return dict(unit=unit,invocation_id=iid,pid=pid,start_ticks=start,boot_id=boot,bound=bound_pin,
                booking=bound["booking"],operator=scope["operator"],cpu_micros=CPU,ram=RAM,
                allocated_image_bytes=WORKSPACE,resource_credit_bytes=0)


def account(whole,prospective_143):
    early=whole["closed143_compute_return"]["compiler143"]
    late=current()
    need(early==late,"fifth compiler entered or left during the full roster")
    if late is None:
        whole["fifth143_compiler_accounting"]=dict(active=False,owner=None,resource_credit_bytes=0)
        return
    third=whole["third_hourly_143_accounting"]
    fourth=whole["fourth_hourly_143_accounting"]
    prepare=whole["fifth143_preparation"]
    need(not prospective_143 and not whole["resource_credit_bytes"] and not whole["preparation_only"] and
         fourth["phase"]=="drained" and fourth["owner"]["iid"]==PREC and fourth["charged"]
         and third["charged"] and third["phase"]=="drained" and third["additional_ram"]==36<<30
         and fourth["combined_ram"]==41<<30 and whole["closed143_compute_return"]["retained_ram"]==5<<30
         and not any(a["epoch"] in (141,143) for a in whole["base_169"]["native"]["observed_actors"])
         and prepare["physical_compiler_bytes"]==WORKSPACE and prepare["future_compiler_bytes"]==256<<20
         and not prepare["fifth_replay_admitted"] and not prepare["resource_credit_bytes"],
         "compiler overlaps the fifth replay or lost its retained compute and disk")
    whole["fifth143_compiler_accounting"]=dict(active=True,owner=late,within_existing_143_ram=RAM,
        within_existing_143_cpu=CPU,additional_ram=0,additional_cpu=0,additional_home=0,resource_credit_bytes=0)

def reservation(whole, seconds):
    """Price a compiler sublease for the full requested interval against the projected cohort."""
    import runpy
    import time
    need(isinstance(seconds,int) and 0<seconds<=LIMIT,"unqualified compiler duration")
    c=runpy.run_path(str(Path(__file__).with_name("physical169_checkpoint.py")))
    shared=c["common"]
    now=time.time()
    fleet=c["read"](whole["fleet"])
    rows=whole["base_169"]["native"]["observed_actors"]
    current_actors=whole["held_guard_floor_comparisons"]["observed"]
    need(0<=now-whole["recorded_unix_seconds"]<=90 and not whole["preparation_only"] and not whole["resource_credit_bytes"]
         and whole["fits"]==(whole["home_margin"]>=0 and whole["ram_margin"]>=0)
         and len(rows)==len(current_actors) and set(current_actors)=={r["unit"] for r in rows}
         and all(r["epoch"] not in (141,143) for r in rows) and fleet["current_private141_first_hourly"]["phase"]=="terminal"
         and not fleet["private_first_hourly_reservation"],"competing first-hourly owner or incomplete guarded cohort")
    fourth=whole["fourth_hourly_143_accounting"]
    third=whole["third_hourly_143_accounting"]
    prepared=whole["fifth143_preparation"]
    need(fourth["phase"]=="drained" and fourth["owner"]["iid"]==PREC and fourth["charged"]
         and fourth["combined_ram"]==41<<30 and third["charged"] and third["additional_ram"]==36<<30
         and whole["closed143_compute_return"]["retained_ram"]==5<<30 and whole["closed_143"]["cpu_quota_micros"]==3_000_000
         and prepared["physical_compiler_bytes"]==WORKSPACE and prepared["future_compiler_bytes"]==256<<20
         and prepared["future_control_bytes"]==64<<20 and not prepared["fifth_replay_admitted"]
         and not whole["third143_exit_recorder"]["active"], "compiler has no paid closed replay reservation")
    lanes=[]
    for r in rows:
        g=current_actors[r["unit"]]
        v=c["sibling_budget"](r,whole,fleet,now,seconds)
        need(v["invocation"]==g["invocation"]==r["invocation_id"] and v["minimum_free"]==g["installed"],
             "changed concurrent producer or guard")
        lanes.append(dict(v,overlap_growth=v["remaining_cap"]))
    extra=c["named_writes"](whole)
    extra.update(background_drawdown=20_011_974_656, audit_and_control=80<<20)
    inventory=shared["century_reserve"](fleet)
    own,live,required=shared["physical_floor"](inventory,0,extra,lanes)
    fs=os.statvfs("/home/sol")
    available=min(whole["available_home"],fs.f_bavail*fs.f_frsize)
    ram=next(int(s.split()[1])*1024 for s in Path("/proc/meminfo").read_text().splitlines() if s.startswith("MemAvailable:"))
    ram_left=min(whole["available_ram"],ram)-whole["required_ram"]
    # These non-replay workloads consume independent capacity, including across a cadence turnover.
    audit=c["read"](dict(path="/var/lib/jetstreamer/horizon_runtime_data/epoch172-current-delivery-20261121-v1/committed-verifier-v1/FINAL_NATIVE_QUOTE.json",sha256="2d901fa27874fa1dccfb807c59f5da4204437397d0ef869d5c1314a43e751f5e"))["prospective"]["plan"]
    sub=whole["closed_167_suballocations"]["checksum_read"]
    need((audit["epoch"],audit["ram_bytes"],audit["cpu_quota_micros"])==(172,2<<30,500_000) and
         (sub["ram_bytes"],sub["cpu_micros_per_second"])==(128<<20,250_000),"changed sibling preparation caps")
    ram_left -= (768+64)<<20
    ram_left -= audit["ram_bytes"]+sub["ram_bytes"]
    donor=min(whole[k]["remaining_donor_cpu_micros"] for k in ("third143_exit_recorder","fifth162_exit_recorder"))
    donor_remaining=donor-audit["cpu_quota_micros"]-sub["cpu_micros_per_second"]
    group=Path("/sys/fs/cgroup/system.slice")
    need([(group/name).read_text().strip() for name in ("cpu.max","memory.max","pids.max")]
         ==["max 100000","max","max"],"system.slice acquired a new aggregate limit")
    return dict(fits=min(available-required,ram_left,donor_remaining)>=0,donor_cpu_after_other_bookings=donor_remaining,home_margin=available-required,ram_margin=ram_left,
                required_home=required,live_floor=live,range_floor=own,additional_home=0,additional_ram=0,additional_cpu=0,
                booked_ram=RAM,shared_143_cpu_micros=3_000_000,booked_cpu_micros=CPU,paid_143_ram=third["additional_ram"],
                seconds=seconds,held_actors=rows,lanes=lanes,auxiliaries=extra,inventory=inventory,resource_credit_bytes=0)
