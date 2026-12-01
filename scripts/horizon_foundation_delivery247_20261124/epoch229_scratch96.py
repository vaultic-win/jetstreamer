"""Render the private epoch 229 scratch retry from its exact fourth-attempt evidence."""

import argparse
import ast
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import stat


if not __debug__:
    raise RuntimeError("epoch 229 source rendering requires Python assertions")

BASE = Path("/var/lib/jetstreamer")
OLD = "98944218-candidate"
NEW = "98944218-scratch96"
OLD_STATE = BASE / f"horizon229-{OLD}-production-v1"
OLD_SCOPE = BASE / f"horizon229-{OLD}-scope-v1/scope.json"
OLD_SCOPE_SHA = "b1282a41d1ad56740734984c5fef1462025b766ee064c0fa2da8323126178756"
OLD_LAUNCHER = BASE / f"horizon229-{OLD}-launcher-v2/epoch229_demotion_launch.py"
OLD_LAUNCHER_SHA = "f8210382f30b35babb5b3511f9fc5a747213ba40b41e65a63f37ea40bf85050e"
OLD_ASSETS = BASE / f"horizon229-{OLD}-startup-assets-v1"
OLD_GUARD = BASE / "horizon229-window-98947808-native-guard-v2/guard"
OLD_GUARD_SHA = "bec14a19e0ef18dee55a9e93ddcad0d81d63e2b8c7b6aa1c5b593deb861d88e9"
OLD_INVOCATION = "cecbce8614e7456ab30588196c5cf75f"
PREVIOUS = {
    "preceding_attempt": (OLD_STATE / "terminal.json", "b4c7b78e19d4d921f8d33d3dd944d1d41285a846380cdff839760bdc34026f03"),
    "preceding_signed_bank_match": (OLD_STATE / "signed-bank-match.json", "166ec1c91b10f830d1301511ad40454aa12256cdac0375838f91ca666ce6cc65"),
    "preceding_guard_stop": (OLD_STATE / "guard-receipts/stop-completion.json", "6836790ab882e0b46f8ccc14466254f516ab482215844486dae6b013759040d6"),
}
NATIVE = BASE / f"horizon229-{NEW}-native-v1"
GUARD = BASE / f"horizon229-{NEW}-guard-v1"
ASSETS = BASE / f"horizon229-{NEW}-startup-assets-v1"
FIXTURE = BASE / f"horizon229-{NEW}-startup-fixture-v1"
SCOPE = BASE / f"horizon229-{NEW}-scope-v1/scope.json"
RELEASE = BASE / f"horizon229-{NEW}-fleet-v1/acceptance.json"
ROOT = f"/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-{NEW}-v1"
UNIT = f"horizon-qualify-229-hourly-compact-transaction-demotion-{NEW}-v1.service"
WORKER_SHA = "a3afca0a82dcb5f0ab0f189d157731229310979fd6b49d0381a5a073fb711f1c"
NATIVE_SOURCE = "4c2693ae1c97aa3aa3ecf3de842d835367472d96"
GUARD_SOURCE = "4c2693ae1c97aa3aa3ecf3de842d835367472d96"
RUNNER_SHA = "4a2b3fc339a4e1f300c93e48cfe21dce630ca30ed4766343dd185bdd36932224"
ISSUER_SHA = "15f63c89220fe6ba84284aad88dafc44b5c15867bda3031fc900685bf344c03a"
INERT_SHA = "f19e100f406dfa3a0b03bb0c0b8b01c46ba9a71fc94c552818e0fb8305b24df9"
RESOURCES = {
    "scratch_bytes": 96 << 30, "maximum_scratch_used_bytes": 94 << 30, "maximum_swap_bytes": 0,
    "producer_memory_bytes": 128 << 30, "guard_memory_bytes": 1 << 30, "launcher_memory_bytes": 512 << 20,
    "home_tree_bytes": 4 << 30, "external_evidence_bytes": 80 << 20,
    "producer_cpus": [0, 1, 2, 3, 4, 5, 7, 12], "guard_cpu": 11, "supervisor_cpu": 11,
}


def sealed(path, expected=None):
    path = Path(path)
    info = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
    # The native guard writes mode 0600. The fourth terminal pins these exact bytes.
    native_stop = (path, expected) == PREVIOUS["preceding_guard_stop"]
    writable_mask = 0o022 if native_stop else 0o222
    assert info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & writable_mask, path
    with path.open("rb") as stream:
        assert os.path.samestat(info, os.fstat(stream.fileno()))
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    after = path.lstat()
    assert os.path.samestat(info, after) and (after.st_ctime_ns, after.st_size) == (info.st_ctime_ns, info.st_size)
    assert expected is None or sha == expected, path
    return {"path": str(path), "sha256": sha}


def load(reference):
    raw = Path(reference["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == reference["sha256"]
    return json.loads(raw)


def predecessor():
    old = load(sealed(OLD_SCOPE, OLD_SCOPE_SHA))
    refs = {key: sealed(path, sha) for key, (path, sha) in PREVIOUS.items()}
    terminal = load(refs["preceding_attempt"])
    signed = load(refs["preceding_signed_bank_match"])
    stop = load(refs["preceding_guard_stop"])
    assert terminal["invocation_id"] == signed["invocation_id"] == stop["producer_invocation_id"] == OLD_INVOCATION
    assert terminal["guard_drained"] and not terminal["terminal_checkpoint_verified"]
    assert terminal["protective_stop"]["reason"] == "scratch-physical-budget"
    assert terminal["protective_stop"]["completion"] == refs["preceding_guard_stop"]
    assert signed["launch"] == terminal["launch"] and signed["signed_bank_matched"] is True
    assert old["unit"] == UNIT.replace(NEW, OLD) and old["run_root"] == ROOT.replace(NEW, OLD)
    assert old["worker"]["sha256"] == WORKER_SHA and old["slots"] == [98939267, 98947808]
    for key in ("source_window", "input_plan", "checkpoints"):
        assert sealed(old[key]["path"], old[key]["sha256"]) == old[key]
    for item in old["inputs"]:
        source = Path(item["source"]["path"])
        m = source.stat()
        assert [m.st_dev, m.st_ino, m.st_size, m.st_ctime_ns, m.st_mtime_ns] == item["stamp"], source
        assert Path(item["target"]).is_relative_to(Path(old["run_root"]) / "ledger")
    return old, refs


def make_scope(old, previous, node, capability, native_ref, guard_ref, fixture_ref):
    scope = deepcopy(old)
    old_root = old["run_root"]
    expected = dict(old["capability"], run_root=ROOT, worker_executable=capability["worker_executable"])
    assert capability == expected and capability["worker_sha256"] == WORKER_SHA
    assert Path(capability["worker_executable"]).is_absolute() and not capability["worker_spawned"]
    assert node["path"] == str(NATIVE / "jetstreamer-node")
    scope.update(previous_scope={"path": str(OLD_SCOPE), "sha256": OLD_SCOPE_SHA},
                 unit=UNIT, run_root=ROOT, private_state=ROOT + "/state", node=node, capability=capability,
                 native_acceptance=native_ref, guard_acceptance=guard_ref, startup_fixture=fixture_ref,
                 guard_reference={"path": str(OLD_GUARD), "sha256": OLD_GUARD_SHA},
                 resources=RESOURCES, **previous)
    for item in scope["inputs"]:
        item["target"] = str(Path(ROOT) / Path(item["target"]).relative_to(old_root))
    scope["exact_cli"] = [arg.replace(old_root, ROOT) for arg in old["exact_cli"]]
    scope["exact_cli"][0] = node["path"]
    scope["worker_environment"] = {k: value.replace(old_root, ROOT) for k, value in old["worker_environment"].items()}
    return scope


def render_scope():
    old, previous = predecessor()
    assert sealed(old["worker"]["path"], WORKER_SHA) == old["worker"]
    node = sealed(NATIVE / "jetstreamer-node")
    native_ref = sealed(NATIVE / "acceptance.json")
    native = load(native_ref)
    cap_ref = sealed(NATIVE / "capability.json")
    cap = load(cap_ref)
    assert native["schema"] == "foundation-epoch229-window-98947808-native-parent-acceptance-v1"
    assert native["source_revision"] == NATIVE_SOURCE and native["node"] == node and native["capability"] == cap_ref
    assert native["worker_sha256"] == WORKER_SHA and native["tests_passed"] == 3
    assert not native["replay_started"] and not native["publication_authorized"]
    assert native["workspace_scope"] == old["source_window"] and native["static_inputs"] == old["input_plan"]
    assert native["compiler_drained"]["ActiveState"] == "inactive" and native["compiler_drained"]["MainPID"] == "0"
    assert native["compiler_drained"]["ControlGroup"] == "" and native["compiler_drained"]["Result"] == "success"
    guard_ref, fixture_ref = sealed(GUARD / "acceptance.json"), sealed(FIXTURE / "startup-fixture.json")
    guard, fixture = load(guard_ref), load(fixture_ref)
    assert guard["schema"] == "foundation-epoch229-demotion-guard-acceptance-v1"
    assert guard["source_revision"] == GUARD_SOURCE and guard["guard_unit"] == UNIT and guard["run_root"] == ROOT
    assert guard["guard"] == fixture["guard"] == sealed(GUARD / "guard")
    assert guard["exact_root_test_passed"] and guard["earlier_guard"] == sealed(OLD_GUARD, OLD_GUARD_SHA)
    assert guard["scratch_bytes"] == RESOURCES["scratch_bytes"]
    assert guard["maximum_scratch_used_bytes"] == RESOURCES["maximum_scratch_used_bytes"]
    assert guard["startup_fixture"] == fixture_ref and fixture["schema"] == "foundation-epoch229-demotion-startup-fixture-v1"
    assert fixture["runner_sha256"] == RUNNER_SHA and fixture["issuer_sha256"] == ISSUER_SHA
    assert fixture["fixture_drained"] and not fixture["actual_historical_worker_started"]
    assert fixture["capture_directory"] == ROOT + "/receipts/bank-trace"
    assert fixture["capture_directory_write_verified"] and fixture["initial_output_empty"] and fixture["original_run_root_reusable"]
    assert fixture["guard_plan"] == sealed(FIXTURE / "guard-plan.json")
    assert fixture["first_protected_worker"] == sealed(FIXTURE / "active-guard.json")
    plan, sample = load(fixture["guard_plan"]), load(fixture["first_protected_worker"])
    assert plan["unit"] == UNIT and plan["worker_root"] == ROOT and plan["maximum_root_physical_bytes"] == 4 << 30
    assert plan["invocation_id"] == fixture["invocation"] == sample["producer_invocation_id"]
    assert plan["epoch227_split_storage"]["maximum_scratch_used_bytes"] == 94 << 30
    assert sample["epoch227_split_storage"]["binding"] == plan["epoch227_split_storage"]
    assert sample["plan_sha256"] == fixture["guard_plan"]["sha256"] and sample["guard_sha256"] == guard["guard"]["sha256"]
    assert sample["producer_stop_enabled"] and sample["trip_reason"] is None and sample["workers"]
    scope = make_scope(old, previous, node, cap, native_ref, guard_ref, fixture_ref)
    return (json.dumps(scope, indent=2, sort_keys=True) + "\n").encode()


def once(source, before, after):
    assert source.count(before) == 1, before
    return source.replace(before, after)


def launcher_geometry(raw):
    assert hashlib.sha256(raw).hexdigest() == OLD_LAUNCHER_SHA
    code = raw.decode()
    assert code.count(OLD) == 7
    code = code.replace(OLD, NEW)
    code = once(code, 'BASE = Path("/var/lib/jetstreamer")',
                'if not __debug__:\n    raise RuntimeError("epoch 229 startup requires Python assertions")\n\n'
                'BASE = Path("/var/lib/jetstreamer")')
    for before, after in (
        ("SCRATCH = 72 << 30", "SCRATCH = 96 << 30"),
        ("MEMORY = 104 << 30", "MEMORY = 128 << 30"),
        ('"maximum_scratch_used_bytes": SCRATCH - (64 << 20)', '"maximum_scratch_used_bytes": 94 << 30'),
        ("--demotion229-window-98947808-fourth-candidate-quote", "--demotion229-window-98947808-scratch96-quote"),
        ("foundation-epoch229-hourly-demotion-roster-v10", "foundation-epoch229-hourly-demotion-roster-v11"),
        ("horizon262-foundation-roster-demotion229-launch-", "horizon262-foundation-roster-demotion229-scratch96-launch-"),
    ):
        code = once(code, before, after)
    return code


def fixture_helper(raw):
    code = launcher_geometry(raw)
    code = once(code, "def check_peers(roster):", "def check_peers(roster, required_disk_bytes):")
    code = once(code, 'space.f_bavail * space.f_frsize >= roster["capacity"]["required_disk_bytes"]',
                'space.f_bavail * space.f_frsize >= required_disk_bytes')
    names = {"ref", "read", "publish", "document", "props", "run", "wait", "pin", "startup_settings",
             "guard_plan", "worker_sample", "guard_drained", "load_issuer", "check_peers"}
    parts = [ast.get_source_segment(code, part) for part in ast.parse(code).body
             if isinstance(part, (ast.Import, ast.ImportFrom))
             or isinstance(part, ast.Assign) and not any(isinstance(t, ast.Name) and t.id == "SOURCE" for t in part.targets)
             or isinstance(part, ast.FunctionDef) and part.name in names]
    return ("\n\n".join(parts) + "\n").encode()


def render_launcher(raw, scope_sha):
    assert re.fullmatch("[a-f0-9]{64}", scope_sha) and scope_sha != OLD_SCOPE_SHA
    code = once(launcher_geometry(raw), OLD_SCOPE_SHA, scope_sha)
    checks = f'''
def check_previous():
    source = read(SOURCE)
    for key in ("preceding_attempt", "preceding_guard_stop", "preceding_signed_bank_match"):
        read(source[key])
    for name in {tuple([UNIT.replace(NEW, OLD), f"qa-229-hourly-{OLD}-controller-v1.service", f"horizon-229-hourly-transaction-demotion-{OLD}-protective-v1.service"])!r}:
        state = props(name, "ActiveState,MainPID,ControlGroup,Job")
        assert state["ActiveState"] in ("inactive", "failed") and state["MainPID"] == "0"
        assert not state["ControlGroup"] and not state["Job"] and not (Path("/sys/fs/cgroup/system.slice") / name).exists()
    assert props("horizon-229-hourly-transaction-demotion-{OLD}-protective-v1.timer", "ActiveState,Job") == {{"ActiveState": "inactive", "Job": ""}}
    assert source["worker"]["sha256"] == "{WORKER_SHA}"

'''
    code = once(code, "def prepare():\n", checks + "\ndef prepare():\n    check_previous()\n")
    anchor = "    guard = read(guard_receipt)"
    code = once(code, anchor, '''    assert guard_receipt == source["guard_acceptance"]
    assert fixture["sha256"] == source["startup_fixture"]["sha256"]
''' + anchor)
    anchor = '        quote = roster["epoch229_hourly_demotion_quote"]'
    code = once(code, anchor, '''        check_previous()
        release = read(ref(BASE / "horizon229-98944218-scratch96-fleet-v1/acceptance.json"))
        assert release["schema"] == "foundation-epoch229-scratch96-fleet-release-v1"
        assert release["scope"] == SOURCE and release["roster"] == ref(roster_image)
        assert release["launcher"] == ref(Path(__file__)) and not release["publication_authorized"]
        assert release["cycle"] == ref(Path(release["cycle"]["path"]))
        cadence_unit = "foundation-publication-cadence-v222"
        assert release["cycle"]["path"] + " run ;" in props(cadence_unit + ".service", "ExecStart")["ExecStart"]
        assert props(cadence_unit + ".timer", "ActiveState,Unit") == {"ActiveState": "active", "Unit": cadence_unit + ".service"}
''' + anchor)
    anchor = '        assert quote["producer_cpus"]'
    code = once(code, anchor, '''        assert quote["maximum_scratch_used_bytes"] == 94 << 30 and quote["maximum_swap_bytes"] == 0
        assert (quote["guard_memory_bytes"], quote["launcher_memory_bytes"]) == (1 << 30, 512 << 20)
        assert (quote["home_tree_bytes"], quote["external_evidence_bytes"]) == (HOME, 80 << 20)
        assert roster["capacity"]["candidate_total_memory_bytes"] == MEMORY + (1 << 30) + (512 << 20)
        assert roster["capacity"]["candidate_disk_bytes"] == HOME + (80 << 20)
        assert roster["epoch229_scratch96_supervisor"]["InvocationID"] == supervisor["InvocationID"]
''' + anchor)
    return code.encode()


def render_fixture(raw):
    assert hashlib.sha256(raw).hexdigest() == "231b18574c40ee3b52b6b0126b28ec789bd995e5982e217809d8c14111b1c7f7"
    code = raw.decode()
    code = once(code, 'launcher_path=Path(sys.argv[1])', f'''import hashlib
import stat
if not __debug__ or os.geteuid() != 0 or len(sys.argv) != 3:
    raise RuntimeError("the guarded fixture needs its admitted helper and receipt under root with assertions")

def checked(path, digest):
    info = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
    assert info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o222
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == digest
    return raw

assets = Path("{ASSETS}")
fit = json.loads(checked(assets / "fixture-fit.json", sys.argv[2]))
launcher_path = Path(sys.argv[1])
assert launcher_path == assets / "epoch229_scratch96_fixture_helper.py"
assert fit["fixture_helper"]["path"] == str(launcher_path)
helper_raw = checked(launcher_path, fit["fixture_helper"]["sha256"])
assert Path(__file__) == assets / "qualify-startup.py" and fit["fixture"]["path"] == __file__
checked(Path(__file__), fit["fixture"]["sha256"])''')
    code = once(code, "spec.loader.exec_module(launch)", 'exec(compile(helper_raw, str(launcher_path), "exec"), launch.__dict__)')
    old_guard = '''scope = {"guard_reference": launch.read({"path":"/var/lib/jetstreamer/horizon229-98940329-capture-guard-v1/acceptance.json",
     "sha256":"6314af98c9528445c25756eba55aec027900238da57b118e45c13477e27ad677"})["guard"]}'''
    new_guard = f'''import fcntl
import time
cycle_lock = launch.LOCK.open("rb")
fcntl.flock(cycle_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
assert fit["schema"] == "foundation-epoch229-scratch96-fixture-fit-v1" and fit["admitted"] is True
assert fit["unit"] == launch.UNIT and fit["guard"] == launch.ref(Path("{GUARD}") / "guard")
assert 0 <= time.time() - fit["recorded_unix_seconds"] <= 120
assert fit["fixture_memory_bytes"] >= 1 << 30 and fit["fixture_disk_bytes"] >= 16 << 20
assert fit["cpu_exclusions"] == [0, 1, 2, 3, 4, 5, 7, 11, 12, 64, 65, 66, 67, 68, 69, 71, 75, 76]
roster = launch.read(fit["roster"])
floor = roster["capacity"]["guard_floor_bytes"]
assert floor > 0 and all(fit["margins"][key] >= 0 for key in ("hard_ram_bytes", "remaining_ram_bytes", "protected_home_bytes"))
required_disk_bytes = roster["capacity"]["protected_existing_disk_bytes"] + fit["fixture_disk_bytes"]
launch.check_peers(roster, required_disk_bytes)
scope = {{"guard_reference": fit["guard"]}}'''
    code = once(code, old_guard, new_guard)
    assert code.count(OLD) == 3
    code = code.replace(OLD, NEW)
    assert code.count("3_770_104_987_645") == 3
    code = code.replace("3_770_104_987_645", "floor")
    anchor = 'assert not root.exists() and not state.exists()'
    code = once(code, anchor, f'''assert launch.ref(assets / "epoch229_demotion_startup.py")["sha256"] == "{RUNNER_SHA}"
assert launch.ref(assets / "epoch227_split_startup.py")["sha256"] == "{ISSUER_SHA}"
assert launch.ref(Path(__file__).with_name("inert"))["sha256"] == "{INERT_SHA}"
''' + anchor)
    code = once(code, "    child=subprocess.Popen", "    launch.check_peers(roster, required_disk_bytes)\n    child=subprocess.Popen")
    return code.encode()


def main():
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", choices=("fixture-helper", "fixture", "scope", "launcher"))
    parser.add_argument("destination", type=Path)
    request = parser.parse_args()
    if request.artifact == "scope":
        raw = render_scope()
    elif request.artifact == "fixture":
        raw = render_fixture((OLD_ASSETS / "qualify-startup.py").read_bytes())
    elif request.artifact == "fixture-helper":
        raw = fixture_helper(OLD_LAUNCHER.read_bytes())
    else:
        expected = hashlib.sha256(render_scope()).hexdigest()
        raw = render_launcher(OLD_LAUNCHER.read_bytes(), sealed(SCOPE, expected)["sha256"])
    if request.artifact != "scope":
        compile(raw, str(request.destination), "exec")
    with request.destination.open("xb") as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())


if __name__ == "__main__":
    main()
