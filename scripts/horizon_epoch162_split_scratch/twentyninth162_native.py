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
from eleventh162_source import verified_inputs
from twentyninth162_inputs import RT, following_interval, signed_terminal
from following_prepare import git, need, read, reference, save
from closed_successor import persist
from qualify_twelfth162_native import run

BASE = RT / "epoch162-twentyninth-input-20261202-v1"
TEMPLATE_SHA = "901cd6df5eb1d40ffb86fcbdab7bfa2bd79ad71210d4d08dffb55094d5083690"
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "d470e21fae2dc89cca317394122103ab9fe8b8ad32632b877140f0af676144ef",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "e780894ce9f07e7b154e9364ecb49fbf034e77de38c6f15eca2574b16381904f",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "79edbbdcebda34c5081ec53ec7a659afeb7f9d283204014707fca894fa476a1c",
}


def check_inputs(interval, base=BASE):
    pair = verified_inputs(interval)
    bootstrap = read(reference(base / "BOOTSTRAP_READ_COMPLETE.json"))
    need(bootstrap["exit"] == 0 and bootstrap["source"] == pair["bootstrap"]
         and bootstrap["pid1"]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
         and read(bootstrap["receipt"])["file"]["sha256"] == pair["bootstrap_sha256"],
         "different verified bootstrap for the native fixture")


def stage_native(interval, terminal, driver, template_sha, changed, revision=None, *,
                 generation=1, added=None, previous_generation=1, previous_base=None):
    repo = HERE.parents[1]
    current = git(repo, "rev-parse", "HEAD").decode().strip()
    if revision is None:
        revision = git(repo, "log", "-1", "--format=%H", current, "--", *changed).decode().strip()
    origin = git(repo, "rev-parse", "origin/account-updates").decode().strip()
    for commit in (current, revision):
        git(repo, "merge-base", "--is-ancestor", commit, origin)
    own = Path(driver).resolve()
    common = Path(__file__).resolve()
    need(all(git(repo, "show", f"{current}:{path.relative_to(repo)}") == path.read_bytes()
             for path in (own, common)),
         "native driver is unpublished")
    base = RT / interval.packet.name
    source = base / f"native-source-v{generation}"
    fixture = base / f"native-fixture-v{generation}"
    if previous_base is None:
        previous_base = RT / base.name.replace(f"-{interval.name}-", f"-{interval.previous}-", 1)
    previous = previous_base / f"native-fixture-v{previous_generation}"
    template = dict(path=str(previous / "build.py"), sha256=template_sha)
    recipe = read(reference(previous / "NATIVE_SOURCE_PLAN.json"))
    need(recipe["build"] == template and reference(template["path"]) == template,
         "unqualified predecessor compiler")
    terminal(interval)
    check_inputs(interval, base)
    need(changed.keys() <= recipe["compiled_inputs"].keys(), "predecessor recipe lacks the compiled native scope")
    inputs = {}
    for path, old in recipe["compiled_inputs"].items():
        body = git(repo, "show", f"{revision}:{path}")
        digest = sha256(body).hexdigest()
        need(digest == changed.get(path, old) and (digest != old) == (path in changed),
             "unexpected native compiler input " + path)
        inputs[path] = digest
    for path, expected in (added or {}).items():
        digest = sha256(git(repo, "show", f"{revision}:{path}")).hexdigest()
        need(path not in inputs and digest == expected, "unexpected added native compiler input " + path)
        inputs[path] = digest
    if not source.exists():
        objects = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-path", "objects").decode().strip())
        need(objects.is_dir() and objects.resolve(strict=True) == objects
             and "\n" not in str(objects), "different local Git object store")
        with TemporaryDirectory(dir=base, prefix="native-source-") as directory:
            staged = Path(directory) / "repository"
            subprocess.run(["/usr/bin/git", "init", "--quiet", str(staged)], check=True)
            persist(staged / ".git/objects/info/alternates", (str(objects) + "\n").encode())
            git(staged, "update-ref", "--no-deref", "HEAD", revision)
            git(staged, "update-ref", "refs/remotes/origin/account-updates", origin)
            git(staged, "read-tree", revision)
            git(staged, "checkout-index", "--", *inputs)
            need(all(reference(staged / name)["sha256"] == digest for name, digest in inputs.items()),
                 "different staged native source bytes")
            staged.rename(source)
    need(git(source, "rev-parse", "HEAD").decode().strip() == revision
         and all(reference(source / name)["sha256"] == digest for name, digest in inputs.items()),
         "different staged native checkout")
    fixture.mkdir(mode=0o700, exist_ok=True)
    (fixture / "out").mkdir(mode=0o700, exist_ok=True)
    compiler = Path(template["path"]).read_text().replace(previous_base.name, base.name)
    compiler = compiler.replace(interval.previous, interval.name)
    compiler = compiler.replace(f"native-source-v{previous_generation}", source.name)
    need(compiler.count("'cpu.max':'25000 100000'") == 1, "different native CPU limit template")
    compile(compiler, str(fixture / "build.py"), "exec")
    persist(fixture / "build.py", compiler.encode())
    return save(fixture / "NATIVE_SOURCE_PLAN.json", dict(
        source_path=str(source), source_revision=revision,
        compiled_inputs=inputs, build=reference(fixture / "build.py"),
    ))


def stage():
    return stage_native(following_interval(), signed_terminal, __file__, TEMPLATE_SHA, CHANGED)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("stage", "qualify"))
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 162 compiler controller")
    os.umask(0o077)
    plan = stage()
    result = run(following_interval(), plan["sha256"], cpu_quota=250_000, runtime_seconds=300) if args.mode == "qualify" else plan
    print(json.dumps(result, sort_keys=True), flush=True)
