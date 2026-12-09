"""Admit the pinned epoch 212 bootstrap on the Foundation filesystem."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time

base=Path("/var/lib/jetstreamer")
state=Path(__file__).resolve().parent
assert os.geteuid()==0 and __debug__
os.umask(0o077)
helper=base/"horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
ops=runpy.run_path(str(helper))
ref,bound,props,run,seal,cpus=(ops[name] for name in ("ref","bound","props","run","seal","cpus"))
assert ref(helper)["sha256"]=="31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
assert sys.argv[1:] in (["quote"],["admit"])
quote_only=sys.argv[1]=="quote"
source=ref(base/"horizon212-91642648-prospective-source-v1/prepared.json")
assert source["sha256"]=="79a64fe8caf32ea9f61a8cf76832a5800b419de61fb6eb2a37544c198cf48080"
scope=bound(source)
assert scope["schema"]=="foundation-epoch212-91642648-prospective-source-v1"
assert scope["publication_authorized"] is scope["intake_admitted"] is False

proof = scope["metadata"]
metadata = bound(proof)
assert metadata["bootstrap"] == scope["bootstrap"]
bootstrap = scope["bootstrap"]
assert (bootstrap["generation"], bootstrap["size"]) == ("1629232349262936", 8_615_654_334)
identity = bootstrap | {"crc32c": bootstrap["crc32c_hash"], "md5Hash": bootstrap["md5_hash"]}
assert identity["storage_url"] == f"gs://{identity['bucket']}/{identity['name']}#{identity['generation']}"
prior_ref = scope["terminal_predecessor"]
terminal = bound(prior_ref)
boundary = bound(scope["verified_boundary"])
assert terminal["epoch"] == 212 and terminal["state"] == "checkpoint-verified"
assert terminal["producer_drained"] and terminal["guard_drained"]
assert boundary["boundary_account_history_verified"]
assert terminal["publication_authorized"] is boundary["publication_authorized"] is False
assert terminal["private_output"]["terminal_checkpoint"] == scope["bootstrap_checkpoint"]
assert (scope["bootstrap_checkpoint"]["slot"], scope["first_slot"], scope["last_slot"]) == (91635541, 91635542, 91642648)
assert (scope["positions"], scope["finalized_blocks"]) == (7107, 6200)

receiver=ref(base/"horizon296-128258593-single-copy-intake-preparation-v1/restore_single_copy.py")
assert receiver["sha256"]=="e27f8b7b6a0a7989a294837c90c7ab1c1c63ea25b57699289ef128486d00a69e"
gcloud=Path("/home/linuxbrew/.linuxbrew/share/google-cloud-sdk/bin/gcloud")
account=run("runuser","-u","ubuntu","--",str(gcloud),"config","get-value","account","--quiet")
billing=run("runuser","-u","ubuntu","--",str(gcloud),"config","get-value","billing/quota_project","--quiet")
assert account and account!="(unset)" and billing and billing!="(unset)"
cadence=ops["CADENCE"]
timer=ops["TIMER"]
command=props(cadence,"ExecStart")["ExecStart"]
live_helper=base/"horizon212-91635541-private-verification-v1/dispatch-v2.py"
assert ref(live_helper)["sha256"]=="c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"
live=runpy.run_path(str(live_helper))
manager=live["props"](cadence,live["CADENCE_FIELDS"])
assert (manager["ActiveState"],manager["Job"],manager["Result"])==("inactive","","success")
_,release_ref,release=live["live_release"](manager)
quote=base/f"horizon262-foundation-roster-212-91635541-successor-intake-{time.time_ns()}"
census=json.loads(run(release["roster"]["path"],str(quote),"--active-census-ready-226",timeout=75))
assert census==ref(quote/"roster.json")
roster=bound(census)
capacity=roster["capacity"]
cpu_set={30,31}
physical={30,31,94,95}
unit="foundation-212-91635541-successor-bootstrap-intake-v1.service"
ram=4<<30
expected=int(identity["size"])
disk=expected+(128<<20)
assert disk==8_749_872_062
watcher="epoch266-window-115107409-retained-terminal-v1.service"
compare="qa-foundation-212-91628579-strict-overlap-v1.service"
controller="qa-227-checkpoint-98209556-controller-v1.service"
with (ops["CONTROL"]/"cycle.lock").open("rb") as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert props(cadence,"ActiveState,Job,ExecStart")=={"ActiveState":"inactive","Job":"","ExecStart":command}
    assert props(timer,"ActiveState,InvocationID")=={"ActiveState":"active","InvocationID":ops["TIMER_IID"]}
    assert live["live_release"](live["props"](cadence,live["CADENCE_FIELDS"]))[1]==release_ref
    trigger=run("busctl","get-property","org.freedesktop.systemd1",
        "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
        "org.freedesktop.systemd1.Timer","NextElapseUSecMonotonic")
    seconds=int(trigger.split()[1])/1e6-time.monotonic()
    assert quote_only or seconds>990
    assert 0<=time.time()-roster["recorded_unix_seconds"]<90
    assert capacity["fits"]
    if capacity["protected_226_suffix_state"]=="outside-quote":
        closure=ref(base/"horizon226-suffix-v1/assembly-source-handoff.json")
        assert closure["sha256"]=="0a3092438c7c4a521def4ebd8ffef42bf87299b01e587c94a14411a39f422a08"
        assert not roster["active_suffix_226_registration"] and not roster["active_assembly_226_registration"]
        assert capacity["pending_suffix226_disk_bytes"]==capacity["pending_suffix226_memory_bytes"]==0
        assert props(bound(closure)["producer_unit"],"ActiveState,Job,MainPID,ControlGroup")=={
            "ActiveState":"inactive","Job":"","MainPID":"0","ControlGroup":""}
    else:
        assert capacity["protected_226_suffix_state"]=="verified-closed"
    owners={name:props(name) for name in roster["owners"]}
    assert all(actor=={key:roster["owners"][name]["systemd"][key] for key in actor} for name,actor in owners.items())
    guards={}
    for row in roster["periodic_guards"].values():
        assert props(row["timer"],"ActiveState,InvocationID,Unit")=={
            "ActiveState":"active","InvocationID":row["timer_invocation_id"],"Unit":row["unit"]}
        guards[row["unit"]]=props(row["unit"],"AllowedCPUs")
    running={line.split()[0] for line in run("systemctl","list-units","--type=service",
        "--state=running,activating","--no-legend","--plain","--no-pager").splitlines()
        if line.startswith(("horizon-","epoch","foundation-","qa-","archive-","jetstreamer-","gent-foundation"))}
    parent="qa-231-99919374-retained-parent-build-v1.service"
    auxiliary_watchers = {
        "epoch296-direct-128273877-split-terminal-v1.service": ("horizon296-128273877-direct-split-v1", "27"),
        "epoch231-99919374-retained-repair-terminal-v1.service":
            ("horizon231-99919374-retained-repair-runtime-v1", "9"),
        "epoch230-trace-99610874-terminal-v1.service":
            ("horizon230-99610874-trace-runtime-v1", "11"),
    }
    repaired229="qa-229-hourly-98978313-token-trial-controller-v1.service"
    poh_state=base/"horizon264-114086812-retained-disk-poh-v1"
    poh_dispatch="qa-foundation-264-114086812-disk-poh-dispatch-v1.service"
    poh_worker="qa-foundation-264-114086812-disk-poh-v1.service"
    poh_peers={poh_dispatch,poh_worker}
    sup=ops["supplemental"](
        running-{watcher,compare,controller,parent,repaired229}-auxiliary_watchers.keys()-poh_peers,
        owners,guards)
    for name in running.intersection(poh_peers) - owners.keys():
        actor=props(name)
        manager=props(name,"SubState,ControlPID,Job")
        if name==poh_dispatch and actor["ActiveState"]=="activating" and manager["SubState"]=="auto-restart":
            assert (actor["MainPID"],actor["ControlGroup"],manager["ControlPID"],manager["Job"]) == ("0","","0","")
            assert not (Path("/sys/fs/cgroup/system.slice")/name).exists()
            continue
        dispatching=name==poh_dispatch
        receipt=ref(poh_state/(f"dispatch-{actor['InvocationID']}.json" if dispatching else "launch.json"))
        binding=bound(receipt)
        assert binding["publication_authorized"] is False
        assert all(value==binding["owner"][key] for key,value in actor.items()), name
        assert actor["AllowedCPUs"]==("15" if dispatching else "46-47")
        assert actor["MemoryMax"]==str((1 if dispatching else 8)<<30) and actor["MemorySwapMax"]=="0"
        sup[name]={"owner":actor,"disk_bytes":0 if dispatching else 64<<20,"receipt":receipt}
    if repaired229 in running and repaired229 not in owners:
        owner_proof=ref(base/"horizon229-98978313-token-trial-fleet-v1/controller-launch.json")
        ownership=bound(owner_proof)
        starter=bound(ownership["fit"])
        current=props(repaired229)
        assert ownership["schema"]=="foundation-epoch229-98978313-token-trial-controller-launch-v1"
        assert starter["schema"]=="foundation-epoch229-98978313-token-trial-controller-fit-v1"
        assert ownership["publication_authorized"] is starter["publication_authorized"] is False
        assert all(value==ownership["owner"][key] for key,value in current.items()), repaired229
        assert current["AllowedCPUs"]=="9" and current["MemoryMax"]==str(2560<<20) and current["MemorySwapMax"]=="0"
        producer="horizon-qualify-229-hourly-98978468-bank98978313-token-trial-v1.service"
        registration=bound(ref(base/"horizon229-98978313-token-trial-runtime-v1/cadence-registration.json"))
        assert producer in owners and registration["invocation_id"]==owners[producer]["InvocationID"]
        assert registration["unit"]==producer and registration["canonical_epoch_publication_authorized"] is False
        sup[repaired229]={"owner":current,"disk_bytes":64<<20,"receipt":owner_proof}

    for name in running.intersection(auxiliary_watchers) - owners.keys():
        directory, cpu = auxiliary_watchers[name]
        receipt = ref(base/directory/"terminal-watcher.json")
        watcher_record = bound(receipt)
        actor = props(name)
        assert actor["ActiveState"] == "active" and actor["AllowedCPUs"] == cpu
        assert actor["MemoryMax"] == str(2 << 30) and actor["MemorySwapMax"] == "0"
        assert all(watcher_record["watcher"][key] == actor[key] for key in ("InvocationID", "MainPID"))
        sup[name] = {"owner": actor, "disk_bytes": 64 << 20, "receipt": receipt}
    if parent in running-owners.keys():
        live=ref(base/"horizon231-99919374-retained-parent-preparation-v1/launch.json")
        row=bound(live)
        terms=bound(row["admission"])
        actor=props(parent)
        assert actor==row["owner"] and terms["schema"]=="foundation-epoch231-99919374-retained-node-admission-v1"
        assert actor["AllowedCPUs"]=="0-3" and actor["MemorySwapMax"]=="0"
        assert int(actor["MemoryMax"])==terms["memory_bytes"]==28<<30 and terms["home_bytes"]==256<<20
        sup[parent]={"owner":actor,"disk_bytes":terms["home_bytes"],"receipt":live}
    if watcher in running-owners.keys():
        state266=base/"horizon266-window-115063170-115107409-retained-runtime-v1"
        live=ref(state266/"terminal-watcher-live.json")
        row=bound(live)
        actor=props(watcher)
        assert row["registration"]==ref(state266/"cadence-registration.json")
        assert row["unit"]==watcher and not row["publication_authorized"]
        assert all(row["watcher"][key]==value for key,value in actor.items() if key in row["watcher"])
        assert actor["AllowedCPUs"]=="15" and actor["MemoryMax"]==str(1<<30)
        sup[watcher]={"owner":actor,"disk_bytes":64<<20,"receipt":live}
    if compare in running-owners.keys():
        directory=base/"horizon212-hourly-91628579-runtime-v1/overlap-comparison-parallel-v1"
        live=ref(directory/"launch.json")
        row=bound(live)
        admission=row["admission"]
        assert admission==ref(directory/"admission.json")
        terms=bound(admission)
        assert terms["schema"]=="foundation-epoch212-91628579-strict-overlap-admission-v1"
        assert terms["publication_authorized"] is False
        actor=props(compare)
        assert actor==row["owner"] and actor["AllowedCPUs"]=="32-35"
        assert actor["MemoryMax"]==str(terms["ram_bytes"]) and actor["MemorySwapMax"]=="0"
        sup[compare]={"owner":actor,"disk_bytes":terms["home_bytes"],"receipt":live}
    if controller in running-owners.keys():
        directory=base/"horizon227-checkpoint-98209556-production-v1"
        live=ref(directory/"controller-launch.json")
        row=bound(live)
        assert row["fit"]==ref(directory/"precontroller-fit.json")
        assert bound(row["fit"])["schema"]=="foundation-epoch227-98209556-complete-prelaunch-fit-v1"
        actor=props(controller)
        assert all(actor[key]==value for key,value in row["owner"].items()) and actor["AllowedCPUs"]=="8"
        assert actor["MemoryMax"]==str(512<<20) and actor["MemorySwapMax"]=="0"
        sup[controller]={"owner":actor,"disk_bytes":64<<20,"receipt":live}
    assert all(cpus(row["AllowedCPUs"]).isdisjoint(physical)
        for row in (*owners.values(),*guards.values(),*(item["owner"] for item in sup.values())))
    for n in cpu_set:
        assert cpus(Path(f"/sys/devices/system/cpu/cpu{n}/topology/thread_siblings_list").read_text())=={n,n+64}
    for t in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            mask=os.sched_getaffinity(int(t.name))
            assert len(mask)==os.cpu_count() or mask.isdisjoint(physical) or not (t/"cmdline").read_bytes(),t
        except (FileNotFoundError,ProcessLookupError):
            continue
    assert state.stat().st_dev==roster["filesystem_device"]
    fs=os.statvfs(state)
    extra_ram=sum(int(record["owner"]["MemoryMax"]) for record in sup.values())
    extra_disk=sum(record["disk_bytes"] for record in sup.values())
    margins={
        "home":min(capacity["available_disk_bytes"],fs.f_bavail*fs.f_frsize)
              -capacity["required_disk_bytes"]-extra_disk-disk,
        "hard_ram":capacity["host_total_memory_bytes"]-capacity["required_hard_memory_bytes"]-extra_ram-ram,
        "live_ram":capacity["available_memory_bytes"]-capacity["required_remaining_memory_bytes"]-extra_ram-ram,
    }
    if quote_only:
        print(json.dumps({"source":source,"metadata":proof,"census":census,"home_bytes":disk,
            "ram_bytes":ram,"cpus":[30,31],"margins":margins,"cadence_seconds_remaining":seconds,
            "fits":min(margins.values())>=0 and seconds>990,"admission_issued":False}))
        sys.exit(0)
    assert min(margins.values())>=0,margins
    assert live["time_to_cadence"]()>990
    assert props(unit,"LoadState,ActiveState,Job")=={"LoadState":"not-found","ActiveState":"inactive","Job":""}
    output=Path("/home/ubuntu/.jetstreamer-private/epoch212-91635541-single-copy-bootstrap-intake-v1")
    assert not output.exists()
    output.mkdir(mode=0o700)
    os.chown(output,1000,1000)
    assert output.stat().st_dev==roster["filesystem_device"]
    local=output/Path(identity["name"]).name
    uri=f"gs://{identity['bucket']}/{identity['name']}#{identity['generation']}"
    floor=capacity["required_disk_bytes"]+extra_disk+(128<<20)
    receipt_file=output/"gcs-restore.json"
    admission=seal(state/"admission.json",{
        "schema":"foundation-epoch212-91635541-single-copy-bootstrap-intake-admission-v1",
        "source":source,"predecessor":prior_ref,"metadata":proof,"receiver":receiver,"release":release_ref,"census":census,
        "supplemental":sup,"identity":identity,"versioned_uri":uri,"destination":str(local),
        "receipt":str(receipt_file),"margins":margins,"cpus":[30,31],"ram_bytes":ram,
        "home_bytes":disk,"minimum_free_bytes":floor,"maximum_elapsed_seconds":900,
        "publication_authorized":False,"replay_admitted":False,
    })
    properties=("AllowedCPUs=30-31","CPUAffinity=30-31","MemoryMax=4G","MemorySwapMax=0",
        "TasksMax=128","RuntimeMaxSec=900",f"LimitFSIZE={expected}","User=ubuntu","Group=ubuntu","ProtectSystem=strict",
        "ProtectHome=read-only",f"ReadWritePaths={output} /home/ubuntu/.config/gcloud","NoNewPrivileges=yes",
        "UMask=0077","OOMPolicy=kill","Restart=no",f"StandardOutput=append:{state}/intake.log",
        f"StandardError=append:{state}/intake.log")
    run("systemd-run","--quiet","--service-type=exec","--unit="+unit,
        *("--property="+option for option in properties),
        "--setenv=CLOUDSDK_CORE_DISABLE_PROMPTS=1","--setenv=CLOUDSDK_CORE_DISABLE_FILE_LOGGING=1",
        "--setenv=CLOUDSDK_CONFIG=/home/ubuntu/.config/gcloud",
        "--setenv=CLOUDSDK_STORAGE_PROCESS_COUNT=1","--setenv=CLOUDSDK_STORAGE_THREAD_COUNT=4",
        "--","/usr/bin/python3","-IB",receiver["path"],"--gcloud-bin",str(gcloud),
        "--gcloud-account",account,"--billing-project",billing,"--versioned-uri",uri,
        "--destination",str(local),"--expected-size",str(expected),"--expected-crc32c",identity["crc32c"],
        "--expected-md5",identity["md5Hash"],"--receipt",str(receipt_file),"--filesystem","/",
        "--minimum-free-bytes",str(floor))
    owner=props(unit)
    assert owner["InvocationID"] and owner["ActiveState"]=="active" and owner["AllowedCPUs"]=="30-31"
    assert owner["MemoryMax"]==str(ram) and owner["MemorySwapMax"]=="0"
    launch=seal(state/"launch.json",{"admission":admission,"owner":owner})
    print(json.dumps({"launch":launch,"invocation":owner["InvocationID"],"margins":margins}))
