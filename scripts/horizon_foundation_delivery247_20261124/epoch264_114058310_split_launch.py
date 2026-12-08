"""Launch the exact admitted epoch 264 split-storage replay."""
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
PHYSICAL = {*range(40, 46), *range(104, 110)}
FIRST, RECORDED, LAST = 114_047_033, 114_048_000, 114_058_310
PRODUCER_GIB, SCRATCH_GIB = 192, 96
HOME_BYTES = (12 << 30) + (128 << 20)
RECEIPT_BYTES = 128 << 20


def launch(version, *, adjacent=False, retained_last=None):
    assert retained_last in (None, 114_072_666, 114_079_612)
    retained = retained_last is not None
    assert not (adjacent and retained)
    oom_retry = retained_last == 114_079_612 and version == "v2"
    assert not (adjacent or retained) or version == "v1" or oom_retry
    retry = version != "v1"
    first, recorded, last = (114_058_311, 114_058_311, 114_065_309) if adjacent else (FIRST, RECORDED, LAST)
    producer_gib, scratch_gib, home_bytes = {
        "v1": (PRODUCER_GIB, SCRATCH_GIB, HOME_BYTES),
        "v2": (PRODUCER_GIB, SCRATCH_GIB, HOME_BYTES),
        "v3": (352, 256, 24 << 30),
        "v4": (480, 384, 20 << 30),
    }[version]
    if retained:
        first, recorded, last = 114_058_311, 114_058_311, retained_last
        producer_gib, scratch_gib, home_bytes = (416, 320, 8 << 30) if oom_retry else (320, 288, 8 << 30)
    elif adjacent:
        producer_gib, scratch_gib, home_bytes = 400, 384, 10 << 30
    split_name = f"{last}-{'retained-' if retained else ''}split"
    state = BASE / f"horizon264-{split_name}-{version}"
    release_path = BASE / f"horizon264-{split_name}-fleet-{version}/acceptance.json"
    unit = f"horizon-qualify-264-{split_name}-{version}.service"
    guard_unit = f"horizon-264-{split_name}-protective-{version}"
    watcher = f"epoch264-{split_name}-terminal-{version}.service"
    root = Path(f"/home/ubuntu/.jetstreamer-private/qualification-264-{split_name}-{version}")
    monitor = f"monitor-hourly264-{last}-split-terminal"
    if retry:
        monitor += f"-{version}"
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    ops = runpy.run_path(str(HELPER))
    ref, bound, props, run, seal, cpus = (ops[key] for key in ("ref","bound","props","run","seal","cpus"))
    assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    release_ref = ref(release_path)
    release = bound(release_ref)
    assert release["schema"] == f"foundation-epoch264-{split_name}-fleet-release-v1"
    assert release["launcher"] == ref(Path(__file__)) and release["publication_authorized"] is False
    proof = bound(release["qualification"])
    assert proof["same_cutoff_equivalent"] and proof["admission_issued"] is False
    for key in ("roster","fleet","collector"):
        assert proof[key] == release[key] == ref(release[key]["path"])
    profile_ref = ref(state / "profile.json")
    preflight = ref(state / "preflight.json")
    assert profile_ref == release["profile"]
    if not retry and not (adjacent or retained):
        assert profile_ref["sha256"] == "825974f986f50ea5576ffe346e187dc69f7ad996e3254070082ab4578be5ec18"
        assert preflight["sha256"] == "23c7e609abed46f85bf3466889cb8cddae629033373867391b322ddc571b6759"
    assert proof["profile"] == release["profile"] and proof["preflight"] == release["preflight"] == preflight
    profile = bound(profile_ref)
    if oom_retry:
        previous_state = BASE / "horizon264-114079612-retained-split-v1"
        terminal_ref = ref(previous_state / "terminal.json")
        terminal = bound(terminal_ref)
        exit_ref = ref(previous_state / "exit/pid1-exit.json")
        exit = bound(exit_ref)
        assert profile["oom_predecessor"] == bound(preflight)["oom_predecessor"] == terminal_ref
        assert terminal["pid1_exit"] == exit_ref and terminal["producer"] == exit["properties"]
        assert terminal["invocation_id"] == exit["producer_invocation"] == "db160f76284043629a03d42d3bff3784"
        assert (exit["properties"]["Result"], exit["properties"]["ExecMainCode"], exit["properties"]["ExecMainStatus"]) == (
            "oom-kill", "2", "9")
        assert terminal["state"] == "failed-needs-repair" and terminal["private_output"] is None
        assert terminal["producer_drained"] and terminal["guard_drained"] and not terminal["publication_authorized"]
        assert props(terminal["unit"], "ActiveState,InvocationID,MainPID,ControlGroup,Job,Result") == {
            "ActiveState": "failed", "InvocationID": terminal["invocation_id"], "MainPID": "0",
            "ControlGroup": "", "Job": "", "Result": "oom-kill",
        }
        assert props(terminal["timer"]["Id"], "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    elif retry:
        previous_state = BASE / "horizon264-114058310-split-v1"
        preparation = ref(previous_state / "recorder-repair-preparation.json")
        repaired = bound(preparation)
        assert profile["recorder_repair"] == preparation == bound(preflight)["recorder_repair"]
        assert repaired["candidate_default_feature_node"] == profile["node"]
        assert repaired["prior_terminal"] == ref(previous_state / "terminal.json")
        terminal = bound(repaired["prior_terminal"])
        assert terminal["state"] == "failed-needs-repair" and terminal["producer_drained"] and terminal["guard_drained"]
    for key in ("node", "worker", "guard", "runner", "issuer", "checkpoint_names"):
        assert ref(profile[key]["path"]) == profile[key]
    assert (profile["unit"], profile["run_root"], profile["first_slot"], profile["last_slot"]) == (
        unit, str(root), first, last)
    assert profile["producer_memory_bytes"] == producer_gib << 30
    assert profile["scratch_tmpfs_noswap_bytes"] == scratch_gib << 30
    assert profile["home_tree_cap_bytes"] == home_bytes and profile["external_home_reserve_bytes"] == RECEIPT_BYTES
    assert profile["terminal_unit"] == watcher and profile["guard_unit"] == guard_unit + ".service"
    assert profile["native_cli_qualified"] and not profile["replay_admitted"] and not profile["publication_authorized"]
    assert len(profile["readonly_bindings"]) == (7 if adjacent or retained else 4)
    fixture_ref = release["fixture_support"]
    fixture_path = Path(fixture_ref["path"])
    fixture_version = "v4" if retained_last == 114_072_666 else version
    fixture_assets = f"horizon264-{split_name}-fixture-tools-{fixture_version}"
    assert fixture_path == BASE / fixture_assets / "fixture_support.py"
    assert ref(fixture_path) == fixture_ref
    spec = importlib.util.spec_from_file_location("split_launch", fixture_path)
    split = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(split)
    split.STATE, split.GUARD, split.UNIT, split.ROOT = state, guard_unit, unit, root
    split.SCRATCH = scratch_gib << 30
    split.HOME = home_bytes
    issuer = split.load_issuer(profile)
    cadence = ops["CADENCE"]
    binding_command = props(cadence,"ExecStart")["ExecStart"]
    assert release["cadence_entry"]["path"] + " run" in binding_command
    assert ref(release["cadence_entry"]["path"]) == release["cadence_entry"]
    directory = BASE / f"horizon262-foundation-roster-264-{last}-launch-{time.time_ns()}"
    if oom_retry:
        quote_flag = "--checkpoint264-114079612-retained-oom-retry-quote"
    elif retained:
        quote_flag = f"--checkpoint264-{last}-retained-split-quote"
    elif adjacent:
        quote_flag = f"--checkpoint264-{last}-split-quote"
    else:
        quote_flag = {
            "v1": "--checkpoint264-114058310-split-quote",
            "v2": "--checkpoint264-114058310-split-retry-quote",
            "v3": "--checkpoint264-114058310-split-larger-quote",
            "v4": "--checkpoint264-114058310-split-384-quote",
        }[version]
    roster_ref = json.loads(run(release["roster"]["path"],str(directory),quote_flag,timeout=75))
    assert roster_ref == ref(directory / "roster.json")
    roster = bound(roster_ref)
    cap = roster["capacity"]
    scope = roster["focused_264_quote"]
    assert roster["schema"] == f"foundation-epoch264-{last}-split-roster-binding-v1"
    assert scope["preflight"] == preflight and set(scope["exclusive_online_cpus"]) == PHYSICAL
    assert cap["candidate_total_memory_bytes"] == (producer_gib + 3) << 30
    assert cap["candidate_disk_bytes"] == home_bytes + RECEIPT_BYTES
    assert cap["fits"]
    if retained and cap["protected_226_suffix_state"] == "outside-quote":
        assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in (
            "active_delivery_226_claim", "active_suffix_226_registration", "active_assembly_226_registration",
            "active_verification_226_launch", "active_holding_226_launch",
        ))
        inventory = bound(roster["fleet"], sealed=False)
        assert (inventory["first_epoch"], inventory["last_epoch"]) == (201, 300)
        [pair] = [entry for entry in inventory["inventory"]["entries"] if entry["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
    else:
        assert cap["protected_226_suffix_state"] == "verified-closed"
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
        if oom_retry:
            for key in ("epoch229_home_scratch_supervisor", "epoch229_scratch96_supervisor"):
                if not (supervisor := roster.get(key)):
                    continue
                name = supervisor["Id"]
                actor = props(name)
                assert actor == {field: supervisor[field] for field in actor}, name
                assert actor["ActiveState"] == "active"
                owners[name] = actor
        guards={}
        for row in roster["periodic_guards"].values():
            assert props(row["timer"],"ActiveState,InvocationID,Unit")=={
                "ActiveState":"active","InvocationID":row["timer_invocation_id"],"Unit":row["unit"]}
            guards[row["unit"]]=props(row["unit"],"AllowedCPUs")
        live={line.split()[0] for line in run("systemctl","list-units","--type=service",
            "--state=running,activating","--no-legend","--plain","--no-pager").splitlines()
            if line.startswith(("horizon-","epoch","foundation-","qa-","archive-","jetstreamer-","gent-foundation"))}
        controller = "qa-227-checkpoint-98201772-controller-v1.service"
        aux = {
            "qa-227-checkpoint-98209556-controller-v1.service": (
                BASE / "horizon227-checkpoint-98209556-production-v1/controller-launch.json",
                "owner", "8", 512 << 20),
            "epoch296-retained-128258593-split-terminal-v1.service": (
                BASE / "horizon296-128258593-retained-split-v1/terminal-watcher.json",
                "watcher", "27", 2 << 30),
            controller: (
                BASE/"horizon227-checkpoint-98201772-production-v1/controller-launch.json",
                "owner", "8", 512<<20),

            "epoch231-99934488-retained-terminal-v1.service": (
                BASE / "horizon231-99934488-retained-runtime-v1/terminal-watcher.json",
                "watcher", "9", 2 << 30),
            "epoch231-99919374-retained-repair-terminal-v1.service": (
                BASE/"horizon231-99919374-retained-repair-runtime-v1/terminal-watcher.json","watcher","9",2<<30),
            "qa-227-checkpoint-98193743-controller-v1.service": (
                BASE/"horizon227-checkpoint-98193743-production-v1/controller-launch.json","owner","8",512<<20),
            "epoch266-window-115107409-retained-terminal-v1.service":(
                BASE/"horizon266-window-115063170-115107409-retained-runtime-v1/terminal-watcher-live.json","watcher","15",1<<30),
        }
        if oom_retry:
            controller227 = "qa-227-checkpoint-98233224-retained-controller-v1.service"
            aux[controller227] = (
                BASE / "horizon227-checkpoint-98233224-retained-production-v1/controller-launch.json",
                "owner", "8", 512 << 20,
            )
        verifiers = (
            ("qa-foundation-230-99618434-retained-private-verification-v1.service",
             "horizon230-99618434-retained-runtime-v1/verification-run-v1",
             "foundation-epoch230-99618434-retained-private-verification-admission-v1"),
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
            recorded_owner = bound(receipt)[key]
            assert (actor["InvocationID"], actor["MainPID"]) == (
                recorded_owner["InvocationID"], recorded_owner["MainPID"])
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
        fs=os.statvfs(root.parent)
        margins={
            "home":min(cap["available_disk_bytes"],fs.f_bavail*fs.f_frsize)-cap["required_disk_bytes"]-extra_disk,
            "hard_ram":cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-extra_ram,
            "live_ram":cap["available_memory_bytes"]-cap["required_remaining_memory_bytes"]-extra_ram,
        }
        assert min(margins.values())>=0 and root.parent.stat().st_dev==roster["filesystem_device"],margins
        for name in (unit, watcher, guard_unit+".service", guard_unit+".timer"):
            assert props(name,"ActiveState,LoadState,Job")=={"ActiveState":"inactive","LoadState":"not-found","Job":""}
        assert not root.exists() and not (state/"cadence-registration.json").exists()
        assert release_ref==ref(release_path)

        assert type(recorded) is int and first <= recorded <= last
        floor=cap["checkpoint_264_worker_guard_floor_bytes"] if oom_retry else cap["guard_floor_bytes"]
        fit=seal(state/"launch-fit.json",{"roster":roster_ref,"support":support,"margins":margins,
            "publication_authorized":False})
        admission=seal(state/"admission.json",{
            "schema":"foundation-epoch264-focused-admission-v1","epoch":264,"admitted":True,
            "profile":profile_ref,"preflight":preflight,"bootstrap_custody":profile["bootstrap_custody"],
            "first_slot":first,"first_recorded_slot":recorded,"last_slot":last,
            "minimum_free_bytes":floor,"roster":roster_ref,"fit":fit,"publication_authorized":False})
        for name, permission in (("startup",0o755),("guard-receipts",0o700),("tokens",0o700)):
            path=state/name
            path.mkdir(mode=permission)
            path.chmod(permission)
        root.mkdir(mode=0o700)
        os.chown(root,1000,1000)
        for leaf in ("ledger", "output", "scratch", "receipts", "state", "input", "index"):
            path=root/leaf
            path.mkdir(mode=0o700)
            os.chown(path,1000,1000)
        if adjacent or retained:
            cache = root / "ledger" / "compact-indexes"
            for directory in (cache, cache / "263", cache / "264"):
                directory.mkdir(mode=0o700)
                os.chown(directory, 1000, 1000)
        for row in profile["readonly_bindings"]:
            path=Path(row["destination"])
            assert path.is_relative_to(root) and path.parent.is_dir()
            path.touch(mode=0o444,exist_ok=False)
        plan=split.document(state/"runner-plan.json",{
            "schema":f"foundation-epoch264-{split_name}-startup-v1","unit":unit,"run_root":str(root),
            "startup_seconds":90,"argv":profile["argv"],"node_sha256":profile["node"]["sha256"],
            "minimum_free_bytes":floor,"guard_plan_path":str(state/"guard-plan.json"),
            "guard_sha256":profile["guard"]["sha256"],"release_root":str(state/"startup"),
        },0o444)
        settings=[item for item in split.startup_settings(profile) if item!="--property=AllowedCPUs=40"]
        settings.extend("--property="+item for item in ("AllowedCPUs=40-43","CPUAffinity=40-43",f"MemoryMax={producer_gib}G",
            "RuntimeMaxSec=21600","TasksMax=512","Restart=no","KillMode=control-group","OOMPolicy=kill",
            "TimeoutStopSec=60","LimitCORE=0","PrivateTmp=yes","ProtectControlGroups=yes",
            "CapabilityBoundingSet=",f"ReadOnlyPaths={root}/index"))
        settings.extend(f"--property=BindReadOnlyPaths={row['path']}:{row['destination']}" for row in profile["readonly_bindings"])
        settings.extend(f"--setenv={key}={value}" for key,value in profile["environment"].items())
        settings.append("--property=UnsetEnvironment=HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY "
                        "JETSTREAMER_ROOT_COHORT_RESUME_RUN JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR JETSTREAMER_LOAD_FROM_DIR")
        started=False
        timer=False
        try:
            run("systemd-run","--quiet","--unit="+unit,*settings,"--","/usr/bin/python3","-IB",
                profile["runner"]["path"],plan["path"],plan["sha256"])
            started=True
            split.wait((root/"receipts/startup-ready.json").is_file,15,"split startup readiness missing")
            identity=issuer.producer_identity(unit)
            iid,pid=identity["producer_invocation_id"],identity["main_pid"]
            proc=Path("/proc")/str(pid)
            mounts={row.split()[4]:row.split()[5].split(",") for row in (proc/"mountinfo").read_text().splitlines()}
            for row in profile["readonly_bindings"]:
                path=row["destination"]
                stamp=(proc/"root"/path.lstrip("/")).stat()
                assert "ro" in mounts[path] and "rw" not in mounts[path]
                assert (stamp.st_dev,stamp.st_ino,stamp.st_size)==(row["device"],row["inode"],row["size"])
            guard=split.guard_plan(proc,identity,floor)
            release_dir=state/"startup"/iid
            release_dir.mkdir(mode=0o755)
            release_dir.chmod(0o755)
            run("systemd-run","--quiet","--unit="+guard_unit,"--on-active=150ms","--on-unit-inactive=8s",
                "--timer-property=AccuracySec=100ms","--property=Type=oneshot",
                "--property=AllowedCPUs=44","--property=MemoryMax=1G","--property=MemorySwapMax=0",
                "--property=RuntimeMaxSec=20","--property=StartLimitIntervalSec=0",
                profile["guard"]["path"],guard["path"],"--plan-sha256",guard["sha256"],
                "--self-sha256",profile["guard"]["sha256"])
            timer=True
            startup=issuer.issue(guard,profile["guard"],profile["runner"],plan,guard_unit+".timer",state/"startup")
            assert startup["producer"]==identity
            start_ref=seal(state/"startup-release.json",startup)
            token_dir=state/"tokens"/iid
            token_dir.mkdir(mode=0o700)
            token=seal(token_dir/"guard-admission.json",{
                "unit":unit,"invocation_id":iid,"guard_plan":guard,"admission":admission,
                "guard_timer_invocation":startup["timer"]["InvocationID"],"publication_authorized":False})
            released=seal(state/"guard-release-fit.json",{
                "schema":f"foundation-epoch264-{last}-split-guard-release-fit-v1",
                "invocation_id":iid,"roster":roster_ref,"guard_plan":guard,"fit":fit,
                "startup_release":start_ref,"publication_authorized":False})
            active=split.wait(lambda:split.worker_sample(iid,guard,issuer,profile),65,
                              "live guard did not observe the exact historical worker")
            observed=bound(active)
            sample=ref(state/"guard-receipts"/f"sample-{observed['guard_invocation_id']}.json")
            assert sample["sha256"]==active["sha256"]
            assert (proc/"cmdline").read_bytes()==b"".join(os.fsencode(arg)+b"\0" for arg in profile["argv"])
            manager=props(unit,"ActiveState,SubState,LoadState,InvocationID,MainPID,NRestarts,Result")
            assert manager=={"ActiveState":"active","SubState":"running","LoadState":"loaded",
                             "InvocationID":iid,"MainPID":str(pid),"NRestarts":"0","Result":"success"}
            unit_evidence={"unit":unit,"main_pid":pid,"invocation_id":iid,"restarts":0,
                           "active_state":manager["ActiveState"],"sub_state":manager["SubState"],
                           "load_state":manager["LoadState"],"result":manager["Result"]}
            registration=seal(state/"cadence-registration.json",{
                "schema":"jetstreamer-historical-performance-launch-receipt-v1",
                "kind":f"epoch264-private-{last}-split-window","epoch":264,"unit":unit,
                "invocation_id":iid,"main_pid":pid,"run_root":str(root),"node_path":profile["node"]["path"],
                "worker":profile["worker"],"bootstrap_custody":profile["bootstrap_custody"],
                "profile":profile_ref,"admission":admission,"guard_plan":guard,"active_guard":sample,
                "launch_token":token,"guard_release_fit":released,"runner_plan":plan,"evidence":{"units":[unit_evidence]},
                "launched":True,"canonical_epoch_publication_authorized":False,
                "remote_mutations":False,"r2_mutations":False})
            collector=release["collector"]
            run("systemd-run","--quiet","--service-type=exec","--unit="+watcher,
                "--property=AllowedCPUs=45","--property=CPUAffinity=45","--property=MemoryMax=2G",
                "--property=MemorySwapMax=0","--property=RuntimeMaxSec=21750",
                "--property=ProtectSystem=strict","--property=ProtectHome=read-only",
                "--property=PrivateNetwork=yes","--property=NoNewPrivileges=yes",
                f"--property=ReadWritePaths={state}","--",collector["path"],
                monitor,registration["sha256"])
            watcher_state=props(watcher,"ActiveState,AllowedCPUs,InvocationID,MainPID,MemoryMax,MemorySwapMax")
            assert watcher_state["ActiveState"]=="active" and watcher_state["AllowedCPUs"]=="45"
            assert watcher_state["MemoryMax"]==str(2<<30) and watcher_state["MemorySwapMax"]=="0" and int(watcher_state["MainPID"])>0
            receipt=seal(state/"terminal-watcher.json",{
                "schema":"foundation-epoch264-hourly-terminal-watcher-v1",
                "unit":watcher,"watcher":watcher_state,"artifact":collector,"collector":collector,
                "registration":registration,"publication_authorized":False})
            print(json.dumps({"registration":registration,"watcher":receipt}),flush=True)
        except BaseException:
            if started:
                run("systemctl","stop",unit)
                assert props(unit,"MainPID,ControlGroup,Job")=={"MainPID":"0","ControlGroup":"","Job":""}
            if timer and props(watcher,"ActiveState")["ActiveState"]!="active":
                run("systemctl","stop",guard_unit+".timer")
                split.wait(split.guard_drained,25,"guard drain incomplete")
            raise


if __name__ == "__main__":
    versions = {(): "v1", ("--recorder-retry",): "v2", ("--larger-scratch",): "v3", ("--scratch-384",): "v4"}
    args = tuple(sys.argv[1:])
    if args == ("--adjacent-114065309",):
        launch("v1", adjacent=True)
    elif args == ("--retained-114072666",):
        launch("v1", retained_last=114_072_666)
    elif args == ("--retained-114079612",):
        launch("v1", retained_last=114_079_612)
    elif args == ("--retained-114079612-oom-retry",):
        launch("v2", retained_last=114_079_612)
    else:
        assert args in versions
        launch(versions[args])
