"""Prepare a single E253 fleet build from the accepted E256 recovery fleet.

The review API reads Git blobs, receipt metadata and the sealed Python recipes.
It never imports a builder, invokes a descriptor or accesses a status endpoint.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import stat

if not __debug__:
    raise RuntimeError("Assertions required")

HERE = Path(__file__).resolve().parent
TOP = HERE.parents[2]
ROOT = Path("/home/ubuntu/.jetstreamer-private")
DONOR = HERE.with_name("epoch256_recovery_compilers_v1")
LIFE = HERE.with_name("epoch256_peer_lifecycle_v1") / "lifecycle256.py"
CTRL = HERE.with_name("epoch229_after256_v1049") / "current256.py"
APPROVED = {
    DONOR / "compiler_plan.py": "3cdb1d8e76e05dff9beaacef56825a1a0f2d2b487aceff4844ff64c92007e05a",
    DONOR / "qualify.py": "fd96e7eb3e44b34f77c6601c87fe125ba1395c5852a263e7429d44654bad31c8",
    HERE.with_name("epoch256_delivery_recovery_v1") / "source_gate.py":
        "53201e74907f7c5dc26881493bd17a581cc24c748b99795903357d8e7941238e",
    LIFE: "bde235e3cf6ab2d4cd06cc30ff66fc7f6d374438aeedce1e994c541dffc06247",
    CTRL: "d21d619cfce23c37d3fa233b66f5290164aeae4f60591d6fcadb53e8e3bc18bb",
}
for path, digest in APPROVED.items():
    assert path.resolve(strict=True) == path and sha256(path.read_bytes()).hexdigest() == digest

Q = runpy.run_path(str(DONOR / "qualify.py"))
C = runpy.run_path(str(LIFE))
K, S = Q["K"], Q["S"]
git, read, blobs, pin, sha, encode, once = (K[k] for k in ("git", "read", "blobs", "pin", "sha", "encode", "once"))
assert K["TOP"] == TOP
PRIVATE = "9abbe9618b6d825ae77f42690ebc8b7372cb7ce8"
RESTORED = "1c7c9ee071973cd7211dd4a00d026083173f50c6"
PUBLIC = "dcd7d27767cea676c84fa8fa16ba912f3bc9c98e"
BASE = S["AUDIT"] / "253-periodic-ready-dec13-v1"
KIT = S["V"] / "horizon253-periodic-ready-dec13-v1-fleet"
UNIT = "qa-foundation-253-periodic-ready-dec13-v1-fleet.service"
TREE = ROOT / "foundation253-periodic-ready-private-dec13-v1"
REGISTRY = "native-registry-tests.json"
DURATION = 240
CPUS, SIBLINGS = [0, 1, 2, 3], [64, 65, 66, 67]
RAM, DISK = 6 << 30, 128 << 20
SWITCHES = (C["QUAL"]["sha256"], "38477df3e0dc38758887bdd09aa44c6be3a348a844ffa35ba9482d1ad06a374f",
            "d2d89cc09443a9c0d5e3e93694d89c98d61de21123dba467d37b70eaa44c3021")
PREFIX = "status_fallback_ready::periodic253::tests::"
NORMAL = (
    "periodic_rejects_foreign_owner_etag_bytes_phase_and_time",
    "uploader_requires_one_exact_claim_and_pid1_drain",
    "readback_requires_exact_reader_archive_and_full_position_count",
    "controls_bind_native_release_fleet_and_committed_source",
    "periodic_plan_rejects_foreign_epoch_receipts_and_destinations",
    "staged_history_requires_exact_retained_generation",
)
REAL = "actual_periodic253_v1049_and_staged_pipeline_bind"
EXTRA = [dict(name=PREFIX + key, ignored=key == REAL) for key in (*NORMAL, REAL)]
READER = pin(S["V"] / "horizon296-current-reader-build-v1/output/build.json",
             "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff")
WRAPPER = "jetstreamer-r2/src/status_fallback_ready.rs"
ALIAS = "jetstreamer-r2/src/status_fallback_ready_periodic253.rs"
MODULE = "jetstreamer-r2/src/status_fallback_ready/periodic253.rs"
DELTA = {
    WRAPPER: "fdf46abdc43ad68aaa8f0fbc2b3178f62278078c973fc6862f74fc9b28906fdf",
    MODULE: "cbf072e074e0d23a7e5cd31b4681caf2fb659efbf842ede50e45bf2f5e016810",
}
EXPECTED_MAP = "2a84fb93df35e65c6aeb7494c7f1fd4b740ee4320d9c16d0a6fe103c3872b5c2"
LIB = S["LIB"]
OUTPUTS = {"jetstreamer-r2.d": 367, LIB: 339, "reader-tests.d": 423}
FILES = K["FILES"] | {REGISTRY, LIFE.name, CTRL.name}
assert len(FILES) == 30


def activation(completion=None):
    refs = C["A"]["arguments"](*Q["ACTIVE"], completion253=completion)
    prior = dict(schema="foundation-227-eof5-joint-controls-binding-v2", activation=refs,
                 release=C["G"]["PRIOR_RELEASE"])
    return C["binding"](prior, *SWITCHES)


def donor(tip):
    bindings = read(C["QUAL"])["scope_bindings"]
    assert bindings == C["scope"](activation(), read)
    actual = S["validate_controls"](bindings, read, C["source_inputs"](S, read, tip, C["D"].git), tip)
    assert actual["release"]["build"] == C["BUILDS"]["native"]
    prior = read(bindings["prepared"])["fleet"]
    sealed = read(bindings["sealed"])["fleet"]
    refs = S["seal"]("fleet", prior, sealed, read)
    assert set(refs) == K["FILES"]
    assert refs["build.py"]["sha256"] == "0d823900df5ccd920ac4be4513ef125372a737e1e73827c1ec08f1b12e934412"
    assert refs["admit.py"]["sha256"] == "5da2c21982675982773a77049d7c7e109fc4951b48df62f4a6a5a9fbd5ce7801"
    assert refs["pricing.py"]["sha256"] == "69849e5723250c056f916fd2de3e928c343517b25bb037d11e1972c7c4e53aa1"
    assert actual["builds"]["fleet"]["inputs"] == refs["sources.json"]
    sources = {}
    for name, ref in refs.items():
        path = Path(ref["path"])
        assert path == S["kit"]("fleet") / name and path.resolve(strict=True) == path
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o444
        assert info.st_uid == info.st_gid == 0 and info.st_nlink == 1 and 0 < info.st_size < 8 << 20
        content = path.read_bytes()
        assert info.st_ctime_ns == path.lstat().st_ctime_ns and sha(content) == ref["sha256"]
        sources[name] = content
    return bindings, actual["builds"], sources


def expected_deps(fleet, native):
    previous = fleet["per_depfile_source_hashes"]
    assert set(previous) == set(OUTPUTS)
    assert len(fleet["source_hashes"]) == 744
    assert previous[LIB] == native["per_depfile_source_hashes"][LIB] and len(native["source_hashes"]) == 374
    assert WRAPPER not in previous[LIB] and {MODULE, ALIAS}.isdisjoint(fleet["source_hashes"])
    assert all(WRAPPER in group for name, group in previous.items() if name != LIB)
    expected = {k: dict(group, **(DELTA if k != LIB else {})) for k, group in previous.items()}
    assert {k: len(v) for k, v in expected.items()} == OUTPUTS
    combined = S["merge"](expected)
    assert combined == dict(fleet["source_hashes"], **DELTA) and len(combined) == 745
    assert sha((json.dumps(combined, sort_keys=True, separators=(",", ":")) + "\n").encode()) == EXPECTED_MAP
    return expected


def lineage(tip, policy, expected, native, current):
    parent = C["PUBLIC"]
    for a, b in ((parent, PRIVATE), (PRIVATE, RESTORED)):
        assert git("show", "-s", "--format=%P", b).decode().strip() == a
    git("merge-base", "--is-ancestor", RESTORED, tip)

    def changed(a, b):
        return set(git("diff", "--name-only", "--no-renames", a, b).decode().splitlines())

    role = S["merge"](expected)
    projection = {k: v for k, v in policy["aliases"].items() if k in role}
    assert len(projection) == 13 and len(policy["aliases"]) == 18
    projection[WRAPPER] = ALIAS
    assert changed(parent, PRIVATE) == projection.keys() | {MODULE}
    assert changed(PRIVATE, RESTORED) == projection.keys() | {ALIAS}
    assert changed(parent, RESTORED) == {MODULE, ALIAS}
    assert len(set(projection.values())) == 14
    assert current.items() >= role.items() and current.items() >= native["source_hashes"].items()
    published = S["merge"]({"prior": policy["published"],
                            "role": {projection.get(k, k): v for k, v in role.items()}})
    assert len(published) == 1029 and published[ALIAS] == DELTA[WRAPPER]
    assert blobs(RESTORED, published) == published
    assert blobs(tip, published) == published
    for path in projection:
        assert git("show", parent + ":" + path) == git("show", tip + ":" + path)
        assert role[path] == published[projection[path]]
    reader = read(READER)["compiled_sources"]
    assert len(reader) == 77 and blobs(PRIVATE, reader) == reader == blobs(tip, reader)
    scope = git("show", PRIVATE + ":jetstreamer-r2/src/current_reader.rs").decode()
    section = scope.split("const PUBLISHED_READER_PATHS: &[&str] = &[", 1)[1].split("];", 1)[0]
    paths = re.findall(r'"([^"]+)"', section)
    assert len(set(paths)) == len(paths) == 28
    for rev in (PRIVATE, RESTORED, tip):
        assert not git("diff", "--name-only", "--no-renames", parent, rev, "--", *paths)
    module = git("show", PRIVATE + ":" + MODULE).decode()
    assert sha(module.encode()) == DELTA[MODULE]
    for key in (*NORMAL, REAL):
        assert module.count("fn " + key + "()") == 1
    assert "#[ignore" in module.split("fn " + REAL + "()")[0].rsplit("#[test]", 1)[1]
    return dict(schema="foundation-253-periodic-ready-compiler-policy-v1", private=PRIVATE,
                restored=RESTORED, parent=parent, source_commit_required=PUBLIC, aliases=projection,
                published=published, donor_controls=C["QUAL"], donor_policy=C["POLICY"], reader=READER,
                reader_count=len(reader), reader_scopes=paths, expected_compiled=len(role),
                expected_role_map_sha256=EXPECTED_MAP, publication_authorized=False, admission_issued=False)


def reversible(raw, changes):
    """Every change has one placement and a unique byte-for-byte inverse."""
    text = raw.decode()
    for old, new in changes:
        assert old != new
        text = once(text, old, new)
    reverse = text
    for old, new in reversed(changes):
        reverse = once(reverse, new, old)
    assert reverse.encode() == raw
    ast.parse(text)
    return text.encode()


def rebind_registry(before, bindings, native):
    assert before["native_acceptance"] == bindings["native"] == C["BUILDS"]["native"]
    assert before["native_release"] == C["RELEASE"] == bindings["roster_release"]
    assert before["native_launch"] == native["launch"]
    assert before["native_source_revision"] == before["source_revision"] == native["source_revision"] == S["PRIVATE"]
    assert before["compiled_input_count"] == len(native["source_hashes"]) == 374
    assert before["fleet_test_execution_claimed"] is False
    assert len(before["selectors"]) == len(set(before["selectors"])) == 266
    for name in before["selectors"]:
        S["passed"](native["additional_exact_tests"][name], name)
    return dict(before, source_revision=PRIVATE)


def recipe(spec, current, policy, expected):
    assert len(spec["sources"]) == 5665 and spec["source_revision"] == S["PRIVATE"]
    assert [len(c) for c in spec["commands"]] == [27, 57, 56]
    assert len(spec["dependency_hashes"]) == 34 and len(spec["additional_env"]) == 6
    assert len(current) == 6036 and set(spec["sources"]) < current.keys()
    assert current.items() >= S["merge"](expected).items()
    changed = {p for p, v in spec["sources"].items() if current[p] != v}
    assert changed == {WRAPPER} | (policy["aliases"].keys() - S["merge"](expected).keys())
    assert len(changed) == 6 and MODULE not in spec["sources"]
    old, new = map(str, (S["TREE"], TREE))
    assert all(sum(p.count(old) for p in cmd) == 1 for cmd in spec["commands"])
    commands = [[v.replace(old, new) for v in cmd] for cmd in spec["commands"]]
    assert [[v.replace(new, old) for v in cmd] for cmd in commands] == spec["commands"]
    assert all(cmd[0] == spec["compiler"]["path"] for cmd in commands)
    return dict(spec, source_revision=PRIVATE, commands=commands, sources=current)


def builder(raw, fleet, spec, upgraded, expected, registry_sha):
    prior = fleet["per_depfile_source_hashes"]
    kit = S["kit"]("fleet")
    assert not {r["name"] for r in EXTRA}.intersection(fleet["additional_exact_tests"])
    assert len(fleet["additional_exact_tests"]) == 84
    check = "registry=json.loads((kit/'native-registry-tests.json').read_bytes())"
    stronger = "assert sh(kit/'native-registry-tests.json')==" + repr(registry_sha) + "\n" + check
    return reversible(raw, [
        (str(kit), str(KIT)), (S["unit"]("fleet"), UNIT), (str(S["TREE"]), str(TREE)),
        (S["PRIVATE"], PRIVATE), ("{52,53,54,55}", "{0,1,2,3}"),
        (K["K"]["coverage"](spec["sources"]), K["K"]["coverage"](upgraded["sources"])),
        (K["K"]["dep_line"]("fleet", prior), K["K"]["dep_line"]("fleet", expected)),
        (check, stronger),
        ("\ncompiled={}\n", "\n" + K["K"]["additional"](EXTRA) + "compiled={}\n"),
    ])


def admission(raw):
    # Preserve the cycle lock, all resource accounting, deadline and PID 1
    # policy. Only rebind the operator, source and exact candidate CPU set.
    line = "release=controls.G['PRIOR_RELEASE']))"
    return reversible(raw, [
        ("with_name('current266.py')", "with_name('lifecycle256.py')"),
        (str(S["kit"]("fleet")), str(KIT)), (S["unit"]("fleet"), UNIT), (str(S["TREE"]), str(TREE)),
        ("PRIVATE='" + S["PRIVATE"] + "'", "PRIVATE='" + PRIVATE + "'"),
        ("=='" + S["PRIVATE"] + "'", "=='" + PRIVATE + "'"),
        (S["RESTORED"], RESTORED), (str(S["BASE_DIR"]), str(BASE)),
        ("FILES=set(" + repr(sorted(K["FILES"])) + ")", "FILES=set(" + repr(sorted(FILES)) + ")"),
        ("len(FILES)==27", "len(FILES)==30"),
        ("CPUS={52,53,54,55}", "CPUS={0,1,2,3}"),
        ("'AllowedCPUs=52-55','CPUAffinity=52-55'", "'AllowedCPUs=0-3','CPUAffinity=0-3'"),
        ("owner['AllowedCPUs']=='52-55'", "owner['AllowedCPUs']=='0-3'"),
        ("horizon262-foundation-roster-256-delivery-recovery-v1-", "horizon262-foundation-roster-253-periodic-ready-v1-"),
        (line, "release=controls.G['PRIOR_RELEASE']),*" + repr(SWITCHES) + ")"),
    ])


def review(tip):
    """Reconstruct each member from authenticated donor receipts and source blobs.

    For an offline rehearsal only, tip can be the restored source child.
    The operational qualifier additionally requires current origin ancestry
    including the later E229 fixes and the full operator checkout.
    """
    refs, builds, prior = donor(tip)
    policy = read(refs["source_policy"])
    fleet, native = builds["fleet"], builds["native"]
    expected = expected_deps(fleet, native)
    spec = read(fleet["inputs"])
    tracked = set(git("ls-tree", "-r", "--name-only", PRIVATE, "--", *K["ROOTS"]).decode().splitlines())
    assert len(tracked) == 5868
    current = blobs(PRIVATE, tracked | spec["sources"].keys())
    proof = lineage(tip, policy, expected, native, current)
    description = recipe(spec, current, policy, expected)
    registry = rebind_registry(read(refs["registry"]), refs, native)
    members = dict(prior)
    members[REGISTRY] = encode(registry)
    members["sources.json"] = encode(description)
    members["build.py"] = builder(prior["build.py"], fleet, spec, description, expected, sha(members[REGISTRY]))
    members["admit.py"] = admission(prior["admit.py"])
    members["pricing.py"] = reversible(prior["pricing.py"], [("CPUS={52,53,54,55}", "CPUS={0,1,2,3}")])
    for path in (LIFE, CTRL):
        data = path.read_bytes()
        assert sha(data) == APPROVED[path]
        members[path.name] = data
    assert set(members) == FILES
    assert {k for k in prior if members[k] != prior[k]} == {"admit.py", "build.py", "sources.json", "pricing.py"}
    for name, data in members.items():
        if name.endswith(".py"):
            ast.parse(data.decode())
    hashes = {name: sha(content) for name, content in sorted(members.items())}
    plan = dict(schema="jetstreamer-sealed-deployment-plan-v1", destination=str(KIT),
                members=[dict(name=k, source=str(BASE / "fleet" / k), sha256=v, mode=0o444) for k, v in hashes.items()])
    members["deployment-plan.json"] = encode(plan)
    row = dict(kit=str(KIT), unit=UNIT, worktree=str(TREE), source_revision=PRIVATE, published_revision=RESTORED,
               admission_release=C["RELEASE"], donor_acceptance=C["BUILDS"]["fleet"], additional_tests=EXTRA,
               members=hashes, cpus=CPUS, siblings=SIBLINGS, memory_bytes=RAM, evidence_bytes=DISK,
               maximum_seconds=DURATION, plan=pin(BASE / "fleet/deployment-plan.json", S["digest"](plan)),
               compiled_depfiles=expected)
    rows = {"fleet": row}
    proof.update(static_rows_sha256=S["digest"](rows), registry=pin(KIT / REGISTRY, hashes[REGISTRY]),
                 source_count=len(current), donor_registry=refs["registry"], donor_inputs=fleet["inputs"])
    files = {"fleet/" + k: v for k, v in members.items()}
    files.update({"prepared-kits.json": encode(rows), "source-policy.json": encode(proof)})
    return rows, files, proof
