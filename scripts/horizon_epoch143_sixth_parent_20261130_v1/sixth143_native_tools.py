"""Build the sixth private epoch 143 gate and guard using the qualified native compiler."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import fcntl
from hashlib import sha256

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import sixth143_predecessor as prefix
from sixth143_inputs import BASE, MIB, PAIR, adapter, git, need, quote, read, reference, save, seal

REVISION = "f5cd96d18a72c4ab5f8760a3904e5ffc38ebd31a"
RECIPE = dict(path=str(BASE.with_name("epoch169-from-73334571-20261130-v1") / "native-build-v1/COMPLETED.json"),
              sha256="e907dbfd59a6865c910b19e687c3e99ab336cbf8a29763828729c748eb47be9d")
UNIT = "horizon-143-sixth-native-"
RAM = 1024 * MIB
DISK = 80 * MIB
OUTPUT = BASE / "native-tools-v1"
GATE = "scripts/horizon_epoch166_bounded_reproduction/gate.rs"
GUARD = "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs"


def source_plan(source):
    need(source.resolve(strict=True) == source and git(source,"rev-parse","HEAD").decode().strip() == REVISION,
         "wrong sixth gate/guard checkout")
    git(source,"merge-base","--is-ancestor",REVISION,"origin/account-updates")
    witness=read(RECIPE)
    settings, build=read(witness["settings"]), read(witness["build"])
    recipe=settings["next_native_build"]
    need(build["commands"]==recipe["command_argv"] and build["compiled_inputs"]==recipe["source_hashes"],
         "different qualified native compile")
    hashes={}
    for name in recipe["source_hashes"]:
        raw=(source/name).read_bytes()
        need(raw==git(source,"show",REVISION+":"+name),"changed native input "+name)
        hashes[name]=sha256(raw).hexdigest()
    commands=[]
    for row in recipe["command_argv"]:
        cmd=[]
        for argument in row:
            if argument=="epoch169_following_hourly":
                need(cmd.pop()=="--cfg","different gate feature selector")
                continue
            cmd.append(argument.replace(settings["source_checkout"],str(source))
                       .replace('feature="epoch169-from-73334571"','feature="epoch143-sixth-hourly"')
                       .replace("epoch169_from_73334571","epoch143_sixth_hourly"))
        commands.append(cmd)
    need(sum("epoch143_sixth_hourly" in c for c in commands)==2 and
         sum('feature="epoch143-sixth-hourly"' in c for c in commands)==2 and
         reference(Path(commands[0][0]))["sha256"]==recipe["compiler_sha256"],"different sixth toolchain")
    for name,digest in recipe["externs"].items():
        need(reference(Path(name))["sha256"]==digest,"different compiler library "+name)
    return dict(source=str(source),revision=REVISION,previous=RECIPE,pair=PAIR,inputs=hashes,commands=commands,
                compiler=recipe["compiler_sha256"],externs=recipe["externs"])


def finish(api, root, plan, *, output=OUTPUT):
    ticket = reference(root/"BOOKING.json")
    booking = read(ticket)
    data = read(reference(root/"BUILD.json"))
    unit = booking["unit"]
    event = api["successful"](unit)
    need(booking["plan"] == plan and data["booking"] == ticket and data["invocation"] == event["INVOCATION_ID"]
         and set(data["outputs"]) == {"hold","guard"}, "different native compiler exit or outputs")
    prefix.drained(unit)
    members = {}
    for name, pin in data["outputs"].items():
        dest = root/name
        need(pin == reference(dest), "changed native output " + name)
        members[name] = dest, 0o555
    members["BUILD.json"] = root/"BUILD.json", 0o444
    return seal(output, members, output.parent/"NATIVE_TOOLS_PLAN.json")


def book(source):
    plan=source_plan(source)
    repo=HERE.parents[1]
    rev=git(repo,"rev-parse","HEAD").decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for f in (Path(__file__).resolve(),HERE/"sixth143_inputs.py",HERE/"sixth143_predecessor.py"):
        need(f.read_bytes()==git(repo,"show",rev+":"+str(f.relative_to(repo))),"unpublished native operator")
    closure=prefix.closed(prefix.plan())
    api=adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        completed = sorted(BASE.glob("native-tools-[0-9]*/BUILD.json"))
        if completed:
            need(len(completed) == 1, "ambiguous sixth native build")
            return finish(api, completed[0].parent, plan)
        need(not OUTPUT.exists(), "native tool deployment lacks its build")
        priced,roster=quote(api,DISK,RAM,1_000_000,time_needed=275,closed_prefix=closure)
        need(priced["fits"],"sixth native tools exceed available resources or cadence window")
        stamp=str(time.time_ns())
        unit=UNIT+stamp+".service"
        root=BASE/("native-tools-"+stamp)
        root.mkdir(mode=0o700)
        (root/"test-files").mkdir(mode=0o700)
        props=["CPUQuota=100%","CPUQuotaPeriodSec=100ms","MemoryMax=1G","MemorySwapMax=0","TasksMax=64",
               "RuntimeMaxSec=250","TimeoutStopSec=8","Restart=no","ProtectSystem=strict","ProtectHome=read-only",
               "PrivateDevices=yes","PrivateNetwork=yes","NoNewPrivileges=yes","UMask=0077","LimitCORE=0",
               "TemporaryFileSystem=/tmp:rw,nosuid,nodev,exec,noswap,size=160M,mode=1777","ReadWritePaths="+str(root)]
        ticket=save(root/"BOOKING.json",dict(unit=unit,source=rev,operator=reference(Path(__file__).resolve()),
                      plan=plan,roster=save(root/"ROSTER.json",roster),quote=priced,properties=props))
        subprocess.run(["systemd-run","--quiet","--wait","--pipe","--service-type=exec","--unit="+unit,
                        *["--property="+p for p in props],"--","/usr/bin/python3","-IB",str(Path(__file__).resolve()),
                        "worker",ticket["path"],ticket["sha256"]],check=True,timeout=265)
        return finish(api,root,plan)


def worker(pin):
    return build_tools(pin, base=BASE, unit_prefix=UNIT, operator=Path(__file__).resolve(),
                       recipe=source_plan, revision=REVISION,
                       guard_test="sixth_hourly_143_guard_requires_its_own_tree_and_receipts")


def build_tools(pin, *, base, unit_prefix, operator, recipe, revision, guard_test):
    booking=read(pin)
    root=Path(pin["path"]).parent
    unit=booking["unit"]
    need(root.parent==base and root.name=="native-tools-"+unit[len(unit_prefix):-8] and
         re.fullmatch(unit_prefix+r"[0-9]+\.service",unit) and booking["quote"]["fits"]
         and booking["operator"]==reference(operator),"foreign native build ticket")
    iid=os.environ["INVOCATION_ID"]
    group=Path("/sys/fs/cgroup/system.slice")/unit
    need(Path("/proc/self/cgroup").read_text().strip()=="0::/system.slice/"+unit and re.fullmatch("[0-9a-f]{32}",iid),
         "wrong native compiler invocation")
    cpu_quota, remainder = divmod(booking["quote"]["caps"]["cpu_micros"], 10)
    need(cpu_quota > 0 and remainder == 0, "invalid quoted CPU quota")
    for field,value in [("cpu.max",f"{cpu_quota} 100000"),("memory.max",str(RAM)),("memory.swap.max","0"),("pids.max","64")]:
        need((group/field).read_text().strip()==value,"wrong "+field)
    scratch=root/"test-files"
    for path,kind in [(Path("/tmp"),"tmpfs"),(scratch,"ext4")]:
        need(subprocess.check_output(["findmnt","-T",str(path),"-no","FSTYPE"],text=True).strip()==kind,
             "different compiler filesystem for "+str(path))
    plan=booking["plan"]
    source=Path(plan["source"])
    need(recipe(source)==plan,"compiler source changed after booking")
    os.chdir("/tmp")
    tests,outputs,actual={},{},{}
    for cmd in plan["commands"]:
        if cmd[0]==plan["commands"][0][0]:
            binary=Path(cmd[-1])
            need(binary in (Path("/tmp")/s for s in ("hold","guard","next-gate-tests","next-guard-tests")) and cmd[-2]=="-o",
                 "unknown native binary")
            subprocess.run(cmd,check=True)
            dep=binary.with_suffix(".d")
            for path in dep.read_text().splitlines()[0].split(": ",1)[1].split():
                f=Path(path).resolve(strict=True)
                rel=str(f.relative_to(source))
                digest=reference(f)["sha256"]
                need(plan["inputs"].get(rel)==digest,"foreign compiler dependency "+rel)
                actual[rel]=digest
            if "--test" not in cmd:
                target=root/binary.name
                shutil.copyfile(binary,target);target.chmod(0o500)
                outputs[binary.name]=reference(target)
            continue
        name=Path(cmd[0]).name
        need(name in ("next-gate-tests","next-guard-tests") and cmd[1:]==["--test-threads=1"],"unexpected test command")
        log=root/(name+".log")
        with log.open("xb") as out:
            result=subprocess.run(cmd,env=dict(os.environ,TMPDIR=str(scratch)),stdout=out,stderr=subprocess.STDOUT)
        body=log.read_text()
        case="hourly_143_uses_exact_plan_and_private_run" if name=="next-gate-tests" else guard_test
        need(result.returncode==0 and case+" ... ok" in body and "0 failed" in body,"native tests failed; see "+str(log))
        tests[name]=reference(log)
    need({GATE,GUARD}.issubset(actual) and set(outputs)=={"hold","guard"} and len(tests)==2,"incomplete hourly 143 tool pair")
    need(plan.get("compiled_members", sorted(actual)) == sorted(actual), "different native compiler input closure")
    return save(root/"BUILD.json",dict(booking=pin,invocation=iid,source=revision,compiled_inputs=actual,
                tests=tests,outputs=outputs,producer_started=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest="mode",required=True)
    for name in ("check","build"):
        modes.add_parser(name).add_argument("source",type=Path)
    run=modes.add_parser("worker");run.add_argument("ticket");run.add_argument("digest")
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__,"use the sealed receipt owner")
    os.umask(0o077)
    if args.mode=="worker":
        result=worker(dict(path=args.ticket,sha256=args.digest))
    elif args.mode=="build":
        result=book(args.source)
    else:
        result=source_plan(args.source)
    print(json.dumps(result,sort_keys=True),flush=True)
