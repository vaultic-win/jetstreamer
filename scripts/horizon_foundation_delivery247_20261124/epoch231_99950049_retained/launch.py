"""Start the retained epoch 231 replay from its admitted native roster."""

import fcntl
import importlib.util
from types import SimpleNamespace
import hashlib
from hashlib import file_digest
import json
import os
import re
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import tempfile
import time

sys.path.insert(1, "/var/lib/jetstreamer/horizon-seven-publication-controller-v222")

BASE=Path('/var/lib/jetstreamer')
CONTROL=BASE/'horizon-seven-publication-controller-v222'
KIND='epoch231-private-hourly-checkpoint'
ROOT=Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99950049-retained-dec12-v1')
STATE=BASE/'horizon231-99950049-retained-runtime-dec12-v1'
UNIT='horizon-qualify-checkpoint-continuation-231-99950049-retained-dec12-v1.service'
PROFILE={'path':str(STATE/'profile.json'),'sha256':'437b8fa0784b3b49204b9b4b68add43227cd4cac3759c73dd70370708cc48447'}
PREFLIGHT={'path':str(STATE/'preflight.json'),'sha256':'a8ff23e429f8a97775f7bbfa60b99519ee264ba7d38c1ce35189c51caaee5e15'}
VERIFIER='foundation-231-99950049-retained-verification-dispatch-v1.service'
VERIFIER_INSTALL_PATH=BASE/'horizon231-99950049-retained-private-verification-v1/installation.json'
STARTUP_SCOPE='foundation231-99950049-retained-startup-dec12-v1.scope'
COMMON=BASE/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
def common():
    assert digest(COMMON)==COMMON_SHA
    return runpy.run_path(str(COMMON))
def encoded(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()


HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
OPERATOR = BASE / "horizon231-99950049-retained-operator-dec12-v1"
GUARDED_STARTUP = OPERATOR / "guarded_startup.py"
GUARDED_STARTUP_SHA = "e3612b4ddd20e684d3b1ae9e47cc4b5f70adc1a2de6f2fd7573a46611b5b445f"
HOOK = {"path": str(BASE / "horizon230-final-tail-tokens-v1/pre-start.sh"),
        "sha256": "14c316bf3fc8ff28800c9b7bb673f42f95995a2a2b1ac0b9654c36c0a83832e0"}
SEALER = {"path": str(BASE / "horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment"),
          "sha256": "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"}
WATCHER = "epoch231-99950049-retained-terminal-dec12-v1.service"
FLAG = "--retained231-99950049-quote"
CADENCE_FIELDS = "ActiveState,Job,Result,ExecStart"


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def startup_surface(ops):
    assert digest(GUARDED_STARTUP) == GUARDED_STARTUP_SHA
    info = GUARDED_STARTUP.lstat()
    assert GUARDED_STARTUP.resolve() == GUARDED_STARTUP and stat.S_ISREG(info.st_mode)
    assert info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o222
    spec = importlib.util.spec_from_file_location("epoch231_guarded_startup", GUARDED_STARTUP)
    surface = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(surface)
    surface.ops = surface.operations(ops)
    return SimpleNamespace(ops=surface.ops, replay=surface, startup=surface), surface


def asset_scope(ops):
    ref,bound=ops['ref'],ops['bound']
    assert ref(STATE/'profile.json')==PROFILE and ref(STATE/'preflight.json')==PREFLIGHT
    profile,preflight=bound(PROFILE),bound(PREFLIGHT)
    assert preflight['profile']==PROFILE and not preflight['production_admission']
    assert (profile['epoch'],profile['first_slot'],profile['last_slot'],profile['positions'],profile['strict_overlap_required_positions'])==(231,99919375,99950049,30675,22465)
    assert profile['checkpoint_slots']==[99919374,99926737,99934488,99941839,99950049]
    assert profile['unit']==UNIT and profile['run_root']==str(ROOT)
    assert profile['scratch_tmpfs_bytes']==96<<30 and profile['guarded_whole_tree_cap_bytes']==16<<30
    assert (profile['producer_cpus'],profile['guard_cpu'],profile['watcher_cpu'])==('38-43',45,44)
    assert profile['exclusive_cpus']=='38-45,102-109'
    namespace,layout=bound(profile['namespace']),bound(profile['adjacent_layout'])
    assert namespace['cgroup_drained'] and namespace['mount_drained'] and namespace['fixture']['kernel_exec_denials']=={'node':13,'worker':13}
    assert namespace['fixture']['images']==layout['images']=={'node':profile['node'],'worker':profile['worker']}
    assert namespace['fixture']['metadata_aliases']==layout['metadata_aliases']==profile['metadata_aliases']
    assert layout['indices']==profile['readonly_bindings'] and len(layout['indices'])==3
    assert layout['run_root']==str(ROOT) and len(layout['metadata_aliases'])==13
    for key in ('genesis','hourly_source','index_projection','predecessor_terminal','predecessor_verification'):
        name={'hourly_source':'source','index_projection':'projection'}.get(key,key)
        assert profile['node_plan_inputs'][key]==layout['small_inputs'][name]
    assert profile['node_plan_inputs']['snapshot']=={'path':layout['snapshot']['target'],'sha256':layout['snapshot']['identity']['sha256']}
    assert all(ref(x['path'])==x for x in (*layout['images'].values(),*layout['small_inputs'].values()))
    for alias in layout['metadata_aliases']:
        assert alias['copy']['sha256']==alias['original']['sha256']
        assert ref(alias['copy']['path'])==alias['copy'] and ref(alias['original']['path'])==alias['original']
    identity(Path(layout['snapshot']['target']),layout['snapshot']['identity'])
    for row in layout['indices']:identity(Path(row['source']),row['identity'])
    previous=bound(profile['node_plan_inputs']['predecessor_terminal'])
    summary=bound(profile['node_plan_inputs']['predecessor_verification'])
    small=layout['small_inputs'];full=bound(small['full_poh']);strict=bound(small['predecessor_overlap']);drain=bound(small['predecessor_drain'])
    assert summary['original_unit_succeeded'] is False and summary['full_poh_verified'] and summary['strict_overlap_verified']
    assert summary['full_poh']==small['full_poh'] and summary['strict_overlap']==small['predecessor_overlap'] and summary['recovery_drain']==small['predecessor_drain']
    assert previous['private_output']['terminal_checkpoint']['slot']==99941839 and previous['guard_drained'] and previous['failure'] is None
    assert full['producer_invocation']==previous['invocation_id']==strict['successor_invocation'] and full['archive']==previous['private_output']['archive']
    assert full['full_poh_verified'] and full['positions']==22465 and full['blocks']==20700 and full['skipped_slots']==1765
    assert drain['completion']==small['recovery_completion'] and drain['overlap_invocation']==summary['overlap_invocation'] and drain['overlap_unit_succeeded']
    for image in (profile['guard'],HOOK,SEALER):assert ref(image['path'])==image
    return PROFILE,PREFLIGHT,profile,layout


def identity(path, expected):
    metadata = path.stat()
    assert stat.S_ISREG(metadata.st_mode)
    assert (metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_ctime_ns, metadata.st_mtime_ns) == tuple(
        expected[key] for key in ("device", "inode", "bytes", "ctime_ns", "mtime_ns")
    )


def receiver_charge(mounts,owners):
    return sum(r['application_ram_bytes'] for unit,r in mounts.items() if not r['active'] or unit not in owners)


def project_registered_controller(census):
    rows = census["checkpoint_227_controllers"]
    if not rows:
        return census, None
    if len(rows) == 1 and rows[0]["Id"] == "qa-227-checkpoint-98257605-retained-controller-v1.service":
        helper = Path("/var/lib/jetstreamer/horizon227-98257605-verifier-projection-v1/verification-controller.py")
        expected = "9d7e2709f1a5a677e6125cb49383be12e0767b0dd34ee0d21bd599523a71b9ae"
    else:
        helper = Path("/var/lib/jetstreamer/horizon212-264-266-corrective-fleet-build-dec12-v1/account_controller.py")
        expected = "49ea435d569eb2c8fad8e4595eb459b52b734198d1d594117809bf8466c832f5"
    info = helper.lstat()
    assert helper.resolve() == helper and info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o222
    assert hashlib.sha256(helper.read_bytes()).hexdigest() == expected
    projected, owner = runpy.run_path(str(helper))['projected'](census)
    assert projected["capacity"] == census["capacity"] and projected["periodic_guards"] == census["periodic_guards"]
    return projected, owner

def check_fit(ops, roster, profile, release, held=False):
    props, run, cpus = ops["props"], ops["run"], ops["cpus"]
    original = roster
    roster, controller = project_registered_controller(original)
    capacity = roster["capacity"]
    assert not roster["admission_issued"] and not roster["candidate_held"]
    assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
    assert roster["focused_231_quote"]["preflight"] == release["preflight"]
    assert capacity["fits"] and capacity["candidate_disk_bytes"] == (16 << 30) + (128 << 20)
    assert capacity["candidate_total_memory_bytes"] == 195 << 30
    stage = capacity["protected_226_suffix_state"]
    assert stage in ("verified-closed", "outside-quote")
    if stage == "outside-quote":
        fleet = ops["bound"](roster["fleet"], sealed=False)
        [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
        assert capacity["pending_suffix226_disk_bytes"] == capacity["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in ("active_delivery_226_claim", "active_suffix_226_registration",
            "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch"))
    selected = set(range(38,46))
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
    extra_ram=held_ram+(512<<20)  # bounded startup controller is not a replay owner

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


def write_plan(ops, profile, release, quote, roster, remote):
    floor = roster["capacity"]["guard_floor_bytes"]
    inputs = profile["node_plan_inputs"]
    assert floor > 0 and remote["epoch"] == 231 and remote["state"] == "missing"
    fit = {
        "schema": "jetstreamer-epoch231-adjacent-admission-v1", "epochs": [231],
        "first_slot": profile["first_slot"], "last_slot": profile["last_slot"],
        "recorded_unix_seconds": int(time.time()), "producer_unit": UNIT, "run_root": str(ROOT),
        "node_sha256": profile["node"]["sha256"], "minimum_free_bytes": floor,
        "hourly_source_sha256": inputs["hourly_source"]["sha256"],
        "scratch_mount_bytes": profile["scratch_tmpfs_bytes"], "snapshot_sha256": inputs["snapshot"]["sha256"],
        "worker_sha256": profile["worker"]["sha256"], "index_projection_sha256": inputs["index_projection"]["sha256"],
        "predecessor_terminal": inputs["predecessor_terminal"],
        "predecessor_verification": inputs["predecessor_verification"],
        "adjacent_prestart_qualification": release["token"], "profile": release["profile"],
        "preflight": release["preflight"], "roster": quote, "remote_inventory": remote,
        "index_projection_namespace": profile["namespace"], "admitted": True,
        "complete_fleet_and_century_floor_bound": True, "actual_guard_and_owner_qualified": True,
        "publication_authorized": False,
    }
    dest = STATE / "admitted"
    assert not dest.exists()
    with tempfile.TemporaryDirectory(dir=STATE) as directory:
        stage = Path(directory)
        stage_fit = ops["seal"](stage / "admission.json", fit)
        admission = stage_fit | {"path": str(dest / "admission.json")}
        stage_node = ops["seal"](stage / "node_plan.json", inputs | {
            "schema": "jetstreamer-private-epoch231-adjacent-plan-v1",
            "producer_unit": UNIT, "run_root": str(ROOT), "node_sha256": profile["node"]["sha256"],
            "admission": admission, "minimum_free_bytes": floor,
        })
        deployment = ops["seal"](stage / "seal-plan.json", {
            "schema": "jetstreamer-sealed-deployment-plan-v1", "destination": str(dest),
            "members": [{"source": item["path"], "name": Path(item["path"]).name,
                         "sha256": item["sha256"], "mode": 0o444} for item in (stage_fit, stage_node)],
        })
        subprocess.run([SEALER["path"], deployment["path"], "--plan-sha256", deployment["sha256"],
                        "--self-sha256", SEALER["sha256"]], check=True, timeout=20, umask=0o022)
        node_plan = stage_node | {"path": str(dest / "node_plan.json")}
    assert ops["ref"](admission["path"]) == admission and ops["ref"](node_plan["path"]) == node_plan
    return admission, node_plan


def mount_scope(layout):
    bindings = [f"{row['source']}:{row['target']}" for row in layout["indices"]]
    immutable=[row['path'] for row in layout['images'].values()]+[layout['small_inputs']['checkpoint_table']['path']]
    # Original metadata names are required by the compiled parent. Expose only
    # their exact sealed copies through private readonly/noexec overlays.
    bindings.extend(f"{a['copy']['path']}:{a['original']['path']}" for a in layout['metadata_aliases'])
    bindings.extend((layout['snapshot']['target'],*immutable,str(STATE/'admitted')))
    noexec=[row['target'] for row in layout['indices']]+[layout['snapshot']['target']]+[a['original']['path'] for a in layout['metadata_aliases']]+[layout['small_inputs']['checkpoint_table']['path'],str(STATE/'admitted')]
    overlays=' '.join(f"{path}:ro,nosuid,nodev,noexec,noswap,size=1M,mode=0755" for path in layout['metadata_overlay_roots'])
    return bindings,noexec,overlays


def start(ops, kit, activate_guarded, release, profile, layout, quote, roster, remote):
    instance = {}
    props, run = ops["props"], ops["run"]
    guard_unit = profile["guard_unit"]
    timer = guard_unit.removesuffix(".service") + ".timer"
    scratch, tokens = ROOT / "scratch", STATE / "tokens"
    assert not list(tokens.iterdir())
    assert {child.name for child in ROOT.iterdir()} == {"ledger", "scratch"} and not list(scratch.iterdir())
    assert not (STATE / "guard-plan.json").exists() and not (STATE / "cadence-registration.json").exists()
    for name in (UNIT, guard_unit, timer, WATCHER):
        assert props(name, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    scan = check_fit(ops, roster, profile, release)
    assert min(scan["margins"].values()) >= 0
    admission, node_plan = write_plan(ops, profile, release, quote, roster, remote)
    template = ops["bound"](profile["static_guard_plan"]) | {
        "minimum_free_bytes": roster["capacity"]["guard_floor_bytes"],
    }
    bindings,noexec,overlays=mount_scope(layout)
    limits = {
        "Type": "exec", "User": "ubuntu", "Group": "ubuntu", "UMask": "0077", "Restart": "no",
        "KillMode": "control-group", "Delegate": "no", "TimeoutStartSec": "180",
        "ProtectSystem": "strict", "ProtectHome": "read-only", "LimitCORE": "0",
        "NoNewPrivileges": "yes", "OOMPolicy": "kill",
        "ReadWritePaths": str(ROOT), "ReadOnlyPaths": str(tokens), "BindReadOnlyPaths": " ".join(bindings),
        "TemporaryFileSystem": f"{scratch}:rw,nosuid,nodev,exec,noswap,size=96G,mode=0700,uid=1000,gid=1000 " + overlays,
        "NoExecPaths":" ".join(noexec),
        "UnsetEnvironment": "HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL",
    } | profile["properties"] | {"PrivateNetwork": "no"}
    environment = {
        "JETSTREAMER_HISTORICAL_WORKER_EPOCH231_CONTINUATION": profile["worker"]["path"],
        "JETSTREAMER_ALLOW_CANDIDATE_RUNTIME": "1", "TMPDIR": str(scratch),
        "CLOUDSDK_CONFIG": str(scratch / "isolated-empty-gcloud"),
        "RAYON_NUM_THREADS": "6", "TOKIO_WORKER_THREADS": "2", "MALLOC_ARENA_MAX": "2", "RUST_MIN_STACK": "67108864",
    }
    arguments = [f"--property={key}={value}" for key, value in limits.items()]
    arguments.extend(f"--setenv={key}={value}" for key, value in environment.items())
    argv = [profile["node"]["path"], "231", str(ROOT / "ledger"), "--verify",
            "--checkpoint-continuation-plan=" + node_plan["path"],
            "--checkpoint-continuation-plan-sha256=" + node_plan["sha256"]]

    def confirm(held, guard_plan, sample, clock, next_tick):
        assert sample["producer_invocation_id"] == held["InvocationID"] and sample["trip_reason"] is None
        assert clock["ActiveState"] == "active" and time.monotonic_ns() // 1000 < next_tick
        child = Path("/proc") / held["ControlPID"]
        assert props(UNIT, "PrivateNetwork") == {"PrivateNetwork": "no"}
        assert (child / "ns/net").readlink() == Path("/proc/1/ns/net").readlink()
        view = child / "root"
        for row in layout["indices"]:
            target = view / Path(row["target"]).relative_to("/")
            identity(target, row["identity"])
            assert os.statvfs(target).f_flag & os.ST_RDONLY and os.statvfs(target).f_flag & os.ST_NOEXEC
        snapshot = view / Path(layout["snapshot"]["target"]).relative_to("/")
        identity(snapshot, layout["snapshot"]["identity"])
        assert os.statvfs(snapshot).f_flag & os.ST_RDONLY and os.statvfs(snapshot).f_flag & os.ST_NOEXEC
        for item in (*layout["small_inputs"].values(), *layout["images"].values(), admission, node_plan):
            target = view / Path(item["path"]).relative_to("/")
            assert os.statvfs(target).f_flag & os.ST_RDONLY and digest(target) == item["sha256"]
        for alias in layout['metadata_aliases']:
            target=view/Path(alias['original']['path']).relative_to('/')
            assert digest(target)==alias['copy']['sha256'] and target.stat().st_ino==Path(alias['copy']['path']).stat().st_ino
            assert os.statvfs(target).f_flag & os.ST_RDONLY and os.statvfs(target).f_flag & os.ST_NOEXEC
        for image in layout['images'].values():
            assert not os.statvfs(view/Path(image['path']).relative_to('/')).f_flag & os.ST_NOEXEC
        mounted, = (line.split(" - ", 1)[1].split() for line in (child / "mountinfo").read_text().splitlines()
                    if line.split()[4] == str(scratch))
        isolated = view / scratch.relative_to("/")
        fs = os.statvfs(isolated)
        assert mounted[0] == "tmpfs" and "noswap" in mounted[2].split(",")
        assert fs.f_blocks * fs.f_frsize == 96 << 30 and not list(isolated.iterdir())
        assert (isolated.stat().st_uid, stat.S_IMODE(isolated.stat().st_mode)) == (1000, 0o700)
        fit = check_fit(ops, roster, profile, release, held=True)
        instance["release"] = ops["seal"](STATE / "guard-release-fit.json", {
            "schema": "foundation-epoch231-hourly-guard-release-fit-v1", "invocation_id": held["InvocationID"],
            "roster": quote, "guard_plan": guard_plan, "node_plan": node_plan, "fit": fit,
            "publication_authorized": False,
        })

    try:
        owner, plan, token, active_guard = activate_guarded(
            kit, 231, STATE, tokens, UNIT, guard_unit, profile["guard"], template, admission,
            arguments, f"ExecStartPre=/usr/bin/bash {HOOK['path']} 60 {tokens}", argv,
            on_held=lambda held: instance.update(invocation=held["InvocationID"]),
            before_release=confirm, guard_cpuset=str(profile["guard_cpu"]),
        )
        registration = ops["seal"](STATE / "cadence-registration.json", {
            "schema": "jetstreamer-historical-performance-launch-receipt-v1", "kind": KIND,
            "epoch": 231, "unit": UNIT, "run_root": str(ROOT), "invocation_id": owner["invocation_id"],
            "main_pid": owner["main_pid"], "node_path": profile["node"]["path"], "worker": profile["worker"],
            "profile": release["profile"], "admission": admission, "node_plan": node_plan,
            "guard_plan": plan, "active_guard": active_guard, "launch_token": token,
            "guard_release_fit": instance["release"], "evidence": {"units": [owner]},
            "launched": True, "diagnostic_only": True, "canonical_epoch_publication_authorized": False,
            "remote_mutations": False, "r2_mutations": False,
        })
        run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + WATCHER,
            "--property=OnSuccess="+VERIFIER, "--property=AllowedCPUs=44", "--property=MemoryMax=2G", "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=32700", "--property=Restart=no",
            "--property=StartLimitIntervalSec=600", "--property=StartLimitBurst=4", "--property=TasksMax=32",
            "--property=LimitCORE=0", "--property=UMask=0077", "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only", "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes",
            f"--property=ReadWritePaths={STATE}", "--", release["collector"]["path"],
            "monitor-hourly231-99950049-retained-terminal", registration["sha256"], timeout=20)
        watcher = props(WATCHER, "ActiveState,InvocationID,MainPID")
        assert watcher["ActiveState"] == "active" and int(watcher["MainPID"]) > 0
        ops["seal"](STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch231-hourly-terminal-watcher-v1", "unit": WATCHER,
            "registration": registration, "artifact": release["collector"], "watcher": watcher,
            "acceptance": release["native_builds"]["collector"], "private_verification_installed":ops["ref"](VERIFIER_INSTALL_PATH), "publication_authorized": False,
        })
        return registration
    except BaseException as error:
        failed_startup(ops, instance.get("invocation"), profile, node_plan, release, error)
        raise


def require_physical_drain(row, group_paths):
    assert row["ActiveState"] in ("inactive", "failed")
    assert tuple(row[key] for key in ("MainPID", "ControlPID", "ControlGroup", "Job")) == ("0", "0", "", "")
    assert all(not path.exists() for path in group_paths), "producer cgroup remains; keep protective guard armed"


def failed_startup(ops, invocation, profile, node_plan, release, error):
    # This is called under the same admission lock. Preserve protection until
    # PID 1 and the kernel both prove that this exact producer has drained.
    props, run = ops["props"], ops["run"]
    cleanup = {}
    try:
        fields = "ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job,ExecStart"
        before = props(UNIT, fields)
        if invocation is not None:
            assert before["InvocationID"] in ("", invocation), "foreign producer invocation; retain guard"
        groups = {Path("/sys/fs/cgroup/system.slice") / UNIT}
        if before["ControlGroup"]:
            groups.add(Path("/sys/fs/cgroup") / before["ControlGroup"].lstrip("/"))
        if before["ActiveState"] not in ("inactive", "failed"):
            if invocation is None:
                # activate_guarded can fail before its on_held callback. The
                # exact node and freshly sealed plan identify that attempt.
                assert all(item in before["ExecStart"] for item in
                           (profile["node"]["path"], node_plan["path"], node_plan["sha256"]))
                invocation = before["InvocationID"]
            assert re.fullmatch("[0-9a-f]{32}", invocation or "")
            assert before["InvocationID"] == invocation, "foreign producer invocation; retain guard"
            run("systemctl", "stop", UNIT, timeout=35)
        after = props(UNIT, fields)
        require_physical_drain(after, groups)
        cleanup["producer"] = after
        guard = profile["guard_unit"]
        plan_path = STATE / "guard-plan.json"
        if plan_path.exists():
            plan = ops["bound"](ops["ref"](plan_path))
            assert plan["unit"] == UNIT and plan["invocation_id"] == invocation
            timer = guard.removesuffix(".service") + ".timer"
            guard_before = props(guard, "LoadState,ActiveState,InvocationID,ExecStart")
            timer_before = props(timer, "ActiveState,InvocationID,Unit")
            live_states = ("active", "activating", "deactivating")
            if guard_before["ActiveState"] in live_states or timer_before["ActiveState"] in live_states:
                assert guard_before["LoadState"] == "loaded"
                plan_ref = ops["ref"](plan_path)
                assert all(item in guard_before["ExecStart"] for item in
                           (profile["guard"]["path"], profile["guard"]["sha256"], plan_ref["path"], plan_ref["sha256"]))
                if timer_before["ActiveState"] in live_states:
                    assert timer_before["Unit"] == guard
                    assert props(timer, "ActiveState,InvocationID,Unit") == timer_before
                    run("systemctl", "stop", timer, timeout=35)
                guard_now = props(guard, "LoadState,ActiveState,InvocationID,ExecStart")
                assert guard_now["ExecStart"] == guard_before["ExecStart"]
                if guard_now["ActiveState"] in live_states:
                    run("systemctl", "stop", guard, timeout=35)
        registration = STATE / "cadence-registration.json"
        if registration.exists():
            proof = ops["ref"](registration)
            registered = ops["bound"](proof)
            assert registered["unit"] == UNIT and registered["invocation_id"] == invocation
            watcher = props(WATCHER, "ActiveState,ExecStart")
            if watcher["ActiveState"] in ("active", "activating", "deactivating"):
                assert release["collector"]["path"] in watcher["ExecStart"] and proof["sha256"] in watcher["ExecStart"]
                run("systemctl", "stop", WATCHER, timeout=35)
            retained = STATE / "failed-cadence-registration.json"
            assert not retained.exists()
            registration.rename(retained)
            cleanup["retained_registration"] = ops["ref"](retained)
        cleanup["producer_physically_drained"] = True
    except BaseException as cleanup_error:
        cleanup["cleanup_error"] = repr(cleanup_error)
        raise
    finally:
        ops["seal"](STATE / "failed-startup.json", {
            "reason": repr(error), "invocation_id": invocation,
            "cleanup": cleanup, "publication_authorized": False,
        })


TOKEN={'path':str(BASE/'horizon231-99934488-retained-runtime-v1/token-access-validation.json'),'sha256':'76aa64d7491c00d097610e87a4710f3a6f168ac3d035c0d17de759d0157e6f24'}

def standing(h,sha):
    import re
    assert re.fullmatch('[0-9a-f]{64}',sha)
    proof={'path':str(STATE/f'dispatch-release-{sha}.json'),'sha256':sha}
    r=h['bound'](proof);enrolled=r['retained231_99950049']
    assert r['schema']=='foundation-231-99950049-retained-dispatch-release-v1'
    assert r['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert r['publication_authorized'] is r['admission_issued'] is False
    assert enrolled['profile']==PROFILE and enrolled['preflight']==PREFLIGHT and enrolled['launcher']==h['reference'](__file__)
    revision=r['operator_revision'];assert re.fullmatch('[0-9a-f]{40}',revision)
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    h['git']('merge-base','--is-ancestor',revision,tip)
    assert enrolled['guarded_startup']==h['reference'](GUARDED_STARTUP)
    for name in ['launch.py','guarded_startup.py','seal_dispatch.py','prepare_deployment.py','prepare_verification.py','finish_controls.py']:
        directory=OPERATOR
        data=(directory/name).read_bytes();source='scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_retained/'+name
        assert h['git']('show',revision+':'+source)==data==h['git']('show',tip+':'+source)
    for label,image in [('roster',r['roster']),('fleet',r['fleet']),('collector',enrolled['collector'])]:
        b=h['bound'](r['native_builds'][label]);assert b['artifact']==image==h['reference'](image['path']) and b['tests_passed']
        h['git']('merge-base','--is-ancestor',b['source_revision'],revision)
        assert b['source_hashes']
        import hashlib
        for name,expected in b['source_hashes'].items():assert hashlib.sha256(h['git']('show',tip+':'+name)).hexdigest()==expected,name
    token=h['bound'](TOKEN)
    assert token['hook']==HOOK and token['cgroup_drained'] and not token['worker_execution']
    assert (token['observed']['missing'],token['observed']['stale'],token['observed']['matching'])==(1,1,0)
    install=h['bound'](h['reference'](VERIFIER_INSTALL_PATH));scope=h['bound'](install['scope'])
    assert scope['roster_release']==proof and scope['guarded_replay_profile']==PROFILE
    assert scope['verification_roster']==r['native_builds']['roster']
    assert scope['actor']==install['actor']==h['reference'](VERIFIER_INSTALL_PATH.parent/'verify-private.py')
    assert scope['handback_unit']==VERIFIER and not scope['publication_authorized']
    for name in (scope['handback_unit'],scope['collection_unit']):
        row=h['props'](name,'LoadState,ActiveState,Job,FragmentPath,ExecStart')
        assert row['LoadState']=='loaded' and row['ActiveState']=='inactive' and not row['Job']
        assert Path(row['FragmentPath']).resolve()==VERIFIER_INSTALL_PATH.parent/name
        assert h['reference'](VERIFIER_INSTALL_PATH.parent/name)==install['units'][name]
        assert scope['actor']['path'] in row['ExecStart']
        if name==VERIFIER:assert install['scope']['sha256'] in row['ExecStart']
    return proof,r|{'collector':enrolled['collector'],'profile':PROFILE,'preflight':PREFLIGHT,'token':TOKEN}


def project(layout):
    # The actual namespace left only its exact, empty index mountpoints.
    expected={ROOT,ROOT/'scratch',ROOT/'ledger',ROOT/'ledger/compact-indexes',ROOT/'ledger/compact-indexes/230',ROOT/'ledger/compact-indexes/231'}
    files={Path(row['target']) for row in layout['indices']}
    assert set(ROOT.rglob('*'))|{ROOT}==expected|files
    for path in expected:
        st=path.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o700
    for path in files:
        st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and st.st_size==0 and stat.S_IMODE(st.st_mode)==0o400
    assert not list((ROOT/'scratch').iterdir())
    for name in ('tokens','guard-receipts'):
        assert not (STATE/name).exists()
    return {'empty_namespace_root_verified':True,'index_mountpoints':len(files),'worker_started':False}


def create_control_paths():
    for name,mode in [('tokens',0o755),('guard-receipts',0o700)]:
        (STATE/name).mkdir(mode=mode);os.chmod(STATE/name,mode)


def require_startup_scope():
    group=f'/system.slice/{STARTUP_SCOPE}'
    assert Path('/proc/self/cgroup').read_text().strip()==f'0::{group}'
    c=Path('/sys/fs/cgroup')/group.lstrip('/')
    assert (c/'memory.max').read_text().strip()==str(512<<20) and (c/'memory.swap.max').read_text().strip()=='0'


def main():
    assert os.geteuid()==0 and __debug__ and len(sys.argv)==3 and sys.argv[1] in ('check','quote','launch')
    os.umask(0o077)
    if sys.argv[1]=='launch':require_startup_scope()
    assert digest(HELPER)=='31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b'
    ops=runpy.run_path(str(HELPER));h=common()
    kit,surface=startup_surface(ops)
    surface.issuer_identity()
    profile_ref,preflight_ref,profile,layout=asset_scope(ops)
    release_ref,release=standing(h,sys.argv[2]);checked=project(layout)
    assert not (STATE/'cadence-registration.json').exists() and not (STATE/'admitted').exists()
    if sys.argv[1]=='check':print(json.dumps(checked|{'profile':profile_ref,'preflight':preflight_ref,'static_scope_verified':True,'worker_started':False,'admission_issued':False}));return
    path=BASE/f'horizon262-foundation-roster-231-99950049-launch-{time.time_ns()}'
    quote=json.loads(ops['run'](release['roster']['path'],str(path),FLAG,timeout=75));assert quote==ops['ref'](path/'roster.json')
    roster=ops['bound'](quote)
    fleet=ops['bound'](roster['fleet'],sealed=False)
    [remote]=[x for x in fleet['inventory']['entries'] if x['epoch']==231]
    assert remote['state']=='missing'
    check_fit(ops,roster,profile,release)
    if sys.argv[1]=='quote':print(json.dumps({'quote':quote,'replay_admitted':False}));return
    with surface.partition_lock(),h['cycle_lock']():
        assert standing(h,sys.argv[2])[0]==release_ref
        asset_scope(ops);project(layout);check_fit(ops,roster,profile,release)
        create_control_paths()
        print(json.dumps(start(ops,kit,surface.activate_guarded,release,profile,layout,quote,roster,remote)),flush=True)

if __name__=='__main__':main()
