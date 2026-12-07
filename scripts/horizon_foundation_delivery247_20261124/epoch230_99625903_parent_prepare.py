"""Bind the epoch 230 parent build to the worker's successful native close."""

import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from tempfile import NamedTemporaryFile

BASE = Path("/var/lib/jetstreamer")
WORK = BASE / "horizon230-99625903-retained-worker-preparation-v1"
PARENT = BASE / "horizon230-99625903-retained-parent-preparation-v1"
BINARY = "jetstreamer-historical-worker-v1-6-20"
WORKER_UNIT = "qa-foundation-230-99625903-retained-worker-build-v1.service"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
SHARED = BASE / "horizon-foundation-release-selection-v1/foundation_successor_source.py"


def install_worker(path, body):
    if path.is_file():
        assert path.read_bytes() == body and path.stat().st_uid == 0 and not path.stat().st_mode & 0o222
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        pending = Path(file.name)
        try:
            os.fchown(file.fileno(), 0, 1000)
            os.fchmod(file.fileno(), 0o550)
            file.write(body)
            file.flush()
            os.fsync(file.fileno())
            os.link(pending, path)
        finally:
            pending.unlink()
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    ops = runpy.run_path(str(HELPER))
    ref, bound, closed = (ops[key] for key in ("ref", "bound", "closed"))
    assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    assert ref(SHARED)["sha256"] == "a2d9a5a3ddee578c1afa5ad6bfa263ee85440408c61a914acd4afee2877f7338"
    seal = runpy.run_path(str(SHARED))["seal"]
    static_ref = ref(PARENT / "static-preparation.json")
    assert static_ref["sha256"] == "cb4749eb94707ddc7bd13115b5e3c609f742bd038b8d48d96fee3a08f54bed63"
    prepared = bound(static_ref)
    draft = bound(prepared["draft_recipe"])
    assert prepared["parent_builder"] == ref(PARENT / "parent-build.py")
    assert draft["source_manifest"] == ref(PARENT / "source.SHA256SUMS")
    scope = bound(prepared["source"])

    with (PARENT / "prepare.lock").open("ab") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        drain_ref = ref(WORK / "verified-drain.json")
        drain = bound(drain_ref)
        assert not drain["replay_admitted"] and not drain["publication_authorized"]
        launch = bound(drain["launch"])
        admission = bound(launch["admission"])
        assert admission["recipe"] == prepared["worker_recipe"] and admission["revision"] == scope["exact_source_revision"]
        assert launch["owner"]["Id"] == WORKER_UNIT and not admission["publication_authorized"]
        _, cursor = closed(WORKER_UNIT, launch["owner"]["InvocationID"])
        assert cursor == drain["pid1_success_cursor"]

        completed = PARENT / "recipe.json"
        if completed.is_file():
            result = bound(ref(completed))
            assert result["worker_drain"] == drain_ref
            print(json.dumps(ref(completed)), flush=True)
            return

        original = WORK / "output" / BINARY
        build_record = WORK / "output" / "worker.json"
        assert (drain["worker"]["path"], drain["build_record"]["path"]) == (str(original), str(build_record))
        for path in (original, build_record):
            assert path.resolve() == path and path.stat().st_uid == 1000 and not path.stat().st_mode & 0o222
        raw = build_record.read_bytes()
        assert sha256(raw).hexdigest() == drain["build_record"]["sha256"]
        record = json.loads(raw)
        assert (record["invocation_id"], record["source"]) == (launch["owner"]["InvocationID"], admission["revision"])
        assert record["native_tests_passed"] == 3 and record["publication_authorized"] is False
        assert record["backend"] == draft["backend"]
        assert 0 < original.stat().st_size == record["worker_bytes"] <= 32 << 20
        body = original.read_bytes()
        assert len(body) == record["worker_bytes"]
        assert sha256(body).hexdigest() == drain["worker"]["sha256"] == record["worker_sha256"]
        deployed = BASE / "horizon230-99625903-retained-worker-deployment-v1"
        deployed.mkdir(mode=0o750, exist_ok=True)
        assert deployed.resolve() == deployed and deployed.stat().st_uid == 0
        os.chown(deployed, 0, 1000)
        worker = deployed / BINARY
        install_worker(worker, body)
        acceptance_path = deployed / "acceptance.json"
        acceptance = {"schema": "foundation-epoch230-99625903-retained-worker-acceptance-v1",
                      "source": prepared["source"], "worker_drain": drain_ref, "worker": ref(worker),
                      "backend": record["backend"], "replay_admitted": False, "publication_authorized": False}
        if acceptance_path.is_file():
            assert bound(ref(acceptance_path)) == acceptance
        else:
            seal(acceptance_path, acceptance)
        (PARENT / "output").mkdir(mode=0o700, exist_ok=True)
        seal(completed, draft | {"worker": ref(worker), "worker_acceptance": ref(acceptance_path),
                                 "worker_drain": drain_ref})
        print(json.dumps(ref(completed)), flush=True)


if __name__ == "__main__":
    main()
