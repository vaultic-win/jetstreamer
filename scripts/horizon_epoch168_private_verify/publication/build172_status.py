"""Qualify the epoch 172 status cleanup tool in the idle delivery booking."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "scripts/horizon_epoch170_checkpoint_suffix")]
from following_prepare import ROOT, git, need, read, reference, save, seal
from prepare_73847915_bootstrap import LOCK, current
from resume167_price import measure172

STATE = ROOT / "epoch172-exact-publication-v1"
REVISION = "c6cce2f2687cfdec96940d7cfbe7ba34ea0b93da"
TEMPLATE = dict(
    path="/home/sol/.jetstreamer-private/epoch168-ready-fallback-20261128.20K7tbyo/build-root.sh",
    sha256="a126d471be0b93cdb54777424f421aebb9158cc3d83635c3ec1d0e755cc4bef1",
)
CACHE = Path("/home/sol/.jetstreamer-private/epoch167-ready-status-20261129.xivnmgEn"
             "/attempt-1795981844641403605/compiler.ext4")
READER_CACHE = ROOT / "epoch167-current-reader-20261130-v1/compiler.ext4"
NATIVE_EVENTS = ROOT / "epoch169-from-73279774-20261129-v1/input-operator-v2/stage.py"
TOOLS = STATE / "fallback-ready-tools-v1"
GIB = 1 << 30
MIB = 1 << 20
IMAGE_BYTES = 2 * GIB
RAM = 3584 * MIB
OUTPUTS = ("jetstreamer-r2", "RUSTC.txt", "INVOCATION_ID", "REVISION", "build.jsonl",
           "build.log", "jetstreamer-r2.d", "tests.log", "test-build.log")


def recipe(source, unit, build):
    need(reference(TEMPLATE["path"]) == TEMPLATE, "different prepared native build recipe")
    body = Path(TEMPLATE["path"]).read_text()
    image_mount = 'mount -o loop,nodev,nosuid,nodiscard,noatime "$stage/compiler.ext4" "$work"'
    for old, new in (
        ("horizon-168-ready-status-qualifier-20261128-v1.service", unit),
        ("4294967296", str(RAM)),
        ('old=/home/sol/.jetstreamer-private/epoch168-anza-reader-build-20261127.jMydZnTw/compiler.ext4',
         f"old={READER_CACHE}"),
        ("275453a64ddc78d5864d281509557e47176c6ac92055e2f6e7fb1dc530589b5a",
         "6eac552cf7288de149efdffbe5c9039f8a7f29bb81b0c0e069ec0bc8ea279bd0"),
        ('''[[ $(sha256sum "$previous/proof/jetstreamer-r2.log" | cut -d' ' -f1) == 664b276cefcf4313ebe99808f421f394f1fc51ff11fe09f7c09ce53347ef743a ]]''',
         '''[[ $(cat "$previous/proof/source-commit") == bc853db9d046b8a53fc6036f22266a5e4eb7c664 ]]'''),
        ('GIT_CONFIG_VALUE_0="$source_dir"', "GIT_CONFIG_VALUE_0=" + shlex.quote(str(source))),
        (image_mount, image_mount + "\nmount -o ro,loop,noload,nodev,nosuid,noexec "
         + shlex.quote(str(CACHE)) + ' "$stage/status-cache"'),
        ("lowerdir=$previous/pub-upper:$work/lower",
         "lowerdir=$stage/status-cache/target-upper:$previous/pub-upper:$work/lower"),
    ):
        need(body.count(old) == 1, "different status compiler recipe: " + old)
        body = body.replace(old, new)
    for name in OUTPUTS:
        mode = "0500" if name == "jetstreamer-r2" else "0400"
        body += f'\ninstall -m {mode} "$work/out/{name}" {shlex.quote(str(build / name))}\n'
    return body


def source_check(source):
    head = git(REPO, "rev-parse", "HEAD").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", head, "origin/account-updates")
    git(REPO, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    need(source.resolve(strict=True) == source and git(source, "rev-parse", "HEAD").decode().strip() == REVISION
         and not git(source, "status", "--porcelain", "--untracked-files=no")
         and all(git(REPO, "show", f"{head}:{path.relative_to(REPO)}") == path.read_bytes()
                 for path in (Path(__file__).resolve(), HERE / "resume167_price.py")),
         "different ready-status source or controller revision")
    return head


def booking():
    before = current()
    (_, provider), (_, writer) = before
    whole = runpy.run_path(str(provider / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    build = read(reference(STATE / "NATIVE_PUBLISHER_PHYSICAL_BUILD.json"))
    binary = build["artifact"]
    need(reference(binary["path"]) == binary, "changed sealed delivery operator")
    priced = json.loads(subprocess.check_output(
        [binary["path"], "account"], input=json.dumps(whole), text=True, timeout=90))
    model = measure172(priced, provider)
    lane = priced["publication172_allocation"]
    fs = os.statvfs(STATE)
    free = min(priced["available_home"], fs.f_bavail * fs.f_frsize)
    need(current() == before and priced["writer"] == reference(writer) and priced["ram_margin"] >= 0
         and lane["owner"]["phase"] == "reserved" and lane["charged"]
         and lane["memory_max"] == 8 * GIB and lane["cpu_micros_per_second"] == 2_000_000
         and free - model["minimum_free_bytes"] >= IMAGE_BYTES + 256 * MIB
         and STATE.stat().st_dev == Path("/home/sol").stat().st_dev, "unfunded or occupied delivery booking")
    fleet = read(priced["fleet"])
    next_time = subprocess.check_output(
        ["systemctl", "show", fleet["sole_next_timer"], "-p", "NextElapseUSecRealtime", "--value"],
        text=True).strip()
    due = int(subprocess.check_output(["date", "-u", "-d", next_time, "+%s"], text=True))
    need(due - time.time() > 460, "status build needs a fresh observation window")
    return dict(provider=priced["package"], writer=priced["writer"], fleet=priced["fleet"],
                allocation=lane, physical=model, memory=RAM, cpu_micros=1_000_000,
                growth_bytes=IMAGE_BYTES + 256 * MIB, next_due=due)


def build(source):
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        revision = source_check(source)
        if TOOLS.exists():
            result = reference(TOOLS / "deployment-seal-receipt.json")
            qualification = read(reference(TOOLS / "QUALIFICATION.json"))
            need(qualification["revision"] == REVISION and qualification["epoch"] == 172
                 and reference(TOOLS / "jetstreamer-r2")["sha256"] == qualification["native_binary"]["sha256"],
                 "different existing status-tool qualification")
            return result
        fit = booking()
        stamp = time.time_ns()
        unit = f"horizon-172-ready-status-qualification-{stamp}.service"
        staging = STATE / f"status-build-{stamp}"
        output = staging / "evidence"
        for path in (staging, output, *(staging / n for n in ("mount", "work", "status-cache"))):
            path.mkdir(mode=0o700)
        (staging / "source").symlink_to(source, target_is_directory=True)
        image = staging / "compiler.ext4"
        with image.open("xb") as stream:
            os.posix_fallocate(stream.fileno(), 0, IMAGE_BYTES)
            os.fsync(stream.fileno())
        subprocess.run(["/usr/sbin/mkfs.ext4", "-q", "-F", "-m", "0", str(image)], check=True)
        for cache, size in ((CACHE, IMAGE_BYTES), (READER_CACHE, 4 * GIB)):
            need(cache.stat().st_size == size and cache.stat().st_uid == 0
                 and not subprocess.check_output(["losetup", "-j", str(cache)]).strip(),
                 "unavailable retained build cache " + cache.name)
        script = output / "compile.sh"
        script.write_text(recipe(source, unit, output))
        script.chmod(0o400)
        subprocess.run(["/bin/bash", "-n", str(script)], check=True)
        properties = [
            "RuntimeMaxSec=6min", "ProtectSystem=strict", "ProtectHome=read-only", "PrivateNetwork=yes",
            "PrivateMounts=yes", "PrivateTmp=yes", "NoNewPrivileges=yes", f"MemoryMax={RAM}", "MemorySwapMax=0",
            "TasksMax=128", "CPUQuota=100%", "CPUQuotaPeriodSec=100ms", "Restart=no",
            "ReadWritePaths=" + " ".join(map(str, (image, staging / "work", output))),
        ]
        command = ["systemd-run", "--quiet", "--wait", "--pipe", "--service-type=exec", "--slice=horizonaudit.slice",
                   f"--unit={unit}", *["--property=" + p for p in properties],
                   "--", "/bin/bash", str(script), str(staging), REVISION]
        intent = save(output / "INTENT.json", dict(unit=unit, source=REVISION, controller=revision,
                     fit=fit, runner=reference(script), archive_mutations=False, status_mutations=False))
        subprocess.run(command, check=True)
        event = runpy.run_path(str(NATIVE_EVENTS))["successful"](unit)
        tests = (output / "tests.log").read_text()
        need(event["INVOCATION_ID"] == (output / "INVOCATION_ID").read_text().strip()
             and (output / "REVISION").read_text().strip() == REVISION
             and "epoch_172_requires_the_verified_archive_identity ... ok" in tests
             and "test result: ok." in tests and not subprocess.check_output(["losetup", "-j", str(image)]).strip(),
             "native build did not prove exact epoch 172 ready status identity")
        evidence = save(output / "BUILD.json", dict(revision=REVISION, booking=intent, native=event,
                        outputs={name: reference(output / name) for name in OUTPUTS}))
        acceptance = save(output / "QUALIFICATION.json", dict(epoch=172, revision=REVISION, build=evidence,
                          native_binary=reference(output / "jetstreamer-r2"), test=reference(output / "tests.log"),
                          status_mutations=False, archive_mutations=False, publication_authorized=False))
        return seal(TOOLS, {name: (output / name, mode) for name, mode in
                    (("jetstreamer-r2", 0o555), ("BUILD.json", 0o444), ("QUALIFICATION.json", 0o444))},
                    output / "SEAL_PLAN.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the native delivery owner")
    os.umask(0o077)
    result = {"source": REVISION, "template": TEMPLATE, "controller": source_check(args.source)} if args.check else build(args.source)
    print(json.dumps(result), flush=True)
