"""Qualify the short-repair static plan and read-only replay namespace."""
import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horizon_epoch170_checkpoint_suffix"))
from closed_successor import persist

UNIT = "horizon-qualify-169-repair-73231504-20261203-v1.service"
ALIAS = Path("/run/horizon-169-repair-73231504-v1")
STATE = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v1")
PRIVATE = Path("/home/sol/.jetstreamer-private")
REGISTRY = (
    b"snapshot-73231504-4jiNtCChrz5ebNwEtFN1v3aqJLjKeFb51kYw6BXm97is.tar.zst\n"
    b"snapshot-73238440-GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5.tar.zst\n"
)
# This process opens the same sources as the replay UID and then exits.
MOUNT_CHECK = r"""
import json, os, stat, sys
from pathlib import Path
if (os.getuid(), os.getgid()) != (1001, 1003):
    raise ValueError("different replay credentials")
mounts = {}
for line in Path("/proc/self/mountinfo").read_text().splitlines():
    fields = line.split()
    mounts.setdefault(fields[4], []).append(fields[5].split(","))
expected = json.loads(sys.argv[1])
for target, identity in expected.items():
    if not any("ro" in options for options in mounts.get(target, [])):
        raise ValueError("missing read-only bind: " + target)
    path = Path(target)
    info = path.stat()
    actual = [info.st_dev, info.st_ino, info.st_size, info.st_uid, info.st_gid, stat.S_IFMT(info.st_mode)]
    if actual != identity or not os.statvfs(path).f_flag & os.ST_RDONLY:
        raise ValueError("different mount identity: " + target)
    if path.is_dir():
        if list(path.iterdir()):
            raise ValueError("fixture barrier is not empty")
    else:
        with path.open("rb") as stream:
            data = stream.read(8)
        if (not data or path.name.endswith(".index") and data != b"compiszd"
            or path.name.endswith(".zst") and data[:4] != bytes.fromhex("28b52ffd")):
            raise ValueError("unexpected input format: " + target)
print(json.dumps({"invocation": os.environ["INVOCATION_ID"], "mounts": expected}))
"""


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def pin(path):
    return {"path": str(path), "sha256": digest(path)}


def frozen(ref):
    path = Path(ref["path"])
    need(path.resolve(strict=True) == path, "indirect proof")
    body = path.read_bytes()
    need(sha256(body).hexdigest() == ref["sha256"], "proof digest changed")
    return body


def write_json(path, value):
    persist(path, (json.dumps(value, indent=2) + "\n").encode())
    return pin(path)


def call(*argv):
    return subprocess.check_output(list(map(str, argv)), timeout=65)


def identity(path):
    meta = path.stat()
    return [meta.st_dev, meta.st_ino, meta.st_size, meta.st_uid, meta.st_gid,
            stat.S_IFMT(meta.st_mode)]


def floor(inventory):
    doc = json.loads(frozen(inventory))
    rows = doc["entries"]
    need(doc["anomalies"] == 0 and [row["epoch"] for row in rows] == list(range(101, 201)),
         "different authenticated inventory")
    sizes = [row["archive_length"] for row in rows if row["state"] == "ready-pair"]
    need(sizes and len(sizes) == doc["ready_pairs"] and all(size > 0 for size in sizes),
         "different ready coverage")
    return (2 * sum(sizes) + len(sizes) - 1) // len(sizes)


def verify_guard(guard, directory, inventory, profile):
    base = dict(
        schema="jetstreamer-horizon-standalone-guard-plan-v1", unit=UNIT,
        invocation_id="a" * 32, filesystem="/home/sol", minimum_free_bytes=floor(inventory),
        worker_root=profile["root"], maximum_worker_vmas=profile["guard"]["maximum_worker_vmas"],
        maximum_root_physical_bytes=profile["output_maximum_bytes"],
        receipt_directory=profile["guard"]["receipt_directory"], archive_inventory=inventory,
    )
    cases = (
        ("exact", {}, True),
        ("wrong-floor", {"minimum_free_bytes": base["minimum_free_bytes"] + 1}, False),
        ("old-output-cap", {"maximum_root_physical_bytes": 32 << 30}, False),
        ("wrong-root", {"worker_root": profile["root"] + "/v158"}, False),
        ("wrong-inventory", {"archive_inventory": dict(inventory, sha256="b" * 64)}, False),
    )
    results = {}
    for name, changes, good in cases:
        ref = write_json(directory / f"guard-{name}.json", base | changes)
        result = subprocess.run(
            [guard, ref["path"], "--plan-sha256", ref["sha256"],
             "--self-sha256", digest(guard), "--validate-plan-only"],
            capture_output=True, text=True, timeout=30,
        )
        need((result.returncode == 0) == good, "unexpected guard case " + name + ": " + result.stderr)
        if good:
            row = json.loads(result.stdout)
            need(row["validated"] and row["unit"] == UNIT, "different accepted guard")
        results[name] = {"plan": ref, "exit": result.returncode,
                         "stdout": result.stdout, "stderr": result.stderr}
    return results


def namespace(admission, scope, plan, directory):
    projection = directory / "namespace-proof"
    projection.mkdir(mode=0o755)
    projection.chmod(0o755)
    barrier = projection / "empty-barrier"
    barrier.mkdir(mode=0o755)
    substitute = {
        STATE / "guard-tools-v3/epoch169-bridge-admission": admission,
        STATE / "SCOPE.json": Path(scope["path"]),
        STATE / "barrier": barrier,
        STATE / "epoch-hashes-169-bridge.txt": projection / "epoch-hashes-169-bridge.txt",
        STATE / "projection/RETAINED_FULL_POH.json": projection / "RETAINED_FULL_POH.json",
        STATE / "projection/BOOTSTRAP_PROOF.json": projection / "BOOTSTRAP_PROOF.json",
    }
    for name, body in (
        ("epoch-hashes-169-bridge.txt", REGISTRY),
        ("RETAINED_FULL_POH.json", frozen(plan["scope"]["prefix"])),
        ("BOOTSTRAP_PROOF.json", frozen(plan["scope"]["bootstrap"])),
    ):
        path = projection / name
        persist(path, body)
        path.chmod(0o444)
    os.chmod(scope["path"], 0o444)

    goal = Path(plan["profile"]["archive"]).parent
    sources = {}
    identities = {}
    instance = "horizon-control-169-short-namespace-" + str(time.time_ns())
    fixture = Path("/run") / instance
    for property_arg in plan["argv"]:
        if not property_arg.startswith("--property=BindReadOnlyPaths="):
            continue
        original, target = map(Path, property_arg.split("=", 2)[2].split(":", 1))
        source = substitute.get(original, original)
        if target.is_relative_to(ALIAS):
            target = fixture / "alias" / target.relative_to(ALIAS)
        elif target.is_relative_to(goal):
            target = fixture / "goal" / target.relative_to(goal)
        else:
            need(source == target and source.name.startswith("snapshot-"), "foreign self bind")
        need(source.resolve(strict=True) == source and target not in sources, "indirect or duplicate source")
        sources[target] = source
        identities[str(target)] = identity(source)
    need(len(sources) == 13, "unexpected number of native read-only binds")
    argv = [
        "/usr/bin/systemd-run", "--quiet", "--wait", "--pipe", "--collect", "--service-type=exec",
        "--unit=" + instance, "--property=User=sol", "--property=Group=horizon",
        "--property=ProtectHome=read-only", "--property=ProtectSystem=strict",
        "--property=NoNewPrivileges=yes", "--property=PrivateTmp=yes", "--property=PrivateNetwork=yes",
        "--property=MemoryMax=256M", "--property=MemorySwapMax=0", "--property=CPUQuota=50%",
        "--property=TasksMax=32", "--property=RuntimeMaxSec=25",
        *(f"--property=BindReadOnlyPaths={source}:{target}" for target, source in sources.items()),
        "--", "/usr/bin/python3", "-IB", "-c", MOUNT_CHECK, json.dumps(identities),
    ]
    report = json.loads(call(*argv))
    need(report["mounts"] == identities
         and all(identity(source) == identities[str(target)] for target, source in sources.items()),
         "mount sources changed during the fixture")
    return {"unit": instance + ".service", "readback": report, "producer_started": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("admission", type=Path)
    parser.add_argument("guard", type=Path)
    parser.add_argument("fleet", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    need(os.geteuid() == 0 and args.output.is_relative_to(PRIVATE)
         and args.output.parent.resolve(strict=True) == args.output.parent,
         "use a fresh private campaign fixture directory")
    args.output.mkdir(mode=0o700)
    fleet = json.loads(args.fleet.read_bytes())
    plan = json.loads(call(args.admission, "static-plan"))
    need(plan["profile"]["unit"] == UNIT and plan["profile"]["range"] == [73231505, 73238440]
         and not plan["replay_launch_authorized"] and not plan["publication_authorized"],
         "foreign or releasing test plan")
    scope_path = args.output / "SCOPE.json"
    persist(scope_path, call(args.admission, "scope"))
    scope = pin(scope_path)
    need(scope["sha256"] == plan["scope_sha256"], "serialized native scope changed")
    guard = verify_guard(args.guard, args.output, fleet["authenticated_inventory"], plan["profile"])
    mounts = namespace(args.admission, scope, plan, args.output)
    print(json.dumps(write_json(args.output / "STATIC_QUALIFICATION.json", {
        "scope": scope, "static_plan": plan, "candidate_gate": pin(args.admission),
        "candidate_guard": pin(args.guard), "fleet_inventory_source": pin(args.fleet),
        "guard_cases": guard, "namespace": mounts, "shared_admission_issued": False,
        "production_started": False, "publication_authorized": False,
    }), sort_keys=True))


if __name__ == "__main__":
    main()
