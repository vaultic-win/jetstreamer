"""Read only the pinned, closed compiler records. Never open an artifact or dependency."""
import hashlib
import json
from pathlib import Path
import re
import stat

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
PINS = "cc307300f4ea0b4df13e56c869f72d2cbb554094cac22d342735f2c79d0d23c2"
NATIVE = "89edde9223b8ed44ae03bbde8abeebc907d99fcf"
COLLECTOR = "2aff9ff02acea8985b1e385402c757bffba634d4"
ROLES = ("native", "collector", "fleet")
# Compiled files, vectors, dependencies, exact tests, unique tests, manifest files.
DIM = {"native": (311, 3, 34, 138, 469, 3269),
       "collector": (127, 5, 56, 259, 270, 3287),
       "fleet": (684, 3, 34, 53, 78, 3279)}
PROJECT = "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()


def pinned(row):
    p = Path(row["path"])
    st = p.lstat()
    assert p.resolve(strict=True) == p and stat.S_ISREG(st.st_mode)
    assert st.st_uid == 0 and st.st_nlink == 1 and not st.st_mode & 0o222
    raw = p.read_bytes()
    assert sha(raw) == row["sha256"], p
    return raw


def bound(row):
    return json.loads(pinned(row))


def pins():
    raw = (HERE / "donors.json").read_bytes()
    assert sha(raw) == PINS
    return json.loads(raw)


def passed(obj):
    if isinstance(obj, str):
        return set(re.findall(r"^test (\S+) \.\.\. ok$", obj, re.M))
    values = obj.values() if isinstance(obj, dict) else obj if isinstance(obj, list) else ()
    return set().union(*(passed(v) for v in values))


def exact(results):
    for name, text in results.items():
        assert "test " + name + " ... ok" in text.splitlines(), name
        assert "1 passed; 0 failed; 0 ignored" in text, name


def verify_receipts(kind, refs, docs):
    previous = docs["accepted-build.json"]
    drain = docs["verified-drain.json"]
    launch = docs["launch.json"]
    admit = docs["admission.json"]
    proof = docs["output/build.json"]
    descriptor = docs["sources.json"]
    iid = launch["owner"]["InvocationID"]
    assert re.fullmatch("[a-f0-9]{32}", iid)
    assert previous["invocation_id"] == drain["invocation_id"] == proof["invocation_id"] == iid
    assert proof["admission"] == launch["admission"] == refs["admission.json"]
    assert admit["actor"] == refs["build.py"] and admit["source"] == refs["sources.json"]
    assert admit["unit"] == drain["unit"]
    assert launch["owner"]["ControlGroup"] == "/system.slice/" + drain["unit"]
    assert previous["launch"] == drain["launch"] == refs["launch.json"]
    assert previous["native_build"] == drain["build"] == refs["output/build.json"]
    assert previous["pid1_success"] == drain["pid1_success"] and drain["pid1_success"]
    assert drain["physically_drained"] is previous["tests_passed"] is True
    assert all(row["publication_authorized"] is False for row in (drain, previous, proof, admit))
    assert proof["artifact"] == previous["artifact"]
    assert proof["additional_exact_tests"] == previous["additional_exact_tests"]
    exact(previous["additional_exact_tests"])
    if kind == "collector":
        revision = COLLECTOR
        assert proof["source_manifest"] == refs["sources.json"]
        assert previous["compiled_depfiles"] == proof["per_depfile_source_inputs"]
        assert descriptor["commands"] == proof["commands"]
        assert descriptor["revision"] == proof["compiled_checkout"] == proof["final_checkout"] == revision
        assert previous["retained_tests"] == proof["tests"]
        dependency_maps = previous["compiled_depfiles"]
        paths = descriptor["source_paths"]
    else:
        revision = NATIVE
        assert proof["inputs"] == refs["sources.json"]
        assert descriptor["source_revision"] == proof["source_revision"] == revision
        assert previous["per_depfile_source_hashes"] == proof["per_depfile_source_hashes"]
        dependency_maps = previous["per_depfile_source_hashes"]
        paths = descriptor["sources"]
    assert previous["source_revision"] == revision
    assert DIM[kind] == (len(previous["source_hashes"]), len(descriptor["commands"]),
                         len(descriptor["dependency_hashes"]), len(previous["additional_exact_tests"]),
                         len(passed(previous)), len(paths))
    assert set(previous["source_hashes"]) == set().union(*(set(m) for m in dependency_maps.values()))
    for rows in dependency_maps.values():
        for path, digest in rows.items():
            assert digest == previous["source_hashes"][path] == paths[path]


def load():
    manifest = pins()
    packets = {}
    for kind in ROLES:
        refs = manifest["roles"][kind]
        assert refs["account_controller.py"]["sha256"] == PROJECT
        files = {key: pinned(ref) for key, ref in refs.items()}
        docs = {key: json.loads(value) for key, value in files.items() if key.endswith(".json")}
        verify_receipts(kind, refs, docs)
        packets[kind] = dict(refs=refs, acceptance=docs["accepted-build.json"],
                             descriptor=docs["sources.json"], build=files["build.py"].decode(),
                             admit=files["admit.py"].decode(), projector=files["account_controller.py"])
    native = packets["native"]
    release = bound(manifest["release"])
    registry = bound(manifest["registry"])
    assert release["build"] == native["refs"]["accepted-build.json"] == registry["native_acceptance"]
    assert release["roster"] == native["acceptance"]["artifact"]
    assert release["source_revision"] == registry["native_source_revision"] == registry["source_revision"] == NATIVE
    assert release["producer_admitted"] is release["publication_authorized"] is False
    assert registry["native_launch"] == native["refs"]["launch.json"]
    assert registry["native_release"] == manifest["release"]
    assert registry["compiled_input_count"] == DIM["native"][0]
    assert registry["fleet_test_execution_claimed"] is False
    assert len(registry["selectors"]) == len(set(registry["selectors"])) == 99
    assert set(registry["selectors"]) <= native["acceptance"]["additional_exact_tests"].keys()
    assert packets["fleet"]["acceptance"]["native_registry_test_prerequisite"] == manifest["registry"]
    assert bound(manifest["h266"])["native_builds"]["collector"] == packets["collector"]["refs"]["accepted-build.json"]
    return packets
