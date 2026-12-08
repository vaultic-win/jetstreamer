"""Build and qualify the exact private epoch 230 parent."""
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

kit = Path(__file__).resolve().parent
stage = Path(sys.argv[1])
assert stage == (kit / "output") and os.geteuid() == 0 and __debug__
assert os.sched_getaffinity(0) == {56, 57}
assert {name for _, name in socket.if_nameindex()} == {"lo"}
unit = "qa-foundation-230-99633916-retained-parent-build-v1.service"
group = Path("/sys/fs/cgroup/system.slice") / unit
assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{unit}"
assert (group / "memory.max").read_text().strip() == str(28 << 30)
assert (group / "memory.swap.max").read_text().strip() == "0"
assert os.statvfs("/tmp").f_blocks * os.statvfs("/tmp").f_frsize == 8 << 30
fstype, options = subprocess.check_output(
    ["/usr/bin/findmnt", "-T", "/tmp", "-no", "FSTYPE,OPTIONS"], text=True,
).split()
assert fstype == "tmpfs" and {"noswap", "rw", "nodev", "nosuid"} <= set(options.split(","))
admission = json.loads((kit / "admission.json").read_bytes())
raw = (kit / "recipe.json").read_bytes()
assert sha256(raw).hexdigest() == admission["recipe"]["sha256"]
recipe = json.loads(raw)
tree = Path(recipe["tree"])
feature = recipe["feature"]
assert admission["schema"] == "foundation-epoch230-99633916-retained-parent-build-admission-v1"
assert recipe["schema"] == "foundation-epoch230-99633916-retained-parent-recipe-v1"
assert recipe["source"] == admission["revision"] == "afbb84baaf053dfd77fc5b54ac9cc7cf34fd8eec"
assert admission["ram_bytes"] == 28 << 30 and admission["home_bytes"] == 256 << 20
assert admission["cpus"] == [56, 57]
assert admission["publication_authorized"] is admission["replay_admitted"] is False
assert not list(stage.iterdir())
def digest(path):
    with Path(path).open("rb") as file:
        return file_digest(file, "sha256").hexdigest()
assert admission["actor"]["sha256"] == digest(__file__)
witness = recipe["bootstrap_cursor_witness"]
assert digest(witness["path"]) == witness["sha256"]
cursor = json.loads(Path(witness["path"]).read_bytes())
assert (cursor["epoch"], cursor["slot"], cursor["next_write_version"]) == (230, 99603083, 117090537410)
assert cursor["snapshot_sha256"] == "6dde7612c870cd57d214150856ad653ade8158fd0ce6a9ae0fd4e56e253624e2"
assert not cursor["publication_authorized"]
for field in ("worker_acceptance", "worker", "diagnostic_source", "dependencies", "dependency_proof", "source_manifest", "worker_drain"):
    ref = recipe[field]
    path = Path(ref["path"])
    metadata = path.stat()
    assert path.resolve() == path and metadata.st_uid == 0 and not metadata.st_mode & 0o222
    assert digest(path) == ref["sha256"], path
worker = Path(recipe["worker"]["path"])
worker_hash = recipe["worker"]["sha256"]
accepted = json.loads(Path(recipe["worker_acceptance"]["path"]).read_bytes())
assert accepted["worker"] == recipe["worker"] and accepted["backend"] == recipe["backend"]
assert not accepted["replay_admitted"] and not accepted["publication_authorized"]
assert accepted["worker_drain"] == recipe["worker_drain"]
assert recipe["worker_drain"] == admission["worker_drain"]
assert (tree.resolve() == tree and tree.is_dir())
for path in (tree, Path(recipe["dependency_root"]), kit):
    options = subprocess.check_output(["/usr/bin/findmnt", "-T", str(path), "-no", "OPTIONS"], text=True)
    assert "ro" in options.strip().split(","), path
assert os.statvfs(stage).f_bavail * os.statvfs(stage).f_frsize >= admission["guard_floor_bytes"] + (256 << 20)
deps = json.loads(Path(recipe["dependencies"]["path"]).read_bytes())
for path, record in deps.items():
    assert Path(path).stat().st_size == record["bytes"] and digest(path) == record["sha256"], path
command = ["/usr/bin/sha256sum", "--strict", "--status", "-c", recipe["source_manifest"]["path"]]
subprocess.run(command, cwd=tree, check=True, timeout=45)
scratch = Path("/tmp/epoch230-parent")
for part in ("out", "tmp", "build-script-out"):
    (scratch / part).mkdir(parents=True, mode=0o700)

def args(values):
    return [value.replace("@SCRATCH@", str(scratch)) for value in values]

def environment(step):
    env = {name: args([value])[0] for name, value in step["environment"].items() if name != "HOME"}
    env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="safe.directory",
               GIT_CONFIG_VALUE_0=str(tree), GIT_OPTIONAL_LOCKS="0", TMPDIR=str(scratch/"tmp"))
    return env

def compile_step(command, env, cwd, limit=250):
    subprocess.run(command, cwd=cwd, env=env, check=True, timeout=limit)

base_env = environment(recipe["steps"][-1])
def source_is_clean():
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tree, env=base_env, text=True).strip() == recipe["source"]
    assert not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=tree, env=base_env)

source_is_clean()
node = tree / "jetstreamer-node"
compile_step(args(recipe["build_script"]), base_env, node, 45)
settings = {f"CARGO_FEATURE_{feature.upper().replace('-', '_')}": "1"}
settings.update(RUSTC=recipe["build_script"][0], TARGET="x86_64-unknown-linux-gnu")
directives = subprocess.check_output([scratch/"out/node-build-script"], cwd=node, env=base_env|settings, timeout=45, text=True).splitlines()
metadata = dict(line.split("=",1)[1].split("=",1) for line in directives if line.startswith("cargo:rustc-env="))
assert metadata["JETSTREAMER_BUILD_REVISION"] == recipe["source"]
assert metadata["JETSTREAMER_BUILD_TARGET"] == "x86_64-unknown-linux-gnu"
cfg = [line.split("=",1)[1] for line in directives if line.startswith("cargo:rustc-cfg=")]
assert cfg == ["called_program_demotion_replay"]
checks = [line.split("=",1)[1] for line in directives if line.startswith("cargo:rustc-check-cfg=")]
flags = sum((["--check-cfg", value] for value in checks), [])
flags += ["--check-cfg", f'cfg(feature,values("{feature}"))', "--cfg", f'feature="{feature}"', "--cfg", cfg[0]]
metadata["JETSTREAMER_EPOCH230_99605380_WORKER_SHA256"] = worker_hash
metadata["JETSTREAMER_EPOCH230_99633916_RETAINED"] = "1"
for row in recipe["steps"]:
    command = args(row["argv"])
    env = environment(row)
    if row["source"].startswith("jetstreamer-node/"):
        command += flags
        env |= metadata
    compile_step(command, env, tree)

parent = scratch / "out" / recipe["steps"][-1]["artifact"]
assert 0 < parent.stat().st_size <= 96 << 20
test_command = command.copy()
marker = next(i for i, value in enumerate(test_command) if value.startswith("extra-filename="))
test_command[marker] += "tests"
compile_step(test_command + ["--test"], env, tree)
tests = parent.with_name(parent.name + "tests")
transcripts = []
for name in recipe["test_names"]:
    result = subprocess.run([tests,"--exact",name,"--test-threads=1"], cwd=tree, env=env,
                            capture_output=True, text=True, timeout=40)
    if result.returncode:
        print(result.stdout + result.stderr, flush=True)
    result.check_returncode()
    assert f"test {name} ... ok" in result.stdout and "test result: ok. 1 passed; 0 failed" in result.stdout
    transcripts.append(result.stdout)
cap_arg = "--epoch230-hourly-transaction-demotion-capability"
def probe(argv, work, status, message):
    probe_env = {"PATH":"/usr/bin:/bin","LANG":"C","RUST_MIN_STACK":"67108864",
                 "JETSTREAMER_HISTORICAL_WORKER_EPOCH230_HOURLY_TRANSACTION_DEMOTION":str(work)}
    result = subprocess.run([parent,*argv], cwd=scratch, env=probe_env, capture_output=True, timeout=25)
    assert result.returncode == status and message in result.stdout+result.stderr,(argv,result.returncode,result.stderr[-2048:])
    return result.stdout
probe(["231","/x","--verify"], worker, 2, b"epoch 230 requires its focused private entrypoint")
probe([cap_arg], parent, 2, b"candidate worker SHA-256 pinned at build time")
cap = json.loads(probe([cap_arg],worker,0,b"epoch230-hourly-transaction-demotion"))
assert (cap["epoch"],cap["bootstrap_slot"],cap["output_slot_start"],cap["bank_hash_slot"],cap["terminal_slot"]) == (230,99603083,99603084,99605380,99633916)
assert cap["runtime_profile"] == recipe["backend"] and cap["worker_sha256"] == worker_hash
assert Path(cap["worker_executable"]).resolve() == worker
assert cap["worker_spawned"] is cap["publication_authorized"] is cap["runtime_promotion_authorized"] is False
assert cap["run_root"] == "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99633916-split-v1"
source_is_clean()
subprocess.run(["/usr/bin/sha256sum","--strict","--status","-c",recipe["source_manifest"]["path"]],cwd=tree,check=True,timeout=45)
assert digest(worker) == worker_hash

def write(name, data, mode):
    path = stage / name
    with path.open("xb") as file:
        os.fchmod(file.fileno(),mode)
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    return {"path":str(path),"sha256":sha256(data).hexdigest()}
artifact = write("jetstreamer-node",parent.read_bytes(),0o500)
tests = write("native-tests.txt","\n".join(transcripts).encode(),0o400)
capability = write("capability.json",(json.dumps(cap,sort_keys=True,indent=2)+"\n").encode(),0o400)
report = {"schema":"foundation-epoch230-99633916-retained-parent-build-v1","source":recipe["source"],
          "invocation_id":os.environ["INVOCATION_ID"],"recipe_sha256":sha256(raw).hexdigest(),
          "node":artifact,"native_tests":tests,"tests_passed":len(transcripts),"capability":capability,
          "worker":recipe["worker"],"worker_drain":recipe["worker_drain"],"diagnostic_source":recipe["diagnostic_source"],
          "replay_admitted":False,"publication_authorized":False}
build_record = write("build.json", (json.dumps(report, sort_keys=True, indent=2) + "\n").encode(), 0o400)
fd = os.open(stage, os.O_DIRECTORY | os.O_RDONLY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
print(json.dumps(build_record), flush=True)
