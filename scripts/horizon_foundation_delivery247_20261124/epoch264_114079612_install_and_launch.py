"""Install qualified epoch 264 controls and dispatch after a fresh native fit."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
KIT = Path(__file__).resolve().parent
BUNDLE = KIT / "release-assets"
PREVIOUS = BASE / "horizon231-99934488-retained-fleet-v1/acceptance.json"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
FIXTURE = BASE / "horizon264-114079612-retained-split-fixture-tools-v1/fixture_support.py"
LAUNCHER = "epoch264_114058310_split_launch.py"
CADENCE_FIELDS = "ActiveState,Job,Result,ExecStart,OnSuccess"
OWNER_FIELDS = "ActiveState,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax"
TIMER_FIELDS = "ActiveState,InvocationID,Unit,NextElapseUSecMonotonic"


def create(path, contents, mode=0o400):
    if path.exists():
        info = path.stat()
        assert path.resolve() == path and info.st_uid == 0 and path.read_bytes() == contents
        assert (info.st_mode & 0o777) == mode
        return
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(), mode)
        stream.write(contents)
        stream.flush()
        os.fsync(stream.fileno())
    descriptor = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    with HELPER.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    ops = runpy.run_path(str(HELPER))
    ref, bound, props, run, seal = (ops[name] for name in ("ref", "bound", "props", "run", "seal"))
    sys.path[:0] = [str(BUNDLE), str(CONTROL), str(BASE / "horizon249-delivery-v214-tools")]
    import epoch264_114079612_retained_cadence as adapter

    qref = ref(KIT / "qualified-controls.json")
    qualification = bound(qref)
    build = bound(qualification["build"])
    recipe = bound(ref(KIT / "recipe.json"))
    assert qualification["same_cutoff_equivalent"] and qualification["admission_issued"] is False
    assert qualification["publication_authorized"] is False
    assert qualification["profile"] == build["profile"] == ref(adapter.STATE / "profile.json")
    assert qualification["preflight"] == build["preflight"] == ref(adapter.STATE / "preflight.json")
    assert build["revision"] == recipe["revision"]
    git = ["/usr/sbin/runuser", "-u", "ubuntu", "--", "git", "-C", recipe["tree"]]
    subprocess.run([*git, "merge-base", "--is-ancestor", recipe["revision"], "origin/account-updates"],
                   check=True, timeout=20)

    prevref = ref(PREVIOUS)
    previous = bound(prevref)
    assert previous["cycle"] == ref(adapter.PREVIOUS_CYCLE) and previous["binding"] == ref(adapter.PREVIOUS_BINDING)
    assert previous["binding"]["sha256"] == adapter.PREVIOUS_BINDING_SHA
    assert qualification["previous_fleet"] == previous["fleet"]
    assert all(ref(qualification[key]["path"]) == qualification[key] for key in ("fleet", "roster", "collector"))
    cadence = ops["CADENCE"]
    timer_unit = ops["TIMER"]
    dropin = Path("/etc/systemd/system") / f"{cadence}.d" / ("z" * 247 + "-82.conf")
    installation = KIT / "cadence-installed.json"

    def check_window():
        observed = props(cadence, CADENCE_FIELDS)
        if (observed["ActiveState"], observed["Job"], observed["Result"]) != ("inactive", "", "success"):
            return None
        value = run("busctl", "get-property", "org.freedesktop.systemd1",
                    "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                    "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
        if int(value.split()[1]) / 1e6 - time.monotonic() < 240:
            return None
        dashboard = props("gent-foundation-dashboard.service", "ActiveState,Job")
        return observed if dashboard == {"ActiveState": "inactive", "Job": ""} else None

    def quote():
        directory = BASE / f"horizon262-foundation-roster-264-114079612-install-{time.time_ns()}"
        result = json.loads(run(qualification["roster"]["path"], str(directory),
                                "--checkpoint264-114079612-retained-split-quote", timeout=80))
        assert result == ref(directory / "roster.json")
        roster = bound(result)
        capacity = roster["capacity"]
        assert roster["schema"] == "foundation-epoch264-114079612-split-roster-binding-v1"
        assert not roster["admission_issued"] and not roster["publication_authorized"]
        assert capacity["candidate_disk_bytes"] == (8 << 30) + (128 << 20)
        assert capacity["candidate_total_memory_bytes"] == 323 << 30
        return result, roster

    with (KIT / "install-and-launch.lock").open("ab") as controller:
        fcntl.flock(controller, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (adapter.STATE / "cadence-registration.json").exists():
            registration = bound(ref(adapter.STATE / "cadence-registration.json"))
            assert registration["unit"] == adapter.UNIT and registration["profile"] == build["profile"]
            return
        assert not (adapter.STATE / "admission.json").exists()
        before = check_window()
        if before is None:
            print("Waiting for a complete cadence window for epoch 264 admission", flush=True)
            return
        native_ref, roster = quote()
        if not roster["capacity"]["fits"]:
            print(json.dumps({"fit": native_ref, "capacity": roster["capacity"]}), flush=True)
            return
        if not installation.exists():
            assert previous["binding"]["path"] + " run" in before["ExecStart"]
            with (CONTROL / "cycle.lock").open("rb") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                assert check_window() == before
                assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
                timer = props(timer_unit, TIMER_FIELDS)
                assert timer["ActiveState"] == "active" and timer["InvocationID"] == ops["TIMER_IID"]
                owners = {name: props(name, OWNER_FIELDS) for name in roster["owners"]}
                assert all(owner == {key: roster["owners"][name]["systemd"][key] for key in owner}
                           for name, owner in owners.items())
                assert all(item.name < dropin.name for item in dropin.parent.glob("*.conf"))
                assert not dropin.exists()
                adapter.RELEASE.parent.mkdir(mode=0o700, exist_ok=True)
                binding = CONTROL / Path(adapter.__file__).name
                launcher = adapter.RELEASE.parent / LAUNCHER
                create(binding, Path(adapter.__file__).read_bytes())
                create(launcher, (BUNDLE / LAUNCHER).read_bytes())
                create(adapter.CYCLE, adapter.render_cycle(adapter.PREVIOUS_CYCLE.read_bytes()))
                release = {
                    **{key: qualification[key] for key in ("fleet", "roster", "collector", "build", "profile", "preflight")},
                    "schema": "foundation-epoch264-114079612-retained-split-fleet-release-v1",
                    "qualification": qref, "previous_release": prevref, "previous_fleet": previous["fleet"],
                    "previous_cycle": previous["cycle"], "previous_binding": previous["binding"],
                    "fixture_support": ref(FIXTURE), "cycle": ref(adapter.CYCLE), "launcher": ref(launcher),
                    "binding": ref(binding), "cadence_entry": ref(binding),
                    "publication_authorized": False, "admission_authorized": False,
                }
                accepted = ref(adapter.RELEASE) if adapter.RELEASE.exists() else seal(adapter.RELEASE, release)
                assert bound(accepted) == release
                assert runpy.run_path(str(binding))["checked_release"]() == release
                try:
                    create(dropin, f"[Service]\nExecStart=\nExecStart=/usr/bin/python3 -B {binding} run\n".encode(), 0o644)
                    run("systemctl", "daemon-reload", timeout=35)
                    after = props(cadence, CADENCE_FIELDS)
                    assert after["ActiveState"] == "inactive" and not after["Job"]
                    assert str(binding) + " run" in after["ExecStart"]
                    assert set(after["OnSuccess"].split()) == set(before["OnSuccess"].split())
                    assert props(timer_unit, TIMER_FIELDS) == timer
                    assert {name: props(name, OWNER_FIELDS) for name in owners} == owners
                except BaseException:
                    if dropin.exists():
                        dropin.rename(KIT / f"rolled-back-cadence-{time.time_ns()}.conf")
                        run("systemctl", "daemon-reload", timeout=35)
                    raise
                print(json.dumps(seal(installation, {
                    "release": accepted, "dropin": ref(dropin), "quote": native_ref,
                    "owners": owners, "timer": timer, "publication_authorized": False,
                })), flush=True)

        installed = bound(ref(installation))
        release = bound(installed["release"])
        if not check_window():
            print("Cadence installed. Waiting for an admission window.", flush=True)
            return
        assert release["cadence_entry"]["path"] + " run" in props(cadence, "ExecStart")["ExecStart"]
        assert ref(release["launcher"]["path"]) == release["launcher"]
        subprocess.run(["/usr/bin/python3", "-IB", release["launcher"]["path"], "--retained-114079612"],
                       check=True, timeout=280)


if __name__ == "__main__":
    main()
