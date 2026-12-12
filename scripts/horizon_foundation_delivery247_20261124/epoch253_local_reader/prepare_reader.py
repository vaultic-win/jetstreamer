"""Prepare epoch 253 independent reader metadata only. No live inventory or launch."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BFILE = HERE / "boundary.py"
if hashlib.sha256(BFILE.read_bytes()).hexdigest() != "be0670e5c06082faeaa13f8e651ca2b87d72e76e0bd67a2a48d031ac5c029801":
    raise ValueError("unexpected boundary verifier")
B = types.SimpleNamespace(**runpy.run_path(str(BFILE)))
V = B.BASE
STAGE = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/253-reader-v1017-dec12-v1")
DEST = V / "horizon253-current-reader-preparation-v1"
SCRATCH = V / "horizon253-reader-scratch-dec12-v1"
SEALER = V / "horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment"
SEAL_SHA = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
READER = "0b621998bc359a3c3264c3e321c7efafd0741675"
BASE = "b4467093c57658c091b2446714f864e56b0a7cdf"
MODULE = "tools/singleton211-launch/src/native262/foundation_roster/publication256.rs"
PLAN = "epoch-253-plan.json"
PREP = "preparation.json"
PROOF = "reader-equivalence.json"
DESCRIPTOR = "plan.json"
PIN = {
    "donor_plan": ("horizon296-v4-publication-v1/reader-plan.json", "f2f0107ac6cb3456925a65c0f2320a48beada2e71a67f04a8c6f5027c59bead2"),
    "reader_qualification": ("horizon296-v4-publication-v1/main-acceptance.json", "ecb98545191d2ccbc149495a81d389dc1437f941b4d88307ad8645b283785a5c"),
    "reader_release": ("horizon296-current-reader-build-v1/verified-drain.json", "964b502d0517399c8fcef9e3b95c2fd237c4f56750828d7399efe7a0ebb7f686"),
    "reader_build": ("horizon296-current-reader-build-v1/output/build.json", "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff"),
    "uploader_qualification": ("horizon296-publication-linked-build-v3/output/build.json", "d354ab162a1527545b5f3f5a81e8b68b2a11d625c46e1226708d493224c9f9ed"),
    "uploader_release": ("horizon296-publication-linked-build-v3/verified-drain.json", "5c807d26dc02002045c7ceaaa3acc78069c8ea3e4f57b0284cc577f6c9a5ead3"),
    "uploader_fixture": ("horizon296-publication-linked-build-v3/output/four-worker-fixture.json", "84abdad7c3a7d8024df3b801d3ee42576abae8222afc70b542a0257d99fc809f"),
    "producer_registration": ("horizon253-full-replay-runtime-v1/cadence-registration.json", "da0333b4a6b964c673eab2aff10009395356bff95931ca59d461fd96f574e030"),
}
REF = {key: {"path": str(V / name), "sha256": digest} for key, (name, digest) in PIN.items()}


def git(*args):
    cmd = ["/usr/bin/git", "--no-replace-objects", "-c", "safe.directory=" + str(ROOT), "-C", str(ROOT)]
    return subprocess.check_output(cmd + list(args), env={"PATH": "/usr/bin:/bin", "GIT_OPTIONAL_LOCKS":"0"},
                                   stdin=subprocess.DEVNULL, timeout=20)


def metadata():
    rows = {}
    for key, (name, digest) in PIN.items():
        p = V / name
        assert p.resolve(strict=True) == p
        raw = B.immutable(p)
        assert B.sha(raw) == digest, key
        rows[key] = B.decode(raw)
    reader = rows["reader_build"]
    donor = rows["donor_plan"]
    qualification = rows["reader_qualification"]
    assert reader["revision"] == donor["reader_commit"] == qualification["reader_commit"] == READER
    assert qualification["minimum_thread_stack_bytes"] == 64 << 20 and donor["threads"] == 4
    assert qualification["source_artifact_correspondence_accepted"] is True
    assert qualification["full_and_plugin_capabilities_accepted"] is True
    assert donor["pipeline"] == reader["artifacts"]["horizon_pipeline"] == qualification["pipeline"]
    assert donor["full_verifier"] == reader["artifacts"]["verify_archive"] == qualification["full_verifier"]
    assert rows["reader_release"]["build"] == REF["reader_build"]
    assert qualification["source_build_evidence"] == [REF["reader_build"], reader["recipe"], REF["reader_release"]]
    assert donor["qualification"] == REF["reader_qualification"] and len(reader["compiled_sources"]) == 77
    assert rows["reader_release"]["synthetic_full_and_plugin_verification_passed"] is True
    up = rows["uploader_qualification"]
    assert rows["uploader_release"]["build"] == REF["uploader_qualification"]
    assert rows["uploader_release"]["artifact"] == up["artifact"]
    assert up["four_worker_fixture"] == REF["uploader_fixture"]
    assert rows["uploader_fixture"]["report"]["worker_count"] == 4
    assert rows["uploader_fixture"]["full_epoch_verified"] is True
    assert all(rows[k]["pid1_success_cursor"] for k in ("reader_release", "uploader_release"))
    return rows


def review(rows, tip):
    assert re.fullmatch("[a-f0-9]{40}", tip)
    donor = git("show", BASE + ":" + MODULE)
    assert B.sha(donor) == "8a54a92abcba72e0e8a7205221c589e0c53c6d4257b92108adec84371657d1c9"
    scopes = ast.literal_eval(donor.decode().split("const PUBLISHED_READER_PATHS: &[&str] = &", 1)[1].split(";", 1)[0])
    hashes = rows["reader_build"]["compiled_sources"]
    assert len(set(scopes)) == len(scopes) == 28 and len(hashes) == 77
    git("merge-base", "--is-ancestor", BASE, tip)
    for rev in dict.fromkeys((READER, BASE, tip)):
        if rev != READER:
            git("merge-base", "--is-ancestor", READER, rev)
            assert not git("diff", "--name-only", "--no-renames", READER, rev, "--", *scopes)
        for path, digest in hashes.items():
            assert B.sha(git("show", rev + ":" + path)) == digest, path
    return {"schema": "foundation-epoch253-reader-scope-v1", "revision": READER,
            "baseline": BASE, "compared_paths": scopes, "compiled_sources": hashes,
            "publication_authorized": False}


def records(original, digest, current, review_doc, fetch):
    expected, summary = B.derive(DEST, fetch)
    files = {B.EXPECTATION: B.pack(expected), B.SUMMARY: B.pack(summary), PROOF: B.pack(review_doc)}
    plan = dict(current["donor_plan"], scratch_directory=str(SCRATCH),
                epoch_expectations={"253": summary["expectation"]})
    files[PLAN] = B.pack(plan)
    files[PREP] = B.pack(dict(
        schema="foundation-epoch253-current-reader-preparation-v1", epoch=253, **REF,
        reader_plan=B.ref(DEST / PLAN, files[PLAN]), checked_branch_tip=BASE,
        original_boundary={"path": str(original / B.SUMMARY), "sha256": digest},
        independent_boundary=summary["expectation"], finalized_edges=B.ref(DEST / B.SUMMARY, files[B.SUMMARY]),
        portability=B.ref(DEST / PROOF, files[PROOF]), reader_scope_exact_change=None,
        proposed_cpu_count=4, proposed_memory_bytes=32 << 30,
        archive_copy_bytes=0, archive_bound=False, fresh_fleet_admission_pending=True,
        publication_authorized=False))
    return files


def materialize(directory, digest):
    assert directory == V / "horizon253-independent-boundary-evidence.ii5i4h98"
    assert digest == "4d9b7cf13102051373e4460847c61388b14c5a77f66cca4da35dac8014880ed4"
    original = B.verify(directory, digest)
    assert original["expectation"]["sha256"] == "a30e352f9fe1f74cbea12455e81378cfd7a2a2239f56cc5d3a474fa3bcd8d4d5"
    rows = metadata()
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    for script in (BFILE, Path(__file__).resolve()):
        assert git("show", tip + ":" + str(script.relative_to(ROOT))) == script.read_bytes()
    scope = review(rows, tip)
    evidence = {}

    def fetch(_, data, req):
        for path in (data, req):
            assert path.parent == DEST and path.name not in evidence
            evidence[path.name] = B.immutable(directory / path.name)
        return evidence[data.name], evidence[req.name]

    files = records(directory, digest, rows, scope, fetch)
    assert len(evidence) == 12 and len(files) == 5
    assert all(B.decode(files[B.SUMMARY])[k] == v for k, v in original.items() if k != "expectation")
    assert B.verify(directory, digest) == original
    assert git("rev-parse", "origin/account-updates").decode().strip() == tip
    return {**evidence, **files}


def descriptor(files):
    return B.pack({"schema":"jetstreamer-sealed-deployment-plan-v1", "destination":str(DEST),
                   "members":[{"name":name, "source":str(STAGE/name), "sha256":B.sha(files[name]),
                               "mode":0o444} for name in sorted(files)]})


def stage(files):
    assert not os.path.lexists(DEST) and not os.path.lexists(STAGE)
    STAGE.mkdir(mode=0o700)
    assert STAGE.resolve(strict=True) == STAGE
    for name, data in {**files, DESCRIPTOR: descriptor(files)}.items():
        B.create(STAGE / name, data)
        assert B.immutable(STAGE / name) == data
    fd = os.open(STAGE, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return B.ref(STAGE / DESCRIPTOR, descriptor(files))


def seal(files, digest, create):
    plan = descriptor(files)
    assert len(files) == 17 and B.sha(plan) == digest and B.immutable(STAGE/DESCRIPTOR) == plan
    assert all(B.immutable(STAGE/name) == data for name, data in files.items())
    if create:
        assert not os.path.lexists(DEST)
        with SEALER.open("rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == SEAL_SHA
        subprocess.run([str(SEALER), str(STAGE / DESCRIPTOR), "--plan-sha256", digest,
                        "--self-sha256", SEAL_SHA], stdin=subprocess.DEVNULL, timeout=90, check=True)
    receipt = DEST / "deployment-seal-receipt.json"
    mode = receipt.lstat()
    assert receipt.resolve(strict=True) == receipt and stat.S_ISREG(mode.st_mode)
    assert mode.st_uid == mode.st_gid == 0 and mode.st_nlink == 1
    assert stat.S_IMODE(mode.st_mode) == 0o444 and 0 < mode.st_size <= B.LIMIT
    raw = receipt.read_bytes()
    assert receipt.lstat().st_ctime_ns == mode.st_ctime_ns
    seal = B.decode(raw)
    assert seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
    assert seal["destination"] == str(DEST) and seal["plan_sha256"] == digest
    assert seal["sealer_sha256"] == SEAL_SHA
    assert all(seal[k] is False for k in ("publication_authorized", "replay_launch_authorized",
                                         "r2_mutations", "remote_mutations"))
    members = {m["name"]:m for m in seal["members"]}
    assert len(members) == len(seal["members"]) == len(files)
    for m in B.decode(plan)["members"]:
        p = DEST/m["name"]
        s = p.lstat()
        assert p.resolve(strict=True) == p and stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode) == 0o444
        assert s.st_uid == s.st_gid == 0 and s.st_nlink == 1 and p.read_bytes() == files[p.name]
        assert members[p.name] == dict(m, mode="0444", bytes=len(files[p.name]))
    return {"seal":B.ref(receipt,raw), "preparation":B.ref(DEST/PREP,files[PREP]),
            "plan":B.ref(DEST/PLAN,files[PLAN]), "boundary":B.ref(DEST/B.EXPECTATION,files[B.EXPECTATION]),
            "finalized_edges":B.ref(DEST/B.SUMMARY,files[B.SUMMARY]),
            "publication_authorized":False}


def main():
    assert __debug__ and os.geteuid() == os.getegid() == 0
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["prepare", "seal", "check"])
    p.add_argument("directory", type=Path)
    p.add_argument("boundary_sha")
    p.add_argument("plan_sha", nargs="?")
    args = p.parse_args()
    assert (args.action == "prepare") == (args.plan_sha is None)
    files = materialize(args.directory, args.boundary_sha)
    result = stage(files) if args.action == "prepare" else seal(files, args.plan_sha, args.action == "seal")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
