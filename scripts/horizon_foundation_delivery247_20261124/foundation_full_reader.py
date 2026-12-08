"""Bind an offline full verifier to its native build and the fetched reader source."""

from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import stat
import subprocess


def sealed(path):
    path = Path(path)
    assert path.resolve() == path
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(descriptor, "rb") as stream:
        info = os.fstat(stream.fileno())
        assert stat.S_ISREG(info.st_mode) and info.st_uid == 0
        assert info.st_nlink == 1 and not info.st_mode & 0o222
        digest = file_digest(stream, "sha256").hexdigest()
        for observed in (os.fstat(stream.fileno()), path.stat()):
            assert (observed.st_dev, observed.st_ino, observed.st_size, observed.st_ctime_ns) == (
                info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns,
            )
        return {"path": str(path), "sha256": digest}


def checked_json(reference):
    path = Path(reference["path"])
    assert sealed(path) == reference
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == reference["sha256"]
    return json.loads(raw)


def checked_full_reader(kit, pinned_preparation, compiler, git_tree):
    kit = Path(kit)
    preparation = sealed(kit / "prepared.json")
    assert preparation["sha256"] == pinned_preparation
    prepared = checked_json(preparation)
    recipe = checked_json(prepared["recipe"])
    completed = sealed(kit / "build-drain.json")
    drain = checked_json(completed)
    launch = checked_json(drain["launch"])
    admission = checked_json(launch["admission"])
    build = checked_json(drain["build"])
    assert drain["cursor"] and launch["actor"]["Id"] == compiler
    assert launch["actor"]["InvocationID"] == build["invocation_id"]
    assert admission["recipe"] == prepared["recipe"] and admission["builder"] == prepared["builder"]
    assert build["recipe_sha256"] == prepared["recipe"]["sha256"]
    assert build["schema"] == "foundation-current-full-reader-build-v1"
    assert build["revision"] == recipe["revision"] == admission["revision"]
    assert build["compiled_sources"] == recipe["compiled_source_digests"]
    assert all(item["publication_authorized"] is False for item in (prepared, recipe, drain, admission, build))
    assert build["canonical_publication_authorized"] is False
    for name in ("reader", "tests", "full_fixture"):
        assert Path(build[name]["path"]).parent == kit / "output"
        assert sealed(build[name]["path"]) == build[name]

    git = ["/usr/bin/git", "--no-optional-locks", "-c", f"safe.directory={git_tree}", "-C", str(git_tree)]
    branch = subprocess.check_output([*git, "rev-parse", "origin/account-updates"], timeout=15).decode().strip()
    subprocess.run([*git, "merge-base", "--is-ancestor", build["revision"], branch], check=True, timeout=15)
    changed = subprocess.check_output(
        [*git, "diff", "--name-only", build["revision"], branch, "--", *recipe["reader_scopes"]],
        timeout=15,
    ).decode().splitlines()
    prior = checked_json(recipe["prior_equivalence"])
    assert prior["reader_scopes"] == recipe["reader_scopes"]
    assert set(changed) <= prior["guard_only_changes"].keys(), changed
    assert set(changed).isdisjoint(build["compiled_sources"]), changed
    for path, digest in build["compiled_sources"].items():
        compiled = subprocess.check_output([*git, "show", f"{branch}:{path}"], timeout=15)
        assert sha256(compiled).hexdigest() == digest, path
    return {"branch": branch, "reader": build["reader"], "build": drain["build"], "drain": completed,
            "preparation": preparation, "tested_revision": build["revision"], "standalone_guard_changes": changed}
