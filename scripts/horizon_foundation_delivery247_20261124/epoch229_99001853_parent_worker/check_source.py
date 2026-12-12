"""Offline Git and fixture checks for the private epoch 229 successor source."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tomllib

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REL = HERE.relative_to(ROOT).as_posix()
BASE = "6ec447441da7b8a0d20d8ff641db7ce555ff25b3"
PRIOR = "2c41352a89e42f26d0ee0a344e36763aa760de70"
CORE = "020072ed000f238993ace34744ea21f4d6ef6195"
OLD = "epoch229-hourly-window-98994104-bank98989675"
FEATURE = "epoch229-hourly-window-99001853-retained"
NEW_WORKER = "runtime::tests::retained_99001853_preserves_the_exact_21_signed_messages"
NEW_PARENT = [
    "called_program_demotion::tests::retained_99001853_checks_both_checkpoints_in_order_and_all_ten_fields",
    "called_program_demotion::tests::retained_99001853_binds_the_longer_range_and_rejects_previous_generation",
]
H = "historical-runtime/v1_6_20"
REGISTRY = f"{H}/vendor/solana-program-1.6.20/src/epoch229_hourly_demotion.rs"
PROFILE = "jetstreamer-node/src/called_program_demotion/epoch229_cold_98979572.rs"
SIGNATURES = "3e95f53e66d81e9554bd6628d0a56bd94cc4f19582e98f08949f591a987101b3"
ACTIVE = [98979572, 98981869, 98984299, 98985338, 98989414, 98989675]
NAMES = "7092c889c558778553be3419e60b6633c10e3802c1a4a0914fab50d13a9799cb"
PINS = {
    "bridge.json": "100c7f16c3eb9da7a634edb6650ccdc5d321f26462a999c8dc598f0cb06c98e4",
    "worker-sources.json": "41c562a610c3e7b7d88a1884961c76987deca507a8f1383881bcc56fdc6f6c72",
    "parent-sources.json": "e5106476f8ec57ae11380b75be4960418615a818d655b36b34388c3caea50b35",
    "worker-recipe.json": "5070d94871818466475af79898cb67579efd4056072d68148a935bff8fbe01c5",
    "parent-recipe.json": "ebac386a89564170236fced15bc513734dbafbbe1944a857e7623585813d25da",
}
DONOR_RECIPES = {
    "worker": "977fd4db3796fe8394f643fd63973effe3f24578166901c3a7d2539cdad1ab06",
    "parent": "dd704870f4bea00ed6288826662f09bca67f984f35eb7cd6dadb5260bbf895da",
}


def sha(raw):
    return sha256(raw).hexdigest()


def pinned(p, digest):
    raw = p.read_bytes()
    assert sha(raw) == digest, p
    return json.loads(raw)


def donor(kind):
    p = HERE.parent / f"epoch229_98989675_{kind}" / "recipe.json"
    return pinned(p, DONOR_RECIPES[kind])


def local(name):
    return pinned(HERE / name, PINS[name])


def git(*args):
    assert __debug__ and os.geteuid() != 0, "Git review runs as the checkout owner"
    return subprocess.check_output(["git", "-C", ROOT, *args])


def listing(rev):
    items = {}
    for l in git("ls-tree", "-rz", rev).split(b"\0"):
        if not l:
            continue
        header, path = l.decode().split("\t", 1)
        mode, kind, oid = header.split()
        if kind == "blob":
            items[path] = (mode, oid)
    return items


def git_blobs(tree, paths):
    assert __debug__ and os.geteuid() != 0
    rows = sorted(paths)
    request = "".join(tree[path][1] + "\n" for path in rows).encode()
    raw = subprocess.check_output(["git", "-C", ROOT, "cat-file", "--batch"], input=request)
    result = {}
    offset = 0
    for path in rows:
        end = raw.index(b"\n", offset)
        oid, kind, size = raw[offset:end].decode().split()
        assert kind == "blob" and oid == tree[path][1]
        offset = end + 1
        result[path] = raw[offset:offset + int(size)]
        offset += int(size) + 1
        assert raw[offset - 1:offset] == b"\n"
    assert offset == len(raw)
    return result


def verify_relocation(base, candidate, published, paths):
    assert set(paths) == {p for p in candidate if base[p] != candidate[p]}
    assert len(paths) == 13
    aliases = set()
    for name, identity in candidate.items():
        assert published[name] == base[name], name
        if name in paths:
            target = paths[name]["published"]
            assert target not in aliases and target not in candidate
            assert published[target][1] == identity[1], target
            aliases.add(target)
    return aliases


def verify_sources(tip):
    assert __debug__ and re.fullmatch("[0-9a-f]{40}", tip)
    bridge = local("bridge.json")
    assert (bridge["core"], bridge["base"], bridge["donor"]) == (CORE, BASE, PRIOR)
    assert git("rev-parse", CORE + "^").decode().strip() == PRIOR
    git("merge-base", "--is-ancestor", BASE, tip)
    git("merge-base", "--is-ancestor", CORE, tip)
    baseline, candidate, published = map(listing, (BASE, CORE, tip))
    assert len(bridge["changed"]) == 7
    assert set(git("diff", "--name-only", PRIOR, CORE).decode().splitlines()) == set(bridge["changed"])
    sources = {}
    for kind, count in (("worker", 291), ("parent", 765)):
        m = local(kind + "-sources.json")
        rows = m if kind == "worker" else m["parent_sources"]
        group = bridge["source_groups"][kind]
        assert group["sha256"] == PINS[kind + "-sources.json"]
        assert len(set(r["file"] for r in rows)) == len(rows) == group["files"] == count
        assert sum(r["bytes"] for r in rows) == group["bytes"]
        if kind == "worker":
            roots = (H + "/", "historical-runtime/fixtures/", "historical-runtime/protocol-schema/")
            assert {r["file"] for r in rows} == {p for p in candidate if p.startswith(roots)} | {".cargo/config.toml"}
        else:
            assert m["source_revision"] == CORE
        for row in rows:
            path = row["file"]
            assert not path.startswith("/") and ".." not in Path(path).parts
            assert sources.setdefault(path, row) == row
            assert candidate[path] == (row["mode"], row["git"])
    assert len(sources) == 1014 and set(bridge["changed"]) <= sources.keys()
    aliases = verify_relocation(baseline, {p: candidate[p] for p in sources}, published, bridge["paths"])
    blobs = git_blobs(candidate, sources)
    for p, row in sources.items():
        assert len(blobs[p]) == row["bytes"] and sha(blobs[p]) == row["sha256"], p
    for p, data in git_blobs(baseline, bridge["paths"]).items():
        r = bridge["paths"][p]
        assert sha(data) == r["original"] and sha(blobs[p]) == r["compiled"]
        assert (ROOT / r["published"]).read_bytes() == blobs[p]
    for filename in [*PINS, "epoch-hashes.txt", "check_source.py", "check_closed.py", "test_source.py"]:
        assert git("show", f"{tip}:{REL}/{filename}") == (HERE / filename).read_bytes()
    assert len(aliases) == 13
    return blobs


def b58(data):
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    number = int.from_bytes(data, "big")
    value = ""
    while number:
        number, i = divmod(number, 58)
        value = alphabet[i] + value
    return "1" * (len(data) - len(data.lstrip(b"\0"))) + value


def signed_registry(blobs):
    # The same aggregate is asserted in the Rust 1.51 production-feature tests.
    source = blobs[REGISTRY].decode()
    definition = source.split("pub const SIGNED_MESSAGES:", 1)[1].split("];", 1)[0]
    rows = re.findall(r"^    \(([A-Z0-9_]+), ([A-Z0-9_]+), (\d)\),$", definition, re.M)
    assert len(rows) == 21
    result = {}
    commitment = sha256()
    for slot_ident, wire_ident, key in rows:
        slot, = re.findall("pub const " + slot_ident + r": u64 = ([0-9_]+);", source)
        filename, = re.findall(r"pub const " + wire_ident + r': .*?fixtures/([^"]+)', source)
        n, key = int(slot), int(key)
        assert n not in result and re.fullmatch(f"epoch229-{n}-tx[0-9]+.bin", filename)
        wire = blobs["historical-runtime/fixtures/" + filename]
        assert wire[0] == 1 and wire[65] == 1
        signature, message = wire[1:65], wire[65:]
        assert message[3] < 128 and key < message[3]
        payer = message[4:36]
        assert b58(message[4+key*32:36+key*32]) == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        Ed25519PublicKey.from_public_bytes(payer).verify(signature, message)
        commitment.update(struct.pack("<QBI", n, key, len(wire)) + wire)
        result[n] = (sha(wire), b58(signature), int(filename.split("-tx")[1][:-4]))
    assert commitment.hexdigest() == SIGNATURES
    assert [n for n in result if 98978469 <= n <= 99001853] == ACTIVE
    assert len({s for _, s, _ in result.values()}) == 21
    return result


def check_recipes(worker, parent):
    originals = {k: donor(k) for k in DONOR_RECIPES}
    w, p = originals["worker"], originals["parent"]
    for new, old, suffix in [(worker, w, ""), (parent, p, "-qualification")]:
        assert new["feature"] == FEATURE + suffix and new["commit"] == CORE
        assert new["toolchain"] == old["toolchain"] and new["environment"] == old["environment"]
        assert new["cargo_lock"]["sha256"] == old["cargo_lock"]["sha256"]
        assert new["proposal"]["logical_cpu_ids"] == [0, 1]
        assert new["proposal"]["logical_cpus"] == 2 and new["proposal"]["physical_siblings"] == [64, 65]
        assert new["proposal"]["cargo_jobs"] == 2 and new["proposal"]["swap_bytes"] == 0
    assert worker["argv"][:8] == w["argv"][:8]
    assert worker["argv"][:25] + worker["argv"][26:] == [
        [FEATURE if a == OLD else a for a in argv] for argv in w["argv"]
    ]
    assert worker["argv"][25] == [NEW_WORKER if a == worker["argv"][12][-4] else a for a in worker["argv"][12]]
    assert worker["command_scopes"] == w["command_scopes"][:-1] + ["candidate-test", "candidate-stdio"]
    assert worker["test_count"] == 26
    assert worker["test_selectors"] == [a[-4] for a in worker["argv"] if a[1] == "test"]
    assert worker["test_selectors"] == w["test_selectors"][:-1] + [NEW_WORKER, w["test_selectors"][-1]]
    assert worker["artifact_contract"] == dict(w["artifact_contract"], stdio_command_index=26)
    for field in ("dependency_test_overlay", "locked_cache", "final_candidate_build_index",
                  "production_source_restored_before_command_index", "readonly_locked_git_sources"):
        assert worker[field] == w[field]
    assert parent["argv"][:4] == [
        [parent["feature"] if a == p["feature"] else a for a in argv] for argv in p["argv"]
    ]
    assert parent["argv"][4:] == [parent["argv"][3][:-3]+[t, "--exact", "--test-threads=1"] for t in NEW_PARENT]
    assert parent["resolved_features"] == p["resolved_features"] + [parent["feature"]]
    assert list(parent["late_bound_environment"]) == ["JETSTREAMER_EPOCH229_99001853_WORKER_SHA256"]
    assert all(parent[key] == p[key] for key in ("static_rocksdb", "link_wrapper"))
    assert parent["post_build"]["expected_slots"] == [98978468, 98978469, 98979572, 99001853]


def check_features(blobs):
    for file, suffix in [(H + "/worker/Cargo.toml", ""), ("jetstreamer-node/Cargo.toml", "-qualification")]:
        features = tomllib.loads(blobs[file].decode())["features"]
        assert features[FEATURE + suffix] == [OLD + suffix]
        selected = set()
        def expand(name):
            if name not in selected:
                selected.add(name)
                for item in features[name]:
                    if "/" not in item:
                        expand(item)
        expand(FEATURE + suffix)
        if suffix:
            assert selected == set(local("parent-recipe.json")["resolved_features"])
        else:
            assert all(any(f"solana-program/epoch229-bank-{n}" in features[name]
                           for name in selected) for n in ACTIVE)
    worker = blobs[H+"/worker/src/runtime.rs"].decode()
    parent = blobs["jetstreamer-node/src/called_program_demotion.rs"].decode()
    assert SIGNATURES in worker and f"fn {NEW_WORKER.split('::')[-1]}(" in worker
    assert all(f"fn {test.split('::')[-1]}(" in parent for test in NEW_PARENT)
    assert 'JETSTREAMER_EPOCH229_99001853_WORKER_SHA256' in blobs[PROFILE].decode()
    assert 'JETSTREAMER_EPOCH229_99001853_WORKER_SHA256' in blobs["jetstreamer-node/build.rs"].decode()
    assert sha((HERE / "epoch-hashes.txt").read_bytes()) == NAMES


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 2
    blobs = verify_sources(sys.argv[1])
    check_features(blobs)
    check_recipes(local("worker-recipe.json"), local("parent-recipe.json"))
    wires = signed_registry(blobs)
    print(json.dumps(dict(core=CORE, tip=sys.argv[1], source_paths=len(blobs), aliases=13,
                          worker_tests_required=26, parent_tests_required=5, signed_messages=len(wires),
                          signature_commitment=SIGNATURES, applicable_slots=ACTIVE, compilation_performed=False)))
