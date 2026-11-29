"""Build, check and seal the one-core epoch 169 operator in a booked Anza unit."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "horizon_epoch170_checkpoint_suffix"))
from following_prepare import git, need, read, reference, save, seal

RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
REVIEW = RT / "epoch169-focused-partial-holding-review-20261129-v1"
TOOLS = REVIEW / "one-core-tools-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
BUILD_INPUT = RT / "epoch167-exact-publication-v1/admission-tools-v1"
ARGS_SHA = "ba5504613e4cfbb515f970a5b7f45d5b91294f8ce6089be2358ece08a5c740cd"
CHAIN_SHA = "f96bd1f9af1a9d5d1af6361287968d66c8fafed155758282e8a6ac5e3987b6bd"
RUSTC = Path("/home/sol/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustc")
SAVED = dict(path=str(RT / "epoch169-from-73286733-20261129-v1/P73_V105_FIXTURE_ROSTER_1795987542901209248.json"),
             sha256="85b7c14a43e81e51aedd2d0d463e191feb3d8061a6296aad5344c0fd6e4a3823")
GOOD = "7ad2d189f7e94e70a38c781354912448"


def unit_binding(kind):
    invocation = os.environ.get("INVOCATION_ID", "")
    relative = Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/")
    group = Path("/sys/fs/cgroup") / relative
    need(re.fullmatch(r"[a-f0-9]{32}", invocation) and
         re.fullmatch(r"system.slice/horizon-169-focused-" + kind + r"-[0-9]{19}\.service", relative),
         "use the controller's booked focused 169 " + kind + " service")
    quota, period = map(int, (group / "cpu.max").read_text().split())
    ram = int((group / "memory.max").read_text())
    need(0 < ram <= 512 << 20 and 0 < quota * 2 <= period and (group / "memory.swap.max").read_text().strip() == "0",
         "different focused operator qualification booking")
    booking=Path(os.environ["HORIZON_FOCUSED_TOOL_BOOKING"])
    pin=dict(path=str(booking),sha256=os.environ["HORIZON_FOCUSED_TOOL_SHA"])
    b=read(pin)
    nonce=group.name.removesuffix(".service").rsplit("-",1)[1]
    stage=kind.removeprefix("tool-")
    need(booking==REVIEW/"one-core-preparation-v1"/(stage+"-"+nonce)/"BOOKING.json"
         and booking.lstat().st_uid==0 and not booking.lstat().st_mode&0o222
         and b["schema"]=="horizon-169-focused-tool-booking-v1" and b["unit"]==group.name and b["price"]["fits"]
         and b["price"]["caps"]==dict(cpu=500000,ram=512<<20,home=16<<20) and b["revision"]==revision(),
         "short unit has no matching whole-roster booking")
    return dict(unit=group.name, invocation=invocation, memory_max=ram, cpu_max=[quota, period],
                booking=pin,boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", ""))


def pid1(binding):
    args = ["/usr/bin/journalctl", "--quiet", "--no-pager", "-o", "json", "-n", "1", "_PID=1",
            "_BOOT_ID="+binding["boot"], "UNIT="+binding["unit"], "INVOCATION_ID="+binding["invocation"], "MESSAGE_ID="+GOOD]
    event = json.loads(subprocess.check_output(args, timeout=30))
    need(event["_PID"] == "1" and event["UNIT"] == binding["unit"] and event["INVOCATION_ID"] == binding["invocation"]
         and event["MESSAGE_ID"] == GOOD and event["_BOOT_ID"] == binding["boot"], "missing clean fixture PID1 exit")
    return {k:event[k] for k in ("UNIT","INVOCATION_ID","_PID","_BOOT_ID","MESSAGE_ID","__CURSOR","__REALTIME_TIMESTAMP")}


def revision():
    rev = git(REPO, "rev-parse", "HEAD").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    files = sorted(p for p in HERE.iterdir() if p.suffix in (".py",".rs",".toml"))
    files.append(HERE.parent / "horizon_epoch168_private_verify/custody.rs")
    for p in files:
        need(p.read_bytes() == git(REPO, "show", rev+":"+str(p.relative_to(REPO))), "unpublished source "+str(p))
    return rev


def private_dir(path):
    path.mkdir(mode=0o700, exist_ok=True)
    m = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISDIR(m.st_mode) and m.st_uid == m.st_gid == 0
         and stat.S_IMODE(m.st_mode) == 0o700 and m.st_dev == Path("/home/sol").stat().st_dev,
         "unsafe home-backed evidence directory "+str(path))
    return path


def run_build(rev):
    owner = unit_binding("tool-build")
    work = private_dir(REVIEW / ("one-core-build-"+owner["invocation"]))
    need(not any(work.iterdir()), "reuse the existing build receipt or request a new invocation")
    argv = BUILD_INPUT / "compiler.args"
    toolchain = BUILD_INPUT / "toolchain.sha256"
    need(reference(argv)["sha256"] == ARGS_SHA and reference(toolchain)["sha256"] == CHAIN_SHA, "different qualified compiler or dependencies")
    def check_tools():
        for line in toolchain.read_text().splitlines():
            digest, name = line.split()
            need(reference(Path(name))["sha256"] == digest, "changed compilation input "+name)
    check_tools()
    image = work / "park169"
    scratch=Path("/tmp")
    fs=os.statvfs(scratch)
    mount=subprocess.check_output(["/usr/bin/findmnt","-n","-o","FSTYPE,OPTIONS","-T",str(scratch)],text=True).strip().split()
    need(mount[0]=="tmpfs" and "noswap" in mount[1].split(",") and fs.f_frsize*fs.f_blocks<=48<<20,
         "missing booked compiler scratch")
    compiled=scratch/"park169"
    env = {**os.environ, "TMPDIR": "/tmp"}
    subprocess.run([str(RUSTC), "@"+str(argv), str(HERE/"main.rs"), "-o", str(compiled)], cwd=scratch, env=env, check=True)
    need(0<compiled.stat().st_size<=6<<20,"operator and its sealed copy exceed the evidence budget")
    with compiled.open("rb") as source, image.open("xb") as output:
        shutil.copyfileobj(source,output)
        output.flush()
        os.fchmod(output.fileno(),0o555)
        os.fsync(output.fileno())
    check_tools()
    need(rev == revision(), "build source advanced")
    result = json.loads(subprocess.check_output([str(image), "check-saved", SAVED["path"], SAVED["sha256"]], timeout=120))
    need(result["baseline"] == SAVED and result["result"]["fits"] and len(result["checks"]) >= 8
         and result["new_bookings"] == result["remote_requests"] == 0, "incomplete saved-roster qualification")
    need(sum(p.stat().st_blocks*512 for p in work.iterdir()) < 15<<20, "tool build exceeded its 16 MiB evidence cap")
    return save(work/"BUILD.json", dict(revision=rev, owner=owner, artifact=reference(image), compiler=reference(argv),
                                       toolchain=reference(toolchain), qualification=result))


def install(pin, rev):
    build = read(pin)
    invocation = build["owner"]["invocation"]
    need(re.fullmatch(r"[0-9a-f]{32}", invocation) and pin["path"] == str(REVIEW/("one-core-build-"+invocation)/"BUILD.json")
         and build["revision"] == rev and build["compiler"]["sha256"] == ARGS_SHA and build["toolchain"]["sha256"] == CHAIN_SHA
         and build["qualification"]["baseline"] == SAVED and build["qualification"]["result"]["fits"],
         "foreign or incomplete operator build")
    observed = pid1(build["owner"])
    image = Path(pin["path"]).with_name("park169")
    need(reference(image) == build["artifact"] and image.lstat().st_uid == 0 and stat.S_IMODE(image.lstat().st_mode) == 0o555,
         "unsealed build product")
    info = image.with_name("DEPLOYMENT.json")
    save(info,dict(build=pin, build_exit=observed, revision=rev, diagnostic_only=True, retirement_authorized=False))
    return seal(TOOLS, {"park169":(image,0o555), "DEPLOYMENT.json":(info,0o444)}, image.with_name("INSTALL_PLAN.json"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["build", "seal"])
    cli.add_argument("proof", nargs="*")
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use root with validation enabled")
    os.umask(0o077)
    rev = revision()
    if args.action == "build":
        need(not args.proof, "build takes no proof argument")
        result = run_build(rev)
    else:
        need(len(args.proof) == 2, "supply BUILD.json path and SHA-256")
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = install(dict(zip(("path","sha256"), args.proof)), rev)
    print(json.dumps(result), flush=True)
