"""Bind private compiler inputs, the exact restored descendant and sealed fixture metadata."""
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
R = SimpleNamespace(**runpy.run_path(str(HERE / "recipes.py")))
D = R.D
TREE = D.TREE
ROUTE = HERE.parent / "epoch230_99698428_retained_v3"
E229 = HERE.parent / "epoch229_98994104_bank98989675"
E264 = HERE.parent / "epoch264_114149276_production484"
GATE = "0dd7b67eedaf55dfa358a65938f14e6e787484f0e2198a3fcc92a370c14132c1"
SEALER = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
SIXTH = {
    "profile.json": "a021c4cbb1f4d8348fb63d89fbf5c29b7c40a9e11eef201fad34215328fbc455",
    "preflight.json": "4c25f69f6504efada3ea42e97e851f96aab9af22ee5ec491824a53913e26a0f1",
}
V = Path("/var/lib/jetstreamer")


def git(*args, stdin=None):
    return subprocess.check_output(["git", "--no-replace-objects", "-c", "safe.directory=" + str(TREE),
                                    "-C", str(TREE), *args], input=stdin, timeout=90,
                                   env=os.environ | {"GIT_OPTIONAL_LOCKS": "0"})


def rel(path):
    return str(path.relative_to(TREE))


def revision_pair(private, published):
    assert __debug__ and os.geteuid() == 0
    assert TREE.resolve(strict=True) == TREE and TREE.is_relative_to(Path("/home/ubuntu/.jetstreamer-private"))
    assert re.fullmatch("[0-9a-f]{40}", private) and re.fullmatch("[0-9a-f]{40}", published)
    assert private != published and git("rev-parse", "HEAD").decode().strip() == private
    assert git("rev-parse", "--abbrev-ref", "HEAD") == b"HEAD\n"
    assert not git("status", "--porcelain", "--untracked-files=all")
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    for earlier, later in ((D.NATIVE, private), (private, published), (published, tip)):
        git("merge-base", "--is-ancestor", earlier, later)
    for folder in (HERE, ROUTE):
        for path in folder.glob("*.py"):
            assert not path.is_symlink()
            assert git("show", private + ":" + rel(path)) == path.read_bytes() == git("show", tip + ":" + rel(path))
    assert D.sha((ROUTE / "source_gate.py").read_bytes()) == GATE
    return tip


def source_hashes(revision, paths):
    """Check all manifest names against both the checkout and retained git blobs in batches."""
    files = sorted(paths)
    assert files and re.fullmatch("[0-9a-f]{40}", revision)
    for name in files:
        assert re.fullmatch(r"[a-zA-Z0-9_./+@-]+", name) and not name.startswith(("/", "-"))
        assert ".." not in Path(name).parts and (TREE / name).resolve(strict=True) == TREE / name
    result = {}
    for pos in range(0, len(files), 48):
        group = files[pos:pos+48]
        raw = git("cat-file", "--batch", stdin="".join(revision+":"+name+"\n" for name in group).encode())
        offset = 0
        for name in group:
            end = raw.index(b"\n", offset)
            oid, kind, count = raw[offset:end].split()
            assert kind == b"blob" and len(oid) == 40
            offset = end + 1
            body = raw[offset:offset+int(count)]
            offset += int(count)
            assert raw[offset:offset+1] == b"\n" and (TREE / name).read_bytes() == body, name
            offset += 1
            result[name] = D.sha(body)
        assert offset == len(raw)
    return result


def validate_seal(path, required):
    receipt = path / "deployment-seal-receipt.json"
    stamp = dict(path=str(receipt), sha256=D.sha(receipt.read_bytes()))
    doc = D.bound(stamp)
    assert doc["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
    assert doc["destination"] == str(path) and doc["sealer_sha256"] == SEALER
    assert all(doc[name] is False for name in ("publication_authorized", "replay_launch_authorized",
                                               "r2_mutations", "remote_mutations"))
    members = {row["name"]: row for row in doc["members"]}
    assert len(members) == len(doc["members"]) and set(required) <= members.keys()
    for name, digest in required.items():
        row = members[name]
        assert row["mode"] in ("0444", "0555") and (digest is None or digest == row["sha256"])
        target = path / name
        assert stat.S_IMODE(target.lstat().st_mode) == int(row["mode"], 8)
        assert len(D.pinned(dict(path=str(target), sha256=row["sha256"]))) == row["bytes"]
    return stamp


def fixtures(emitted, retry, e264_runtime):
    roots = {
        "230": (Path(emitted["profiles"]["profile.json"]["path"]).parent,
                {k: row["sha256"] for k, row in emitted["profiles"].items()}),
        "229": (V / "horizon229-98994104-bank98989675-disk-v1", SIXTH),
    }
    if retry:
        path = V / "horizon264-114149276-retained-disk-v2"
        assert e264_runtime is None or e264_runtime == str(path)
        module = (TREE / "tools/singleton211-launch/src/native262/foundation_roster/retained264_114149276_retry.rs").read_text()
        assert str(path) in module
        names = ("profile.json", "preflight.json", "recorded-extent.json", "production-slot-ranges.json")
        pins = {name: D.sha((E264 / "prepared" / name).read_bytes()) for name in names}
        assert all(pins[name] in module for name in SIXTH)
        roots["264"] = path, pins
    else:
        assert e264_runtime is None
    assert roots["230"][0] == V / "horizon230-99698428-retained-disk-dec12-v2"
    checks = {}
    for label, (state, expected) in roots.items():
        assert state.parent == V and state.name.startswith("horizon" + label + "-")
        folder = {"230": ROUTE, "229": E229, "264": E264}[label]
        runtime = validate_seal(state, {**expected, "launch.py": D.sha((folder / "launch.py").read_bytes())})
        assets = validate_seal(state / "assets", {"disk_startup.py": D.sha((folder / "disk_startup.py").read_bytes())})
        checks[label] = dict(runtime=runtime, assets=assets, profile=expected["profile.json"],
                             preflight=expected["preflight.json"])
    return checks


def current(private, published, e264_runtime, *, audit=False):
    tip = revision_pair(private, published)
    manifest = D.pins()
    packets = D.load()
    api = SimpleNamespace(**runpy.run_path(str(ROUTE / "review_production.py")))
    overlay = api.O
    assert overlay.TREE == TREE and overlay.DONOR == D.NATIVE
    ledger_path = overlay.RESTORATION
    encoded = git("show", published + ":" + ledger_path)
    assert encoded == git("show", tip + ":" + ledger_path)
    ledger = json.loads(encoded)
    assert ledger["joined_229"] is True and ledger["private_build"] == private
    assert type(ledger["joined_264"]) is bool
    assert type(ledger["joined_266"]) is bool
    assert ledger["joined_266"] is (ledger["epoch266_base"] is not None)
    assert ledger["selectors"] == overlay.selector_paths(True, ledger["joined_264"], ledger["joined_266"])
    contract = api.configure(TREE, private, published)
    if audit:
        proof = overlay.audit(SimpleNamespace(restored=published))
        assert proof["private_build"] == private and proof["restored"] == published
        assert proof["contract"] == contract["result"]
        assert proof["prior_control_inputs_checked"] == 836 and proof["prior_reader_paths_checked"] == 77
    audit_tip = overlay.P.controls(tip)
    assert audit_tip["reader_path_count"] == 77
    assert audit_tip["cpu_correction"]["restored_inputs"] == 836
    assert audit_tip["native_release"] == manifest["release"] and audit_tip["registry"] == manifest["registry"]
    # The standing roster still binds the earlier E212 collector. The new test vectors use E266.
    assert audit_tip["controls"]["collector"] == overlay.P.D.ACCEPTED["collector"]
    assert audit_tip["controls"]["collector"]["sha256"] == "c81ebca59a25c94c5865e98e3cd6c28eccd5fed114627279306c97101c93c6b1"
    for kind in ("native", "fleet"):
        assert audit_tip["controls"][kind] == contract["result"]["donors"][kind]
    assert contract["result"]["donors"]["collector"] == packets["collector"]["refs"]["accepted-build.json"]
    suites = []
    for name in ledger["selectors"]:
        body = git("show", private + ":" + name)
        assert body == git("show", tip + ":" + name)
        suites.append(json.loads(body))
    emitted = json.loads(git("show", private + ":" + overlay.OVERLAY))
    sealed = fixtures(emitted, ledger["joined_264"], e264_runtime)
    request = dict(private_build=private, restored=published, ledger_sha256=D.sha(encoded), fixtures=sealed,
                   selector_sources=ledger["selectors"], admission_release=manifest["release"],
                   native_registry=manifest["registry"], donor_contract=contract["result"])
    for kind, packet in packets.items():
        assert R.additions(kind, packet, suites) == contract["result"]["additional_exact_tests"][kind]
    projected = {kind: contract["expected_files"](kind, packet["acceptance"]["source_hashes"])
                 for kind, packet in packets.items()}
    if ledger["joined_264"]:
        for role in ("native", "fleet"):
            assert {overlay.E264_NATIVE, rel(E264 / "verify_private.py")} <= projected[role]
        assert overlay.E264_POH in projected["collector"]
    if ledger["joined_266"]:
        assert suites[-1] == R.E266_SUITE and suites[-1]["native"][0]["ignored"] is False
        assert overlay.E266_TEST == R.E266_SELECTOR
        assert ledger["selectors"][-1] == overlay.E266_SELECTORS
        assert overlay.E266_ACTOR not in projected["collector"]
        for role in ("native", "fleet"):
            assert {overlay.E266_ORIGINAL, overlay.E266_ACTOR, overlay.V} <= projected[role]
        for name in ("joint.rs.in", "joint-test.rs.in", "dispatch.py", "overlay.py", "control-selectors.json"):
            source = overlay.E266 + name
            assert git("show", private + ":" + source) == git("show", tip + ":" + source) == (TREE / source).read_bytes()
    private_files = source_hashes(private, set().union(*projected.values()))
    for kind, paths in projected.items():
        expected = dict(source_revision=private, source_hashes={path: private_files[path] for path in paths})
        label = "roster" if kind == "native" else kind
        assert api.G.verify(label, expected, published, tip, call=git) == private

    def compare(kind, prior, result, revision):
        assert revision == private and prior == packets[kind]["acceptance"]
        assert result["publication_authorized"] is False
        D.exact(result["additional_exact_tests"])
        required = set(prior["additional_exact_tests"]) | {row["selector"] for suite in suites for row in suite[kind]}
        assert set(result["additional_exact_tests"]) == required
        count = contract["compare_compiled"](kind, prior, result, private)
        assert count == contract["result"]["expected"][kind]["files"]
        label = "roster" if kind == "native" else kind
        assert api.G.verify(label, result, published, tip, call=git) == private
        return count

    return dict(packets=packets, suites=suites, contract=contract, request=request, compare_compiled=compare)
