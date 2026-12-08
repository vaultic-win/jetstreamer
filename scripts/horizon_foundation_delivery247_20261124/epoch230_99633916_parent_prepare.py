"""Bind the epoch 230 parent recipe to the exact verified worker drain."""
import fcntl
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import runpy
import stat
import sys
from tempfile import NamedTemporaryFile

BASE = Path("/var/lib/jetstreamer")
WORKER_KIT = BASE / "horizon230-99633916-retained-worker-preparation-v1"
PARENT_KIT = BASE / "horizon230-99633916-retained-parent-preparation-v1"
DEPLOYMENT = BASE / "horizon230-99633916-retained-worker-deployment-v1"
BINARY = "jetstreamer-historical-worker-v1-6-20"
WORKER_UNIT = "qa-foundation-230-99633916-retained-worker-build-v1.service"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
HELPER_SHA = "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
REVISION = "afbb84baaf053dfd77fc5b54ac9cc7cf34fd8eec"
WORKER_RECIPE_SHA = "fefcb00bdbe5bd253bd16366750c54c014c32d3a5b999ab757fb47e9f2fd3ac1"
SOURCE_SHA = "65f01b2bde85c0796036acdb094f930acc709ffc7370ed37484f57142b8d8a02"
CURSOR_SHA = "2d2370d83f0c7d5f8bef9bda3b4529c9331477a2b02b3e9e1d39ef683f6b0cad"


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def checked_inputs(ops, kit, deployed):
    static = kit / "static-preparation.json"
    if deployed:
        assert kit.stat().st_uid == 0 and not kit.stat().st_mode & 0o022
        prepared = ops["bound"](ops["ref"](static))
    else:
        prepared = json.loads(static.read_bytes())
    assert prepared["schema"] == "foundation-epoch230-99633916-retained-parent-static-v1"
    assert prepared["parent_admitted"] is prepared["publication_authorized"] is False
    assert prepared["required_worker_drain"] == str(WORKER_KIT / "verified-drain.json")
    files = {
        "draft_recipe": "recipe-awaiting-worker.json", "parent_builder": "parent-build.py",
        "source": "source.json", "source_manifest": "source.SHA256SUMS",
    }
    for field, name in files.items():
        sealed = prepared[field]
        assert sealed["path"] == str(PARENT_KIT / name) and sealed["sha256"] == digest(kit / name)
        if deployed:
            assert sealed == ops["ref"](kit / name) and not (kit / name).stat().st_mode & 0o222
    assert prepared["source"]["sha256"] == SOURCE_SHA
    assert prepared["worker_recipe"] == {"path": str(WORKER_KIT / "recipe.json"), "sha256": WORKER_RECIPE_SHA}
    worker_recipe = ops["bound"](prepared["worker_recipe"])
    assert worker_recipe["revision"] == REVISION
    source = json.loads((kit / "source.json").read_bytes())
    assert (source["epoch"], source["bootstrap_slot"], source["last_slot"]) == (230, 99603083, 99633916)
    assert source["exact_source_revision"] == REVISION and source["new_snapshot_payload_bytes"] == 0
    assert source["replay_admitted"] is source["publication_authorized"] is False
    draft = json.loads((kit / "recipe-awaiting-worker.json").read_bytes())
    assert draft["schema"] == "foundation-epoch230-99633916-retained-parent-recipe-v1"
    assert not (draft.keys() & {"worker", "worker_acceptance", "worker_drain"})
    assert draft["source"] == REVISION and draft["diagnostic_source"] == prepared["source"]
    assert draft["source_manifest"] == prepared["source_manifest"]
    assert draft["build_switch"] == "JETSTREAMER_EPOCH230_99633916_RETAINED"
    assert draft["backend"] == worker_recipe["backend"]
    cursor = ops["bound"](draft["bootstrap_cursor_witness"])
    assert draft["bootstrap_cursor_witness"]["sha256"] == CURSOR_SHA
    snapshot = next(item for item in source["reused_readonly_inputs"] if "/snapshot-" in item["path"])
    assert cursor["snapshot_sha256"] == snapshot["sha256"]
    assert (cursor["epoch"], cursor["slot"], cursor["next_write_version"]) == (230, 99603083, 117090537410)
    assert not cursor["publication_authorized"]
    dependencies = ops["bound"](draft["dependencies"])
    assert len(dependencies) == 1766
    assert all(Path(path).stat().st_size == row["bytes"] for path, row in dependencies.items())
    assert digest(draft["dependency_proof"]["path"]) == draft["dependency_proof"]["sha256"]
    return prepared, draft, worker_recipe


def read_worker_artifact(ref, maximum):
    path = Path(ref["path"])
    assert path.resolve() == path
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
        before = os.fstat(stream.fileno())
        assert stat.S_ISREG(before.st_mode) and before.st_uid == 1000 and not before.st_mode & 0o222
        assert 0 < before.st_size <= maximum
        body = stream.read(maximum + 1)
        after = os.fstat(stream.fileno())
    assert (before.st_dev, before.st_ino, before.st_size, before.st_ctime_ns) == (
        after.st_dev, after.st_ino, after.st_size, after.st_ctime_ns,
    )
    assert len(body) == before.st_size and sha256(body).hexdigest() == ref["sha256"]
    return body


def verified_worker(ops, prepared, recipe, kit=WORKER_KIT):
    ref, bound, closed = (ops[key] for key in ("ref", "bound", "closed"))
    drain_ref = ref(kit / "verified-drain.json")
    drain = bound(drain_ref)
    assert drain["replay_admitted"] is drain["publication_authorized"] is False
    assert drain["launch"] == ref(kit / "launch.json")
    launch = bound(drain["launch"])
    assert launch["admission"] == ref(kit / "admission.json")
    admission = bound(launch["admission"])
    assert admission["schema"] == "foundation-epoch230-99633916-retained-worker-build-admission-v1"
    assert admission["recipe"] == prepared["worker_recipe"] and admission["revision"] == REVISION
    assert admission["publication_authorized"] is admission["replay_admitted"] is False
    assert launch["owner"]["Id"] == WORKER_UNIT
    invocation = launch["owner"]["InvocationID"]
    _, native_cursor = closed(WORKER_UNIT, invocation)
    assert native_cursor == drain["pid1_success_cursor"] and native_cursor

    for key, name in (("worker", BINARY), ("build_record", "worker.json"), ("native_tests", "native-tests.txt")):
        assert drain[key]["path"] == str(kit / "output" / name)
    build = json.loads(read_worker_artifact(drain["build_record"], 64 << 10))
    assert build["schema"] == "foundation-epoch230-99633916-retained-worker-build-v1"
    assert (build["invocation_id"], build["source"]) == (invocation, REVISION)
    assert build["admission_sha256"] == launch["admission"]["sha256"]
    assert build["recipe_sha256"] == prepared["worker_recipe"]["sha256"]
    assert build["source_manifest_sha256"] == recipe["files"]["source.SHA256SUMS"]
    assert build["features"] == recipe["features"] and build["backend"] == recipe["backend"]
    assert build["native_tests_passed"] == 3 and build["publication_authorized"] is False
    assert drain["native_tests"]["sha256"] == build["native_tests_sha256"]
    tests = read_worker_artifact(drain["native_tests"], 256 << 10).decode()
    assert all(f"test {test} ... ok" in tests.splitlines() for test in recipe["expected_native_tests"])
    worker = read_worker_artifact(drain["worker"], 32 << 20)
    assert build["worker_sha256"] == drain["worker"]["sha256"] and build["worker_bytes"] == len(worker)
    return drain_ref, build, worker


def install_binary(path, contents):
    if path.is_file():
        assert path.resolve() == path and path.stat().st_uid == 0 and not path.stat().st_mode & 0o222
        assert digest(path) == sha256(contents).hexdigest()
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        pending = Path(stream.name)
        try:
            os.fchown(stream.fileno(), 0, 1000)
            os.fchmod(stream.fileno(), 0o550)
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
            os.link(pending, path)
        finally:
            pending.unlink()
    fd = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def bind_worker(ops, prepared, draft, recipe):
    ref, bound, seal = (ops[key] for key in ("ref", "bound", "seal"))
    with (PARENT_KIT / "prepare.lock").open("ab") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        drain, build, body = verified_worker(ops, prepared, recipe)
        DEPLOYMENT.mkdir(mode=0o750, exist_ok=True)
        assert DEPLOYMENT.resolve() == DEPLOYMENT and DEPLOYMENT.stat().st_uid == 0
        assert not DEPLOYMENT.stat().st_mode & 0o022
        os.chown(DEPLOYMENT, 0, 1000)
        worker = DEPLOYMENT / BINARY
        install_binary(worker, body)
        worker_ref = ref(worker)
        assert worker_ref["sha256"] == build["worker_sha256"]
        acceptance = {
            "schema": "foundation-epoch230-99633916-retained-worker-acceptance-v1",
            "source": prepared["source"], "worker_drain": drain, "worker": worker_ref,
            "backend": build["backend"], "replay_admitted": False, "publication_authorized": False,
        }
        accepted_path = DEPLOYMENT / "acceptance.json"
        if accepted_path.is_file():
            accepted = ref(accepted_path)
            assert bound(accepted) == acceptance
        else:
            accepted = seal(accepted_path, acceptance)
        completed = PARENT_KIT / "recipe.json"
        final = draft | {"worker": worker_ref, "worker_acceptance": accepted, "worker_drain": drain}
        if completed.is_file():
            result = ref(completed)
            assert bound(result) == final
            return result
        return seal(completed, final)


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    assert digest(HELPER) == HELPER_SHA
    ops = runpy.run_path(str(HELPER))
    args = sys.argv[1:]
    assert args in (["--bind"], ["--check"]) or len(args) == 2 and args[0] == "--check"
    prepared, draft, recipe = checked_inputs(ops, PARENT_KIT if len(args) == 1 else Path(args[1]), len(args) == 1)
    if args[0] == "--check":
        print(json.dumps({"static": prepared["draft_recipe"], "worker_drain_present":
                          (WORKER_KIT / "verified-drain.json").is_file(), "parent_admitted": False}))
    else:
        print(json.dumps(bind_worker(ops, prepared, draft, recipe)))


if __name__ == "__main__":
    main()
