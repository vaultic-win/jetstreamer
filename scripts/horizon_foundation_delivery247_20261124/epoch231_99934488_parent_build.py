"""Link and test the retained epoch 231 Node against the verified worker."""

from hashlib import file_digest
import json
import os
from pathlib import Path
import socket
import subprocess


KIT = Path(__file__).resolve().parent
UNIT = "qa-foundation-231-99934488-retained-parent-build-v4.service"
FEATURE = "epoch231-retained-99934488-diagnostic"
CPU = {36, 37}
SCRATCH = Path("/tmp/epoch231-parent")
OUTPUT = KIT / "output"
REQUIRED_TESTS = (
    "checkpoint_continuation231::adjacent::tests::adjacent_dispatch_requires_exact_scope",
    "checkpoint_continuation231::adjacent::tests::adjacent_restart_keeps_the_terminal_checkpoint_pending_until_replay",
    "checkpoint_continuation231::tests::entrypoint_rejects_other_plans_and_routes_before_dispatch",
    "checkpoint_continuation231::adjacent::route::tests::retained_route_requires_bootstrap_seam_and_terminal",
    "checkpoint_continuation231::adjacent::route::tests::retained_route_binds_full_predecessor_verification",
)


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def checked(ref):
    path = Path(ref["path"])
    assert path.resolve(strict=True) == path and not path.stat().st_mode & 0o222
    assert digest(path) == ref["sha256"], path
    return path


def write(name, data, mode):
    path = OUTPUT / name
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(), mode)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return {"path": str(path), "sha256": digest(path)}


def main():
    assert os.geteuid() == 0 and __debug__ and os.sched_getaffinity(0) == CPU
    assert {name for _, name in socket.if_nameindex()} == {"lo"}
    group = Path("/sys/fs/cgroup/system.slice") / UNIT
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    assert (group / "memory.max").read_text().strip() == str(28 << 30)
    assert (group / "memory.swap.max").read_text().strip() == "0"
    tmp = os.statvfs("/tmp")
    assert tmp.f_blocks * tmp.f_frsize == 8 << 30
    admission_file = Path(os.environ["CREDENTIALS_DIRECTORY"]) / "admission.json"
    admission = json.loads(admission_file.read_bytes())
    assert checked(admission["actor"]) == Path(__file__)
    assert checked(admission["recipe"]) == KIT / "recipe.json"
    recipe = json.loads((KIT / "recipe.json").read_bytes())
    assert (recipe["revision"], recipe["feature"]) == (admission["revision"], FEATURE)
    assert recipe["publication_authorized"] is admission["publication_authorized"] is False
    assert recipe["actor_sha256"] == admission["actor"]["sha256"]
    assert tuple(recipe["test_names"]) == REQUIRED_TESTS
    assert not list(OUTPUT.iterdir())

    worker_drain = json.loads(checked(admission["worker_drain"]).read_bytes())
    worker = admission["worker"]
    assert worker_drain["worker"] == worker and worker_drain["pid1_success_cursor"]
    assert worker_drain["publication_authorized"] is worker_drain["replay_admitted"] is False
    worker_path = checked(worker)
    checked(recipe["source"])
    source_manifest = checked(recipe["source_manifest"])
    for name, identity in json.loads(checked(recipe["dependencies"]).read_bytes()).items():
        path = Path(name)
        assert path.stat().st_size == identity["bytes"] and digest(path) == identity["sha256"], path

    tree = Path(recipe["tree"])
    for part in ("out", "tmp", "build-script-out"):
        (SCRATCH / part).mkdir(parents=True, mode=0o700)

    def expand(value):
        return value.replace("@SCRATCH@", str(SCRATCH))

    def environment(step):
        env = {name: expand(value) for name, value in step["environment"].items() if name != "HOME"}
        env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="safe.directory", GIT_CONFIG_VALUE_0=str(tree),
                   GIT_OPTIONAL_LOCKS="0", TMPDIR=str(SCRATCH / "tmp"))
        return env

    base = environment(recipe["steps"][-1])

    def check_source():
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tree, env=base, text=True).strip()
        assert head == recipe["revision"]
        assert not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=tree, env=base)
        subprocess.run(["/usr/bin/sha256sum", "--strict", "--status", "-c", source_manifest],
                       cwd=tree, check=True, timeout=45)

    check_source()
    node_dir = tree / "jetstreamer-node"
    subprocess.run([expand(arg) for arg in recipe["build_script"]], cwd=node_dir, env=base, check=True, timeout=45)
    features = recipe["features"]
    assert FEATURE in features and features.count(FEATURE) == 1
    feature_env = {f"CARGO_FEATURE_{name.upper().replace('-', '_')}": "1" for name in features}
    feature_env.update(RUSTC=recipe["build_script"][0], TARGET="x86_64-unknown-linux-gnu")
    directives = subprocess.check_output([SCRATCH / "out/node-build-script"], cwd=node_dir,
                                         env=base | feature_env, text=True, timeout=45).splitlines()
    build_env = dict(line.removeprefix("cargo:rustc-env=").split("=", 1)
                     for line in directives if line.startswith("cargo:rustc-env="))
    assert build_env["JETSTREAMER_BUILD_REVISION"] == recipe["revision"]
    assert build_env["JETSTREAMER_BUILD_TARGET"] == "x86_64-unknown-linux-gnu"
    assert not any(line.startswith("cargo:rustc-cfg=") for line in directives)
    build_env["JETSTREAMER_EPOCH231_99934488_WORKER_SHA256"] = worker["sha256"]
    flags = [arg for name in features for arg in ("--cfg", f'feature="{name}"')]
    for line in directives:
        if line.startswith("cargo:rustc-check-cfg="):
            flags.extend(("--check-cfg", line.removeprefix("cargo:rustc-check-cfg=")))
    declared = ", ".join(json.dumps(name) for name in features)
    flags.extend(("--check-cfg", f"cfg(feature, values({declared}))"))

    for step in recipe["steps"]:
        command = [expand(arg) for arg in step["argv"]]
        env = environment(step)
        if step["source"].startswith("jetstreamer-node/"):
            command.extend(flags)
            env.update(build_env)
        subprocess.run(command, cwd=tree, env=env, check=True, timeout=250)

    parent = SCRATCH / "out" / recipe["steps"][-1]["artifact"]
    assert 0 < parent.stat().st_size <= 96 << 20
    test_command = command.copy()
    marker = next(i for i, arg in enumerate(test_command) if arg.startswith("extra-filename="))
    test_command[marker] += "tests"
    subprocess.run(test_command + ["--test"], cwd=tree, env=env, check=True, timeout=175)
    test_binary = parent.with_name(parent.name + "tests")
    listing = subprocess.check_output([test_binary, "--list"], text=True, timeout=35)
    available_tests = {line.removesuffix(": test") for line in listing.splitlines() if line.endswith(": test")}
    missing_tests = set(recipe["test_names"]) - available_tests
    if missing_tests:
        raise RuntimeError(f"Node test binary is missing required tests: {sorted(missing_tests)}")
    transcripts = []
    for name in recipe["test_names"]:
        result = subprocess.run([test_binary, "--exact", name, "--test-threads=1"],
                                cwd=tree, env=env, capture_output=True, text=True, timeout=35)
        print(result.stdout + result.stderr, flush=True)
        result.check_returncode()
        assert f"test {name} ... ok" in result.stdout and "test result: ok. 1 passed; 0 failed" in result.stdout
        transcripts.append(result.stdout)
    check_source()
    assert checked(worker) == worker_path
    artifact = write("jetstreamer-node", parent.read_bytes(), 0o500)
    tests = write("native-tests.txt", "\n".join(transcripts).encode(), 0o400)
    report = {
        "schema": "foundation-epoch231-99934488-retained-parent-build-v1",
        "invocation_id": os.environ["INVOCATION_ID"], "revision": recipe["revision"],
        "admission_sha256": digest(admission_file), "source": recipe["source"],
        "worker": worker, "worker_drain": admission["worker_drain"], "node": artifact,
        "native_tests": tests, "tests_passed": recipe["test_names"],
        "replay_admitted": False, "publication_authorized": False,
    }
    seal = write("build.json", (json.dumps(report, sort_keys=True) + "\n").encode(), 0o400)
    directory = os.open(OUTPUT, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    print(json.dumps(seal), flush=True)


if __name__ == "__main__":
    main()
