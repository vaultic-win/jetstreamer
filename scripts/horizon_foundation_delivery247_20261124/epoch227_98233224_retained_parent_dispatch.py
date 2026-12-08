"""Admit the retained epoch 227 parent upon the worker's verified PID 1 drain."""
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
KIT = BASE / "horizon227-98233224-retained-worker-preparation-v1"
WORKER_DISPATCH = KIT / "dispatch.py"
DISPATCH = "checkpoint-foundation-227-98233224-retained-parent.service"
UNIT = "qa-foundation-227-98233224-retained-parent-build-v1.service"
SCHEMA = "foundation-epoch227-98233224-retained-parent-build-admission-v1"
SCRIPT_DIR = "scripts/horizon_foundation_delivery247_20261124"
SCRIPT = "epoch227_98233224_retained_parent_dispatch.py"
RUNTIME = 540


def worker_inputs(ops, common, files):
    ref,bound = ops["ref"],ops["bound"]
    ready_ref = ref(KIT/"parent-ready.json")
    ready = bound(ready_ref)
    verified = bound(ready["worker_acceptance"])
    launch = bound(verified["launch"])
    grant = bound(launch["admission"])
    recipe = bound(files["parent-recipe.json"])
    if (ready["schema"] != "foundation-epoch227-98233224-retained-parent-ready-v1"
            or ready["unit"] != UNIT or ready["revision"] != common["REVISION"]
            or ready["feature"] != common["FEATURE"] or ready["stage"] != str(KIT/"parent-output")
            or ready["resources"] != recipe["stage_resources"]
            or ready["resources"]["timeout_seconds"] != RUNTIME
            or ready["recipe"] != files["parent-recipe.json"] or ready["builder"] != files["parent-build.py"]
            or ready["source_scope"] != files["source-scope.json"]
            or ready["checkpoint_names"] != files["epoch-hashes.txt"]
            or ready["worker_acceptance"] != ref(KIT/"worker-acceptance.json")
            or any(ready[key] is not False for key in ("parent_admitted","replay_admitted","publication_authorized"))):
        raise common["Waiting"]("parent readiness does not bind its exact planned source and executable")
    if (verified["schema"] != common["ACCEPTED"] or verified["revision"] != ready["revision"]
            or verified["feature"] != ready["feature"] or verified["source_archive"] != files["source.tar"]
            or verified["checkpoint_names"] != files["epoch-hashes.txt"]
            or verified["launch"] != ref(KIT/"launch.json") or launch["admission"] != ref(KIT/"admission.json")
            or grant["schema"] != common["ADMISSION"] or grant["inputs"] != files
            or grant["unit"] != common["UNIT"] or grant["revision"] != ready["revision"]
            or launch["owner"]["Id"] != common["UNIT"] or launch["owner"]["InvocationID"] != verified["invocation_id"]
            or verified["tests_passed"] != len(common["TESTS"])
            or verified["worker"] != ref(KIT/"output"/common["WORKER"])
            or verified["build_log"] != ref(KIT/"output/build.log")
            or verified["publication_authorized"] is not False or verified["replay_admitted"] is not False):
        raise common["Waiting"]("the predecessor worker receipt changed its exact admission, source or tools")
    _,cursor = ops["closed"](common["UNIT"],verified["invocation_id"])
    if not cursor or cursor != verified["pid1_success_cursor"]:
        raise common["Waiting"]("the predecessor worker lacks its exact clean PID 1 drain")
    return ready_ref,ready


def verify_parent_owner(ops, common, owner, admission):
    expected = f"/usr/bin/python3 -IB {KIT}/parent-build.py {KIT}/parent-output {admission['path']} {admission['sha256']}"
    if (owner["Id"] != UNIT or owner["ActiveState"] != "active" or len(owner["InvocationID"]) != 32
            or int(owner["MainPID"]) <= 1 or owner["ControlGroup"] != f"/system.slice/{UNIT}"
            or owner["AllowedCPUs"] != common["CPU_LIST"] or owner["MemoryMax"] != str(common["RAM"])
            or owner["MemorySwapMax"] != "0"
            or "argv[]="+expected+" ;" not in ops["props"](UNIT,"ExecStart")["ExecStart"]):
        raise common["Waiting"]("the parent compiler is missing its exact PID 1 command and resource witness")


def admit(ops, common, peer, inputs, ready_ref, ready):
    release_ref,release,files = inputs
    window = common["window"]
    before = window(ops,release,RUNTIME)
    dest = BASE/f"horizon262-foundation-roster-227-98233224-retained-parent-{time.time_ns()}"
    result = subprocess.run([release["roster"]["path"],str(dest),"--active-census"],
                            capture_output=True,text=True,timeout=75)
    if result.returncode:
        raise common["Waiting"](result.stderr.strip() or f"native census exited {result.returncode}")
    quote = json.loads(result.stdout)
    assert quote == ops["ref"](dest/"roster.json")
    roster = ops["bound"](quote)
    _,fleet = peer["standing_sample"](ops,roster)
    assert roster["admission_issued"] is roster["publication_authorized"] is False
    if not roster["capacity"]["fits"]:
        raise common["Waiting"]("existing reservations exhaust the native fit")
    common["protect_226"](roster,fleet)

    with (ops["CONTROL"]/"cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as issue:
            raise common["Waiting"]("standing operation lock is already held") from issue
        def recheck_window():
            if window(ops,release,RUNTIME) != before or not 0 <= time.time()-roster["recorded_unix_seconds"] < 90:
                raise common["Waiting"]("standing window or 90-second native census changed")
        recheck_window()
        owners,guards = peer["protected"](ops,roster)
        support = common["live_support"](ops,roster,owners,guards,DISPATCH)
        common["check_cpus"](ops,owners,guards,support)
        mount = os.statvfs(KIT)
        avail = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
                     if line.startswith("MemAvailable:"))
        assert KIT.stat().st_dev == roster["filesystem_device"]
        margin = common["protected_fit"](roster["capacity"],mount.f_bavail*mount.f_frsize,support,avail)
        if min(margin.values()) < 0:
            raise common["Waiting"](f"native parent margins are short: {margin}")
        assert not list((KIT/"parent-output").iterdir())
        assert ops["props"](UNIT,"LoadState,ActiveState,Job") == {"LoadState":"not-found","ActiveState":"inactive","Job":""}
        if (owners,guards) != peer["protected"](ops,roster) or support != common["live_support"](ops,roster,owners,guards,DISPATCH):
            raise common["Waiting"]("protected owners changed before parent compiler start")
        recheck_window()
        assert worker_inputs(ops,common,files) == (ready_ref,ready)
        receipt = ops["seal"](KIT/"parent-admission.json",{
            "schema":SCHEMA,"unit":UNIT,"stage":ready["stage"],"revision":ready["revision"],"resources":ready["resources"],
            "recipe":ready["recipe"],"builder":ready["builder"],"worker_acceptance":ready["worker_acceptance"],
            "ready":ready_ref,"release":release_ref,"census":quote,"standing_completion":roster["completion"],
            "cadence_invocation_id":before[0]["InvocationID"],"next_cutoff_monotonic_usec":before[1],
            "guards":roster["periodic_guards"],"support":support,"margins":margin,
            "replay_admitted":False,"publication_authorized":False,
        })
        settings = tuple(f"RuntimeMaxSec={RUNTIME}" if rule.startswith("RuntimeMaxSec=") else rule
                         for rule in common["COMMON_SETTINGS"])
        ops["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,
                   *("--property="+rule for rule in (*settings,f"ReadWritePaths={KIT/'parent-output'}")),
                   "--","/usr/bin/python3","-IB",ready["builder"]["path"],ready["stage"],receipt["path"],receipt["sha256"])
        owner = ops["props"](UNIT)
        verify_parent_owner(ops,common,owner,receipt)
        return ops["seal"](KIT/"parent-launch.json",{"admission":receipt,"owner":owner})


def close_parent(ops, common, launch_ref, ready_ref, ready):
    launch = ops["bound"](launch_ref)
    terms = ops["bound"](launch["admission"])
    assert terms["schema"] == SCHEMA and terms["unit"] == UNIT and terms["ready"] == ready_ref
    assert terms["recipe"] == ready["recipe"] and terms["worker_acceptance"] == ready["worker_acceptance"]
    owner = launch["owner"]
    assert owner["Id"] == UNIT
    deadline = time.monotonic() + RUNTIME + 20
    while ops["props"](UNIT,"ActiveState")["ActiveState"] in {"active","activating","deactivating"}:
        if time.monotonic() >= deadline:
            raise common["Waiting"]("parent compiler did not drain within its exact unit bound")
        time.sleep(5)
    _,cursor = ops["closed"](UNIT,owner["InvocationID"])
    result_ref = ops["ref"](KIT/"parent-output/result.json")
    result = ops["bound"](result_ref)
    assert result["schema"] == "foundation-epoch227-98233224-retained-linked-parent-result-v1"
    assert result["revision"] == ready["revision"] and result["invocation_id"] == owner["InvocationID"]
    assert result["admission"] == launch["admission"] and result["recipe"] == ready["recipe"]
    recipe = ops["bound"](ready["recipe"])
    assert result["source"] == recipe["source_scope"]
    assert result["source"]["sha256"] == ready["source_scope"]["sha256"]
    assert common["checksum"](Path(result["source"]["path"])) == ready["source_scope"]["sha256"]
    assert ops["ref"](KIT/"source-scope.json") == ready["source_scope"]
    assert result["worker_acceptance"] == ready["worker_acceptance"]
    assert result["preflight_passed"] is result["publication_authorized"] is result["replay_admitted"] is False
    for label,name in (("node","jetstreamer-node"),("test_transcript","tests.log"),("sources","compiled-sources.json")):
        assert result[label] == ops["ref"](KIT/"parent-output"/name)
    assert (KIT/"parent-output/jetstreamer-node").stat().st_mode & 0o222 == 0
    transcript = Path(result["test_transcript"]["path"]).read_text()
    assert all(f"test {test} ... ok" in transcript for test in recipe["test_cases"])
    assert transcript.count("test result: ok. 1 passed") == len(recipe["test_cases"])
    return ops["seal"](KIT/"parent-verified-drain.json",{
        "schema":"foundation-epoch227-98233224-retained-parent-verified-drain-v1",
        "launch":launch_ref,"result":result_ref,"pid1_success_cursor":cursor,
        "recipe":ready["recipe"],"source_scope":ready["source_scope"],"node":result["node"],
        "worker_acceptance":ready["worker_acceptance"],"preflight_passed":False,
        "replay_admitted":False,"publication_authorized":False,
    })


def main():
    assert os.geteuid() == 0 and __debug__ and sys.argv[1:] in (["--check"],["--dispatch"])
    os.umask(0o077)
    common = runpy.run_path(str(WORKER_DISPATCH))
    assert sha256(common["git"]("show",f"origin/account-updates:{SCRIPT_DIR}/{common['SCRIPT']}")).hexdigest() == common["checksum"](WORKER_DISPATCH)
    assert sha256(common["git"]("show",f"origin/account-updates:{SCRIPT_DIR}/{SCRIPT}")).hexdigest() == common["checksum"](__file__)
    ops,peer = common["load_ops"]()
    inputs = common["checked_inputs"](ops)
    if sys.argv[1:] == ["--check"]:
        print(json.dumps({"static_inputs_valid":True,"worker_ready":(KIT/"parent-ready.json").is_file(),
                          "minimum_window_seconds":RUNTIME+common["CLEARANCE"],"dispatch_started":False}))
        return
    with (KIT/"parent-controller.lock").open("ab") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        done = KIT/"parent-verified-drain.json"
        prior = KIT/"parent-launch.json"
        admission = KIT/"parent-admission.json"
        if done.is_file():
            receipt = ops["ref"](done)
            assert ops["bound"](receipt)["launch"] == ops["ref"](prior)
            print(json.dumps(receipt))
            return
        try:
            ready_ref,ready = worker_inputs(ops,common,inputs[2])
            if prior.is_file():
                launch_ref = ops["ref"](prior)
            elif admission.is_file():
                bound_admission = ops["ref"](admission)
                terms = ops["bound"](bound_admission)
                assert terms["schema"] == SCHEMA and terms["ready"] == ready_ref
                owner = ops["props"](UNIT)
                verify_parent_owner(ops,common,owner,bound_admission)
                launch_ref = ops["seal"](prior,{"admission":bound_admission,"owner":owner,"recovered":True})
            else:
                launch_ref = admit(ops,common,peer,inputs,ready_ref,ready)
            print(json.dumps(close_parent(ops,common,launch_ref,ready_ref,ready)))
        except (common["Waiting"],peer["Waiting"]) as issue:
            print(json.dumps({"waiting":str(issue),"parent_ready":False}))


if __name__ == "__main__":
    main()
