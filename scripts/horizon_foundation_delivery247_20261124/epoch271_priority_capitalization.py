"""Launch the private epoch 271 capitalization comparison on the current fleet."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time

from epoch271_boundary_replay import NAMESPACE_CHECK, load, mkdir, sealed_image, staged_file

V = Path("/var/lib/jetstreamer")
CONTROL = V / "horizon-seven-publication-controller-v222"
PRIOR = V / "horizon271-stake-input-replay-v307"
STATE = V / "horizon271-priority-capitalization-replay-v1"
SOURCE = V / "horizon271-priority-repair-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-271-priority-capitalization-v1")
UNIT = "horizon-qualify-271-priority-capitalization-v1.service"
GUARD = "horizon-271-priority-capitalization-protective-v1.service"
TIMER = GUARD.replace(".service", ".timer")
TOKENS = V / "horizon271-priority-capitalization-tokens-v1"
WORKER = V / "horizon271-priority-capitalization-worker-v1-qualified/jetstreamer-historical-worker-v1-8-11"
NODE = V / "horizon271-priority-capitalization-node-v1/jetstreamer-node"
GUARD_BINARY = V / "horizon271-stake-input-guard-v307-qualified/guard"
HOOK = V / "horizon271-europe-bounded-tokens-v287/pre-start.sh"
ADAPTER = "diagnostic271_stake_inputs.py"
REPO = "/home/ubuntu/workspace/jetstreamer"
SCRIPTS = "scripts/horizon_foundation_delivery247_20261124"
ROSTER_TOOL = Path("/home/sol/.jetstreamer-private/horizon262-delivery-fleet-v2/horizon-native262-foundation-roster")
CPUS = set(range(40, 48))
EXCLUSIVE = CPUS | set(range(104, 112))
GUARD_CPU = "104"
GIB = 1 << 30
FIELDS = "Id ActiveState SubState InvocationID MainPID ControlGroup AllowedCPUs MemoryMax".split()
CAPITALIZATION_STATE = STATE
BUDGET_STATE = V / "horizon271-priority-reward-budget-replay-v1"
BUDGET_COMPARISON = False
RUNTIME_COMPARISON = False
RUNTIME_STREAMING = False
TAIL_REPLAY = False
TAIL_RETRY = False
TAIL_CODEC = False
CODEC_PREPARATION = V / "horizon271-codec-node-build-preparation-v1"
CODEC_TERMINAL = V / "horizon271-codec-tail-terminal-v1"
CODEC_SOURCE = "e57aa2d6844a35a39c07a44212cde37de17127b5"
CODEC_DRAIN = {
    "path": str(V / "horizon271-v1814-tail-instruction-failure-v1/guard-drained.json"),
    "sha256": "7d31b9b600bb1c0f8fea354db3b76b12beedc3e3e209fdc9ca0ba87354fec077",
}
ROOTED_MANIFEST = V / "horizon274-rooted-slot-ranges-v1/manifest-270-274.json"
ROOTED_MANIFEST_SHA = "a1ddfbf5ad7f7a8932895d0c2e8b6a61e5f597fbaae3790e9a719e928df2395f"
TAIL_FAILURE_STATE = V / "horizon271-v1814-tail-runtime-v1"
TAIL_FAILURE_SHA = "36e75c53626bf0af5e958da815f8b93b55328f9741d4ce76030abdfa2fc7d67f"
RETRY_GUARD_PATCH = "epoch271-v1814-tail-retry-guard.patch"
RUNTIME_STATE = V / "horizon271-v1814-runtime-v1"
TAIL_PACKAGE = V / "horizon271-v1814-tail-profile-v1"
TAIL_INPUTS = Path("/home/sol/.jetstreamer-private/epoch271-v1814-full-inputs-v1")
TAIL_ROSTER = V / "horizon271-v1814-tail-launch-v2"
RUNTIME_STATUS = V / "horizon271-v1814-repair-status-v1/completion.json"
RUNTIME_PREDECESSOR = {
    "path": str(BUDGET_STATE / "terminal.json"),
    "sha256": "53aa73eb4dd1c5c0df8095bcaea6df302f8d905009317dbff7b5db0ba41eef9a",
}


def select_reward_budget():
    global BUDGET_COMPARISON, STATE, ROOT, UNIT, GUARD, TIMER, TOKENS, WORKER, GUARD_BINARY
    BUDGET_COMPARISON = True
    STATE = BUDGET_STATE
    ROOT = ROOT.parent / "qualification-271-priority-reward-budget-v1"
    UNIT = "horizon-perf-epoch271-priority-reward-budget@v1.service"
    GUARD = "horizon-271-priority-reward-budget-protective-v1.service"
    TIMER = GUARD.replace(".service", ".timer")
    TOKENS = V / "horizon271-priority-reward-budget-tokens-v1"
    WORKER = V / "horizon271-priority-reward-budget-worker-v1-qualified" / WORKER.name
    GUARD_BINARY = V / "horizon271-priority-reward-budget-guard-v1-qualified/guard"


def select_runtime_comparison(streaming=False):
    global RUNTIME_COMPARISON, RUNTIME_STREAMING, RUNTIME_PREDECESSOR
    global STATE, ROOT, UNIT, GUARD, TIMER, TOKENS, WORKER, NODE, GUARD_BINARY
    RUNTIME_COMPARISON = True
    RUNTIME_STREAMING = streaming
    version = 2 if streaming else 1
    STATE = V / f"horizon271-v1814-runtime-v{version}"
    ROOT = ROOT.parent / f"qualification-271-v1814-v{version}"
    UNIT = f"horizon-perf-epoch271-v1814@v{version}.service"
    GUARD = f"horizon-271-v1814-protective-v{version}.service"
    TIMER = GUARD.replace(".service", ".timer")
    TOKENS = V / f"horizon271-v1814-tokens-v{version}"
    WORKER = V / "horizon271-v1814-worker-v1/jetstreamer-historical-worker-v1-8-14"
    NODE = V / "horizon271-v1814-node-f857c1b6-v1/jetstreamer-node"
    GUARD_BINARY = V / f"horizon271-v1814-guard-v{version}/guard"
    if streaming:
        NODE = V / "horizon271-v1814-streaming-node-v1/jetstreamer-node"
        RUNTIME_PREDECESSOR = {
            "path": str(RUNTIME_STATE / "terminal.json"),
            "sha256": "d147f8525fd8bd3370ddd8f6f3cad223987292da93ed69a13ec05a36c5eeb3fb",
        }


def select_tail_replay(retry=False, codec=False):
    global TAIL_REPLAY, TAIL_RETRY, TAIL_CODEC, TAIL_PACKAGE, TAIL_ROSTER
    global STATE, ROOT, UNIT, GUARD, TIMER, TOKENS, WORKER, NODE, GUARD_BINARY
    TAIL_REPLAY = True
    TAIL_RETRY = retry
    TAIL_CODEC = codec
    attempt = 3 if codec else 2 if retry else 1
    if retry:
        TAIL_PACKAGE = V / "horizon271-v1814-tail-profile-v2"
        TAIL_ROSTER = V / "horizon271-v1814-tail-retry-launch-v1"
    STATE = V / f"horizon271-v1814-tail-runtime-v{attempt}"
    ROOT = ROOT.parent / f"qualification-271-v1814-tail-v{attempt}"
    UNIT = f"horizon-perf-epoch271-v1814@tail-v{attempt}.service"
    GUARD = f"horizon-271-v1814-tail-protective-v{attempt}.service"
    TIMER = GUARD.replace(".service", ".timer")
    TOKENS = V / f"horizon271-v1814-tail-tokens-v{attempt}"
    WORKER = V / "horizon271-v1814-tail-worker-v1/jetstreamer-historical-worker-v1-8-14"
    NODE = V / "horizon271-v1814-tail-node-v1/jetstreamer-node"
    GUARD_BINARY = TAIL_PACKAGE / "guard"
    if codec:
        TAIL_PACKAGE = V / "horizon271-v1814-tail-profile-v2"
        TAIL_ROSTER = V / "horizon271-partial-custody-tools-7802dfe4-v1"
        NODE = V / "horizon271-v1814-codec-node-e57aa2d6-v1/jetstreamer-node"
        GUARD_BINARY = V / "horizon271-v1814-tail-guard-v3/guard"


def git(*args):
    return subprocess.check_output(
        ["runuser", "-u", "ubuntu", "--", "git", "-C", REPO, *args], timeout=15)


def source_pin(ops):
    revision = git("rev-parse", "origin/account-updates").decode().strip()
    assert git("show", f"{revision}:{SCRIPTS}/{Path(__file__).name}") == Path(__file__).read_bytes()
    if TAIL_REPLAY:
        verified = CODEC_SOURCE if TAIL_CODEC else "032b2e18d77293cb24947272ab7c356337db995d"
        git("merge-base", "--is-ancestor", verified, revision)
        git("merge-base", "--is-ancestor", "58382ab5", revision)
        assert not git("diff", "--name-only", verified, revision, "--",
                       "jetstreamer-node", "jetstreamer-horizon", "jetstreamer-firehose",
                       "jetstreamer-plugin", "historical-runtime/v1_8_14", "historical-runtime/v1_8_11",
                       "historical-runtime/protocol-schema", ".cargo", "Cargo.toml", "Cargo.lock",
                       ":(exclude)jetstreamer-node/src/bin",
                       ":(exclude)jetstreamer-node/src/checkpoint_continuation266.rs")
        assert not git("diff", "--name-only", "58382ab5", revision, "--",
                       f"{SCRIPTS}/epoch271-v1814-tail-guard.patch")
        if TAIL_RETRY:
            acceptance = ops.bound(ops.ref(TAIL_ROSTER / "acceptance.json"))
            patch = git("show", f"{revision}:{SCRIPTS}/{RETRY_GUARD_PATCH}")
            assert hashlib.sha256(patch).hexdigest() == acceptance["guard_patch_sha256"]
        return revision, git("show", f"{revision}:{SCRIPTS}/{ADAPTER}")
    build = ops.bound(ops.ref(WORKER.parent / "completion.json"))
    git("merge-base", "--is-ancestor", build["worker_source_commit"], revision)
    if RUNTIME_COMPARISON:
        assert build["solana_commit"] == "9c01d90c709cc2208dbbfedb12705bbaee320c91"
        assert build["stdout_protocol_equal_to_reference"]
        node = ops.bound(ops.ref(NODE.parent / "source-equivalence.json"))
        git("merge-base", "--is-ancestor", node["revision"], revision)
        assert not git("diff", "--name-only", node["revision"], revision, "--", *node["source_paths"])
        guard = ops.bound(ops.ref(GUARD_BINARY.parent / "build.json"))
        git("merge-base", "--is-ancestor", guard["source_commit"], revision)
        patch_name = "epoch271-v1814-streaming-guard.patch" if RUNTIME_STREAMING else "epoch271-v1814-guard.patch"
        assert not git("diff", "--name-only", guard["source_commit"], revision, "--",
                       f"{SCRIPTS}/{patch_name}")
        sources = ("historical-runtime/v1_8_14", "historical-runtime/v1_8_11")
    else:
        assert build["features"] == ["epoch271-boundary-trace"] and build["stdout_protocol_equal_to_reference"]
        sources = ("historical-runtime/v1_8_11",)
    assert not git("diff", "--name-only", build["worker_source_commit"], revision, "--",
                   *sources, "historical-runtime/protocol-schema")
    return revision, git("show", f"{revision}:{SCRIPTS}/{ADAPTER}")


def inputs(ops):
    terminal = ops.ref(PRIOR / "terminal.json")
    row = ops.bound(terminal)
    producer = row["producer"]
    assert ops.props(producer["Id"], list(producer)) == producer
    assert row["timer_drained"]["ActiveState"] == row["guard_drained"]["ActiveState"] == "inactive"
    profile = ops.bound(ops.ref(PRIOR / "profile.json"))
    snapshot = ops.bound(ops.ref(SOURCE / "snapshot-sealed.json"))["snapshot"]
    old = ops.bound(profile["snapshot"])["snapshot"]
    assert (snapshot["size"], snapshot["sha256"]) == (old["size"], old["sha256"])
    worker, node, guard = (sealed_image(ops, image) for image in (WORKER, NODE, GUARD_BINARY))
    if RUNTIME_COMPARISON:
        terminal = RUNTIME_PREDECESSOR
        previous = ops.bound(terminal)
        if RUNTIME_STREAMING:
            assert previous["parent_verified"] and not previous["child_bank_freeze_observed"]
            assert previous["first_divergent_slot"] == 117072004
            assert "67108864-byte compatibility limit" in previous["failure"]
        else:
            assert previous["staking_and_voting_reward_tuples_match"]
        assert previous["producer"] == ops.props(previous["producer"]["Id"], list(previous["producer"]))
        assert previous["timer_drained"]["ActiveState"] == "inactive"
        assert previous["guard_drained"]["ActiveState"] in ("inactive", "failed")
        node_build = ops.bound(ops.ref(NODE.parent / "source-equivalence.json"))
        assert node["sha256"] == node_build["artifact"]["sha256"]
    elif BUDGET_COMPARISON:
        assert node["sha256"] == profile["node"]["sha256"]
        terminal = ops.ref(CAPITALIZATION_STATE / "terminal.json")
        previous = ops.bound(terminal)
        assert previous["sum_equals_tracked"] and not previous["scanned_in_payout_implied_interval"]
        assert ops.props(previous["producer"]["Id"], list(previous["producer"])) == previous["producer"]
        assert previous["timer_drained"]["ActiveState"] == previous["guard_drained"]["ActiveState"] == "inactive"
        basis = ops.bound(ops.ref(CAPITALIZATION_STATE / "reward-budget-comparison-basis.json"))
        assert basis["parent_trace"] == terminal
        assert basis["derived_comparison_budget"] == 201851626818056
        assert basis["expected_child_bank_hash"] == "EVrQCh4RPfLHagLcsSwHnnFqfm9CPDrEEsWDPYAeuH1N"
    else:
        assert node["sha256"] == profile["node"]["sha256"]
        assert guard == profile["guard"]
    assert ops.ref(HOOK) == profile["token"]
    return profile, snapshot, old, worker, node, guard, terminal


def prepare(kit):
    ops = kit.ops
    branch, _ = source_pin(ops)
    if TAIL_REPLAY:
        return prepare_tail(kit, branch)
    prior, snapshot, old, worker, node, guard, terminal = inputs(ops)
    mkdir(STATE, 0o700)
    mkdir(STATE / "guard-receipts", 0o700)
    mkdir(TOKENS, 0o755)
    mkdir(ROOT, 0o700, 1000)
    for leaf in ("output", "output/compact-indexes", "output/compact-indexes/270",
                 "output/compact-indexes/271", "state", "tmp", "tmp/isolated-empty-gcloud"):
        mkdir(ROOT / leaf, 0o700, 1000)
    staged_file(ROOT / "output/genesis.tar.bz2", b"", 0o444)
    assert ops.ref(PRIOR / "producer.service") == prior["producer"]
    service = "\n".join(line for line in (PRIOR / "producer.service").read_text().splitlines()
                        if not line.startswith(("ExecStartPre=", 'Environment="JETSTREAMER_EPOCH271_STAKE_INPUT_DIR=')))
    for previous, updated in {
        prior["run_root"]: str(ROOT), old["path"]: snapshot["path"],
        str(V / "horizon271-stake-inputs-tokens-v307"): str(TOKENS),
        prior["worker"]["path"]: str(WORKER),
        str(Path(prior["worker"]["path"]).parent): str(WORKER.parent),
        "AllowedCPUs=72-79": "AllowedCPUs=40-47", "CPUAffinity=72-79": "CPUAffinity=40-47",
        "ExecStart=/usr/bin/env -- " + prior["argv"][2]: "ExecStart=" + str(NODE),
        "ReadOnlyPaths=": f"ReadOnlyPaths={NODE} ",
    }.items():
        assert previous in service, previous
        service = service.replace(previous, updated, 1 if previous == "ReadOnlyPaths=" else -1)
    if RUNTIME_COMPARISON:
        service = service.replace("JETSTREAMER_HISTORICAL_WORKER_V1_8_11", "JETSTREAMER_HISTORICAL_WORKER_V1_8_14")
        service = service.replace("epoch-271-boundary-trace.jet", "epoch-271-v1-8-14-diagnostic.jet")
        service = "\n".join(
            f"{line} --replay-scratch={ROOT / 'tmp'}" if line.startswith("ExecStart=") else line
            for line in service.splitlines()
        ) + "\n"
        assert "JETSTREAMER_EPOCH271_COMPARE_" not in service
        setting = f"JETSTREAMER_HISTORICAL_WORKER_V1_8_14={WORKER}"
    else:
        setting = ("JETSTREAMER_EPOCH271_COMPARE_REWARD_BUDGET=201851626818056" if BUDGET_COMPARISON
                   else "JETSTREAMER_EPOCH271_COMPARE_CAPITALIZATION=1")
        service += '\nEnvironment="' + setting + '"\n'
    config = STATE / "producer.service"
    staged_file(config, service.encode())
    props, argv = kit.startup.start_props(UNIT, config)
    assert argv[0] == str(NODE) and "--qualification-end-slot=117081376" in argv
    mounts = {name.replace(prior["run_root"], str(ROOT)): row for name, row in prior["mounts"].items()}
    proof = dict(snapshot=snapshot, worker=worker, mounts=mounts, argv=argv, node=node)
    name, value = setting.split("=")
    check = NAMESPACE_CHECK + f"""
assert os.environ[{name!r}] == {value!r}
node = Path(args["node"]["path"])
assert os.statvfs(node).f_flag & os.ST_RDONLY
assert hashlib.sha256(node.read_bytes()).hexdigest() == args["node"]["sha256"]
"""
    command = ["systemd-run", "--quiet", "--wait", "--pipe", "--collect",
               f"--unit=foundation-271-{'v1814' if RUNTIME_COMPARISON else 'capitalization'}-namespace-v1", *props,
               "--", "/usr/bin/python3", "-IB", "-c", check, json.dumps(proof)]
    result = json.loads(subprocess.check_output(command, timeout=45))
    assert result == dict(mounts=len(mounts), worker_readonly=True, snapshot_readonly=True)
    namespace = ops.funds.put(STATE / "namespace.json", dict(proof, result=result))
    return ops.funds.put(STATE / "profile.json", dict(
        schema="foundation-epoch271-capitalization-profile-v1", node=node, guard=guard, worker=worker,
        snapshot=ops.ref(SOURCE / "snapshot-sealed.json"), prior_trace=terminal, producer=ops.ref(config),
        namespace=namespace, source=branch, memory_max_bytes=prior["memory_max_bytes"],
        disk_cap_bytes=prior["disk_cap_bytes"]))


def verify_sealed_members(ops, directory, expected_sha):
    reference = ops.ref(directory / "deployment-seal-receipt.json")
    assert reference["sha256"] == expected_sha
    seal = ops.bound(reference)
    assert seal["destination"] == str(directory) and seal["replay_launch_authorized"] is False
    for member in seal["members"]:
        path = directory / member["name"]
        assert path.parent == directory and path.resolve() == path
        with path.open("rb") as stream:
            before = os.fstat(stream.fileno())
            assert stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1
            assert stat.S_IMODE(before.st_mode) == int(member["mode"], 8) and before.st_size == member["bytes"]
            assert hashlib.file_digest(stream, "sha256").hexdigest() == member["sha256"]
            after = path.lstat()
            assert (before.st_dev, before.st_ino, before.st_mtime_ns, before.st_ctime_ns) == (
                after.st_dev, after.st_ino, after.st_mtime_ns, after.st_ctime_ns)
    return reference


def tail_inputs(ops):
    if TAIL_CODEC:
        verify_sealed_members(ops, TAIL_PACKAGE, "94d14e96c968d1b25914c6f22b6dcef0d1e53f5e3705d0fb8d9703e7826d033d")
        drain = ops.bound(CODEC_DRAIN)
        assert drain["schema"] == "foundation-epoch271-failed-guard-drain-v1"
        assert drain["guard"] == ops.props(drain["guard"]["Id"], list(drain["guard"]))
        assert drain["timer"] == ops.props(drain["timer"]["Id"], list(drain["timer"]))
        current = ops.props(drain["unit"], ["InvocationID", "ActiveState", "MainPID", "ControlPID", "Job"])
        assert current == dict(InvocationID=drain["invocation"], ActiveState="failed",
                               MainPID="0", ControlPID="0", Job="")
    elif TAIL_RETRY:
        terminal = ops.bound({"path": str(TAIL_FAILURE_STATE / "terminal.json"), "sha256": TAIL_FAILURE_SHA})
        producer = terminal["producer"]
        assert producer == ops.props(producer["Id"], list(producer))
        assert producer["ActiveState"] == "failed" and producer["Result"] == "exit-code"
        assert terminal["timer_drained"] == {"ActiveState": "inactive", "Job": ""}
        assert terminal["guard_drained"] == ops.props(
            "horizon-271-v1814-tail-protective-v1.service", list(terminal["guard_drained"]))
        acceptance = ops.bound(ops.ref(TAIL_ROSTER / "acceptance.json"))
        verify_sealed_members(ops, TAIL_PACKAGE, acceptance["profile_seal_sha256"])
    else:
        verify_sealed_members(ops, TAIL_PACKAGE, "539478789156281dc3b9d104c6789d5efbcd50d6a937731279924858a0daae2e")
    previous = {"path": str(V / "horizon271-v1814-runtime-v2/terminal.json"),
                "sha256": "99c4cf439dc9412774e4f3006d00013209f589d80cbcfba0e7532415edc97730"}
    closure = ops.bound(previous)
    assert closure["hourly_checkpoint_verified"] and closure["evidence"]["terminal_checkpoint"]["slot"] == 117081376
    assert closure["timer_drained"] == ops.props("horizon-271-v1814-protective-v2.timer", ["ActiveState", "Job"])
    assert closure["timer_drained"] == {"ActiveState": "inactive", "Job": ""}
    seal = verify_sealed_members(ops, TAIL_INPUTS, "a4badd99de19f30da4cc3bdc9b0d401af2d4e1959b2b6f9e6d5af6d9a4d27176")
    custody = ops.ref(TAIL_INPUTS / "snapshot-custody.json")
    snapshot = ops.bound(custody)["snapshot"]
    assert ops.ref(HOOK)["sha256"] == "14c316bf3fc8ff28800c9b7bb673f42f95995a2a2b1ac0b9654c36c0a83832e0"
    return previous, custody, snapshot, seal


CODEC_NAMESPACE_CHECK = """
import hashlib
import json
import os
from pathlib import Path
import sys

proof = json.loads(sys.argv[1])
assert os.getuid() == proof["uid"]
for setting, expected in proof["settings"].items():
    assert os.environ[setting] == expected, setting
for path in proof["read_only_directories"]:
    assert os.statvfs(path).f_flag & os.ST_RDONLY, path
for row in proof["mounted_inputs"]:
    path = Path(row["target"])
    assert os.statvfs(path).f_flag & os.ST_RDONLY, path
    with path.open("rb") as stream:
        stamp = os.fstat(stream.fileno())
        assert (stamp.st_dev, stamp.st_ino, stamp.st_size) == (row["dev"], row["ino"], row["size"]), path
        if row["sha256"] is not None:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == row["sha256"], path
print(json.dumps({"uid": os.getuid(), "bindings": len(proof["mounted_inputs"])}))
"""


def codec_namespace(kit, snapshot, worker, node, seal):
    ops = kit.ops
    config = STATE / "producer.service"
    namespace = STATE / "namespace-check.json"
    static = ops.bound(ops.ref(CODEC_PREPARATION / "retry-static-profile.json"))
    assert static["unit"] == UNIT and static["current_namespace_qualified"] is False
    original = ops.bound(static["corrected_node"])
    assert original["node"] == node and original["inherited_worker"] == worker
    assert original["source_revision"] == CODEC_SOURCE
    service = Path(static["producer"]["path"]).read_bytes()
    assert hashlib.sha256(service).hexdigest() == static["producer"]["sha256"]
    prior_tokens = str(V / "horizon271-v1814-tail-tokens-v2").encode()
    assert service.count(prior_tokens) == 1
    service = service.replace(prior_tokens, str(TOKENS).encode())
    if namespace.is_file():
        assert config.read_bytes() == service
        return config, ops.ref(namespace)

    for path, mode, uid in ((STATE, 0o700, 0), (STATE / "guard-receipts", 0o700, 0),
                            (TOKENS, 0o755, 0), (ROOT, 0o700, 1000)):
        if not path.exists():
            mkdir(path, mode, uid)
        stamp = path.lstat()
        assert stat.S_ISDIR(stamp.st_mode) and stamp.st_uid == uid and stat.S_IMODE(stamp.st_mode) == mode
    for leaf in ("output", "output/compact-indexes", "output/compact-indexes/270",
                 "output/compact-indexes/271", "output/compact-indexes/272",
                 "state", "tmp", "tmp/isolated-empty-gcloud"):
        path = ROOT / leaf
        if not path.exists():
            mkdir(path, 0o700, 1000)
        stamp = path.lstat()
        assert stat.S_ISDIR(stamp.st_mode) and stamp.st_uid == 1000 and stat.S_IMODE(stamp.st_mode) == 0o700
    if not config.exists():
        staged_file(config, service)
    assert config.read_bytes() == service
    props, argv = kit.startup.start_props(UNIT, config)
    assert argv == static["argv"]
    prior = ops.bound(ops.ref(TAIL_PACKAGE / "namespace-check.json"))
    old_root = "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v2"
    mounts = [dict(row, target=row["target"].replace(old_root, str(ROOT))) for row in prior["mounted_inputs"]]

    def exact_file(path, sha256):
        info = Path(path).lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o222
        return dict(target=path, dev=info.st_dev, ino=info.st_ino, size=info.st_size, sha256=sha256)

    bootstrap = exact_file(snapshot["path"], None)
    assert (bootstrap["dev"], bootstrap["ino"], bootstrap["size"]) == tuple(
        snapshot[key] for key in ("device", "inode", "size"))
    checks = [bootstrap, *(exact_file(image["path"], image["sha256"]) for image in (node, worker))]
    checks.extend(exact_file(str(TAIL_INPUTS / member["name"]), member["sha256"])
                  for member in ops.bound(seal)["members"] if member["name"] == "epoch-hashes.txt")
    proof = dict(uid=1000, mounted_inputs=mounts + checks, settings={
        "JETSTREAMER_HISTORICAL_WORKER_V1_8_14": str(WORKER),
        "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST": str(ROOTED_MANIFEST),
        "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256": ROOTED_MANIFEST_SHA,
    }, read_only_directories=[str(TOKENS), str(TAIL_INPUTS), str(ROOT / "output/compact-indexes")])
    # The probe uses the production mount properties with a small, disjoint CPU and memory budget.
    probe_properties = [prop for prop in props if not prop.startswith(tuple(
        "--property=" + name + "=" for name in ("AllowedCPUs", "CPUAffinity", "CPUQuota", "MemoryHigh", "MemoryMax")
    ))]
    command = ["systemd-run", "--quiet", "--wait", "--pipe", "--collect",
               "--unit=foundation-271-tail-v3-namespace", *probe_properties,
               "--property=AllowedCPUs=42", "--property=CPUAffinity=42", "--property=CPUQuota=100%",
               "--property=MemoryMax=256M", "--", "/usr/bin/python3", "-IB", "-c",
               CODEC_NAMESPACE_CHECK, json.dumps(proof)]
    result = json.loads(subprocess.check_output(command, timeout=45))
    assert result == dict(uid=1000, bindings=len(proof["mounted_inputs"]))
    return config, ops.funds.put(namespace, dict(
        **result, profile_sha256=ops.ref(config)["sha256"], producer_started=False,
        bootstrap_identity_matched=True, same_digests=True, mounts_read_only=True,
        mounted_inputs=proof["mounted_inputs"], rooted_manifest=prior["rooted_manifest"],
        rooted_ranges_epochs=prior["rooted_ranges_epochs"]))


def prepare_tail(kit, branch):
    ops = kit.ops
    previous, custody, snapshot, seal = tail_inputs(ops)
    worker, node, guard = (sealed_image(ops, image) for image in (WORKER, NODE, GUARD_BINARY))
    assert node["sha256"] == (
        "9589a44d36e0949675d138bf7461d7e55a82a87947138b9f5bb849156fe22f5b" if TAIL_CODEC
        else "9746658c4447f11352b95dc0853ba764ccccbceacb553ab9fb61d4bb5c3d4a2f")
    assert worker["sha256"] == "afb62e7d116f5d094d1c79ea39a4eb03e70440005fec582753c784a7b7d2f32d"
    if TAIL_CODEC:
        config, namespace = codec_namespace(kit, snapshot, worker, node, seal)
    else:
        config = TAIL_PACKAGE / "producer.service"
        namespace = ops.ref(TAIL_PACKAGE / "namespace-check.json")
    verified = ops.bound(namespace)
    assert verified["uid"] == 1000 and verified["bootstrap_identity_matched"] and verified["same_digests"]
    assert verified["mounts_read_only"] and verified["producer_started"] is False
    assert verified["profile_sha256"] == ops.ref(config)["sha256"]
    if TAIL_RETRY or TAIL_CODEC:
        assert verified["rooted_manifest"] == {"path": str(ROOTED_MANIFEST), "sha256": ROOTED_MANIFEST_SHA}
        assert verified["rooted_ranges_epochs"] == [270, 271, 272, 273, 274]
    props, argv = kit.startup.start_props(UNIT, config)
    expected = [str(NODE), "271", str(ROOT / "output"), "--verify",
                f"--snapshot-archive={snapshot['path']}", f"--epoch-hashes={TAIL_INPUTS}/epoch-hashes.txt",
                "--qualification-end-slot=117515824",
                f"--horizon-output={ROOT}/output/epoch-271-with-verification-tail.jet",
                f"--replay-scratch={ROOT}/tmp"]
    assert argv == expected
    assert "--property=AllowedCPUs=40-47" in props
    assert "--property=MemoryMax=206158430208" in props
    path = STATE / "profile.json"
    profile = dict(
        schema="foundation-epoch271-verification-tail-profile-v1", source=branch, unit=UNIT,
        node=node, worker=worker, guard=guard, prior_trace=previous, snapshot=custody,
        input_seal=seal, producer=ops.ref(config), namespace=namespace, argv=argv,
        memory_max_bytes=192 * GIB, disk_cap_bytes=522676178529, publication_authorized=False)
    if TAIL_CODEC:
        profile["failed_retry_drain"] = CODEC_DRAIN
    if path.exists():
        reference = ops.ref(path)
        recorded = ops.bound(reference)
        assert recorded == dict(profile, source=recorded["source"])
        git("merge-base", "--is-ancestor", recorded["source"], branch)
        return reference
    return ops.funds.put(path, profile)


def parse_cpus(value):
    cpus = set()
    for part in value.split(","):
        start, _, stop = part.partition("-")
        cpus.update(range(int(start), int(stop or start) + 1))
    return cpus


def siblings(cpus):
    result = set()
    for cpu in cpus:
        path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        result.update(parse_cpus(path.read_text().strip()))
    return result


def check_fit(ops, roster, profile, held=False):
    now = int(time.time())
    assert now - roster["recorded_unix_seconds"] <= 110, "native roster expired"
    if TAIL_REPLAY:
        expected_schema = "foundation-epoch271-v1814-tail-replay-roster-binding-v1"
        quote = roster["epoch271_tail_replay_quote"]
        assert quote["predecessor_drain"] == profile["prior_trace"]
        assert quote["inputs"]["node"] == profile["node"] and quote["inputs"]["worker"] == profile["worker"]
        assert quote["inputs"]["input_seal"] == profile["input_seal"]
        if TAIL_CODEC:
            assert quote["failed_retry_drain"] == profile["failed_retry_drain"] == CODEC_DRAIN
            assert quote["inputs"]["guard"] == profile["guard"]
            assert quote["inputs"]["node_proof"] == ops.ref(CODEC_PREPARATION / "node-acceptance.json")
            assert quote["inputs"]["guard_proof"] == ops.ref(CODEC_PREPARATION / "guard-static-acceptance-v3.json")
        assert quote["whole_tree_cap_bytes"] == profile["disk_cap_bytes"]
        assert quote["candidate_disk_bytes"] == profile["disk_cap_bytes"] + (256 << 20)
        assert quote["candidate_memory_bytes"] == profile["memory_max_bytes"] + GIB
        assert quote["exclusive_online_cpus"] == sorted(EXCLUSIVE)
        assert quote["candidate_cpus"] == sorted(CPUS)
        assert (quote["first_output_slot"], quote["last_epoch_slot"], quote["terminal_checkpoint_slot"]) == (
            117072000, 117503999, 117515824)
        assert roster["capacity"]["fits"]
    elif RUNTIME_COMPARISON:
        expected_schema = "foundation-epoch271-v1814-roster-binding-v1"
        quote = roster["runtime_comparison_271_quote"]
        assert quote["producer_unit"] == UNIT and quote["predecessor_drain"] == RUNTIME_PREDECESSOR
        assert quote["exclusive_online_cpus"] == sorted(EXCLUSIVE)
        assert quote["candidate_cpus"] == sorted(CPUS)
        assert roster["capacity"]["fits"]
    else:
        expected_schema = ("foundation-epoch266-following-bootstrap-intake-roster-binding-v1" if BUDGET_COMPARISON
                           else "foundation-epoch262-delivery-roster-binding-v1")
    assert roster["schema"] == expected_schema, roster["schema"]
    assert not roster["candidate_held"] and not roster["admission_issued"]
    owners = roster["owners"]
    capacity = roster["capacity"]
    assert os.stat(ROOT).st_dev == roster["filesystem_device"]
    assert siblings(CPUS | {int(GUARD_CPU)}) == EXCLUSIVE
    assert EXCLUSIVE.isdisjoint(siblings({14, *range(16, 24)}))
    allowed = set(owners) | {row["unit"] for row in roster["periodic_guards"].values()}
    if held:
        allowed |= {UNIT, GUARD}
    units = subprocess.check_output(["systemctl", "list-units", "--type=service", "--state=running,activating",
                                     "--plain", "--no-legend", "--no-pager"], text=True, timeout=10)
    live = {line.split()[0] for line in units.splitlines()
            if line.startswith(("horizon-", "foundation-", "archive-", "jetstreamer-"))}
    assert set(owners) <= live <= allowed, (set(owners) - live, live - allowed)
    before = remaining = 0
    for name, entry in owners.items():
        accepted = entry["systemd"]
        current = ops.props(name, [*FIELDS, "MemoryCurrent"])
        assert all(current[field] == accepted[field] for field in FIELDS), name
        assert EXCLUSIVE.isdisjoint(siblings(parse_cpus(current["AllowedCPUs"]))), name
        process = Path("/proc") / current["MainPID"] / "stat"
        assert int(process.read_text().rpartition(")")[2].split()[19]) == entry["process_start_ticks"], name
        ceiling = int(current["MemoryMax"])
        before += max(0, ceiling - entry["memory_current_bytes"])
        remaining += max(0, ceiling - int(current["MemoryCurrent"]))
    ram = profile["memory_max_bytes"] + GIB
    baseline = capacity["candidate_total_memory_bytes"]
    hard = capacity["required_hard_memory_bytes"] - baseline + ram
    remaining += max(0, capacity["required_remaining_memory_bytes"] - baseline - before) + ram
    available = int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))) * 1024
    fs = os.statvfs(ROOT)
    free = fs.f_bavail * fs.f_frsize
    required = capacity["protected_existing_disk_bytes"] + profile["disk_cap_bytes"] + (256 << 20)
    result = dict(free_bytes=free, required_disk_bytes=required, disk_margin_bytes=free - required,
                  memory_available_bytes=available, required_remaining_memory_bytes=remaining,
                  required_hard_memory_bytes=hard, guard_minimum_free_bytes=capacity["guard_floor_bytes"],
                  reserved_cpus=sorted(EXCLUSIVE), requested_memory_bytes=ram, sampled_unix_seconds=now)
    assert free >= required and available >= remaining and capacity["host_total_memory_bytes"] >= hard, result
    return result


def install_adapter(ops, branch, adapter):
    active = CONTROL / ADAPTER
    original = ops.ref(active)
    existing = STATE / "cadence-deployment.json"
    if existing.is_file():
        evidence = ops.ref(existing)
        if ops.bound(evidence)["installed"] == original and active.read_bytes() == adapter:
            return evidence
        assert ops.bound(evidence)["installed"] == original
        existing = STATE / "cadence-deployment-v2.json"
        backup = STATE / "cadence-adapter.before-v2.py"
    else:
        if TAIL_REPLAY:
            if TAIL_CODEC:
                predecessor = V / "horizon271-v1814-tail-runtime-v2"
            else:
                predecessor = TAIL_FAILURE_STATE if TAIL_RETRY else V / "horizon271-v1814-runtime-v2"
            prior = ops.bound(ops.ref(predecessor / "cadence-deployment.json"))
            assert original == prior["installed"]
        elif RUNTIME_STREAMING:
            prior = ops.bound(ops.ref(RUNTIME_STATE / "cadence-deployment.json"))
            assert original == prior["installed"]
        elif RUNTIME_COMPARISON:
            prior = ops.bound(ops.ref(BUDGET_STATE / "cadence-deployment.json"))
            assert original == prior["installed"]
        elif BUDGET_COMPARISON:
            prior = ops.bound(ops.ref(CAPITALIZATION_STATE / "cadence-deployment-v2.json"))
            assert original == prior["installed"]
        else:
            assert original["sha256"] == "3ed59fce00a33c41545378cd3e07843c47fb16efcafcd566a3396c276cd24764"
        backup = STATE / "cadence-adapter.previous.py"
    compile(adapter, ADAPTER, "exec")
    staged_file(backup, active.read_bytes())
    with tempfile.NamedTemporaryFile(dir=CONTROL, delete=False) as temporary:
        os.fchmod(temporary.fileno(), 0o400)
        temporary.write(adapter)
        temporary.flush()
        os.fsync(temporary.fileno())
    os.replace(temporary.name, active)
    fd = os.open(CONTROL, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return ops.funds.put(existing, {
        "source_commit": branch, "before": ops.ref(backup), "installed": ops.ref(active),
        "cycle": ops.ref(CONTROL / "cycle.py"), "native_binding": ops.ref(CONTROL / "native_binding_replays.py"),
    })


def registration(ops, path, unit, admission, plan, guard, token, prior=None):
    receipt = dict(
        schema="jetstreamer-historical-performance-launch-receipt-v1",
        kind="europe-rooted-vote-comparison", epoch=271, unit=UNIT, launched=True,
        entry_replay_requested=True, run_root=str(ROOT), invocation_id=unit["invocation_id"],
        main_pid=unit["main_pid"], node_path=str(NODE), bootstrap_slot=117070995,
        target_slot=117072007, terminal_slot=117081376, admission=admission, guard_plan=plan,
        active_guard=guard, launch_token=token, evidence=dict(units=[unit]),
        canonical_epoch_publication_authorized=False, remote_mutations=False, r2_mutations=False)
    if TAIL_REPLAY:
        receipt.update(kind="epoch271-private-verification-tail", terminal_slot=117515824,
                       last_epoch_slot=117503999)
    if prior is not None:
        receipt["corrects_launch_receipt"] = prior
    return ops.funds.put(path, receipt)


def reconcile_registration(kit):
    ops = kit.ops
    branch, adapter = source_pin(ops)
    prior = ops.ref(STATE / "cadence-registration.json")
    receipt = ops.bound(prior)
    unit, = receipt["evidence"]["units"]
    state = ops.props(UNIT, ["ActiveState", "SubState", "InvocationID", "MainPID", "NRestarts"])
    assert state == dict(ActiveState="active", SubState="running", InvocationID=unit["invocation_id"],
                         MainPID=str(unit["main_pid"]), NRestarts="0")
    assert (Path("/proc") / state["MainPID"] / "exe").samefile(NODE)
    guard = ops.bound(receipt["active_guard"])
    assert guard["producer_invocation_id"] == unit["invocation_id"] and guard["trip_reason"] is None
    assert guard["plan_sha256"] == receipt["guard_plan"]["sha256"] and guard["producer_stop_enabled"]
    assert guard["producer"]["pid"] == unit["main_pid"]
    result = registration(ops, STATE / "cadence-registration-v2.json", unit, receipt["admission"],
                          receipt["guard_plan"], receipt["active_guard"], receipt["launch_token"], prior)
    install_adapter(ops, branch, adapter)
    return result


def codec_terminal_scope(ops, branch):
    collector = sealed_image(ops, CODEC_TERMINAL / "horizon266-overlap-compare")
    recipe = ops.bound(ops.ref(CODEC_TERMINAL / "recipe.json"))
    root = Path(recipe["commands"][0]["cwd"])
    for source, digest in recipe["sources_and_direct_libraries"].items():
        path = Path(source)
        if path.is_relative_to(root):
            tracked = path.relative_to(root)
            assert hashlib.sha256(git("show", f"{branch}:{tracked}")).hexdigest() == digest, tracked
    exit_root = V / "horizon271-tail-pid1-exit-v3"
    if not exit_root.exists():
        mkdir(exit_root, 0o700)
    stamp = exit_root.lstat()
    assert stat.S_ISDIR(stamp.st_mode) and stamp.st_uid == 0 and stat.S_IMODE(stamp.st_mode) == 0o700
    destination = exit_root / "evidence"
    assert not destination.exists()
    return collector, destination


def arm_codec_terminal(ops, collector, destination, registration):
    observer = "epoch271-tail-codec-pid1-exit-v1.service"
    terminal = "epoch271-tail-codec-terminal-collector-v1.service"
    for unit in (observer, terminal, terminal.replace(".service", ".path")):
        assert ops.props(unit, ["LoadState", "ActiveState", "Job"]) == dict(
            LoadState="not-found", ActiveState="inactive", Job=""), unit
    subprocess.run([
        "systemd-run", "--quiet", f"--unit={terminal}",
        f"--path-property=PathExists={destination / 'pid1-exit.json'}",
        "--path-property=TriggerLimitIntervalSec=1h", "--path-property=TriggerLimitBurst=1",
        "--property=Type=oneshot", "--property=RemainAfterExit=yes", "--property=Restart=no",
        "--property=AllowedCPUs=41-42", "--property=CPUQuota=150%", "--property=MemoryMax=7G",
        "--property=MemorySwapMax=0", "--property=TimeoutStartSec=2h", "--property=UMask=0077",
        "--", collector["path"], "finish-271-tail-codec", registration["sha256"],
    ], check=True, timeout=12)
    subprocess.run([
        "systemd-run", "--quiet", f"--unit={observer}", "--property=Type=exec",
        "--property=AllowedCPUs=40", "--property=CPUQuota=25%", "--property=MemoryMax=128M",
        "--property=MemorySwapMax=0", "--property=RuntimeMaxSec=434000", "--property=UMask=0077",
        "--", collector["path"], "capture-271-tail-codec-exit", registration["sha256"], str(destination),
    ], check=True, timeout=12)
    path = terminal.replace(".service", ".path")
    armed = ops.props(path, ["ActiveState", "SubState", "Unit"])
    assert armed == dict(ActiveState="active", SubState="waiting", Unit=terminal), armed
    active = ops.props(observer, ["ActiveState", "SubState", "InvocationID", "MainPID"])
    assert active["ActiveState"] == "active" and active["SubState"] == "running" and int(active["MainPID"]) > 0
    return ops.funds.put(STATE / "terminal-capture.json", dict(
        registration=registration, collector=collector, exit_destination=str(destination),
        observer=active, observer_unit=observer, terminal_unit=terminal, terminal_trigger=armed))


def launch(kit, roster_ref, archive):
    ops = kit.ops
    branch, adapter = source_pin(ops)
    helper = SOURCE / "epoch230_checkpoint_continuation_launch.py"
    assert helper.read_bytes() == git("show", f"{branch}:{SCRIPTS}/{helper.name}")
    activate_guarded = load("priority_271_guarded_startup", helper).activate_guarded
    profile_ref = ops.ref(STATE / "profile.json")
    profile = ops.bound(profile_ref)
    ns = ops.bound(profile["namespace"])
    if TAIL_REPLAY:
        terminal, custody, snapshot, seal = tail_inputs(ops)
        assert (terminal, custody, seal) == tuple(profile[key] for key in ("prior_trace", "snapshot", "input_seal"))
        worker, node, guard = (sealed_image(ops, image) for image in (WORKER, NODE, GUARD_BINARY))
        config = (STATE if TAIL_CODEC else TAIL_PACKAGE) / "producer.service"
        assert ns["profile_sha256"] == profile["producer"]["sha256"]
        mounts = {row["target"]: dict(device=row["dev"], inode=row["ino"], size=row["size"])
                  for row in ns["mounted_inputs"]}
        for key in ("node", "worker"):
            path = Path(profile[key]["path"])
            info = path.stat()
            mounts[str(path)] = dict(device=info.st_dev, inode=info.st_ino, size=info.st_size)
        for member in ops.bound(seal)["members"]:
            if member["name"] in ("epoch-hashes.txt", "slot-ranges.json") or member["name"].endswith("-slot-ranges.raw"):
                path = TAIL_INPUTS / member["name"]
                info = path.stat()
                mounts[str(path)] = dict(device=info.st_dev, inode=info.st_ino, size=info.st_size)
        expected_argv = profile["argv"]
    else:
        prior, snapshot, _, worker, node, guard, terminal = inputs(ops)
        assert ns["snapshot"] == snapshot and ns["result"]["snapshot_readonly"] and ns["result"]["worker_readonly"]
        config = STATE / "producer.service"
        mounts, expected_argv = ns["mounts"], ns["argv"]
    assert (worker, node, guard, terminal) == tuple(profile[key] for key in ("worker", "node", "guard", "prior_trace"))
    assert ops.ref(config) == profile["producer"]
    props, argv = kit.startup.start_props(UNIT, config)
    assert argv == expected_argv
    status = ops.bound(ops.ref(RUNTIME_STATUS if RUNTIME_COMPARISON or TAIL_REPLAY else SOURCE / "completion.json"))
    assert status["authenticated_exact_byte_readback"] and ops.bound(status["readback"])["epoch"] == 271
    for unit in (UNIT, GUARD, TIMER):
        assert ops.props(unit, ["LoadState", "ActiveState", "Job"]) == dict(
            LoadState="not-found", ActiveState="inactive", Job=""), unit
    roster = ops.bound(roster_ref)
    measured = check_fit(ops, roster, profile)
    if TAIL_CODEC:
        collector, destination = codec_terminal_scope(ops, branch)
        template_path = CODEC_PREPARATION / "static-guard-plan-v3.json"
        guard_proof = ops.bound(roster["epoch271_tail_replay_quote"]["inputs"]["guard_proof"])
        assert ops.ref(template_path) == guard_proof["template"]
    else:
        template_path = TAIL_PACKAGE / "static-plan.json" if TAIL_REPLAY else PRIOR / "static-guard-plan.json"
    template = ops.bound(ops.ref(template_path))
    assert template["maximum_root_physical_bytes"] == profile["disk_cap_bytes"]
    template.update(unit=UNIT, worker_root=str(ROOT), receipt_directory=str(STATE / "guard-receipts"),
                    minimum_free_bytes=measured["guard_minimum_free_bytes"])
    fixed = ops.funds.put(STATE / "static-guard-plan-v3.json", template)
    cmd = [guard["path"], fixed["path"], "--plan-sha256", fixed["sha256"],
           "--self-sha256", guard["sha256"], "--validate-plan-only"]
    checked = json.loads(subprocess.check_output(cmd, timeout=15))
    assert checked["validated"] and checked["unit"] == UNIT and checked["self_sha256"] == guard["sha256"]
    deployment = install_adapter(ops, branch, adapter)
    admission = ops.funds.put(STATE / "admission-v2.json", dict(
        epoch=271, roster=roster_ref, fit=measured, profile=profile_ref, inventory=archive,
        guard_validation=checked, cadence=deployment, publication_authorized=False))
    held = None

    def capture(owner):
        nonlocal held
        held = owner
        ops.funds.put(STATE / "held-owner.json", owner)

    def release(owner, plan, sample, clock, deadline):
        pid = int(owner["ControlPID"])
        assert os.sched_getaffinity(pid) == CPUS
        process = Path("/proc") / str(pid)
        assert (process / "cgroup").read_text().strip() == "0::/system.slice/" + UNIT
        for name, binding in (*mounts.items(), (snapshot["path"], snapshot)):
            target = process / "root" / name.lstrip("/")
            observed = target.stat()
            assert (observed.st_dev, observed.st_ino, observed.st_size) == tuple(
                binding[key] for key in ("device", "inode", "size")), name
            assert os.statvfs(target).f_flag & os.ST_RDONLY, name
        result = check_fit(ops, roster, profile, held=True)
        assert sample["available_bytes"] >= result["required_disk_bytes"]
        ops.funds.put(STATE / "release-fit.json", dict(result, owner=owner, guard_plan=plan))

    try:
        unit, plan, token, first_active_guard = activate_guarded(
            kit, 271, STATE, TOKENS, UNIT, GUARD, guard, template, admission, props,
            f"ExecStartPre=/usr/bin/bash {HOOK} 60 {TOKENS}", argv, on_held=capture,
            before_release=release, guard_cpuset=GUARD_CPU)
        registered = registration(ops, STATE / "cadence-registration-v2.json", unit, admission, plan,
                                  first_active_guard, token)
    except Exception as error:
        current = ops.props(UNIT, ["ActiveState", "InvocationID", "MainPID", "ControlPID", "ControlGroup"])
        ops.funds.put(STATE / "startup-error-v2.json", dict(error=repr(error), owner=current, admission=admission))
        if held and current["InvocationID"] == held["InvocationID"]:
            subprocess.run(["systemctl", "stop", UNIT], check=True, timeout=210)
            drained = ops.props(UNIT, ["ActiveState", "MainPID", "ControlPID", "ControlGroup"])
            assert drained["ActiveState"] in ("inactive", "failed")
            assert drained["MainPID"] == drained["ControlPID"] == "0" and not drained["ControlGroup"]
            subprocess.run(["systemctl", "stop", TIMER, GUARD], check=True, timeout=100)
        raise

    if TAIL_CODEC:
        arm_codec_terminal(ops, collector, destination, registered)
    return registered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "launch", "reconcile-registration"))
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--reward-budget", action="store_true")
    variant.add_argument("--v1814", action="store_true")
    variant.add_argument("--v1814-streaming", action="store_true")
    variant.add_argument("--v1814-tail", action="store_true")
    variant.add_argument("--v1814-tail-retry", action="store_true")
    variant.add_argument("--v1814-tail-codec", action="store_true")
    args = parser.parse_args()
    if args.reward_budget:
        assert args.action in ("prepare", "launch")
        select_reward_budget()
    if args.v1814 or args.v1814_streaming:
        assert args.action in ("prepare", "launch")
        select_runtime_comparison(streaming=args.v1814_streaming)
    if args.v1814_tail or args.v1814_tail_retry:
        assert args.action in ("prepare", "launch")
        select_tail_replay(retry=args.v1814_tail_retry)
    if args.v1814_tail_codec:
        assert args.action in ("prepare", "launch")
        select_tail_replay(codec=True)
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    kit = load("priority_271_launch_kit", V / "horizon271-europe-bounded-v287/admit.py")
    assert os.environ["CODEX_THREAD_ID"] == kit.replay.THREAD
    roster = archive = None
    if args.action == "launch":
        if TAIL_CODEC:
            tool = TAIL_ROSTER / "horizon-native262-foundation-roster"
            roster_image = sealed_image(kit.ops, tool)
            quote = "--tail271-codec-retry-quote"
        elif TAIL_REPLAY:
            tool = TAIL_ROSTER / "horizon-native262-foundation-roster"
            roster_image = kit.ops.bound(kit.ops.ref(TAIL_ROSTER / "acceptance.json"))["roster"]
            quote = "--tail271-replay-quote"
        elif RUNTIME_COMPARISON:
            version = 2 if RUNTIME_STREAMING else 1
            tool = V / f"horizon271-v1814-roster-v{version}/horizon-native262-foundation-roster"
            roster_image = sealed_image(kit.ops, tool)
            quote = "--runtime-streaming271-quote" if RUNTIME_STREAMING else "--runtime-comparison271-quote"
        elif BUDGET_COMPARISON:
            tool = V / "horizon271-current-roster-budget-v1/horizon-native262-foundation-roster"
            roster_image = sealed_image(kit.ops, tool)
            quote = "--following266-intake-quote"
        else:
            tool = ROSTER_TOOL
            roster_image = kit.ops.bound(kit.ops.ref(tool.parent / "acceptance.json"))["roster"]
            quote = "--delivery262-quote"
        assert kit.ops.checked_image(roster_image) == str(tool)
        archive = kit.inventory()
        root = V / f"horizon262-foundation-roster-priority271-launch-{time.time_ns()}"
        roster = json.loads(subprocess.check_output([str(tool), str(root), quote], timeout=65))
    with kit.partition.take(), (CONTROL / "cycle.lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert kit.partition.locked(kit.partition.LOCK, os.getpid())
        service = kit.ops.props("foundation-publication-cadence-v222.service", ["ActiveState", "Job"])
        assert service["ActiveState"] in ("inactive", "failed") and not service["Job"], service
        if args.action == "prepare":
            result = prepare(kit)
        elif args.action == "launch":
            result = launch(kit, roster, archive)
        else:
            result = reconcile_registration(kit)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
