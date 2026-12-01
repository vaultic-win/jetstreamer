"""Stage and qualify the exact native gate and guard for epoch 162’s next replay."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from twentyfifth162_inputs import following_interval, RT
from following_prepare import git, need, read, reference, save
from closed_successor import persist
from qualify_twelfth162_native import run

BASE = RT / "epoch162-twentyfifth-input-20261201-v1"
PREVIOUS = RT / "epoch162-twentyfourth-input-20261201-v1"
FIXTURE = BASE / "native-fixture-v1"
SOURCE = BASE / "native-source-v1"
BUILD_REVISION = "45531a8752e82a1a69bbcc82502f29c760915e4c"
TEMPLATE_SHA = "ccfcf3476435ab837761bc7cd64ffb43ebe8b514e05896d63faea148e33ee532"
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs",
}


def stage():
    repo = HERE.parents[1]
    current = git(repo, "rev-parse", "HEAD").decode().strip()
    revision = git(repo, "rev-parse", BUILD_REVISION).decode().strip()
    origin = git(repo, "rev-parse", "origin/account-updates").decode().strip()
    for commit in (current, revision):
        git(repo, "merge-base", "--is-ancestor", commit, origin)
    own = Path(__file__).resolve()
    need(git(repo, "show", f"{current}:{own.relative_to(repo)}") == own.read_bytes(),
         "native driver is unpublished")
    previous = PREVIOUS / "native-fixture-v1"
    template = dict(path=str(previous / "build.py"), sha256=TEMPLATE_SHA)
    recipe = read(reference(previous / "NATIVE_SOURCE_PLAN.json"))
    need(recipe["build"] == template and reference(template["path"]) == template,
         "unqualified predecessor compiler")
    interval = following_interval()
    bootstrap = reference(BASE / "BOOTSTRAP_READ_COMPLETE.json")
    pair = read(reference(interval.packet / "CHECKPOINT_PAIR_METADATA.json"))
    need(read(bootstrap)["exit"] == 0 and pair["first"] == interval.boot + 1 and pair["last"] == interval.last
         and pair["twentyfourth_closure"] == reference(interval.predecessor / "split-v1/TERMINAL.json"),
         "new scope needs its verified bootstrap and predecessor custody")
    inputs = {}
    for path, old in recipe["compiled_inputs"].items():
        body = git(repo, "show", f"{revision}:{path}")
        digest = sha256(body).hexdigest()
        need((digest != old) == (path in CHANGED), "unexpected native compiler input " + path)
        inputs[path] = digest
    if not SOURCE.exists():
        objects = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-path", "objects").decode().strip())
        need(objects.is_dir() and objects.resolve(strict=True) == objects
             and "\n" not in str(objects), "different local Git object store")
        with TemporaryDirectory(dir=BASE, prefix="native-source-") as directory:
            staged = Path(directory) / "repository"
            subprocess.run(["/usr/bin/git", "init", "--quiet", str(staged)], check=True)
            persist(staged / ".git/objects/info/alternates", (str(objects) + "\n").encode())
            git(staged, "update-ref", "--no-deref", "HEAD", revision)
            git(staged, "update-ref", "refs/remotes/origin/account-updates", origin)
            git(staged, "read-tree", revision)
            git(staged, "checkout-index", "--", *inputs)
            need(all(reference(staged / name)["sha256"] == digest for name, digest in inputs.items()),
                 "different staged native source bytes")
            staged.rename(SOURCE)
    need(git(SOURCE, "rev-parse", "HEAD").decode().strip() == revision
         and all(reference(SOURCE / name)["sha256"] == digest for name, digest in inputs.items()),
         "different staged native checkout")
    FIXTURE.mkdir(mode=0o700, exist_ok=True)
    (FIXTURE / "out").mkdir(mode=0o700, exist_ok=True)
    compiler = Path(template["path"]).read_text().replace("twentyfourth", "twentyfifth")
    need(compiler.count("'cpu.max':'100000 100000'") == 1, "different native CPU limit template")
    compiler = compiler.replace("'cpu.max':'100000 100000'", "'cpu.max':'25000 100000'")
    compile(compiler, str(FIXTURE / "build.py"), "exec")
    persist(FIXTURE / "build.py", compiler.encode())
    return save(FIXTURE / "NATIVE_SOURCE_PLAN.json", dict(
        source_path=str(SOURCE), source_revision=revision,
        compiled_inputs=inputs, build=reference(FIXTURE / "build.py"),
    ))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("stage", "qualify"))
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 162 compiler controller")
    os.umask(0o077)
    plan = stage()
    result = run(following_interval(), plan["sha256"], cpu_quota=250_000, runtime_seconds=300) if args.mode == "qualify" else plan
    print(json.dumps(result, sort_keys=True), flush=True)
