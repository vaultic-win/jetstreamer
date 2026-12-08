"""Admit the native retained epoch 231 controls build under the live Foundation roster."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE=Path("/var/lib/jetstreamer")
KIT=Path(__file__).resolve().parent
HELP=BASE/"horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
UNIT="qa-foundation-231-99934488-retained-linked-controls-v2.service"
ROSTER_RELEASE=BASE/"horizon264-114072666-retained-split-fleet-v1/acceptance.json"
VERIFY264="qa-foundation-264-114072666-retained-private-verification-v1.service"
STATE264=BASE/"horizon264-114072666-retained-split-v1"
GUARD_FIELDS="ActiveState,InvocationID,Unit"
CADENCE_FIELDS="ActiveState,Job,ExecStart,Result"
CPUS={28,29}
PHYSICAL=CPUS|{cpu+64 for cpu in CPUS}
RAM=28<<30
DISK=512<<20
RUNTIME=550
assert os.geteuid()==0 and __debug__
os.umask(0o077)
ops=runpy.run_path(str(HELP))
ref,bound,seal,run,props,cpus=(ops[k] for k in ("ref","bound","seal","run","props","cpus"))
assert ref(HELP)["sha256"]=="31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"

def cutoff():
    text=run("busctl","get-property","org.freedesktop.systemd1",
             "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
             "org.freedesktop.systemd1.Timer","NextElapseUSecMonotonic")
    return int(text.split()[1])/1e6-time.monotonic()

class NotReady(Exception):
    """A live adjacent owner or the normal cadence delays the next admission."""

def live_support(remaining):
    selector = "qa-foundation-296-restored-prefix-selection-v1.service"
    if "gent-foundation-dashboard.service" in remaining:
        raise NotReady("standing dashboard publisher is active")
    try:
        cohort = ops["supplemental"](remaining - {selector, VERIFY264}, {}, {})
    except AssertionError as error:
        if error.args and isinstance(error.args[0], str) and error.args[0] in remaining:
            raise NotReady(f"unclassified live resource owner: {error.args[0]}") from None
        raise
    out = {name: row | {"home_bytes": row["disk_bytes"]} for name, row in cohort.items()}
    if VERIFY264 in remaining:
        state = STATE264 / "verification-run-v1"
        reference = ref(state / "launch.json")
        launch = bound(reference)
        actor = props(VERIFY264)
        if actor != launch["owner"] or actor["ActiveState"] != "active":
            raise NotReady("epoch 264 verifier changed during the quote")
        assert launch["admission"] == ref(state / "admission.json")
        terms = bound(launch["admission"])
        assert terms["schema"] == "foundation-epoch264-114072666-retained-private-poh-admission-v1"
        assert terms["cpus"] == [46, 47] and terms["memory_bytes"] == 8 << 30 and terms["disk_bytes"] == 64 << 20
        assert (actor["AllowedCPUs"], actor["MemoryMax"], actor["MemorySwapMax"]) == ("46-47", str(8 << 30), "0")
        assert terms["publication_authorized"] is False
        out[VERIFY264] = {"owner": actor, "receipt": reference, "home_bytes": terms["disk_bytes"]}
    if selector in remaining:
        path = BASE/"horizon296-virtual-assembly-inputs-v1/prefix-selection-run-v1/launch.json"
        reference = ref(path)
        launch = bound(reference)
        booking = bound(launch["admission"])
        actor = props(selector)
        if actor != launch["owner"]:
            raise NotReady
        assert booking["schema"] == "foundation-epoch296-restored-prefix-selection-admission-v1"
        assert booking["cpus"] == [30,31] and booking["ram_bytes"] == 8<<30 and booking["disk_bytes"] == 64<<20
        assert actor["AllowedCPUs"] == "30-31" and actor["MemorySwapMax"] == "0"
        assert actor["MemoryMax"] == str(booking["ram_bytes"])
        out[selector] = {"owner":actor, "receipt":reference, "home_bytes":booking["disk_bytes"]}
    if remaining - out.keys():
        raise NotReady(f"support inventory changed: {sorted(remaining - out.keys())}")
    return out

def admit():
    if not (KIT/"recipe.json").is_file():
        raise NotReady("waiting for the qualified runtime recipe")
    state=props(ops["CADENCE"],CADENCE_FIELDS)
    if state["ActiveState"] != "inactive" or state["Job"] or state["Result"] != "success":
        raise NotReady("standing observation has not closed successfully")
    if cutoff() < RUNTIME + 100:
        raise NotReady("next standing observation is too close for linked controls")
    release_ref=ref(ROSTER_RELEASE)
    assert release_ref["sha256"]=="5ee2c402d2b3878eab4b580755cd7bc7aa511703b227404b9351e1f492399ca5"
    release=bound(release_ref)
    if release["binding"]["path"]+" run" not in state["ExecStart"]:
        raise NotReady
    image=release["roster"]
    assert image==ref(image["path"]) and not release["publication_authorized"]
    request=BASE/f"horizon262-foundation-roster-231-99934488-retained-linked-controls-build-{time.time_ns()}"
    checked=subprocess.run([image["path"],str(request),"--active-census"],
        capture_output=True,text=True,timeout=75)
    if checked.returncode:
        if any(k in checked.stderr for k in ("busy","stale/future","unknown owner","unaccounted","changed across")):
            print(checked.stderr.strip(),flush=True)
            raise NotReady
        raise RuntimeError(checked.stderr.strip())
    census=json.loads(checked.stdout)
    assert census==ref(request/"roster.json")
    roster=bound(census); cap=roster["capacity"]
    assert not roster["admission_issued"] and not roster["publication_authorized"]
    if not cap["fits"]:
        print(json.dumps({"census":census,"capacity":cap}),flush=True)
        raise NotReady
    if cap["protected_226_suffix_state"] != "verified-closed":
        assert cap["protected_226_suffix_state"] == "outside-quote"
        assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in ("active_delivery_226_claim","active_suffix_226_registration",
            "active_assembly_226_registration","active_verification_226_launch","active_holding_226_launch"))
        fleet=bound(roster["fleet"],sealed=False)
        assert (fleet["first_epoch"],fleet["last_epoch"])==(201,300)
        [pair]=[row for row in fleet["inventory"]["entries"] if row["epoch"]==226]
        assert pair["state"]=="ready-pair"
        assert pair["sidecar_sha256"]==pair["archive_metadata_sha256"]
    with (ops["CONTROL"]/"cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise NotReady from None
        if props(ops["CADENCE"],CADENCE_FIELDS)!=state or cutoff()<RUNTIME+90:
            raise NotReady
        assert props(ops["TIMER"],"ActiveState,InvocationID")=={"ActiveState":"active","InvocationID":ops["TIMER_IID"]}
        if not 0<=time.time()-roster["recorded_unix_seconds"]<90:
            raise NotReady
        owners={unit:props(unit) for unit in roster["owners"]}
        if any(owner!={key:roster["owners"][unit]["systemd"][key] for key in owner} for unit,owner in owners.items()):
            raise NotReady
        guards={}
        for row in roster["periodic_guards"].values():
            if props(row["timer"],GUARD_FIELDS)!={"ActiveState":"active","InvocationID":row["timer_invocation_id"],"Unit":row["unit"]}:
                raise NotReady
            guards[row["unit"]]=props(row["unit"],"AllowedCPUs")
        live={row.split()[0] for row in run("systemctl","list-units","--type=service","--state=running,activating",
            "--no-pager","--plain","--no-legend").splitlines() if row.startswith(
            ("horizon-","epoch","foundation-","qa-","archive-","jetstreamer-","gent-foundation"))}
        support=live_support(live-owners.keys()-guards.keys())
        if any(not cpus(owner["AllowedCPUs"]).isdisjoint(PHYSICAL) for owner in
               (*owners.values(), *guards.values(), *(row["owner"] for row in support.values()))):
            raise NotReady("linked controls CPU sibling resources are occupied")
        for cpu in CPUS:
            assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text().strip())=={cpu,cpu+64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask=os.sched_getaffinity(int(task.name))
                if len(mask) != os.cpu_count() and not mask.isdisjoint(PHYSICAL) and (task / "cmdline").read_bytes():
                    raise NotReady(f"linked controls CPU siblings have affine task {task}")
            except (FileNotFoundError,ProcessLookupError):
                continue
        assert KIT.stat().st_dev==roster["filesystem_device"]
        physical_disk=os.statvfs(KIT)
        mem={line.split()[0].rstrip(":"):int(line.split()[1])*1024
             for line in Path("/proc/meminfo").read_text().splitlines()
             if line.startswith(("MemAvailable:","MemTotal:"))}
        booked_ram=RAM+sum(int(row["owner"]["MemoryMax"]) for row in support.values())
        booked_disk=DISK+sum(row["home_bytes"] for row in support.values())
        margins={"home":min(cap["available_disk_bytes"],physical_disk.f_bavail*physical_disk.f_frsize)-cap["required_disk_bytes"]-booked_disk,
                 "hard_ram":mem["MemTotal"]-cap["required_hard_memory_bytes"]-booked_ram,
                 "live_ram":min(mem["MemAvailable"],cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-booked_ram}
        if min(margins.values())<0:
            print(json.dumps({"census":census,"margins":margins}),flush=True)
            raise NotReady
        recipe=ref(KIT/"recipe.json")
        builder=ref(KIT/"compile.py")
        preparation = bound(recipe)
        assert preparation["schema"] == "foundation-epoch231-99934488-retained-linked-controls-recipe-v1"
        assert preparation["qualified_profile"] == ref(BASE/"horizon231-99934488-retained-runtime-v1/profile.json")
        assert preparation["qualified_preflight"] == ref(BASE/"horizon231-99934488-retained-runtime-v1/preflight.json")
        assert bound(preparation["qualified_preflight"])["profile"] == preparation["qualified_profile"]
        assert preparation["build_admitted"] is preparation["replay_admitted"] is preparation["publication_authorized"] is False
        assert not list((KIT / "output").iterdir())
        assert not (KIT/"admission.json").exists()
        assert props(UNIT,"LoadState,ActiveState,Job")=={"LoadState":"not-found","ActiveState":"inactive","Job":""}
        admission=seal(KIT/"admission.json",{"schema":"foundation-epoch231-99934488-retained-linked-controls-build-admission-v1",
            "recipe":recipe,"builder":builder,"revision":bound(recipe)["revision"],
            "census":census,"release":release_ref,"support":support,"margins":margins,
            "memory_bytes":RAM,"home_bytes":DISK,"cpus":sorted(CPUS),"replay_admitted":False,
            "publication_authorized":False})
        options=("AllowedCPUs=28-29","CPUAffinity=28-29","MemoryMax=28G","MemorySwapMax=0",
            "PrivateNetwork=yes","NoNewPrivileges=yes","UMask=0077","ProtectSystem=strict",
            "ProtectHome=read-only","TemporaryFileSystem=/tmp:rw,nosuid,nodev,noswap,size=3G",
            f"RuntimeMaxSec={RUNTIME}",f"ReadWritePaths={KIT/'output'}",
            f"StandardOutput=append:{KIT/'build.log'}","StandardError=inherit")
        run("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,
            *("--property="+option for option in options),"--","/usr/bin/python3","-IB",builder["path"])
        actor=props(UNIT)
        assert actor["ActiveState"]=="active" and actor["AllowedCPUs"]=="28-29"
        return seal(KIT/"launch.json",{"admission":admission,"actor":actor,"publication_authorized":False})

def finish(launched):
    owner = bound(launched)["actor"]
    closing = time.monotonic() + RUNTIME + 30
    while time.monotonic() < closing:
        status = props(UNIT, "ActiveState,InvocationID,Result")
        if status["ActiveState"] not in ("active", "activating", "deactivating"):
            break
        assert status["InvocationID"] == owner["InvocationID"]
        time.sleep(5)
    else:
        raise TimeoutError("epoch 231 linked compiler did not drain")
    _, cursor = ops["closed"](UNIT, owner["InvocationID"])
    build = ref(KIT / "output/build.json")
    result = bound(build)
    ticket = bound(launched)["admission"]
    recipe_ref = bound(ticket)["recipe"]
    recipe = bound(recipe_ref)
    assert result["schema"] == "foundation-epoch231-99934488-retained-linked-controls-build-v1"
    assert result["invocation_id"] == owner["InvocationID"] and result["recipe_sha256"] == recipe_ref["sha256"]
    assert result["revision"] == recipe["revision"]
    assert result["profile"] == recipe["qualified_profile"] and result["preflight"] == recipe["qualified_preflight"]
    assert result["replay_admitted"] is result["publication_authorized"] is False
    assert all(ref(item["path"]) == item for item in result["artifacts"].values())
    assert set(result["artifacts"]) == {"horizon-native262-foundation-roster", "jetstreamer-r2", "horizon266-overlap-compare"}
    print(json.dumps(seal(KIT / "build-drain.json", {
        "launch": launched, "build": build, "cursor": cursor, "publication_authorized": False,
    })), flush=True)


def main():
    assert sys.argv[1:] == ["await"]
    with (KIT / "controller.lock").open("ab") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        if (KIT / "build-drain.json").is_file():
            return
        if (KIT / "launch.json").is_file():
            finish(ref(KIT / "launch.json"))
            return
        assert not (KIT / "admission.json").exists()
        deadline = time.monotonic() + 3 * 3600
        last = None
        while time.monotonic() < deadline:
            try:
                launched = admit()
            except NotReady as error:
                assert not (KIT / "admission.json").exists()
                reason = str(error)
                if reason and reason != last:
                    print(reason, flush=True)
                    last = reason
                time.sleep(8)
                continue
            print(json.dumps(launched), flush=True)
            finish(launched)
            return
    raise TimeoutError("no complete compiler window for the retained epoch 231 controls")


if __name__ == "__main__":
    main()
