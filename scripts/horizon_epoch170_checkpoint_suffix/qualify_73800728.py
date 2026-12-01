"""Run the existing epoch 170 native build, seal and namespace checks on the next closed booking."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly170_from_73800728 as route
from following_prepare import git, need, read, reference, save
from physical170_guard_build import GUARD, SERIAL
from seal_hourly170_from_73780397 import prepare
from stage_hourly170_turnover import stage
from next_hourly170 import route_for
from next_hourly170_package import package, document
from next_hourly170_preflight import preflight

REPO = HERE.parents[1]
LOCK = route.restore.LOCK
GATE = "scripts/horizon_epoch166_bounded_reproduction/gate.rs"
GATE_RECIPE = dict(path=str(route.PREVIOUS.parent / "static-v1/BUILD.json"),
                   sha256="edcee0de148c481930ad1d9d32be7b7b61b6e14b5100b2482af9f327539c6891")
GUARD_RECIPE = dict(path=str(route.PREVIOUS.parent / "physical-guard-qualification-v1/tools-v1/BUILD.json"),
                    sha256="9111be48bc11d451f5f3f483eb4d523446367fe239ae1a84fbb7d6a5f4e25492")
COMBINED_RECIPE = dict(path=str(route.ROOT / "static-v1/BUILD.json"),
                       sha256="26fcfd50144674aaab6134614f0ad43ae30705b16765e43a3f8214cd8f7a5a82")
SEVENTH_RECIPE = dict(path=str(route.ROOT.with_name("epoch170-from-73807326-ram-20261130-v1") / "static-v1/BUILD.json"),
                      sha256="6d16a06957fec0d664fa5c3b33fe3a94920498eb08b6cfc68209158b6c49e111")
EIGHTH_RECIPE = dict(path=str(route.ROOT.with_name("epoch170-from-73814094-ram-20261130-v1") / "static-v1/BUILD.json"),
                     sha256="a966073ec0b39d82762898c83a8ee2383eeb9f4bde1e356c99300859f410b521")
NINTH_RECIPE = dict(path=str(route.ROOT.with_name("epoch170-from-73820715-ram-20261130-v1") / "static-v1/BUILD.json"),
                     sha256="63dbbfdf9da7fbe02c87f0ee252815e1248a630bd31963561aaf15144c3b91ee")
TENTH_RECIPE = dict(path=str(route.ROOT.with_name("epoch170-from-73827564-ram-20261130-v1") / "static-v1/BUILD.json"),
                     sha256="78ded83d07dccd7932fb9eb4847b0cf9c743cbd6aca7f9d65f1658cf1d127666")
ELEVENTH_RECIPE = dict(path=str(route.ROOT.with_name("epoch170-from-73834369-ram-20261130-v1") / "static-v1/BUILD.json"),
                       sha256="2d32ad72cebe4166bff286bee07b737cbdac64fd7a6f60e63990ab7e9c0acf87")
TWELFTH_RECIPE = dict(path=str(route.ROOT.with_name("epoch170-from-73841166-ram-20261130-v1") / "static-v1/BUILD.json"),
                      sha256="66e95a09f04bf591cd8c71402e79a37ca5562e2fe38ca8c0ece016abd992e0e0")
THIRTEENTH_RECIPE = dict(path=str(route.ROOT.with_name("epoch170-from-73847915-ram-20261201-v1") / "static-v1/BUILD.json"),
                         sha256="e706f0093119f02bb4573df202fd8bb265f8258da34f0de7be48707cab3914ff")
FOURTEENTH_RECIPE = dict(path=str(route.ROOT.with_name("epoch170-from-73854775-ram-20261201-v1") / "static-v1/BUILD.json"),
                         sha256="86e9c46754f381cc11ec6ca660f385ddfad984c249ec5e49556778801ba773ac")
FIFTEENTH_RECIPE = dict(path=str(route.ROOT.with_name("epoch170-from-73861391-ram-20261201-v1") / "static-v1/BUILD.json"),
                        sha256="5e640c6046637611a7aa179e418c9b073ea39ce330164d6016ffbab9a93d5b6c")
M = 1 << 20


def recipe_refs():
    if route.SLOTS[0] == 73_868_047:
        return FIFTEENTH_RECIPE, FIFTEENTH_RECIPE
    if route.SLOTS[0] == 73_861_391:
        return FOURTEENTH_RECIPE, FOURTEENTH_RECIPE
    if route.SLOTS[0] == 73_854_775:
        return THIRTEENTH_RECIPE, THIRTEENTH_RECIPE
    if route.SLOTS[0] == 73_847_915:
        return TWELFTH_RECIPE, TWELFTH_RECIPE
    if route.SLOTS[0] == 73_841_166:
        return ELEVENTH_RECIPE, ELEVENTH_RECIPE
    if route.SLOTS[0] == 73_834_369:
        return TENTH_RECIPE, TENTH_RECIPE
    if route.SLOTS[0] == 73_827_564:
        return NINTH_RECIPE, NINTH_RECIPE
    if route.SLOTS[0] == 73_820_715:
        return EIGHTH_RECIPE, EIGHTH_RECIPE
    if route.SLOTS[0] == 73_814_094:
        return SEVENTH_RECIPE, SEVENTH_RECIPE
    if route.SLOTS[0] == 73_807_326:
        return COMBINED_RECIPE, COMBINED_RECIPE
    return GATE_RECIPE, GUARD_RECIPE


def recipe():
    gate_ref, guard_ref = recipe_refs()
    gate, guard = read(gate_ref), read(guard_ref)
    if gate_ref == guard_ref:
        expected = {
            FIFTEENTH_RECIPE["sha256"]: (FOURTEENTH_RECIPE, FOURTEENTH_RECIPE),
            FOURTEENTH_RECIPE["sha256"]: (THIRTEENTH_RECIPE, THIRTEENTH_RECIPE),
            THIRTEENTH_RECIPE["sha256"]: (TWELFTH_RECIPE, TWELFTH_RECIPE),
            TWELFTH_RECIPE["sha256"]: (ELEVENTH_RECIPE, ELEVENTH_RECIPE),
            ELEVENTH_RECIPE["sha256"]: (TENTH_RECIPE, TENTH_RECIPE),
            TENTH_RECIPE["sha256"]: (NINTH_RECIPE, NINTH_RECIPE),
            NINTH_RECIPE["sha256"]: (EIGHTH_RECIPE, EIGHTH_RECIPE),
            EIGHTH_RECIPE["sha256"]: (SEVENTH_RECIPE, SEVENTH_RECIPE),
            SEVENTH_RECIPE["sha256"]: (COMBINED_RECIPE, COMBINED_RECIPE),
            COMBINED_RECIPE["sha256"]: (GATE_RECIPE, GUARD_RECIPE),
        }[gate_ref["sha256"]]
        need((gate["recipe"], gate["guard_recipe"]) == expected
             and gate["schema"] == f"horizon-170-{route.prior.SLOTS[0]}-native-build-v1" and gate["source_pair"] == route.prior.PAIR,
             "different predecessor build lineage")
    else:
        need(guard["previous_recipe"] == gate_ref, "different prior gate recipe")
    need(gate["compiler"] == guard["compiler"] and gate["externs"] == guard["externs"],
         "different native Rust closure")
    commands = []
    for name in ("gate-tests","guard-tests","gate","guard"):
        gate_build = name.startswith("gate")
        part = GATE if gate_build else GUARD
        previous = gate if gate_build else guard
        command, = [r.copy() for r in previous["commands"] if r[-1] == "/tmp/"+name]
        index, = [i for i,x in enumerate(command) if x.endswith("/"+part)]
        command[index] = str(REPO / part)
        flags = [command[i+1] for i,s in enumerate(command) if s == "--cfg"]
        combined = gate_ref == guard_ref
        slot = route.SLOTS[0]
        if gate_build:
            old = f"epoch170_from_{route.prior.SLOTS[0]}" if combined else "epoch170_from_73794079"
            need(flags == ["epoch170_continuation", old], "foreign gate route")
            command[command.index(old)] = f"epoch170_from_{slot}"
        else:
            old = f'feature="epoch170-from-{route.prior.SLOTS[0]}"' if combined else None
            common = ['feature="root-budget-fd"', 'feature="epoch170-checkpoint-continuation"',
                      'feature="epoch170-from-73794079-physical"']
            need(flags == (common + [old] if combined else common), "foreign guard features")
            new = f'feature="epoch170-from-{slot}"'
            if combined:
                command[command.index(old)] = new
            else:
                command[-2:-2] = ["--cfg", new]
        commands.append(command)
    return gate["compiler"], gate["externs"], commands


def worker(ticket):
    booked = read(ticket)
    output = Path(ticket["path"]).parent
    group = Path("/sys/fs/cgroup") / Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/")
    need(group.name == booked["unit"] and output.parent == route.PREPARATION and
         [(group / k).read_text().strip() for k in ("memory.max","memory.swap.max","cpu.max","pids.max")]
         == [str(768*M),"0","50000 100000","96"] and booked["driver"] == reference(__file__),
         "different native booking or compiler cgroup")
    fs = os.statvfs("/tmp")
    opts = subprocess.check_output(["findmnt","-n","-o","OPTIONS","-T","/tmp"],text=True).strip().split(",")
    need("noswap" in opts and fs.f_blocks*fs.f_frsize <= 128*M, "different private compiler workspace")
    revision = booked["revision"]
    git(REPO,"merge-base","--is-ancestor",revision,"origin/account-updates")
    rustc, externs, commands = recipe()
    for path, digest in externs.items():
        need(reference(path)["sha256"] == digest, "changed Rust extern " + path)
    tests, compiled, outputs = [], {}, {}
    for command in commands:
        binary = Path(command[-1])
        need(reference(command[0])["sha256"] == rustc, "different rustc")
        subprocess.run(command,cwd="/tmp",check=True)
        dependencies = binary.with_suffix(".d").read_text().splitlines()[0].partition(": ")[2].split()
        for path in map(Path,dependencies):
            relative = str(path.resolve(strict=True).relative_to(REPO))
            need(path.read_bytes() == git(REPO,"show",revision+":"+relative), "unpublished Rust input "+relative)
            compiled[relative] = reference(path)["sha256"]
        if binary.name.endswith("-tests"):
            # The allocation-window tests inspect ext4 block identities on the campaign filesystem.
            test_root = output if binary.name == "guard-tests" else Path("/tmp")
            with tempfile.TemporaryDirectory(dir=test_root) as tmp:
                cmd = [str(binary),"--test-threads=1"]
                if binary.name == "guard-tests":
                    cmd = ["/usr/bin/prlimit","--fsize=1099511627776:1099511627776","--",*cmd]
                run = subprocess.run(cmd,cwd=tmp,env=dict(os.environ,TMPDIR=tmp),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            (output/(binary.name+".log")).write_bytes(run.stdout)
            run.check_returncode()
            summary, = [s for s in run.stdout.decode().splitlines() if s.startswith("test result: ")]
            need("test result: ok." in summary and "0 failed;" in summary,"unaccepted native suite")
            tests.append(summary)
        else:
            target = output/binary.name
            with binary.open("rb") as src, target.open("xb") as out:
                shutil.copyfileobj(src,out)
                os.fchmod(out.fileno(),0o555)
                out.flush()
                os.fsync(out.fileno())
            outputs[binary.name] = reference(target)
    return save(output/"BUILD.json", dict(schema=f"horizon-170-{route.SLOTS[0]}-native-build-v1", invocation=os.environ["INVOCATION_ID"],
                 source_commit=revision, compiled_inputs=compiled, tests=tests, commands=commands, compiler=rustc, externs=externs,
                 recipe=recipe_refs()[0], guard_recipe=recipe_refs()[1], source_pair=route.PAIR, outputs=outputs, production_launch=False))


def run_child(name, memory, home, timeout, action, evidence):
    done_path = route.PREPARATION/(name.upper()+"_COMPLETE.json")
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if done_path.exists():
            done = read(reference(done_path))
            result = done["result"]
            need(reference(result["path"]) == result and done["native_exit"]["INVOCATION_ID"] == done["invocation"],
                 "different prior qualification")
            return result
        revision = git(REPO,"rev-parse","HEAD").decode().strip()
        git(REPO,"merge-base","--is-ancestor",revision,"origin/account-updates")
        inputs = [Path(__file__), Path(route.__file__), *(HERE/p for p in route.PACKAGE_SOURCES),
                  HERE/"next_hourly170_preflight.py", HERE/"next_hourly170_package.py", HERE/"seal_hourly170_from_73780397.py"]
        for path in inputs:
            need(git(REPO,"show",revision+":"+str(path.relative_to(REPO))) == path.read_bytes(), "unpublished control "+path.name)
        whole, parents, fit = route.workerless_capacity(memory, home)
        need(fit["fits"], "workerless phase exceeds fleet margins: "+str((fit["home_margin"],fit["ram_margin"])))
        stamp = time.time_ns()
        root = route.ROOT
        root.mkdir(mode=0o700,exist_ok=True)
        folder = route.PREPARATION / (name+"-"+str(stamp))
        folder.mkdir(mode=0o700)
        unit = f"horizon-170-next-{name}-{stamp}.service"
        roster = save(folder/"ROSTER.json",whole)
        ticket = save(folder/"BOOKING.json",dict(phase=name,revision=revision,driver=reference(__file__),unit=unit,
                      full_roster=roster,parents=parents,fit=fit,source=route.PAIR,evidence=evidence))
        props = ["CPUQuota=50%","CPUQuotaPeriodSec=100ms",f"MemoryMax={memory}","MemorySwapMax=0","TasksMax=96",
                 f"RuntimeMaxSec={timeout}s","KillMode=control-group","Restart=no","NoNewPrivileges=yes",
                 "ProtectHome=read-only","ProtectSystem=strict","PrivateDevices=yes","PrivateNetwork=yes","Nice=15",
                 "LimitFSIZE=33554432:1099511627776","LimitCORE=0","UMask=0022",
                 "TemporaryFileSystem=/tmp:rw,noswap,exec,size=128M,mode=1777",
                 "ReadWritePaths="+str(folder)+(" "+str(root) if name != "native" else "")]
        cmd = ["systemd-run","--quiet","--wait","--pipe","--service-type=exec","--unit="+unit,*["--property="+x for x in props],
               "--",sys.executable,"-IB",__file__,"--bootstrap-slot",str(route.SLOTS[0]),action,ticket["path"],ticket["sha256"]]
        print(json.dumps(dict(booking=ticket,unit=unit,ram_margin=fit["ram_margin"],disk_margin=fit["home_margin"])),flush=True)
        subprocess.run(cmd,check=True)
        completed = read(reference(folder/"RESULT.json"))
        api = runpy.run_path(str(route.restore.CONTROL))
        ended = api["complete"](unit,completed["invocation"])
        need(completed["booking"] == ticket and ended["INVOCATION_ID"] == completed["invocation"],"different native terminal")
        save(done_path,dict(completed, native_exit=ended))
        return completed["result"]


def issue(phase, *, wait_for_compiler=False):
    if phase == "native":
        # This route books the drained producer's allocation under LOCK. Its
        # compiler reads the sealed externs and writes to an isolated workspace.
        if getattr(route, "USE_RETIRED_PRODUCER_FOR_NATIVE_BUILD", False):
            return run_child(phase, 768*M, 16*M, 285, "compile", route.PAIR)
        with open(SERIAL,"rb") as serial:
            fcntl.flock(serial, fcntl.LOCK_EX if wait_for_compiler else fcntl.LOCK_EX | fcntl.LOCK_NB)
            return run_child(phase,768*M,16*M,285,"compile",route.PAIR)
    build = read(reference(route.PREPARATION/"NATIVE_COMPLETE.json"))["result"]
    if phase == "static":
        return run_child(phase,128*M,16*M,60,"seal-static",build)
    if phase == "package":
        staged = stage(route)
        return run_child(phase,256*M,32*M,180,"seal-package",staged)
    fact = preflight(route)
    return save(route.ROOT/"NEXT_HOURLY_WRITER_INTERFACE.json", document(fact, route))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap-slot", type=int,
                        choices=(73_800_728, 73_807_326, 73_814_094, 73_820_715, 73_827_564,
                                 73_834_369, 73_841_166, 73_847_915, 73_854_775, 73_861_391, 73_868_047),
                        default=73_800_728)
    parser.add_argument("phase", choices=("recipe", "check", "prepare", "native", "static", "package",
                                          "namespace", "compile", "seal-static", "seal-package"))
    parser.add_argument("ticket", nargs="*")
    args = parser.parse_args()
    route = route_for(args.bootstrap_slot)
    os.umask(0o077)
    need(os.geteuid()==0 and __debug__,"use the evidence owner")
    if args.phase == "recipe":
        compiler, externs, commands = recipe()
        result = dict(bootstrap=route.SLOTS[0], compiler=compiler, externs=len(externs), commands=len(commands))
    elif args.phase == "check":
        source = route.source()
        result = dict(scope=[source["first"],source["last"]], input=route.input_ref(), recipes=recipe_refs(),
                      test_and_release_commands=len(recipe()[2]), fixture_plan=route.guard_fixture(source))
    elif args.phase == "prepare":
        need(not args.ticket, "preparation does not consume a worker ticket")
        result = {phase: issue(phase, wait_for_compiler=True) for phase in ("native", "static", "package", "namespace")}
    elif args.ticket:
        ticket = dict(zip(("path","sha256"),args.ticket,strict=True))
        data = read(ticket)
        need(data["driver"]==reference(__file__) and data["source"]==route.PAIR and
             data["unit"]==Path(Path("/proc/self/cgroup").read_text().strip()).name,
             "different worker or source")
        if args.phase == "compile":
            result = worker(ticket)
        elif args.phase == "seal-static" and data["phase"] == "static":
            result = prepare(data["evidence"],route)
        elif args.phase == "seal-package" and data["phase"] == "package":
            result = package(read(route.input_ref())["custody"],reference(route.ROOT/"PREDECESSOR_READY.json"),data["evidence"],route)["package"]
        else:
            raise ValueError("wrong worker phase")
        save(Path(ticket["path"]).with_name("RESULT.json"), dict(booking=ticket,invocation=os.environ["INVOCATION_ID"],result=result))
    else:
        result = issue(args.phase)
    print(json.dumps(result), flush=True)
