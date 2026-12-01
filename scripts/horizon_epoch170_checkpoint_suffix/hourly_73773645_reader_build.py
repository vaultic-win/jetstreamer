"""Compile the private epoch 170 checkpoint reader for the interval from Bank 73,773,645."""
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from following_prepare import ROOT as RUNTIME, git, need, read, reference, save
from closed_successor import persist
from after_floor170_reader_build import RECIPE

ROOT = RUNTIME / "epoch170-from-73773645-ram-20261128-v1"
UNIT = "horizon-qualify-170-from-73773645-ram-20261128-v1.service"
SCOPE = dict(path=str(ROOT/"NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="e0e29124718eeb7d630559b27704ff989b768c49944ff3912564ab0087e33359")
IID = "2f29696f86564cc092152ddad1567ae3"


def checked_bindings(root, scope, unit, invocation, release_sha, progress_sha):
    release = dict(path=str(root/"SUCCESSOR_RELEASE.json"), sha256=release_sha)
    progress = dict(path=str(root/"FIRST_PROTECTED_PROGRESS.json"), sha256=progress_sha)
    grant, first = read(release), read(progress)
    actor = read(grant["actor"])
    need(first["scope"] == grant["interface"] == actor["interface"] == scope
         and first["release"] == release and first["actor"] == grant["actor"]
         and first["producer_invocation_id"] == grant["producer_invocation_id"] == actor["producer_invocation_id"] == invocation
         and first["guard_timer_invocation_id"] == grant["guard_timer_invocation_id"] and actor["unit"] == unit
         and actor["producer_pid"] == first["producer_pid"] and first["worker"]["pid"] > 0
         and not first["canonical_publication_authorized"], "different guarded producer")
    return dict(invocation=invocation,release=release,progress=progress,actor=first["actor"],scope=scope)


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "17dcc51c232493809bef042abc7d6a8cf86fba55b34bc889fb91060cc6e275ac",
        "f6f23680f5db4c7a6f40dda7d336864f9187ba719a289361dcb3f0b4a3f15cab")


def build():
    build_reader(ROOT, SCOPE, 73_773_645, "hourly_73773645_checkpoints.rs", bindings, Path(__file__))


def build_reader(root, scope, bootstrap_slot, reader_name, binding_check, driver, *, collected=False, cpu_quota=50_000):
    group = Path("/sys/fs/cgroup")/Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/")
    need(group.name.startswith("horizon-170-hourly-reader-build-") and
         [(group/file).read_text().strip() for file in ("memory.max","memory.swap.max","cpu.max","pids.max")]
         == [str(704<<20),"0",f"{cpu_quota} 100000","64"], "different reader build scope")
    scratch = Path("/tmp")
    fs = os.statvfs(scratch)
    mount = subprocess.check_output(["findmnt","-n","-o","FSTYPE,OPTIONS","-T",scratch],text=True).split()
    need(mount[0]=="tmpfs" and "noswap" in mount[1].split(",") and fs.f_frsize*fs.f_blocks <= 96<<20,
         "different build scratch")
    proof = binding_check()
    recipe = read(RECIPE)
    repo = HERE.parents[1]
    revision = git(repo,"rev-parse","HEAD").decode().strip()
    git(repo,"merge-base","--is-ancestor",revision,"origin/account-updates")
    for filename,expected in recipe["externs"].items():
        need(reference(filename)["sha256"]==expected, "changed dependency "+filename)
    commands, tests, members = [], [], {}
    for name,original in [("hourly-tests","gap-check-tests"),("hourly-checkpoints","gap-checkpoints")]:
        cmd, = [list(row) for row in recipe["commands"] if row[-1] == "/tmp/"+original]
        need(reference(cmd[0])["sha256"] == recipe["compiler"], "changed rustc")
        index, = [i for i,v in enumerate(cmd) if v.endswith("/gap_checkpoints.rs")]
        cmd[index] = str(HERE/reader_name)
        dep = scratch/(name+".d")
        exe = scratch/name
        cmd[1] = "--emit=dep-info="+str(dep)+",link"
        cmd[-1] = str(exe)
        subprocess.run(cmd,cwd=scratch,check=True)
        commands.append(cmd)
        for filename in dep.read_text().splitlines()[0].split(": ",1)[1].split():
            path = Path(filename).resolve(strict=True)
            key = str(path.relative_to(repo))
            need(path.read_bytes() == git(repo,"show",revision+":"+key), "unmerged reader input "+key)
            members[key] = reference(path)["sha256"]
        if name == "hourly-tests":
            out = subprocess.check_output([exe,"--test-threads=1"],text=True)
            need("test result: ok." in out and "0 failed" in out, "native suite failed")
            tests.append(out)
    for proof_source in {Path(__file__).resolve(), driver.resolve()}:
        key = str(proof_source.relative_to(repo))
        need(proof_source.read_bytes() == git(repo, "show", revision + ":" + key), "unmerged builder " + key)
        members[key] = reference(proof_source)["sha256"]
    bootstrap = json.loads(subprocess.check_output([exe,"bootstrap"],text=True))
    need(bootstrap["checkpoints"][0]["slot"]==bootstrap_slot and bootstrap["release"]==proof["release"]
         and bootstrap["interface"]==scope and bootstrap["evidence"]["comparison"]=="bootstrap"
         and not bootstrap["canonical_publication_authorized"],"different actual bootstrap")
    closed = subprocess.run([exe,"closed"],capture_output=True,text=True)
    need(closed.returncode==1 and not (root/"hourly-exit/PID1_EXIT.json").exists(),
         "unexpected success before recorded producer exit")
    preflight = {}
    if collected:
        evidence = json.loads(subprocess.check_output([exe, "collected-preflight"], text=True))
        need(evidence["source"] == "pid1-journal-after-unit-collection"
             and evidence["started"]["INVOCATION_ID"] == evidence["journal"]["INVOCATION_ID"] == proof["invocation"]
             and "native" not in evidence, "different post-collection native evidence")
        preflight["collected_preflight"] = evidence
    directory=root/"hourly-reader-build"/os.environ["INVOCATION_ID"]
    directory.mkdir(mode=0o700)
    dest=directory/exe.name
    persist(dest,exe.read_bytes())
    dest.chmod(0o500)
    need(dest.stat().st_size < 4<<20, "oversize native reader")
    result=save(directory/"BUILD.json",dict(bindings=proof,unit=group.name,invocation=os.environ["INVOCATION_ID"],
        source_revision=revision,source=members,recipe=RECIPE,commands=commands,compiler=recipe["compiler"],
        binary=reference(dest),bootstrap=bootstrap,native_tests=tests,closed_refusal=closed.stderr,
        canonical_publication_authorized=False,**preflight))
    print(json.dumps(result),flush=True)


if __name__ == "__main__":
    build()
