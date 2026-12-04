"""Check the exact epoch 166 successor mounts under the replay user."""

import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from next166_bootstrap import COMPLETED, SCOPES, STAGING
import following166_capacity as following
import next_checkpoint166_capacity as successor
import next_checkpoint166_72050466_inputs as after_72050466
import next_checkpoint166_72057246_restore as after_72057246
from next166_enrollment import AFTER_72029823
from next166_capacity import NEXT_UNIT, checked_source
from capture_enrollment_runtime import RUNTIME, document, need, read, selected
from following_prepare import git, save

STATE = RUNTIME / "epoch166-from-72004310-20261202-v1"
GUARD = RUNTIME / "epoch166-from-72004310-guard-20261202-v1" / "GUARD_QUALIFIED.json"

# This runs inside the replica mount namespace as the replay user.
CHECK = r"""
import json, os, stat, sys
from pathlib import Path

assert (os.getuid(), os.getgid()) == (1001, 1003)
assert os.getcwd() == sys.argv[2]
mounts = {}
for line in Path("/proc/self/mountinfo").read_text().splitlines():
    fields = line.split()
    mounts.setdefault(fields[4], []).append(fields[5].split(","))
expected = json.loads(sys.argv[1])
result = {}
for target, binding in expected.items():
    assert any("ro" in options for options in mounts.get(target, [])), target
    path = Path(target)
    assert os.statvfs(path).f_flag & os.ST_RDONLY, target
    info = path.stat()
    actual = [info.st_dev, info.st_ino, info.st_size, info.st_uid, info.st_gid, stat.S_IFMT(info.st_mode)]
    assert actual == binding, (target, actual, binding)
    if stat.S_ISREG(info.st_mode):
        with path.open("rb") as stream:
            magic = stream.read(4)
        assert magic and (not target.endswith(".tar.zst") or magic == bytes.fromhex("28b52ffd")), target
    else:
        next(path.iterdir(), None)
    result[target] = actual
print(json.dumps({"mounts": result, "invocation": os.environ["INVOCATION_ID"]}, sort_keys=True))
"""


def identity(path):
    metadata = path.stat()
    return [metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_uid, metadata.st_gid,
            stat.S_IFMT(metadata.st_mode)]


def preflight(*, state=STATE, guard_path=GUARD, completed=COMPLETED, staging=STAGING,
              source_reader=checked_source, unit_name=NEXT_UNIT):
    workspace = Path(__file__).resolve().parents[2]
    revision = git(workspace, "rev-parse", "HEAD").decode().strip()
    git(workspace, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    member = Path(__file__).resolve()
    need(git(workspace, "show", f"{revision}:{member.relative_to(workspace)}") == member.read_bytes(),
         "different published mount preflight")
    root_pin, root = document(state / "SUCCESSOR_ROOT.json")
    guard_pin, guard = document(guard_path)
    boot_pin, boot = document(completed)
    source, _, bootstrap = source_reader()
    snapshot = staging / Path(bootstrap["name"]).name
    quote = read(boot["booking"])
    info = snapshot.stat()
    need(guard["root"] == root_pin and guard["inputs"] == root["input_deployment"]
         and not guard["production_started"] and guard["cases"]["exact"]["result"]["validated"]
         and quote["source"] == source and quote["archive"] == bootstrap
         and boot["path"] == str(snapshot) == quote["target"] and not boot["replay_admitted"]
         and (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_uid) ==
         tuple(boot["snapshot"][key] for key in ("device", "inode", "size", "mtime_ns", "uid")),
         "successor mounts are missing the sealed guard or authenticated bootstrap")
    unit = selected(root["input_deployment"], unit_name)
    text = Path(unit["path"]).read_text()
    properties = {}
    binds = {}
    for line in text.splitlines():
        if line.startswith("BindReadOnlyPaths="):
            original, target = line.split("=", 1)[1].split(":")
            binds[target] = original
        elif line.startswith(("User=", "Group=", "WorkingDirectory=", "NoExecPaths=", "ExecPaths=",
                              "InaccessiblePaths=", "ReadWritePaths=", "ProtectHome=", "ProtectSystem=",
                              "NoNewPrivileges=", "PrivateTmp=", "PrivateDevices=")):
            name, value = line.split("=", 1)
            properties[name] = value
    need(len(binds) == 8 and str(snapshot) in binds.values()
         and properties["WorkingDirectory"] == str(Path(root["root"]) / "ledger"),
         "different prepared successor mount unit")
    expected = {}
    for projected, original in binds.items():
        path = Path(original)
        need(path.resolve(strict=True) == path, "indirect replay input: " + original)
        expected[projected] = identity(path)
    stamp = time.time_ns()
    probe = f"horizon-control-166-namespace-{stamp}.service"
    argv = [
        "/usr/bin/systemd-run", "--quiet", "--wait", "--pipe", "--service-type=exec", "--unit=" + probe,
        "--property=MemoryMax=256M", "--property=MemorySwapMax=0", "--property=CPUQuota=50%",
        "--property=TasksMax=64", "--property=RuntimeMaxSec=45", "--property=PrivateNetwork=yes",
        *(f"--property={key}={value}" for key, value in properties.items()),
        *(f"--property=BindReadOnlyPaths={original}:{projected}" for projected, original in binds.items()),
        "--", "/usr/bin/python3", "-IB", "-c", CHECK, json.dumps(expected), properties["WorkingDirectory"],
    ]
    checked = json.loads(subprocess.check_output(argv, text=True, timeout=65))
    need(checked["mounts"] == expected
         and all(identity(Path(original)) == expected[projected] for projected, original in binds.items()),
         "mount sources changed during namespace preflight")
    return save(state / f"NAMESPACE_{stamp}.json", dict(
        root=root_pin, guard=guard_pin, source=source, bootstrap=boot_pin, unit=unit, probe=probe,
        revision=revision, read_only_mounts=checked, replay_started=False,
    ))


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the successor namespace operator")
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap-slot", type=int, choices=SCOPES, default=72_004_310)
    slot = parser.parse_args().bootstrap_slot
    if slot == after_72057246.BOOT:
        scope = SCOPES[slot]
        state = RUNTIME / "epoch166-from-72057246-20261204-v1"
        guard = RUNTIME / "epoch166-from-72057246-guard-20261204-v1/GUARD_QUALIFIED.json"
        result = preflight(state=state, guard_path=guard, completed=scope.state / "BOOTSTRAP_RESTORED.json",
                           staging=scope.staging, source_reader=scope.pricing.checked_source,
                           unit_name=scope.pricing.UNIT)
    elif slot == after_72050466.BOOT:
        scope = SCOPES[slot]
        state = RUNTIME / "epoch166-from-72050466-20261203-v1"
        guard = RUNTIME / "epoch166-from-72050466-guard-20261203-236g-v1/GUARD_QUALIFIED.json"
        result = preflight(state=state, guard_path=guard, completed=scope.state / "BOOTSTRAP_RESTORED.json",
                           staging=scope.staging, source_reader=scope.pricing.checked_source,
                           unit_name=scope.pricing.UNIT)
    elif slot == AFTER_72029823.boot:
        scope = SCOPES[slot]
        guard = RUNTIME / "epoch166-from-72029823-guard-20261203-v1/GUARD_QUALIFIED.json"
        result = preflight(state=AFTER_72029823.state, guard_path=guard,
                           completed=scope.state / "BOOTSTRAP_RESTORED.json",
                           staging=scope.staging, source_reader=scope.pricing.checked_source,
                           unit_name=AFTER_72029823.unit)
    elif slot == successor.BOOT:
        scope = SCOPES[slot]
        state = RUNTIME / "epoch166-from-72016542-20261203-v1"
        guard = RUNTIME / "epoch166-from-72016542-guard-20261203-v1/GUARD_QUALIFIED.json"
        result = preflight(state=state, guard_path=guard, completed=scope.state / "BOOTSTRAP_RESTORED.json",
                           staging=scope.staging, source_reader=successor.checked_source, unit_name=successor.UNIT)
    elif slot == following.BOOT:
        scope = SCOPES[slot]
        state = RUNTIME / "epoch166-from-72010490-20261202-v1"
        guard = RUNTIME / "epoch166-from-72010490-guard-20261202-v1/GUARD_QUALIFIED.json"
        result = preflight(state=state, guard_path=guard, completed=scope.state / "BOOTSTRAP_RESTORED.json",
                           staging=scope.staging, source_reader=following.checked_source, unit_name=following.UNIT)
    else:
        result = preflight()
    print(json.dumps(result, sort_keys=True))
