"""Compare exact compiler-source receipts and Git objects without invoking a build or unit."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess

V = Path("/var/lib/jetstreamer")
ACTIVE = "48e3ba8738abc5c39997f20d71fbb4e1d33263cf"
BASE = "5f41c4a61263342866441cdbb4a470323e9b0bfd"
STEM = "horizon229-98989414-controls-fifth-v995-dec12-v2-"
ACTOR = "scripts/horizon_foundation_delivery247_20261124/epoch266_115155416_retained/repair_dispatch_v3.py"
MODULE = "tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs"
COPY = MODULE.replace("handoff.rs", "handoff_266_v3.rs")
PRIVATE_SHA = "4b0f8241395c7b1094025256d610219b69ec79f5d1ae62cdb7c60313a4348971"
ACTOR_SHA = "4c6d5c9adb429e0f953447a7f4e0231d1e80c684d4c555cf2d177ec5fc55496a"
LEGACY_SHA = "60ac2803a864935fea863ce246fb34783a69404a09faca3096b1ade001e6af94"
ACCEPTED = {
    "native": (V / (STEM + "native/accepted-build.json"),
               "73e4512ba655f509cbb0c7f3b655a61c969be8cc410c10c05f2f9ea565e4a8db", 300),
    "fleet": (V / (STEM + "fleet/accepted-build.json"),
              "ffa8b3fcc42cb0083c1d614155a1349e69f8311376504f8974d965776bc39770", 673),
    "fifth_collector": (V / (STEM + "collector/accepted-build.json"),
                        "42a8ebfcded4b384e41d9458b25f6e62c41039f52b036a35e167b1179aafd26e", 119),
    "collector": (V / "horizon266-115155416-controls-union-v989-dec12-v1-collector/accepted-build.json",
                  "b7826911e58a4057c4d56c98d5cc3e60d4802e31837f0558d3c5034a0a4d903f", 112),
    "reader": (V / "horizon296-current-reader-build-v1/output/build.json",
               "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff", 77),
}


def sha(body):
    return hashlib.sha256(body).hexdigest()


def read_control(path, digest):
    st = path.lstat()
    assert path.is_absolute() and path.resolve(strict=True) == path
    assert stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_mode & 0o222 == 0
    assert 0 < st.st_size <= 16 << 20
    data = path.read_bytes()
    assert sha(data) == digest
    return json.loads(data)


def git(repo, *args, payload=None):
    return subprocess.check_output(["git", "--no-replace-objects", "-c", f"safe.directory={repo}",
                                    "-C", str(repo), *args], input=payload, timeout=60)


def verify_objects(repo, revision, mapping):
    """Require an exact blob SHA256 for every path, without accessing the working files."""
    assert re.fullmatch("[0-9a-f]{40}", revision) and mapping
    names = sorted(mapping)
    for start in range(0, len(names), 64):
        batch = names[start:start + 64]
        for name in batch:
            assert re.fullmatch(r"[a-zA-Z0-9_/+.-]+", name), name
            assert not Path(name).is_absolute() and ".." not in Path(name).parts
        raw = git(repo, "cat-file", "--batch",
                  payload="".join(f"{revision}:{name}\n" for name in batch).encode())
        cursor = 0
        for name in batch:
            end = raw.index(b"\n", cursor)
            header = raw[cursor:end].split()
            assert len(header) == 3 and header[1] == b"blob", (revision, name)
            size = int(header[2])
            cursor = end + 1 + size
            assert raw[cursor:cursor+1] == b"\n"
            assert sha(raw[end+1:cursor]) == mapping[name], (revision, name)
            cursor += 1
        assert cursor == len(raw)


def expected_private(mapping):
    result = dict(mapping)
    assert ACTOR not in result and COPY not in result
    if MODULE in result:
        assert result[MODULE] == LEGACY_SHA
        result[MODULE] = PRIVATE_SHA
        result[ACTOR] = ACTOR_SHA
    return result


def compare_private(previous, current, revision):
    assert current["source_revision"] == revision
    assert current["tests_passed"] is True and current["publication_authorized"] is False
    expected = expected_private(previous["source_hashes"])
    assert expected[ACTOR] == ACTOR_SHA and current["source_hashes"] == expected
    assert current["per_depfile_source_hashes"] == {
        key: expected_private(paths) for key, paths in previous["per_depfile_source_hashes"].items()
    }
    return len(expected)


def review(repo, revision, tip, refs=None):
    assert __debug__ and repo.is_absolute() and repo.resolve() == repo
    assert all(re.fullmatch("[0-9a-f]{40}", r) for r in (revision, tip))
    for ancestor, child in ((ACTIVE, BASE), (BASE, revision), (revision, tip)):
        git(repo, "merge-base", "--is-ancestor", ancestor, child)
    # Independent of the dispatcher's proof. Do not substitute a digest for
    # this literal equality of the compiled source and both supplemental blobs.
    original = git(repo, "show", f"{ACTIVE}:{MODULE}")
    compiled = git(repo, "show", f"{revision}:{MODULE}")
    assert sha(original) == LEGACY_SHA and sha(compiled) == PRIVATE_SHA
    assert original == git(repo, "show", f"{tip}:{MODULE}")
    assert compiled == git(repo, "show", f"{revision}:{COPY}") == git(repo, "show", f"{tip}:{COPY}")
    prior = {}
    builds = {}
    checks = {}
    for kind, (path, digest, count) in ACCEPTED.items():
        doc = builds[kind] = read_control(path, digest)
        if kind == "reader":
            source, mapping = doc["revision"], doc["compiled_sources"]
        else:
            source, mapping = doc["source_revision"], doc["source_hashes"]
            assert doc["tests_passed"] is True and doc["publication_authorized"] is False
            if kind != "collector":
                assert source == ACTIVE
        assert len(mapping) == count
        git(repo, "merge-base", "--is-ancestor", source, tip)
        verify_objects(repo, source, mapping)
        for name, expected in mapping.items():
            assert prior.setdefault(name, expected) == expected, name
        checks[kind] = dict(source=source, sha256=digest, inputs=count)
        if kind == "collector":
            assert len(prior) == 819
    # Every old source is unchanged at the final tip. The build additionally
    # has exactly one changed registry and one extra included Python actor.
    verify_objects(repo, tip, {**prior, COPY: PRIVATE_SHA, ACTOR: ACTOR_SHA})
    verify_objects(repo, revision, {**expected_private(prior), COPY: PRIVATE_SHA})
    private = dict(relocated=MODULE, published=COPY, sha256=PRIVATE_SHA, actor=ACTOR_SHA,
                   same_bytes=True, accepted_maps_verified=False)
    if refs is not None:
        assert set(refs) == {"native", "fleet", "collector"}
        path, digest, _ = ACCEPTED["collector"]
        assert refs["collector"] == dict(path=str(path), sha256=digest)
        for kind in ("native", "fleet"):
            binding = refs[kind]
            actual = read_control(Path(binding["path"]), binding["sha256"])
            private[kind] = compare_private(builds[kind], actual, revision)
        private["accepted_maps_verified"] = True
    return dict(build_revision=revision, tip=tip, prior=checks, prior_registry=LEGACY_SHA,
                compiled_controls=819, unique_with_reader=len(prior), private=private)


def main():
    if not __debug__:
        raise SystemExit("Python assertions required")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("build_revision")
    p.add_argument("tip")
    p.add_argument("--repo", type=Path, default=Path.cwd())
    p.add_argument("--native", nargs=2, metavar=("ACCEPTANCE", "SHA256"))
    p.add_argument("--fleet", nargs=2, metavar=("ACCEPTANCE", "SHA256"))
    a = p.parse_args()
    assert bool(a.native) == bool(a.fleet)
    refs = None
    if a.native:
        path, digest, _ = ACCEPTED["collector"]
        refs = dict(native=dict(path=a.native[0], sha256=a.native[1]),
                    fleet=dict(path=a.fleet[0], sha256=a.fleet[1]),
                    collector=dict(path=str(path), sha256=digest))
    print(json.dumps(review(a.repo, a.build_revision, a.tip, refs), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
