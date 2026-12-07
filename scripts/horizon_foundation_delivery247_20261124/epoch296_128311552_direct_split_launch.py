"""Launch the exact admitted epoch 296 retained split-storage replay."""
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import runpy
import sys
import time

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
PHYSICAL = {*range(18, 28), *range(82, 92)}
FIRST, LAST = 128_301_970, 128_311_552
PRODUCER_GIB, SCRATCH_GIB = 208, 144
HOME_BYTES = 10 << 30
RECEIPT_BYTES = 128 << 20


def launch(retry=False):
    version = "v2" if retry else "v1"
    STATE = BASE / f"horizon296-128311552-direct-split-{version}"
    RELEASE = BASE / f"horizon296-128311552-direct-split-fleet-{version}/acceptance.json"
    UNIT = f"horizon-qualify-296-direct-128311552-split-{version}.service"
    GUARD = f"horizon-296-direct-128311552-split-protective-{version}"
    WATCHER = f"epoch296-direct-128311552-split-terminal-{version}.service"
    ROOT = Path(f"/home/ubuntu/.jetstreamer-private/qualification-296-direct-128311552-split-{version}")
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    ops = runpy.run_path(str(HELPER))
    ref, bound, props, run, seal, cpus = (ops[key] for key in ("ref","bound","props","run","seal","cpus"))
    assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    release_ref = ref(RELEASE)
    release = bound(release_ref)
    assert release["schema"] == "foundation-epoch296-128311552-direct-split-fleet-release-v1"
    assert release["launcher"] == ref(Path(__file__)) and release["publication_authorized"] is False
    proof = bound(release["qualification"])
    assert proof["same_cutoff_equivalent"] and proof["admission_issued"] is False
    for key in ("roster","fleet","collector"):
        assert proof[key] == release[key] == ref(release[key]["path"])
    profile_ref = ref(STATE / "profile.json")
    preflight = ref(STATE / "preflight.json")
    assert profile_ref == release["profile"]
    assert proof["profile"] == release["profile"] and proof["preflight"] == release["preflight"] == preflight
    profile = bound(profile_ref)
    for key in ("node", "worker", "guard", "runner", "issuer", "checkpoint_names"):
        assert ref(profile[key]["path"]) == profile[key]
    assert (profile["unit"], profile["run_root"], profile["first_slot"], profile["last_slot"]) == (
        UNIT, str(ROOT), FIRST, LAST)
    assert profile["producer_memory_bytes"] == PRODUCER_GIB << 30
    assert profile["scratch_tmpfs_noswap_bytes"] == SCRATCH_GIB << 30
    assert profile["home_tree_cap_bytes"] == HOME_BYTES and profile["external_home_reserve_bytes"] == RECEIPT_BYTES
    assert profile["terminal_unit"] == WATCHER and profile["guard_unit"] == GUARD + ".service"
    assert profile["native_cli_qualified"] and not profile["replay_admitted"] and not profile["publication_authorized"]
    assert len(profile["readonly_bindings"]) == (6 if retry else 5)
    if retry:
        assert profile["retry_mount_qualification"] == bound(preflight)["retry_mount_qualification"]
        assert bound(profile["retry_mount_qualification"])["read_only_mounts"]["existing_epoch297_directory"]
    assert profile["canonical_selection"] == [FIRST, 128_303_999]
    assert profile["source"] == release["source"]
    source = bound(profile["source"])
    assert source["predecessor_full_poh"]["sha256"] == "9c732f572c28606046fee066c0fae268d4d21a403e3d4f4e98b473b98e346d07"
    fixture_ref = bound(profile["fixture_fit"])["fixture_assets"]["fixture_support.py"]
    fixture_path = Path(fixture_ref["path"])
    assert fixture_path == BASE / f"horizon296-128311552-direct-split-fixture-tools-{version}/fixture_support.py"
    assert ref(fixture_path) == fixture_ref
    spec = importlib.util.spec_from_file_location("split_launch", fixture_path)
    split = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(split)
    split.STATE, split.GUARD, split.UNIT, split.ROOT = STATE, GUARD, UNIT, ROOT
    split.SCRATCH = SCRATCH_GIB << 30
    split.HOME = HOME_BYTES
    issuer = split.load_issuer(profile)
    cadence = ops["CADENCE"]
    binding_command = props(cadence,"ExecStart")["ExecStart"]
    assert release["binding"]["path"] + " run" in binding_command
    assert ref(release["binding"]["path"]) == release["binding"]
    directory = BASE / f"horizon262-foundation-roster-296-128311552-launch-{time.time_ns()}"
    quote = "--direct296-128311552-split-retry-quote" if retry else "--direct296-128311552-split-quote"
    roster_ref = json.loads(run(release["roster"]["path"],str(directory),quote,timeout=75))
    assert roster_ref == ref(directory / "roster.json")
    roster = bound(roster_ref)
    cap = roster["capacity"]
    scope = roster["focused_296_quote"]
    assert roster["schema"] == "foundation-epoch296-128311552-direct-split-roster-binding-v1"
    assert scope["preflight"] == preflight and set(scope["exclusive_online_cpus"]) == PHYSICAL
    assert cap["candidate_total_memory_bytes"] == (PRODUCER_GIB + 3) << 30
    assert cap["candidate_disk_bytes"] == HOME_BYTES + RECEIPT_BYTES
    assert cap["protected_226_suffix_state"] == "verified-closed" and cap["fits"]
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert props(cadence,"ActiveState,Job,ExecStart") == {
            "ActiveState":"inactive","Job":"","ExecStart":binding_command}
        assert props(ops["TIMER"],"ActiveState,InvocationID")=={
            "ActiveState":"active","InvocationID":ops["TIMER_IID"]}
        trigger=run("busctl","get-property","org.freedesktop.systemd1",
            "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
            "org.freedesktop.systemd1.Timer","NextElapseUSecMonotonic")
        assert int(trigger.split()[1])/1e6-time.monotonic()>150
        assert 0<=time.time()-roster["recorded_unix_seconds"]<=90
        owners={name:props(name) for name in roster["owners"]}
        assert all(actor=={key:roster["owners"][name]["systemd"][key] for key in actor} for name,actor in owners.items())
        guards={}
        for row in roster["periodic_guards"].values():
            assert props(row["timer"],"ActiveState,InvocationID,Unit")=={
                "ActiveState":"active","InvocationID":row["timer_invocation_id"],"Unit":row["unit"]}
            guards[row["unit"]]=props(row["unit"],"AllowedCPUs")
        live={line.split()[0] for line in run("systemctl","list-units","--type=service",
            "--state=running,activating","--no-legend","--plain","--no-pager").splitlines()
            if line.startswith(("horizon-","epoch","foundation-","qa-","archive-","jetstreamer-","gent-foundation"))}
        controller = "qa-227-checkpoint-98209556-controller-v1.service"
        aux = {
            "qa-227-checkpoint-98217355-controller-v1.service": (
                BASE/"horizon227-checkpoint-98217355-production-v1/controller-launch.json",
                "owner", "8", 512<<20),
            "epoch231-99926737-retained-terminal-v1.service": (
                BASE/"horizon231-99926737-retained-runtime-v1/terminal-watcher.json","watcher","9",2<<30),
            controller: (
                BASE/"horizon227-checkpoint-98209556-production-v1/controller-launch.json",
                "owner", "8", 512<<20),

            "epoch231-99919374-retained-repair-terminal-v1.service": (
                BASE/"horizon231-99919374-retained-repair-runtime-v1/terminal-watcher.json","watcher","9",2<<30),
            "qa-227-checkpoint-98193743-controller-v1.service": (
                BASE/"horizon227-checkpoint-98193743-production-v1/controller-launch.json","owner","8",512<<20),
            "epoch266-window-115107409-retained-terminal-v1.service":(
                BASE/"horizon266-window-115063170-115107409-retained-runtime-v1/terminal-watcher-live.json","watcher","15",1<<30),
            "epoch266-window-115107409-retained-terminal-v2.service": (
                BASE / "horizon266-window-115063170-115107409-retained-runtime-v2/terminal-watcher-live.json",
                "watcher", "15", 1 << 30),
        }
        verifiers = (
            ("qa-foundation-230-99610874-scratch-retry-private-verification-v3.service",
             "horizon230-99610874-scratch-retry-runtime-v3/verification-run-v1",
             "foundation-epoch230-99610874-scratch-retry-private-verification-admission-v1"),
            ("qa-foundation-231-99919374-retained-repair-private-verification-v1.service",
             "horizon231-99919374-retained-repair-runtime-v1/verification-run-v1",
             "foundation-epoch231-99919374-retained-repair-private-verification-admission-v1"),
        )
        for name, relative, schema in verifiers:
            if name not in live - owners.keys():
                continue
            directory = BASE / relative
            receipt = bound(ref(directory / "launch.json"))
            assert receipt["admission"] == ref(directory / "admission.json")
            assert receipt["owner"]["ControlGroup"] == f"/system.slice/{name}"
            booking = bound(receipt["admission"])
            assert booking["schema"] == schema and booking["publication_authorized"] is False
            assert booking["cpus"] == [32, 33, 34, 35]
            assert booking["ram_bytes"] == 8 << 30 and booking["disk_bytes"] == 64 << 20
            aux[name] = (directory / "launch.json", "owner", "32-35", booking["ram_bytes"])
        support=ops["supplemental"](live-aux.keys(),owners,guards)
        for name in live.intersection(aux)-owners.keys():
            path,key,cpu,memory=aux[name]
            actor=props(name)
            receipt=ref(path)
            recorded=bound(receipt)[key]
            assert (actor["InvocationID"],actor["MainPID"])==(recorded["InvocationID"],recorded["MainPID"])
            assert actor["ActiveState"]=="active" and actor["AllowedCPUs"]==cpu
            assert actor["MemoryMax"]==str(memory) and actor["MemorySwapMax"]=="0"
            support[name]={"owner":actor,"disk_bytes":64<<20,"receipt":receipt}
        assert all(cpus(row["AllowedCPUs"]).isdisjoint(PHYSICAL)
                   for row in (*owners.values(),*guards.values(),*(entry["owner"] for entry in support.values())))
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask=os.sched_getaffinity(int(task.name))
                assert len(mask)==os.cpu_count() or mask.isdisjoint(PHYSICAL) or not (task/"cmdline").read_bytes(), task
            except (FileNotFoundError,ProcessLookupError):
                continue
        extra_ram=sum(int(entry["owner"]["MemoryMax"]) for entry in support.values())
        extra_disk=sum(entry["disk_bytes"] for entry in support.values())
        fs=os.statvfs(ROOT.parent)
        margins={
            "home":min(cap["available_disk_bytes"],fs.f_bavail*fs.f_frsize)-cap["required_disk_bytes"]-extra_disk,
            "hard_ram":cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-extra_ram,
            "live_ram":cap["available_memory_bytes"]-cap["required_remaining_memory_bytes"]-extra_ram,
        }
        assert min(margins.values())>=0 and ROOT.parent.stat().st_dev==roster["filesystem_device"],margins
        for name in (UNIT, WATCHER, GUARD+".service", GUARD+".timer"):
            assert props(name,"ActiveState,LoadState,Job")=={"ActiveState":"inactive","LoadState":"not-found","Job":""}
        assert not (STATE/"cadence-registration.json").exists()
        assert release_ref==ref(RELEASE)

        expected_root_members = {
            ROOT / item for item in ("ledger", "output", "scratch", "receipts", "state", "ledger/input",
                "ledger/compact-indexes", "ledger/compact-indexes/295", "ledger/compact-indexes/296")
        }
        if retry:
            expected_root_members.add(ROOT / "ledger/compact-indexes/297")
        expected_placeholders = {Path(row["destination"]) for row in profile["readonly_bindings"]}
        assert set(ROOT.rglob("*")) == expected_root_members | expected_placeholders
        for path in {ROOT, *expected_root_members}:
            metadata = path.lstat()
            assert path.is_dir() and not path.is_symlink() and metadata.st_uid == 1000
        for row in profile["readonly_bindings"]:
            path = Path(row["destination"])
            assert path.is_relative_to(ROOT/"ledger") and path.name == Path(row["path"]).name
            metadata = path.lstat()
            assert path.is_file() and not path.is_symlink() and metadata.st_nlink == 1
            assert metadata.st_size == 0 and metadata.st_uid == 1000
        for name in ("startup", "guard-receipts", "tokens"):
            path = STATE / name
            assert path.is_dir() and path.resolve() == path and path.stat().st_uid == 0 and not list(path.iterdir())

        floor=cap["guard_floor_bytes"]
        fit=seal(STATE/"launch-fit.json",{"release":release_ref,"roster":roster_ref,"support":support,"margins":margins,
            "publication_authorized":False})
        admission=seal(STATE/"admission.json",{
            "schema":"foundation-epoch296-focused-admission-v1","epoch":296,"admitted":True,
            "profile":profile_ref,"preflight":preflight,"bootstrap_custody":profile["bootstrap_custody"],
            "first_slot":FIRST,"first_recorded_slot":FIRST,"last_slot":LAST,
            "minimum_free_bytes":floor,"roster":roster_ref,"fit":fit,"publication_authorized":False})
        plan=split.document(STATE/"runner-plan.json",{
            "schema":"foundation-epoch296-direct-128311552-split-startup-v1","unit":UNIT,"run_root":str(ROOT),
            "startup_seconds":90,"argv":profile["argv"],"node_sha256":profile["node"]["sha256"],
            "minimum_free_bytes":floor,"guard_plan_path":str(STATE/"guard-plan.json"),
            "guard_sha256":profile["guard"]["sha256"],"release_root":str(STATE/"startup"),
        },0o444)
        settings=[item for item in split.startup_settings(profile) if not item.startswith("--property=AllowedCPUs=")]
        settings.extend("--property="+item for item in ("AllowedCPUs=18-25","CPUAffinity=18-25",f"MemoryMax={PRODUCER_GIB}G",
            "RuntimeMaxSec=21600","TasksMax=512","Restart=no","KillMode=control-group","OOMPolicy=kill",
            "TimeoutStopSec=60","LimitCORE=0","PrivateTmp=yes","ProtectControlGroups=yes",
            "CapabilityBoundingSet=",f"ReadOnlyPaths={ROOT}/ledger/compact-indexes"))
        settings.extend(f"--property=BindReadOnlyPaths={row['path']}:{row['destination']}" for row in profile["readonly_bindings"])
        settings.extend(f"--setenv={key}={value}" for key,value in profile["environment"].items())
        settings.append("--property=UnsetEnvironment=HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY "
                        "JETSTREAMER_ROOT_COHORT_RESUME_RUN JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR JETSTREAMER_LOAD_FROM_DIR")
        started=False
        timer=False
        try:
            run("systemd-run","--quiet","--unit="+UNIT,*settings,"--","/usr/bin/python3","-IB",
                profile["runner"]["path"],plan["path"],plan["sha256"])
            started=True
            split.wait((ROOT/"receipts/startup-ready.json").is_file,15,"split startup readiness missing")
            identity=issuer.producer_identity(UNIT)
            iid,pid=identity["producer_invocation_id"],identity["main_pid"]
            proc=Path("/proc")/str(pid)
            mounts={row.split()[4]:row.split()[5].split(",") for row in (proc/"mountinfo").read_text().splitlines()}
            if retry:
                assert "ro" in mounts[str(ROOT/"ledger/compact-indexes")]
                assert (proc/"root"/str(ROOT/"ledger/compact-indexes/297").lstrip("/")).is_dir()
            for row in profile["readonly_bindings"]:
                path=row["destination"]
                stamp=(proc/"root"/path.lstrip("/")).stat()
                assert "ro" in mounts[path] and "rw" not in mounts[path]
                assert (stamp.st_dev,stamp.st_ino,stamp.st_size)==(row["device"],row["inode"],row["size"])
            guard=split.guard_plan(proc,identity,floor)
            release_dir=STATE/"startup"/iid
            release_dir.mkdir(mode=0o755)
            release_dir.chmod(0o755)
            run("systemd-run","--quiet","--unit="+GUARD,"--on-active=150ms","--on-unit-inactive=8s",
                "--timer-property=AccuracySec=100ms","--property=Type=oneshot",
                "--property=AllowedCPUs=26","--property=MemoryMax=1G","--property=MemorySwapMax=0",
                "--property=RuntimeMaxSec=20","--property=StartLimitIntervalSec=0",
                profile["guard"]["path"],guard["path"],"--plan-sha256",guard["sha256"],
                "--self-sha256",profile["guard"]["sha256"])
            timer=True
            startup=issuer.issue(guard,profile["guard"],profile["runner"],plan,GUARD+".timer",STATE/"startup")
            assert startup["producer"]==identity
            start_ref=seal(STATE/"startup-release.json",startup)
            token_dir=STATE/"tokens"/iid
            token_dir.mkdir(mode=0o700)
            token=seal(token_dir/"guard-admission.json",{
                "unit":UNIT,"invocation_id":iid,"guard_plan":guard,"admission":admission,
                "guard_timer_invocation":startup["timer"]["InvocationID"],"publication_authorized":False})
            released=seal(STATE/"guard-release-fit.json",{
                "schema":"foundation-epoch296-128311552-direct-split-guard-release-fit-v1",
                "invocation_id":iid,"roster":roster_ref,"guard_plan":guard,"fit":fit,
                "startup_release":start_ref,"publication_authorized":False})
            active=split.wait(lambda:split.worker_sample(iid,guard,issuer,profile),65,
                              "live guard did not observe the exact historical worker")
            observed=bound(active)
            sample=ref(STATE/"guard-receipts"/f"sample-{observed['guard_invocation_id']}.json")
            assert sample["sha256"]==active["sha256"]
            assert (proc/"cmdline").read_bytes()==b"".join(os.fsencode(arg)+b"\0" for arg in profile["argv"])
            manager=props(UNIT,"ActiveState,SubState,LoadState,InvocationID,MainPID,NRestarts,Result")
            assert manager=={"ActiveState":"active","SubState":"running","LoadState":"loaded",
                             "InvocationID":iid,"MainPID":str(pid),"NRestarts":"0","Result":"success"}
            unit_evidence={"unit":UNIT,"main_pid":pid,"invocation_id":iid,"restarts":0,
                           "active_state":manager["ActiveState"],"sub_state":manager["SubState"],
                           "load_state":manager["LoadState"],"result":manager["Result"]}
            registration=seal(STATE/"cadence-registration.json",{
                "schema":"jetstreamer-historical-performance-launch-receipt-v1",
                "kind":"epoch296-private-direct-128311552-split-window","epoch":296,"unit":UNIT,
                "invocation_id":iid,"main_pid":pid,"run_root":str(ROOT),"node_path":profile["node"]["path"],
                "worker":profile["worker"],"bootstrap_custody":profile["bootstrap_custody"],
                "profile":profile_ref,"admission":admission,"guard_plan":guard,"active_guard":sample,
                "launch_token":token,"guard_release_fit":released,"runner_plan":plan,"evidence":{"units":[unit_evidence]},
                "launched":True,"canonical_epoch_publication_authorized":False,
                "remote_mutations":False,"r2_mutations":False})
            collector=release["collector"]
            monitor = ("monitor-hourly296-128311552-direct-split-retry-terminal" if retry
                       else "monitor-hourly296-128311552-direct-split-terminal")
            run("systemd-run","--quiet","--service-type=exec","--unit="+WATCHER,
                "--property=AllowedCPUs=27","--property=CPUAffinity=27","--property=MemoryMax=2G",
                "--property=MemorySwapMax=0","--property=RuntimeMaxSec=21750",
                "--property=ProtectSystem=strict","--property=ProtectHome=read-only",
                "--property=PrivateNetwork=yes","--property=NoNewPrivileges=yes",
                f"--property=ReadWritePaths={STATE}","--",collector["path"],
                monitor,registration["sha256"])
            watcher=props(WATCHER,"ActiveState,AllowedCPUs,InvocationID,MainPID,MemoryMax,MemorySwapMax")
            assert watcher["ActiveState"]=="active" and watcher["AllowedCPUs"]=="27"
            assert watcher["MemoryMax"]==str(2<<30) and watcher["MemorySwapMax"]=="0" and int(watcher["MainPID"])>0
            receipt=seal(STATE/"terminal-watcher.json",{
                "schema":"foundation-epoch296-hourly-terminal-watcher-v1",
                "unit":WATCHER,"watcher":watcher,"artifact":collector,"collector":collector,
                "registration":registration,"publication_authorized":False})
            print(json.dumps({"registration":registration,"watcher":receipt}),flush=True)
        except BaseException:
            if started:
                run("systemctl","stop",UNIT)
                assert props(UNIT,"MainPID,ControlGroup,Job")=={"MainPID":"0","ControlGroup":"","Job":""}
            if timer and props(WATCHER,"ActiveState")["ActiveState"]!="active":
                run("systemctl","stop",GUARD+".timer")
                split.wait(split.guard_drained,25,"guard drain incomplete")
            raise


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--retry"])
    launch(retry=bool(sys.argv[1:]))
