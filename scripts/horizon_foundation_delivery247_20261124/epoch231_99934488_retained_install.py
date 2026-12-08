"""Install and dispatch the qualified private epoch 231 replay."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
KIT = Path(__file__).resolve().parent
BUNDLE = KIT / "release-assets"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
PREVIOUS = BASE / "horizon264-114072666-retained-split-fleet-v1/acceptance.json"
STATE = BASE / "horizon231-99934488-retained-runtime-v1"
CLOSE230 = BASE / "horizon230-99625903-retained-runtime-v1/verification-run-v1/verified-drain.json"
OLD230 = "horizon-qualify-230-retained-99625903-split-v1.service"
CADENCE_FIELDS = "ActiveState,Job,Result,ExecStart,ExecStartPost,OnSuccess"
TIMER_FIELDS = "ActiveState,InvocationID,Unit,NextElapseUSecMonotonic"


class Waiting(Exception):
    pass


def write(ops, path, contents, mode=0o400):
    if path.exists():
        sealed = path.stat()
        assert path.resolve() == path and sealed.st_uid == 0
        assert not sealed.st_mode & 0o222 and path.read_bytes() == contents
    else:
        with path.open("xb") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
        directory = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    return ops["ref"](path)


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    with HELPER.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    ops = runpy.run_path(str(HELPER))
    ref, bound, props, run, seal = (ops[key] for key in ("ref", "bound", "props", "run", "seal"))
    sys.path[:0] = [str(BUNDLE), str(CONTROL), str(BASE / "horizon249-delivery-v214-tools")]
    import epoch231_99934488_retained_cadence as adapter
    import epoch231_99934488_retained_launch as launcher

    profile, preflight, scope, _ = launcher.asset_scope(ops)
    token = ref(STATE / "token-access-validation.json")
    assert bound(token)["cgroup_drained"] and not bound(token)["worker_execution"]
    qualified = ref(KIT / "qualified-controls.json")
    acceptance = bound(qualified)
    assert acceptance["preflight"] == preflight and acceptance["same_cutoff_equivalent"]
    assert acceptance["admission_issued"] is acceptance["publication_authorized"] is False
    build = bound(acceptance["build"])
    revision = build["revision"]
    source_tree = bound(ref(KIT / "recipe.json"))["tree"]
    git = ["/usr/sbin/runuser", "-u", "ubuntu", "--", "git", "-C", source_tree]
    subprocess.run([*git, "merge-base", "--is-ancestor", revision, "origin/account-updates"], check=True, timeout=15)
    artifact = acceptance["artifacts"]
    assert all(ref(item["path"]) == item for item in artifact.values())

    previous_ref = ref(PREVIOUS)
    previous = bound(previous_ref)
    assert previous["binding"] == ref(adapter.PREVIOUS_BINDING)
    baseline_cycle = Path(previous["cycle"]["path"])
    assert ref(baseline_cycle) == previous["cycle"]
    cycle = adapter.render_cycle(baseline_cycle.read_bytes())
    installer_receipt = KIT / "cadence-installed.json"
    cadence = ops["CADENCE"]
    timer_unit = ops["TIMER"]
    timer_cap = Path("/etc/systemd/system") / (cadence + ".d") / ("z" * 247 + "-81.conf")

    def quote():
        observed = props(cadence, CADENCE_FIELDS)
        if (observed["ActiveState"], observed["Job"], observed["Result"]) != ("inactive", "", "success"):
            raise Waiting("standing observation has not closed successfully")
        tick = run("busctl", "get-property", "org.freedesktop.systemd1",
                   "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                   "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
        if int(tick.split()[1]) / 1e6 - time.monotonic() < 240:
            raise Waiting("next standing observation is too close for guard and launcher")
        if "gent-foundation-dashboard.service" in run("systemctl", "list-units",
                "--type=service", "--state=running,activating", "--plain", "--no-pager", "--no-legend"):
            raise Waiting("standing dashboard publishing is active")
        path = BASE / f"horizon262-foundation-roster-231-99934488-install-{time.time_ns()}"
        sampled = subprocess.run([artifact["horizon-native262-foundation-roster"]["path"], str(path), launcher.FLAG],
                                 capture_output=True, text=True, timeout=75)
        if sampled.returncode:
            if any(term in sampled.stderr for term in ("stale/future", "lock is busy", "changed across")):
                raise Waiting(sampled.stderr.strip())
            raise RuntimeError(sampled.stderr.strip())
        reference = json.loads(sampled.stdout)
        assert reference == ref(path / "roster.json")
        roster = bound(reference)
        if not roster["capacity"]["fits"]:
            raise Waiting(f"fresh epoch 231 quote does not fit: {reference}")
        return observed, reference, roster

    def install():
        # The existing 230 verifier's sealed release resolver ends at 264.
        # Keep that release installed through the already armed final verification.
        if not CLOSE230.is_file():
            terminal = CLOSE230.parents[1] / "terminal.json"
            if not terminal.is_file() or bound(ref(terminal))["state"] == "checkpoint-verified":
                raise Waiting("existing epoch 230 checkpoint verification still needs its installed cadence")
            assert props(OLD230, "ActiveState,MainPID,ControlGroup") == {
                "ActiveState": "inactive", "MainPID": "0", "ControlGroup": "",
            }
            assert bound(ref(terminal))["guard_drained"]
        before, native_quote, roster = quote()
        assert previous["binding"]["path"] + " run" in before["ExecStart"]
        with (CONTROL / "cycle.lock").open("rb") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Waiting("standing operation lock is held") from None
            if props(cadence, CADENCE_FIELDS) != before:
                raise Waiting("standing observation changed before install")
            timer = props(timer_unit, TIMER_FIELDS)
            assert timer["ActiveState"] == "active" and timer["InvocationID"] == ops["TIMER_IID"]
            assert all(path.name < timer_cap.name for path in timer_cap.parent.glob("*.conf"))
            fields = "ActiveState,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax"
            owners = {name: props(name, fields) for name in roster["owners"]}
            if any(current != {key: roster["owners"][name]["systemd"][key] for key in current}
                   for name, current in owners.items()):
                raise Waiting("protected owners changed before install")
            timers = {row["timer"]: props(row["timer"], "ActiveState,InvocationID,Unit")
                      for row in roster["periodic_guards"].values()}
            adapter.RELEASE.parent.mkdir(mode=0o700, exist_ok=True)
            binding = write(ops, CONTROL / Path(adapter.__file__).name, Path(adapter.__file__).read_bytes())
            launch_ref = write(ops, adapter.RELEASE.parent / Path(launcher.__file__).name,
                               Path(launcher.__file__).read_bytes())
            release = {
                "schema": "foundation-epoch231-99934488-retained-fleet-release-v1",
                "previous_release": previous_ref, "previous_binding": previous["binding"],
                "previous_cycle": previous["cycle"], "previous_fleet": acceptance["baseline_image"],
                "cycle": write(ops, adapter.CYCLE, cycle), "binding": binding, "launcher": launch_ref,
                "profile": profile, "preflight": preflight, "token": token, "qualification": qualified,
                "fleet": artifact["jetstreamer-r2"], "roster": artifact["horizon-native262-foundation-roster"],
                "collector": artifact["horizon266-overlap-compare"], "build": acceptance["build"],
                "admission_authorized": False, "publication_authorized": False,
            }
            launcher.check_fit(ops, roster, scope, release)
            deployed = ref(adapter.RELEASE) if adapter.RELEASE.exists() else seal(adapter.RELEASE, release)
            assert bound(deployed) == release
            assert runpy.run_path(binding["path"])["checked_release"]() == release
            try:
                config = f"[Service]\nExecStart=\nExecStart=/usr/bin/python3 -B {binding['path']} run\n"
                with timer_cap.open("x") as stream:
                    os.fchmod(stream.fileno(), 0o644)
                    stream.write(config)
                    stream.flush()
                    os.fsync(stream.fileno())
                run("systemctl", "daemon-reload", timeout=35)
                after = props(cadence, CADENCE_FIELDS)
                assert after["ActiveState"] == "inactive" and not after["Job"]
                assert binding["path"] + " run" in after["ExecStart"]
                command = re.compile(r"path=(.*?) ; argv\[\]=(.*?) ; ignore_errors=(\w+)")
                assert command.findall(after["ExecStartPost"]) == command.findall(before["ExecStartPost"])
                assert set(after["OnSuccess"].split()) == set(before["OnSuccess"].split())
                assert props(timer_unit, TIMER_FIELDS) == timer
                assert {name: props(name, fields) for name in owners} == owners
                assert {name: props(name, "ActiveState,InvocationID,Unit") for name in timers} == timers
            except BaseException:
                if timer_cap.exists():
                    timer_cap.rename(KIT / f"rolled-back-cadence-{time.time_ns()}.conf")
                    run("systemctl", "daemon-reload", timeout=35)
                raise
            return seal(installer_receipt, {
                "release": deployed, "dropin": ref(timer_cap), "quote": native_quote, "timer": timer,
                "original_owners": owners, "original_guards": timers,
                "admission_issued": False, "publication_authorized": False,
            })

    with (KIT / "install-and-launch.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        until = time.monotonic() + 3 * 3600
        last = None
        while time.monotonic() < until:
            try:
                receipt = ref(installer_receipt) if installer_receipt.exists() else install()
                if (STATE / "cadence-registration.json").exists():
                    registered = bound(ref(STATE / "cadence-registration.json"))
                    live = props(adapter.UNIT, "ActiveState,InvocationID,MainPID")
                    assert live == {"ActiveState": "active", "InvocationID": registered["invocation_id"],
                                    "MainPID": str(registered["main_pid"])}
                    assert (STATE / "terminal-watcher.json").exists()
                    return
                observed, _, roster = quote()
                release = bound(bound(receipt)["release"])
                assert release["binding"]["path"] + " run" in observed["ExecStart"]
                launcher.check_fit(ops, roster, scope, release)
                environment = os.environ | {
                    "CODEX_THREAD_ID": "01a1f8f4-293b-7a91-a36e-2e7658bba721",
                    "PYTHONPATH": str(BASE / "horizon249-delivery-v214-tools"),
                }
                subprocess.run(["/usr/bin/python3", "-B", release["launcher"]["path"], "--launch"],
                               check=True, env=environment, timeout=270)
                return
            except Waiting as error:
                if str(error) != last:
                    print(error, flush=True)
                    last = str(error)
                time.sleep(20)
        raise TimeoutError(f"no exact epoch 231 installation and launch window: {last}")


if __name__ == "__main__":
    main()
