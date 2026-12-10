"""Prepare the already staged epoch 253 singleton and exercise its projected inputs."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

BASE = Path("/var/lib/jetstreamer")
STATIC = BASE / "horizon253-singleton-static-preflight-v1"
STATE = BASE / "horizon253-full-replay-runtime-v1"
DEPLOY = BASE / "horizon253-singleton-dispatch-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1")
UNIT = "horizon-qualify-253-singleton-v1.service"
GUARD = "horizon-253-singleton-protective-v1"
STATIC_SHA = "006832bec8fdad93a15e546a653a50169a923b64b1105991ecc6149de9e569c8"
TEMPLATE = BASE / "horizon256-full-replay-runtime-v1/profile.json"
TEMPLATE_SHA = "6bea7df4fc9dd672d9f6938c9aeb180ebf7f3602c1c3cbbc59c07ae6ec706975"
MEMORY = 128_000_000_000
TREE = 506_191_984_640
RECEIPTS = 256 << 20
CPUS = "8-15"


def ref(path):
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def checked(binding):
    path = Path(binding["path"])
    if ref(path) != binding:
        raise ValueError(f"changed input {path}")
    return json.loads(path.read_bytes())


def seal(path, body, mode=0o400):
    data = (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()
    if path.exists():
        assert path.read_bytes() == data, path
    else:
        with path.open("xb") as f:
            f.write(data)
            f.flush()
            os.fchmod(f.fileno(), mode)
            os.fsync(f.fileno())
    assert path.stat().st_uid == 0 and path.stat().st_mode & 0o777 == mode, path
    return ref(path)


def directory(path, gid=0, uid=0, mode=0o700):
    if not path.exists():
        path.mkdir(mode=mode)
        os.chown(path, uid, gid)
        os.chmod(path, mode)
    st = path.lstat()
    assert path.is_dir() and path.resolve() == path and (st.st_uid, st.st_gid, st.st_mode & 0o777) == (uid, gid, mode)


def member(src, dest, sha):
    s = src.stat()
    if s.st_size < 32 << 20:
        assert ref(src)["sha256"] == sha
    for p in reversed(dest.parents):
        if p.is_relative_to(ROOT) and not p.exists():
            directory(p, 1000, 1000)
    if not dest.exists():
        with dest.open("xb") as f:
            os.fchown(f.fileno(), 1000, 1000)
            os.fchmod(f.fileno(), 0o400)
    d = dest.lstat()
    assert d.st_size == 0 and d.st_uid == 1000 and dest.resolve() == dest
    return dict(path=str(src), destination=str(dest), sha256=sha, bytes=s.st_size, inode=s.st_ino, device=s.st_dev,
                mtime_ns=s.st_mtime_ns, ctime_ns=s.st_ctime_ns)


def prepare():
    assert os.geteuid() == 0 and __debug__
    static_ref = {"path": str(STATIC / "completion.json"), "sha256": STATIC_SHA}
    static = checked(static_ref)
    template = checked({"path": str(TEMPLATE), "sha256": TEMPLATE_SHA})
    custody = checked(static["staged_bootstrap"])["snapshot"]
    warmup = checked(static["warmup_index"])
    indexes = checked(warmup["qualification"])["warmup_compact_indexes"]
    recommended = checked(ref(STATIC / "capacity-estimate.json"))
    assert recommended["requested_candidate_disk_bytes"] == TREE + RECEIPTS
    assert recommended["requested_combined_ram_bytes"] == MEMORY + (1 << 30) + (256 << 20)
    assert custody["generation"] == 1638564437434808 and static["checkpoint"]["generation"] == 1638818595616653
    assert warmup["present"] == 962 and warmup["skipped"] == 141
    for v in (static["node"], static["qualified_worker"], template["guard"], static["cohort_manifest"],
              static["slot_ranges_overrides"], *checked(static["slot_ranges_overrides"])["entries"]):
        assert ref(Path(v["path"]))["sha256"] == v["sha256"]
    directory(STATE)
    directory(STATE / "guard-receipts")
    directory(DEPLOY, mode=0o755)
    directory(DEPLOY / "tokens", mode=0o755)
    directory(ROOT, 1000, 1000)
    for leaf in ("input", "output", "state", "tmp", "tmp/isolated-empty-gcloud"):
        directory(ROOT / leaf, 1000, 1000)
    snap = Path(custody["path"])
    warm = Path(indexes[0]["path"])
    legacy = Path("/home/ubuntu/.jetstreamer-private/qualification-253-legacy-index-20261118-v1/epoch-253-slot-to-cid.index")
    header_root = "bafyreifeisqsl6xgw4psvvwhdkq2wz5gjuwuath5eovuc4ymf4iecw5jua"
    genesis = static["binds"][1]
    binding = [
        member(snap, ROOT / "input" / snap.name, custody["sha256"]),
        member(warm, ROOT / "output/compact-indexes/252" / warm.name, indexes[0]["sha256"]),
        member(legacy, ROOT / "output/compact-indexes/253" / f"epoch-253-{header_root}-mainnet-slot-to-cid.index",
               "6aa80cd4c918a58560c28badf62782b3cb4439a6550d010b2985da11021d0fbf"),
        member(Path(genesis["path"]), ROOT / "output/genesis.tar.bz2", genesis["sha256"]),
    ]
    for k in ("inode", "device", "mtime_ns", "ctime_ns", "sha256"):
        assert binding[0][k] == custody[k] == static["binds"][0][k]
    assert binding[0]["bytes"] == 14_264_938_619 == custody["size"]
    capacity = dict(working_tree_cap_bytes=TREE, receipt_reserve_bytes=RECEIPTS, producer_memory_max_bytes=MEMORY,
                    guard_memory_max_bytes=1 << 30, cpus=CPUS, resource_reference=ref(STATIC / "capacity-estimate.json"))
    source = dict(schema="foundation-epoch253-full-replay-input-envelope-v1", epoch=253, node=static["node"],
                  worker=static["qualified_worker"], manifest=static["cohort_manifest"], bootstrap=custody,
                  terminal_checkpoint=static["checkpoint"], slot_ranges_override=static["slot_ranges_overrides"],
                  prior_static_preflight=static_ref, capacity_model=capacity, readonly_bindings=binding,
                  warmup_index=static["warmup_index"], full_replay_admitted=False, publication_authorized=False)
    inputs = seal(STATE / "replay-inputs.json", source)
    plan = seal(STATE / "static-guard-plan.json", dict(schema="jetstreamer-horizon-standalone-guard-plan-v1", unit=UNIT,
                invocation_id="0" * 32, filesystem="/", worker_root=str(ROOT), minimum_free_bytes=RECEIPTS,
                maximum_root_physical_bytes=TREE, maximum_worker_vmas=3_500_000, receipt_directory=str(STATE / "guard-receipts")))
    props = template["properties"] | dict(MemoryHigh=str(112_000_000_000), MemoryMax=str(MEMORY), AllowedCPUs=CPUS,
                                          CPUAffinity=CPUS, ReadWritePaths=str(ROOT), WorkingDirectory=str(ROOT))
    environment = {k: v.replace(template["worker_root"], str(ROOT)) for k, v in template["environment"].items()}
    environment.update(JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST=static["slot_ranges_overrides"]["path"],
                       JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256=static["slot_ranges_overrides"]["sha256"])
    argv = [static["node"]["path"], "253", str(ROOT / "output"), "--verify", "--root-checkpoint-cohort",
            "--cohort-manifest=" + static["cohort_manifest"]["path"], "--cohort-manifest-fingerprint=" + static["manifest_fingerprint"],
            "--snapshot-archive=" + binding[0]["destination"]]
    profile = seal(STATE / "profile.json", dict(schema="foundation-epoch253-full-runtime-profile-v1", epoch=253,
              worker_root=str(ROOT), unit=UNIT, guard_unit=GUARD, allowed_cpus=CPUS, inputs=inputs,
              guard=template["guard"], static_guard_plan=plan, maximum_root_physical_bytes=TREE,
              maximum_memory_bytes=MEMORY, receipt_disk_reservation_bytes=RECEIPTS, readonly_bindings=binding,
              argv=argv, environment=environment, properties=props, admission=False, replay_launched=False,
              publication_authorized=False))
    executable = template["guard"]
    args = [executable["path"], plan["path"], "--plan-sha256", plan["sha256"], "--self-sha256", executable["sha256"],
            "--validate-plan-only"]
    validation = json.loads(subprocess.check_output(args))
    assert validation["validated"] and not validation["producer_signaled"]
    result = seal(STATE / "guard-validation.json", validation)
    return dict(profile=profile, inputs=inputs, guard_plan=plan, guard_validation=result, capacity_model=capacity)


def namespace_probe(profile):
    assert os.geteuid() == 1000
    group = Path("/sys/fs/cgroup") / Path("/proc/self/cgroup").read_text().strip().split("::/")[1]
    assert group.name == "review-253-singleton-namespace-v1.service"
    assert os.sched_getaffinity(0) == set(range(8, 16))
    assert (group / "memory.max").read_text().strip() == str(MEMORY)
    assert (group / "memory.swap.max").read_text().strip() == "0"
    bindings = []
    mounts = {line.split()[4]: set(line.split()[5].split(",")) for line in Path("/proc/self/mountinfo").read_text().splitlines()}
    for item in profile["readonly_bindings"]:
        p = Path(item["destination"])
        meta = p.stat()
        assert (meta.st_ino, meta.st_dev, meta.st_size) == (item["inode"], item["device"], item["bytes"])
        assert "ro" in mounts[str(p)]
        with p.open("rb") as stream:
            assert stream.read(1)
        bindings.append(dict(destination=str(p), mount_read_only=True, inode=meta.st_ino, device=meta.st_dev, bytes=meta.st_size))
    probe = ROOT / "state" / os.environ["INVOCATION_ID"]
    with probe.open("xb") as f:
        f.write(b"epoch253")
        f.flush()
        os.fsync(f.fileno())
    assert probe.read_bytes() == b"epoch253"
    probe.unlink()
    return dict(bindings=bindings, invocation_id=os.environ["INVOCATION_ID"], private_state_writable=True,
                effective_cpus=sorted(os.sched_getaffinity(0)), memory_max=MEMORY, worker_started=False)


def qualify():
    controls = prepare()
    path = STATE / "preparation.json"
    if path.exists():
        existing = checked(ref(path))
        assert all(existing[k] == v for k, v in controls.items())
        checked(existing["namespace"])
        return ref(path)
    profile = checked(controls["profile"])
    binds = " ".join(f"{i['path']}:{i['destination']}" for i in profile["readonly_bindings"])
    cmd = ["systemd-run", "--quiet", "--wait", "--pipe", "--collect", "--unit=review-253-singleton-namespace-v1"]
    cmd.extend(f"--property={k}={v}" for k, v in profile["properties"].items())
    cmd.extend(("--property=BindReadOnlyPaths=" + binds, "--", "/usr/bin/python3", "-IB", str(Path(__file__).resolve()),
                "probe", json.dumps(profile)))
    proof = json.loads(subprocess.check_output(cmd))
    assert len(proof["bindings"]) == 4 and all(Path(i["destination"]).lstat().st_size == 0 for i in profile["readonly_bindings"])
    proof.update(profile=controls["profile"], host_guard_sees_empty_placeholders=True, publication_authorized=False)
    ns = seal(STATE / "namespace.json", proof)
    return seal(path, controls | dict(schema="foundation-epoch253-full-static-handoff-v1", epoch=253, namespace=ns,
                                       admission_issued=False, replay_launched=False, publication_authorized=False))


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:] == ["qualify"]:
        result = qualify()
    elif sys.argv[1:2] == ["probe"] and len(sys.argv) == 3:
        result = namespace_probe(json.loads(sys.argv[2]))
    else:
        raise SystemExit("expected qualify")
    print(json.dumps(result, sort_keys=True))
