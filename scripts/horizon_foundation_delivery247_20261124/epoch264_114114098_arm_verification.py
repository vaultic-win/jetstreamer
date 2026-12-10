"""Enroll the interval's private verification in the running terminal watcher's success handoff."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys

BASE = Path("/var/lib/jetstreamer")
RUNTIME = BASE / "horizon264-114114098-standalone-disk-v2"
STATE = BASE / "horizon264-114114098-recovery-private-verification-v1"
ACTOR = "scripts/horizon_foundation_delivery247_20261124/epoch264_114114098_recovery_verify.py"
REPO = "/home/ubuntu/workspace/jetstreamer"
SYSTEM = Path("/run/systemd/system")
RELEASE = "329db82be872725516a9f9e2bfed6cc6da0889c20e738ae91b5e02b959bfde91"


def trusted_file(path, data, mode=0o400):
    if not path.exists():
        with path.open("xb") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        fd = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == 0 and stat.S_IMODE(info.st_mode) == mode
    assert path.read_bytes() == data and path.resolve() == path


def git(*args):
    return subprocess.check_output(["git", "-c", "safe.directory=" + REPO, "-C", REPO, *args])


def units(actor, scope_sha):
    common = """[Service]
Type=exec
AllowedCPUs=47
CPUAffinity=47
MemoryMax=1G
MemorySwapMax=0
TasksMax=64
RuntimeMaxSec=180
PrivateNetwork=yes
NoNewPrivileges=yes
UMask=0077
KillMode=control-group
Restart=no
"""
    return {name: f"[Unit]\nDescription=Private epoch 264 checkpoint verification {action}\n" +
            common + f"ExecStart=/usr/bin/python3 -IB {STATE}/verify-private.py {action}{arg}\n"
            for name, action, arg in [(actor["DISPATCH"], "dispatch", " " + scope_sha),
                                      (actor["COLLECTION"], "collect", "")]}


def arm(revision, roster_sha):
    assert __debug__ and os.getuid() == 0 and re.fullmatch(r"[0-9a-f]{40}", revision)
    assert re.fullmatch(r"[0-9a-f]{64}", roster_sha)
    git("merge-base", "--is-ancestor", revision, "origin/account-updates")
    source = git("show", f"{revision}:{ACTOR}")
    assert source == git("show", f"origin/account-updates:{ACTOR}")
    STATE.mkdir(mode=0o700, exist_ok=True)
    assert STATE.resolve() == STATE and STATE.stat().st_uid == 0 and not STATE.stat().st_mode & 0o022
    actor_path = STATE / "verify-private.py"
    trusted_file(actor_path, source)
    actor = runpy.run_path(str(actor_path))
    h = actor["helper"]()
    ref, bound, props = (h[k] for k in ("reference", "bound", "props"))
    launch = ref(RUNTIME / "cadence-registration.json")
    watcher = ref(RUNTIME / "terminal-watcher.json")
    assert launch["sha256"] == actor["REGISTRATION_SHA"] and watcher["sha256"] == actor["WATCHER_SHA"]
    qualified = actor["plan"]()
    roster = {"path": str(actor["VERIFICATION_ROSTER"]), "sha256": roster_sha}
    actor["verification_roster"](roster)
    release = {"path": str(RUNTIME / f"dispatch-release-{RELEASE}.json"), "sha256": RELEASE}
    assert bound(release)["standalone264_114114098"]["profile"] == ref(RUNTIME / "profile.json")
    doc = dict(schema="foundation-epoch264-114114098-private-verification-scope-v1", actor=ref(actor_path),
               actor_source=ACTOR, actor_revision=revision, producer=actor["PRODUCER"], reader=qualified["reader"],
               guarded_replay_profile=ref(RUNTIME / "profile.json"), roster_release=release, verification_roster=roster,
               registration=launch, terminal_watcher=watcher, verifier_cpus=[42, 43], handback_unit=actor["DISPATCH"],
               collection_unit=actor["COLLECTION"], publication_authorized=False)
    scope = h["publish"](STATE / "dispatch-scope.json", doc)
    rendered = units(actor, scope["sha256"])
    for name, content in rendered.items():
        trusted_file(STATE / name, content.encode(), 0o444)
    subprocess.run(["systemd-analyze", "verify", *(str(STATE / n) for n in rendered)], check=True, timeout=30,
                   env=dict(os.environ, SYSTEMD_UNIT_PATH=f"{STATE}:/usr/lib/systemd/system"))
    manager_fields = "Id,InvocationID,MainPID,ActiveState,ControlGroup"
    with (BASE / "horizon-seven-publication-controller-v222/cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        protected = {name: props(name, manager_fields) for name in (actor["PRODUCER"], actor["WATCHER"])}
        assert protected[actor["PRODUCER"]]["InvocationID"] == actor["INVOCATION"]
        before = protected[actor["WATCHER"]]
        assert before["InvocationID"] == bound(watcher)["watcher"]["InvocationID"]
        assert all(v["ActiveState"] == "active" and int(v["MainPID"]) for v in protected.values())
        assert not (RUNTIME / "terminal.json").exists() and not (STATE / "admission.json").exists()
        for name in rendered:
            path = SYSTEM / name
            properties = props(name, "LoadState,ActiveState,Job,FragmentPath")
            assert properties["ActiveState"] == "inactive" and not properties["Job"]
            if properties["FragmentPath"]:
                assert Path(properties["FragmentPath"]).resolve() == STATE / name
            if not path.is_symlink():
                path.symlink_to(STATE / name)
            assert path.resolve() == STATE / name
        previous = props(actor["WATCHER"], "OnSuccess")["OnSuccess"]
        assert previous in ("", actor["DISPATCH"])
        dropin = SYSTEM / (actor["WATCHER"] + ".d")
        dropin.mkdir(mode=0o755, exist_ok=True)
        assert dropin.resolve() == dropin and dropin.stat().st_uid == 0 and not dropin.stat().st_mode & 0o022
        enrollment = dropin / "90-epoch264-private-verification.conf"
        trusted_file(enrollment, f"[Unit]\nOnSuccess={actor['DISPATCH']}\n".encode(), 0o444)
        subprocess.run(["systemctl", "daemon-reload"], check=True, timeout=60)
        assert props(actor["WATCHER"], "OnSuccess")["OnSuccess"] == actor["DISPATCH"]
        assert protected == {name: props(name, manager_fields) for name in protected}
        loaded = {}
        for name in rendered:
            row = props(name, "FragmentPath,ExecStart,AllowedCPUs,MemoryMax,MemorySwapMax,ActiveState,Job")
            assert Path(row["FragmentPath"]).resolve() == STATE / name and str(actor_path) in row["ExecStart"]
            assert row["AllowedCPUs"] == "47" and row["MemoryMax"] == str(1 << 30) and row["MemorySwapMax"] == "0"
            assert row["ActiveState"] == "inactive" and not row["Job"]
            loaded[name] = row
        return h["publish"](STATE / "installation.json", dict(scope=scope, registration=launch, watcher=watcher,
                   units=loaded, enrollment=ref(enrollment), source_revision=revision, protected=protected,
                   next_action=actor["DISPATCH"], admission_issued=False, publication_authorized=False))


if __name__ == "__main__":
    print(json.dumps(arm(*sys.argv[1:]), sort_keys=True))
