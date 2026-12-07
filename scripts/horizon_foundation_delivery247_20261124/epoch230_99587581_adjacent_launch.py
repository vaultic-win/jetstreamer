"""Launch the exact admitted epoch 230 split-storage replay."""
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
FIXTURE = BASE / "horizon230-99587581-adjacent-fixture-tools-v1/fixture_support.py"
PHYSICAL = {6, 11, 70, 75, *range(56, 64), *range(120, 128)}
CHECKPOINTS = {
    "99587581": (99_579_783, 192, 128, "3a0daa518ed9282d0e00498ef86531eada089ea522708641b571eac9d9cbfb26"),
    "99595323": (99_587_582, 144, 96, None),
    "99603083": (99_595_324, 144, 96, None),
    "99610874": (99_603_084, 144, 96, None),
    "99618434": (99_603_084, 320, 256, "de4a91386625e8c51f1475b78eb36f31f5171585e2401182be7a563a2b573a3f"),
    "99625903": (99_603_084, 448, 384, None),
}


def launch(checkpoint="99587581"):
    assert os.geteuid() == 0 and __debug__
    mode = "adjacent"
    if checkpoint in {"99610874-trace", "99610874-repair", "99610874-cold-cursor-retry",
                      "99610874-scratch-retry", "99610874-scratch-retry-v4", "99618434-retained", "99625903-retained"}:
        checkpoint, mode = checkpoint.split("-", 1)
    retained = mode == "retained"
    assert checkpoint not in {"99618434", "99625903"} or retained
    first_slot, producer_gib, scratch_gib, expected_profile = CHECKPOINTS[checkpoint]
    schema_suffix = "" if mode == "adjacent" else f"-{mode}"
    version = {"cold-cursor-retry": "v2", "scratch-retry": "v3", "scratch-retry-v4": "v4"}.get(mode, "v1")
    namespace_mode = "scratch-retry" if mode == "scratch-retry-v4" else mode
    home_gib = 10 if checkpoint == "99625903" else 3 if schema_suffix and not retained else 8
    if mode == "scratch-retry":
        producer_gib, scratch_gib = 160, 112
    if mode == "scratch-retry-v4":
        producer_gib, scratch_gib, home_gib = 192, 144, 4
    suffix = f"{namespace_mode}-split-{version}" if schema_suffix and not retained else "split-v1"
    route = "retained" if retained else "adjacent"
    STATE = BASE / f"horizon230-{checkpoint}-{namespace_mode}-runtime-{version}"
    RELEASE = BASE / f"horizon230-{checkpoint}-{namespace_mode}-fleet-{version}/acceptance.json"
    UNIT = f"horizon-qualify-230-{route}-{checkpoint}-{suffix}.service"
    GUARD = f"horizon-230-{namespace_mode}-{checkpoint}-protective-{version}"
    WATCHER = f"epoch230-{namespace_mode}-{checkpoint}-terminal-{version}.service"
    ROOT = Path(f"/home/ubuntu/.jetstreamer-private/qualification-230-{route}-{checkpoint}-{suffix}")
    os.umask(0o077)
    ops = runpy.run_path(str(HELPER))
    ref, bound, props, run, seal, cpus = (ops[key] for key in ("ref","bound","props","run","seal","cpus"))
    assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    release_ref = ref(RELEASE)
    release = bound(release_ref)
    assert release["schema"] == f"foundation-epoch230-{checkpoint}{schema_suffix}-fleet-release-v1"
    assert release["launcher230"] == ref(Path(__file__)) and release["publication_authorized"] is False
    proof = bound(release["qualification"])
    assert proof["same_cutoff_equivalent"] and proof["admission_issued"] is False
    for key in ("roster","fleet","collector"):
        assert proof[key] == release[key] == ref(release[key]["path"])
    profile_ref = ref(STATE / "profile.json")
    preflight = ref(STATE / ("exact-namespace-preflight.json" if retained else "preflight.json"))
    assert profile_ref == release["profile"]
    if expected_profile is not None:
        assert profile_ref["sha256"] == expected_profile
    assert proof["profile"] == ref(proof["profile"]["path"])
    assert proof["profile"]["sha256"] == profile_ref["sha256"]
    assert preflight == release["preflight"]
    profile = bound(profile_ref)
    for key in ("node","worker","guard","runner","issuer","checkpoint_names"):
        assert ref(profile[key]["path"]) == profile[key]
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    assert profile["producer_memory_bytes"] == producer_gib << 30
    assert profile["scratch_tmpfs_noswap_bytes"] == scratch_gib << 30
    if mode == "scratch-retry-v4" or retained:
        assert profile["home_tree_cap_bytes"] == home_gib << 30
    assert profile["terminal_unit"] == WATCHER and profile["guard_unit"] == GUARD + ".service"
    assert profile["final_namespace_qualified"] and profile["publication_authorized"] is False
    fixture_path = FIXTURE
    fixture_ref = {"path": str(FIXTURE), "sha256": "5bc5d019a95111586176191cc445cf43e527d57cd22b51a0a2b3a6f509999724"}
    if mode == "trace":
        assert profile["environment"]["JETSTREAMER_HISTORICAL_TRACE"] == "1"
    if retained:
        parent = bound(profile["parent_acceptance"])
        assert parent["manager"] == {"ActiveState":"inactive","ControlGroup":"","ExecMainStatus":"0",
            "MainPID":"0","Result":"success"}
        assert profile["node"] == parent["node"] and profile["worker"] == parent["worker"]
        assert len(profile["readonly_bindings"]) == 5
        assert profile["exact_namespace"] == preflight
    if namespace_mode in {"repair", "cold-cursor-retry", "scratch-retry"}:
        parent = bound(profile["parent_acceptance"])
        assert parent["producer_drained"] and parent["build_result"] == "success"
        assert profile["node"] == parent["node"] and profile["worker"] == parent["worker"]
        assert len(profile["readonly_bindings"]) == 5
    if retained:
        fixture_ref = bound(profile["fixture_fit"])["fixture_assets"]["fixture_support.py"]
        fixture_path = BASE / f"horizon230-{checkpoint}-retained-guard-tools-v1/fixture_support.py"
    elif schema_suffix:
        fixture_ref = bound(profile["fixture_fit"])["fixture_assets"]["fixture_support.py"]
        fixture_release = "v2" if mode == "repair" else version
        fixture_path = BASE / f"horizon230-99610874-{namespace_mode}-fixture-tools-{fixture_release}/fixture_support.py"
    assert ref(fixture_path) == fixture_ref
    spec = importlib.util.spec_from_file_location("split_launch", fixture_path)
    split = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(split)
    split.STATE, split.GUARD, split.UNIT, split.ROOT = STATE, GUARD, UNIT, ROOT
    split.SCRATCH = scratch_gib << 30
    split.HOME = home_gib << 30
    issuer = split.load_issuer(profile)
    cadence = ops["CADENCE"]
    binding_command = props(cadence,"ExecStart")["ExecStart"]
    assert release["binding"]["path"] + " run" in binding_command
    directory = BASE / f"horizon262-foundation-roster-230-{checkpoint}-launch-{time.time_ns()}"
    roster_ref = json.loads(run(release["roster"]["path"],str(directory),f"--adjacent230-{checkpoint}{schema_suffix}-split-quote",timeout=75))
    assert roster_ref == ref(directory / "roster.json")
    roster = bound(roster_ref)
    cap = roster["capacity"]
    scope = roster["focused_230_quote"]
    assert roster["schema"] == f"foundation-epoch230-{checkpoint}{schema_suffix}-split-replay-roster-binding-v1"
    assert scope["preflight"] == preflight and set(scope["exclusive_online_cpus"]) == PHYSICAL
    assert cap["candidate_total_memory_bytes"] == (producer_gib + 3) << 30
    assert cap["candidate_disk_bytes"] == (home_gib << 30) + (128 << 20)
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
        aux={
            "epoch231-99919374-retained-repair-terminal-v1.service": (
                BASE/"horizon231-99919374-retained-repair-runtime-v1/terminal-watcher.json","watcher","9",2<<30),
            "qa-227-checkpoint-98193743-controller-v1.service": (
                BASE/"horizon227-checkpoint-98193743-production-v1/controller-launch.json","owner","8",512<<20),
            "qa-227-checkpoint-98201772-controller-v1.service": (
                BASE/"horizon227-checkpoint-98201772-production-v1/controller-launch.json","owner","8",512<<20),
            "epoch296-retained-128245311-split-terminal-v1.service": (
                BASE/"horizon296-128245311-retained-split-v1/terminal-watcher.json","watcher","27",2<<30),
            "epoch266-window-115107409-retained-terminal-v1.service":(
                BASE/"horizon266-window-115063170-115107409-retained-runtime-v1/terminal-watcher-live.json","watcher","15",1<<30),
        }
        if retained:
            controller = "qa-227-checkpoint-98225281-controller-v1.service"
            aux[controller] = (BASE/"horizon227-checkpoint-98225281-production-v1/controller-launch.json",
                               "owner", "8", 512 << 20)
            verifier_227 = "qa-foundation-227-98225281-private-verification-v1.service"
            if verifier_227 in live - owners.keys():
                directory = BASE/"horizon227-checkpoint-98225281-production-v1/verification-run-v1"
                launched = bound(ref(directory/"launch.json"))
                booking = bound(launched["admission"])
                assert booking["publication_authorized"] is False
                assert booking["cpus"] == [40,41,42,43] and booking["ram_bytes"] == 8 << 30
                aux[verifier_227] = (directory/"launch.json", "owner", "40-43", 8 << 30)
        verifier = "qa-foundation-296-128229757-adjacent-private-verification-v1.service"
        if verifier in live - owners.keys():
            directory = BASE / "horizon296-codec-window-128229757-adjacent-v1/verification-run-v1"
            receipt = bound(ref(directory / "launch.json"))
            assert receipt["admission"] == ref(directory / "admission.json")
            assert receipt["owner"]["ControlGroup"] == f"/system.slice/{verifier}"
            booking = bound(receipt["admission"])
            assert booking["schema"] == "foundation-epoch296-128229757-adjacent-private-verification-admission-v1"
            assert booking["publication_authorized"] is False and booking["cpus"] == [32, 33, 34, 35]
            assert booking["ram_bytes"] == 8 << 30 and booking["disk_bytes"] == 64 << 20
            aux[verifier] = (directory / "launch.json", "owner", "32-35", booking["ram_bytes"])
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
        assert not ROOT.exists() and not (STATE/"cadence-registration.json").exists()
        assert release_ref==ref(RELEASE)

        floor=cap["guard_floor_bytes"]
        fit=seal(STATE/"launch-fit.json",{"roster":roster_ref,"support":support,"margins":margins,
            "publication_authorized":False})
        admission=seal(STATE/"admission.json",{
            "schema":"foundation-epoch230-focused-admission-v1","epoch":230,"admitted":True,
            "profile":profile_ref,"preflight":preflight,"bootstrap_custody":profile["bootstrap_custody"],
            "first_slot":first_slot,"first_recorded_slot":first_slot,"last_slot":int(checkpoint),
            "minimum_free_bytes":floor,"roster":roster_ref,"fit":fit,"publication_authorized":False})
        for name, permission in (("startup",0o755),("guard-receipts",0o700),("tokens",0o700)):
            path=STATE/name
            path.mkdir(mode=permission)
            path.chmod(permission)
        ROOT.mkdir(mode=0o700)
        os.chown(ROOT,1000,1000)
        for leaf in ("ledger","output","scratch","receipts","state","input","ledger/compact-indexes","ledger/compact-indexes/230"):
            path=ROOT/leaf
            path.mkdir(mode=0o700)
            os.chown(path,1000,1000)
        for row in profile["readonly_bindings"]:
            path=Path(row["destination"])
            assert path.is_relative_to(ROOT)
            if retained and row.get("kind") == "historical-worker":
                assert path == ROOT/"ledger/historical-worker" and row["path"] == profile["worker"]["path"]
            else:
                assert path.name == Path(row["path"]).name
            path.touch(mode=0o444,exist_ok=False)
        plan=split.document(STATE/"runner-plan.json",{
            "schema":(f"foundation-epoch230-retained-{checkpoint}-split-startup-v1" if retained else
                      f"foundation-epoch230-adjacent-{checkpoint}-startup-v1"),"unit":UNIT,"run_root":str(ROOT),
            "startup_seconds":90,"argv":profile["argv"],"node_sha256":profile["node"]["sha256"],
            "minimum_free_bytes":floor,"guard_plan_path":str(STATE/"guard-plan.json"),
            "guard_sha256":profile["guard"]["sha256"],"release_root":str(STATE/"startup"),
        },0o444)
        settings=[item for item in split.startup_settings(profile) if item!="--property=AllowedCPUs=56"]
        settings.extend("--property="+item for item in ("AllowedCPUs=56-63","CPUAffinity=56-63",f"MemoryMax={producer_gib}G",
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
                "--property=AllowedCPUs=6","--property=MemoryMax=1G","--property=MemorySwapMax=0",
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
                "schema":f"foundation-epoch230-{checkpoint}-split-guard-release-fit-v1",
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
                "kind":(f"epoch230-private-retained-{checkpoint}-split-window" if retained else
                        f"epoch230-private-adjacent-{checkpoint}{schema_suffix}-split-window"),"epoch":230,"unit":UNIT,
                "invocation_id":iid,"main_pid":pid,"run_root":str(ROOT),"node_path":profile["node"]["path"],
                "worker":profile["worker"],"bootstrap_custody":profile["bootstrap_custody"],
                "profile":profile_ref,"admission":admission,"guard_plan":guard,"active_guard":sample,
                "launch_token":token,"guard_release_fit":released,"runner_plan":plan,"evidence":{"units":[unit_evidence]},
                "launched":True,"canonical_epoch_publication_authorized":False,
                "remote_mutations":False,"r2_mutations":False})
            collector=release["collector"]
            run("systemd-run","--quiet","--service-type=exec","--unit="+WATCHER,
                "--property=AllowedCPUs=11","--property=CPUAffinity=11","--property=MemoryMax=2G",
                "--property=MemorySwapMax=0","--property=RuntimeMaxSec=21750",
                "--property=ProtectSystem=strict","--property=ProtectHome=read-only",
                "--property=PrivateNetwork=yes","--property=NoNewPrivileges=yes",
                f"--property=ReadWritePaths={STATE}","--",collector["path"],
                f"monitor-hourly230-{checkpoint}-{mode}-terminal",registration["sha256"])
            watcher=props(WATCHER,"ActiveState,AllowedCPUs,InvocationID,MainPID,MemoryMax,MemorySwapMax")
            assert watcher["ActiveState"]=="active" and watcher["AllowedCPUs"]=="11"
            assert watcher["MemoryMax"]==str(2<<30) and watcher["MemorySwapMax"]=="0" and int(watcher["MainPID"])>0
            receipt=seal(STATE/"terminal-watcher.json",{
                "schema":"foundation-epoch230-hourly-terminal-watcher-v1",
                "unit":WATCHER,"watcher":watcher,"artifact":collector,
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
    assert len(sys.argv) in (1, 2)
    launch(*sys.argv[1:])
