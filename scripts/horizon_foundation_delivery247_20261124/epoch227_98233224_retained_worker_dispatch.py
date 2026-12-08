"""Dispatch the retained epoch 227 worker after an accepted Foundation observation."""
import fcntl
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
KIT = BASE / "horizon227-98233224-retained-worker-preparation-v1"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
HELPER_SHA = "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
PEER_WORKER = BASE / "horizon230-99633916-retained-worker-preparation-v1/admit.py"
PEER_WORKER_SOURCE = "epoch230_99633916_worker_admit.py"
RELEASE = BASE / "horizon264-114079612-retained-split-fleet-v1/acceptance.json"
RELEASE_SHA = "6c85188d6f90f1666c06a06cbe3ba4fcb8a409b8dc1c6eb264425abaa318517e"
SOURCE_TREE = Path("/home/ubuntu/.jetstreamer-private/epoch227-98233224-retained.H3gWzA19/tree")
REVISION = "34fba4398c052b8f1ff41327ad9453489f0b2782"
FEATURE = "epoch227-v1-6-25-retained-98233224"
UNIT = "qa-foundation-227-98233224-retained-worker-build-v1.service"
DISPATCH = "checkpoint-foundation-227-98233224-retained-worker.service"
PARENT = "qa-foundation-227-98233224-retained-parent-build-v1.service"
SCRIPT_DIR = "scripts/horizon_foundation_delivery247_20261124"
SCRIPT = "epoch227_98233224_retained_worker_dispatch.py"
WORKER_SCRIPT = "epoch227_98233224_retained_worker_build.sh"
ADMISSION = "foundation-epoch227-98233224-retained-worker-build-admission-v1"
ACCEPTED = "foundation-epoch227-98233224-retained-worker-accepted-v1"
WORKER = "jetstreamer-historical-worker-v1-6-25"
HOME, RAM, RUNTIME, CLEARANCE = 320 << 20, 28 << 30, 500, 90
CPU_SET = set(range(12, 16))
PHYSICAL_CPUS = CPU_SET | {cpu + 64 for cpu in CPU_SET}
STATE296 = BASE / "horizon296-long-prefix-linked-build-v1"
COMPILE296 = "qa-foundation-296-long-prefix-linked-build-v1.service"
DISPATCH296 = "checkpoint-foundation-296-long-prefix-build.service"
STATE230 = BASE / "horizon230-99633916-retained-parent-preparation-v1"
WORKER230 = "qa-foundation-230-99633916-retained-worker-build-v1.service"
DISPATCH_WORKER230 = "checkpoint-foundation-230-99633916-worker.service"
PARENT230 = "qa-foundation-230-99633916-retained-parent-build-v1.service"
DISPATCH230 = "checkpoint-foundation-230-99633916-parent.service"
WATCHER231 = "epoch231-99934488-retained-terminal-v1.service"
WATCHER231_STATE = BASE / "horizon231-99934488-retained-runtime-v1"
CADENCE_FIELDS = "ActiveState,Job,ExecStart,Result,InvocationID,ExecMainExitTimestampMonotonic"
TESTS = (
    "candidate_range_is_closed_at_both_ends",
    "boundary_snapshot_test_anchor_matches_the_strict_build_profile",
    "epoch227_out_of_scope_batch_is_rejected_before_decode_or_bank_mutation",
)
DIGESTS = {
    "worker-recipe.json": "5ece423991e81e6d0f4b03ef1c56aca1e0dc798079cdad21178fb138300866da",
    "worker-build.sh": "545c822ff793d6ed57afeda4eb777f582e434d42574f3b15fb0a3827a7742b22",
    "source.tar": "415f5da3dd5db80f3e452e71a6292e956ab2b6ec72925b8c192e906d4ead8e94",
    "source-scope.json": "83f87877bcddeb772b187a7f82a0c42e71c9578815aaa957d178d29d0b0f5c84",
    "epoch-hashes.txt": "882c072d9e9fc2887ac4b90069830f3f6420d64bec24206e4e6e18022857d1f7",
    "parent-recipe.json": "faeae17a14496a11d5f5fb60f27e7d50f973a1afe2a85207535e4a59196dbf4b",
    "parent-build.py": "6084abf22bb6701f0af299c4a3f8e06b2c352f2fccaabe5eb49a58c671004f4f",
}
CPU_LIST = "12-15"
COMMON_SETTINGS = (
    f"AllowedCPUs={CPU_LIST}", f"CPUAffinity={CPU_LIST}", f"MemoryMax={RAM}", "MemorySwapMax=0",
    "TasksMax=160", f"RuntimeMaxSec={RUNTIME}", "ProtectSystem=strict", "ProtectHome=read-only",
    "PrivateNetwork=yes", "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no",
    "KillMode=control-group", "TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777",
)

class Waiting(Exception):
    """A subsequent accepted observation or recorded phase transition can retry."""


def checksum(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def git(*args):
    return subprocess.check_output(
        ["/usr/sbin/runuser","-u","ubuntu","--","/usr/bin/git","-C",str(SOURCE_TREE),*args], timeout=20,
    )


def load_ops():
    assert checksum(HELPER) == HELPER_SHA
    ops = runpy.run_path(str(HELPER))
    peer = git("show", f"origin/account-updates:{SCRIPT_DIR}/{PEER_WORKER_SOURCE}")
    assert checksum(PEER_WORKER) == sha256(peer).hexdigest()
    return ops, runpy.run_path(str(PEER_WORKER))


def checked_inputs(ops, kit=KIT, deployment=True):
    release_ref = {"path":str(RELEASE),"sha256":RELEASE_SHA}
    release = ops["bound"](release_ref)
    assert release["schema"] == "foundation-epoch264-114079612-retained-split-fleet-release-v1"
    assert release["binding"] == release["cadence_entry"] == ops["ref"](release["binding"]["path"])
    qualification = ops["bound"](release["qualification"])
    assert qualification["same_cutoff_equivalent"] and qualification["admission_issued"] is False
    assert release["roster"] == qualification["roster"] == ops["ref"](release["roster"]["path"])
    assert release["publication_authorized"] is False

    files = {name:{"path":str(kit/name),"sha256":digest} for name,digest in DIGESTS.items()}
    for name, binding in files.items():
        assert checksum(binding["path"]) == binding["sha256"], name
        if deployment:
            assert ops["ref"](binding["path"]) == binding and not (kit/name).stat().st_mode & 0o222
    if deployment:
        assert kit.resolve() == kit and kit.stat().st_uid == 0 and not kit.stat().st_mode & 0o022
        for command,tar_name in ((SCRIPT,"dispatch.py"),(WORKER_SCRIPT,"worker-build.sh")):
            assert sha256(git("show",f"origin/account-updates:{SCRIPT_DIR}/{command}")).hexdigest() == checksum(kit/tar_name)
        assert Path(__file__).resolve() == kit/"dispatch.py"

    recipe = json.loads((kit/"worker-recipe.json").read_bytes())
    assert recipe["schema"] == "foundation-epoch227-98233224-retained-worker-recipe-v1"
    assert recipe["revision"] == REVISION and recipe["feature"] == FEATURE
    assert recipe["source_tar"]["sha256"] == files["source.tar"]["sha256"]
    assert recipe["action"]["sha256"] == files["worker-build.sh"]["sha256"]
    assert recipe["stage_resources"] == {"cpu_list":CPU_LIST,"siblings":"76-79","memory_bytes":RAM,
        "swap_bytes":0,"tmpfs_bytes":8<<30,"home_bytes":HOME,"timeout_seconds":RUNTIME}
    assert git("rev-parse","HEAD").decode().strip() == REVISION
    git("merge-base","--is-ancestor",REVISION,"origin/account-updates")

    scope = json.loads((kit/"source-scope.json").read_bytes())
    assert (scope["epoch"],scope["bootstrap_slot"],scope["overlap_last_slot"],scope["terminal_slot"]) == (
        227,98217355,98225281,98233224)
    assert scope["publication_authorized"] is scope["production_authorized"] is False
    assert scope["feature"] == FEATURE and scope["checkpoint_names"]["sha256"] == files["epoch-hashes.txt"]["sha256"]
    custody = ops["bound"](scope["bootstrap_custody"])
    before = Path(scope["bootstrap"]["path"]).lstat()
    assert custody["input"] == scope["bootstrap"] and custody["whole_file_sha256_verified_by_restore"]
    assert stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1 and before.st_mode & 0o222 == 0
    assert [before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns] == [
        custody["input"][key] for key in ("device","inode","bytes","mtime_ns","ctime_ns")
    ]
    drain = ops["bound"](scope["overlap_poh_drain"])
    completion = ops["bound"](drain["completion"])
    assert verified_overlap(scope, drain, completion)
    for name, expected in recipe["toolchain"].items():
        assert Path(expected["path"]).name == name and checksum(expected["path"]) == expected["sha256"]
    parent = json.loads((kit/"parent-recipe.json").read_bytes())
    assert parent["revision"] == REVISION and parent["feature"] == FEATURE
    assert parent["source_archive"]["sha256"] == files["source.tar"]["sha256"]
    return release_ref, release, files


def verified_overlap(scope, drain, completion):
    return (bool(drain["pid1_success_cursor"]) and completion["full_poh_verified"] is True
            and completion["verified"] is True and completion["terminal"] == scope["overlap_terminal"]
            and (completion["positions"],completion["blocks"]) == (7926,7300)
            and completion["publication_authorized"] is False)


def window(ops, release, runtime=RUNTIME):
    cadence = ops["props"](ops["CADENCE"], CADENCE_FIELDS)
    if cadence["ActiveState"] != "inactive" or cadence["Job"] or cadence["Result"] != "success":
        raise Waiting("standing observation has not drained successfully")
    if release["cadence_entry"]["path"] + " run ;" not in cadence["ExecStart"]:
        raise Waiting("standing cadence moved to a different release")
    if ops["props"](ops["TIMER"], "ActiveState,InvocationID") != {"ActiveState":"active","InvocationID":ops["TIMER_IID"]}:
        raise Waiting("standing timer identity changed")
    tick = ops["run"]("busctl","get-property","org.freedesktop.systemd1",
        "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
        "org.freedesktop.systemd1.Timer","NextElapseUSecMonotonic")
    cutoff = int(tick.split()[1])
    if cutoff/1e6 - time.monotonic() <= runtime + CLEARANCE:
        raise Waiting(f"standing cutoff cannot cover the {runtime}-second build plus {CLEARANCE} seconds")
    return cadence, cutoff


def require_peer_owner(ops, unit, expected, cores, cap, launch_argv):
    props = ops["props"]
    observed = props(unit)
    if observed != expected:
        raise Waiting(f"{unit} no longer matches its exact support receipt")
    if (observed["Id"] != unit or observed["ActiveState"] != "active" or int(observed["MainPID"]) <= 1
            or observed["ControlGroup"] != f"/system.slice/{unit}" or observed["AllowedCPUs"] != cores
            or observed["MemoryMax"] != str(cap) or observed["MemorySwapMax"] != "0"
            or len(observed["InvocationID"]) != 32):
        raise Waiting(f"{unit} changed its exact support envelope")
    if "argv[]=" + launch_argv + " ;" not in props(unit,"ExecStart")["ExecStart"]:
        raise Waiting(f"{unit} changed its support command")
    return observed


def peer_parent_support(ops, roster, units):
    if units & {WORKER230, DISPATCH_WORKER230}:
        raise Waiting("epoch 230 worker keeps priority through its verified drain")
    if DISPATCH230 in units and PARENT230 not in units:
        raise Waiting("the epoch 230 parent dispatcher is reconciling its compiler")
    if PARENT230 not in units:
        return {}
    ref,bound = ops["ref"],ops["bound"]
    launch_ref = ref(STATE230/"launch.json")
    launch = bound(launch_ref)
    if launch["admission"] != ref(STATE230/"admission.json"):
        raise Waiting("epoch 230 parent launch points to a foreign admission")
    admission = bound(launch["admission"])
    if (admission["schema"] != "foundation-epoch230-99633916-retained-parent-build-admission-v1"
            or admission["standing_completion"] != roster["completion"] or admission["cpus"] != [56,57]
            or admission["ram_bytes"] != 28<<30 or admission["home_bytes"] != 256<<20
            or admission["guard_floor_bytes"] != roster["capacity"]["guard_floor_bytes"]
            or admission["replay_admitted"] is not False or admission["publication_authorized"] is not False
            or admission["recipe"] != ref(STATE230/"recipe.json")
            or admission["actor"] != ref(STATE230/"parent-build.py")):
        raise Waiting("epoch 230 parent admission differs from the protected sample or exact envelope")
    worker = bound(admission["worker_drain"])
    if not worker["pid1_success_cursor"] or worker["publication_authorized"] is not False:
        raise Waiting("epoch 230 parent compiler lacks verified predecessor worker drain")
    owner = require_peer_owner(ops,PARENT230,launch["owner"],"56-57",28<<30,
        f"/usr/bin/python3 -IB {STATE230}/parent-build.py {STATE230}/output")
    support = {PARENT230:{"owner":owner,"disk_bytes":admission["home_bytes"],"receipt":launch_ref}}
    controller = admission["support"].get(DISPATCH230)
    if DISPATCH230 in units:
        if controller is None or controller["disk_bytes"] != 0:
            raise Waiting("epoch 230 parent controller lacks a matched reservation")
        owner = require_peer_owner(ops,DISPATCH230,controller["owner"],"",512<<20,
            f"/usr/bin/python3 -IB {STATE230}/dispatch.py --dispatch")
        support[DISPATCH230] = {"owner":owner,"disk_bytes":0,"receipt":launch["admission"]}
    return support


def prefix_build_support(ops, roster, units):
    if DISPATCH296 in units:
        raise Waiting("the epoch 296 linked compiler dispatcher has priority while it seals its grant")
    if COMPILE296 not in units:
        return {}
    ref,bound = ops["ref"],ops["bound"]
    try:
        launch_ref = ref(STATE296/"launch.json")
    except FileNotFoundError as issue:
        raise Waiting("the epoch 296 linked compiler launch receipt is pending") from issue
    launch = bound(launch_ref)
    if launch["admission"] != ref(STATE296/"admission.json"):
        raise Waiting("epoch 296 linked compiler has a foreign admission")
    terms = bound(launch["admission"])
    census = bound(terms["census"])
    if (terms["schema"] != "foundation-epoch296-long-prefix-linked-build-admission-v1"
            or terms["revision"] != bound(terms["recipe"])["revision"]
            or terms["recipe"] != ref(STATE296/"recipe.json")
            or terms["builder"] != ref(STATE296/"build.py")
            or terms["release"] != ref(RELEASE)
            or census["completion"] != roster["completion"]
            or census["capacity"]["guard_floor_bytes"] != roster["capacity"]["guard_floor_bytes"]
            or terms["cpus"] != [28,29] or terms["memory_bytes"] != 32<<30
            or terms["home_bytes"] != 512<<20 or terms["scratch_bytes"] != 4<<30
            or terms["admission_issued"] is not True or terms["publication_authorized"] is not False):
        raise Waiting("epoch 296 linked compiler differs from its accepted sample or exact protected envelope")
    compiler = require_peer_owner(ops,COMPILE296,launch["owner"],"28-29",32<<30,
        f"/usr/bin/python3 -IB {STATE296}/build.py")
    return {COMPILE296:{"owner":compiler,"disk_bytes":terms["home_bytes"],"receipt":launch_ref}}


def live_support(ops, roster, owners, guards, dispatcher=DISPATCH):
    lines = ops["run"]("systemctl","list-units","--type=service","--state=running,activating",
                       "--plain","--no-legend","--no-pager").splitlines()
    scoped = ("epoch","qa-","horizon-","foundation-","archive-","jetstreamer-","gent-foundation")
    named = {WATCHER231,dispatcher,WORKER230,DISPATCH_WORKER230,PARENT230,DISPATCH230,COMPILE296,DISPATCH296}
    units = {line.split()[0] for line in lines if line and (line.startswith(scoped) or line.split()[0] in named
                         or line.startswith("checkpoint-foundation-264-114079612-first-progress.service"))}
    support = peer_parent_support(ops,roster,units) | prefix_build_support(ops,roster,units - owners.keys())
    try:
        support.update(ops["supplemental"](units - named,owners,guards))
    except AssertionError as issue:
        raise Waiting(f"a live supplemental owner needs an exact receipt: {issue}") from issue
    if WATCHER231 in units - owners.keys():
        binding = ops["ref"](WATCHER231_STATE/"terminal-watcher.json")
        row = ops["bound"](binding)
        actor = ops["props"](WATCHER231)
        if (row["registration"] != ops["ref"](WATCHER231_STATE/"cadence-registration.json")
                or row["unit"] != WATCHER231 or row["publication_authorized"] is not False
                or any(actor[key] != value for key,value in row["watcher"].items())
                or (actor["AllowedCPUs"],actor["MemoryMax"],actor["MemorySwapMax"]) != ("9",str(2<<30),"0")):
            raise Waiting("epoch 231 terminal watcher changed after its receipt")
        support[WATCHER231] = {"owner":actor,"disk_bytes":64<<20,"receipt":binding}
    actor = ops["props"](dispatcher)
    if (actor["ActiveState"] != "active" or actor["InvocationID"] != os.environ["INVOCATION_ID"]
            or (actor["MemoryMax"],actor["MemorySwapMax"]) != (str(512<<20),"0")):
        raise Waiting("the epoch 227 dispatcher needs its exact manager envelope")
    support[dispatcher] = {"owner":actor,"disk_bytes":0}
    return support


def protected_fit(cap, live_home, support, live_ram=None):
    extra_home = HOME + sum(row["disk_bytes"] for row in support.values())
    extra_ram = RAM + sum(int(row["owner"]["MemoryMax"]) for row in support.values())
    return {
        "home":min(cap["available_disk_bytes"],live_home) - cap["required_disk_bytes"] - extra_home,
        "hard_ram":cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - extra_ram,
        "live_ram":min(cap["available_memory_bytes"],live_ram if live_ram is not None else cap["available_memory_bytes"])
                    - cap["required_remaining_memory_bytes"] - extra_ram,
    }


def check_cpus(ops, owners, guards, support):
    actors = (*owners.values(),*guards.values(),*(row["owner"] for row in support.values()))
    if any(not ops["cpus"](actor["AllowedCPUs"]).isdisjoint(PHYSICAL_CPUS) for actor in actors):
        raise Waiting("an owner uses CPU 12–15 or its physical siblings")
    for cpu in CPU_SET:
        path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        assert ops["cpus"](path.read_text()) == {cpu,cpu+64}
    for path in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            mask = os.sched_getaffinity(int(path.name))
            if len(mask) != os.cpu_count() and not mask.isdisjoint(PHYSICAL_CPUS) and (path/"cmdline").read_bytes():
                raise Waiting(f"candidate cores have an affine task at {path}")
        except (FileNotFoundError,ProcessLookupError):
            continue


def protect_226(roster, fleet):
    cap = roster["capacity"]
    if cap["protected_226_suffix_state"] == "verified-closed":
        return
    assert cap["protected_226_suffix_state"] == "outside-quote"
    assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
    assert all(roster[key] is None for key in (
        "active_delivery_226_claim","active_suffix_226_registration","active_assembly_226_registration",
        "active_verification_226_launch","active_holding_226_launch"))
    [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
    assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]


def admit(ops, peer, inputs):
    release_ref,release,files = inputs
    before = window(ops,release)
    dest = BASE/f"horizon262-foundation-roster-227-98233224-retained-worker-{time.time_ns()}"
    result = subprocess.run([release["roster"]["path"],str(dest),"--active-census"],
                            capture_output=True,text=True,timeout=75)
    if result.returncode:
        raise Waiting(result.stderr.strip() or f"native census exited {result.returncode}")
    quote = json.loads(result.stdout)
    assert quote == ops["ref"](dest/"roster.json")
    roster = ops["bound"](quote)
    _,fleet = peer["standing_sample"](ops,roster)
    assert roster["admission_issued"] is roster["publication_authorized"] is False
    if not roster["capacity"]["fits"]:
        raise Waiting("existing protected owners exhaust the current capacity fit")
    protect_226(roster,fleet)
    with (ops["CONTROL"]/"cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as issue:
            raise Waiting("standing operation lock is in use") from issue
        if window(ops,release) != before or not 0 <= time.time()-roster["recorded_unix_seconds"] < 90:
            raise Waiting("the cadence or fresh native census changed before admission")
        owners,guards = peer["protected"](ops,roster)
        support = live_support(ops,roster,owners,guards)
        check_cpus(ops,owners,guards,support)
        fs = os.statvfs(KIT)
        assert KIT.stat().st_dev == roster["filesystem_device"]
        margin = protected_fit(roster["capacity"],fs.f_bavail*fs.f_frsize,support)
        if min(margin.values()) < 0:
            raise Waiting(f"fresh protected margin is {margin}")
        assert not list((KIT/"output").iterdir())
        assert ops["props"](UNIT,"LoadState,ActiveState,Job") == {"LoadState":"not-found","ActiveState":"inactive","Job":""}
        if window(ops,release) != before or not 0 <= time.time()-roster["recorded_unix_seconds"] < 90:
            raise Waiting("the standing window changed during protected CPU checking")
        if (owners,guards) != peer["protected"](ops,roster) or live_support(ops,roster,owners,guards) != support:
            raise Waiting("protected owners changed before compiler start")
        admission = ops["seal"](KIT/"admission.json",{
            "schema":ADMISSION,"unit":UNIT,"revision":REVISION,"feature":FEATURE,"inputs":files,
            "release":release_ref,"census":quote,"standing_completion":roster["completion"],
            "cadence_invocation_id":before[0]["InvocationID"],"next_cutoff_monotonic_usec":before[1],
            "guards":roster["periodic_guards"],"support":support,"margins":margin,"cpus":sorted(CPU_SET),
            "home_bytes":HOME,"ram_bytes":RAM,"publication_authorized":False,"replay_admitted":False,
        })
        settings = (*COMMON_SETTINGS,f"ReadWritePaths={KIT/'output'}",
                    f"StandardOutput=append:{KIT/'output/build.log'}",f"StandardError=append:{KIT/'output/build.log'}")
        ops["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,
                   *("--property="+value for value in settings),"--","/usr/bin/bash",
                   files["worker-build.sh"]["path"],str(KIT/"output"))
        owner = ops["props"](UNIT)
        verify_worker_owner(ops,owner)
        return ops["seal"](KIT/"launch.json",{"admission":admission,"owner":owner})


def verify_worker_owner(ops, owner):
    if (owner["Id"] != UNIT or owner["ActiveState"] != "active" or len(owner["InvocationID"]) != 32
            or int(owner["MainPID"]) <= 1 or owner["ControlGroup"] != f"/system.slice/{UNIT}"
            or owner["AllowedCPUs"] != CPU_LIST or owner["MemoryMax"] != str(RAM) or owner["MemorySwapMax"] != "0"):
        raise Waiting("worker compiler lacks its exact started owner")
    command = f"/usr/bin/bash {KIT}/worker-build.sh {KIT}/output"
    if "argv[]="+command+" ;" not in ops["props"](UNIT,"ExecStart")["ExecStart"]:
        raise Waiting("worker compiler does not run its bound actor")


def candidate_tests(log, worker_hash):
    footer = log.rstrip().split("\n")[-1].split()
    if (any(f"test runtime::tests::{name} ... ok" not in log for name in TESTS)
            or log.count("test result: ok. 1 passed;") != len(TESTS)
            or footer[:1] != [worker_hash]):
        raise ValueError("worker compiler transcript failed the exact tests and executable digest")
    return len(TESTS)


def finish(ops, launch_ref, files):
    launch = ops["bound"](launch_ref)
    terms = ops["bound"](launch["admission"])
    assert terms["schema"] == ADMISSION and terms["inputs"] == files and terms["revision"] == REVISION
    owner = launch["owner"]
    assert owner["Id"] == UNIT
    deadline = time.monotonic() + RUNTIME + 20
    while ops["props"](UNIT,"ActiveState")["ActiveState"] in {"active","activating","deactivating"}:
        if time.monotonic() >= deadline:
            raise Waiting("worker did not drain within its exact unit bound")
        time.sleep(5)
    _,cursor = ops["closed"](UNIT,owner["InvocationID"])
    binary = KIT/"output"/WORKER
    log = KIT/"output/build.log"
    md = binary.lstat()
    assert stat.S_ISREG(md.st_mode) and md.st_uid == 0 and md.st_nlink == 1
    assert stat.S_IMODE(md.st_mode) == 0o500 and 0 < md.st_size <= 64<<20
    md = log.lstat()
    assert stat.S_ISREG(md.st_mode) and md.st_uid == 0 and md.st_nlink == 1 and md.st_size <= 8<<20
    worker = ops["ref"](binary)
    tests_passed = candidate_tests(log.read_text(),worker["sha256"])
    log.chmod(0o400)
    return ops["seal"](KIT/"worker-acceptance.json",{
        "schema":ACCEPTED,"feature":FEATURE,"revision":REVISION,"launch":launch_ref,
        "invocation_id":owner["InvocationID"],"pid1_success_cursor":cursor,"worker":worker,
        "source_archive":files["source.tar"],"checkpoint_names":files["epoch-hashes.txt"],
        "build_log":ops["ref"](log),"tests_passed":tests_passed,
        "publication_authorized":False,"replay_admitted":False,
    })


def parent_ready(ops, worker_ref, files):
    worker = ops["bound"](worker_ref)
    assert worker["schema"] == ACCEPTED and worker["revision"] == REVISION and worker["feature"] == FEATURE
    assert worker["source_archive"] == files["source.tar"] and worker["checkpoint_names"] == files["epoch-hashes.txt"]
    assert worker["tests_passed"] == len(TESTS) and worker["pid1_success_cursor"]
    assert ops["ref"](worker["worker"]["path"]) == worker["worker"]
    return ops["seal"](KIT/"parent-ready.json",{
        "schema":"foundation-epoch227-98233224-retained-parent-ready-v1","unit":PARENT,
        "revision":REVISION,"feature":FEATURE,"stage":str(KIT/"parent-output"),
        "resources":{"cpu_list":CPU_LIST,"siblings":"76-79","memory_bytes":RAM,"swap_bytes":0,
                     "tmpfs_bytes":8<<30,"home_bytes":HOME,"timeout_seconds":540},
        "recipe":files["parent-recipe.json"],"builder":files["parent-build.py"],"worker_acceptance":worker_ref,
        "source_scope":files["source-scope.json"],"checkpoint_names":files["epoch-hashes.txt"],
        "parent_admitted":False,"publication_authorized":False,"replay_admitted":False,
    })


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    args = sys.argv[1:]
    assert args in (["--dispatch"],["--check"]) or len(args) == 2 and args[0] == "--check"
    ops,peer = load_ops()
    deployment = len(args) == 1
    inputs = checked_inputs(ops,KIT if deployment else Path(args[1]).resolve(),deployment)
    if args[0] == "--check":
        print(json.dumps({"static_inputs_valid":True,"release":inputs[0],"dispatch_started":False}))
        return
    with (KIT/"controller.lock").open("ab") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        ready = KIT/"parent-ready.json"
        worker = KIT/"worker-acceptance.json"
        launch = KIT/"launch.json"
        admission = KIT/"admission.json"
        files = inputs[2]
        if ready.is_file():
            existing = ops["ref"](ready)
            assert ops["bound"](existing)["worker_acceptance"] == ops["ref"](worker)
            print(json.dumps(existing))
            return
        try:
            if worker.is_file():
                worker_ref = ops["ref"](worker)
            else:
                if launch.is_file():
                    launch_ref = ops["ref"](launch)
                elif admission.is_file():
                    terms = ops["bound"](ops["ref"](admission))
                    assert terms["inputs"] == files and terms["schema"] == ADMISSION
                    owner = ops["props"](UNIT)
                    verify_worker_owner(ops,owner)
                    launch_ref = ops["seal"](launch,{"admission":ops["ref"](admission),"owner":owner,"recovered":True})
                else:
                    launch_ref = admit(ops,peer,inputs)
                worker_ref = finish(ops,launch_ref,files)
            print(json.dumps(parent_ready(ops,worker_ref,files)),flush=True)
        except (Waiting,peer["Waiting"]) as wait:
            print(json.dumps({"waiting":str(wait),"worker_ready":False}),flush=True)


if __name__ == "__main__":
    main()
