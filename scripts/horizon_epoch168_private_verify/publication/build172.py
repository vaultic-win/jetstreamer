"""Build and seal the exact epoch 172 publisher in a bounded native invocation."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "scripts/horizon_epoch143_sixth_parent_20261130_v1"),
                str(REPO / "scripts/horizon_epoch170_checkpoint_suffix")]
import prepare172
import sixth143_inputs as capacity
from following_prepare import git, need, read, reference, save, seal

ROOT = prepare172.ROOT
PREVIOUS = prepare172.OLD / "admission-build-1795929133301923006"
ARGS = dict(path=str(PREVIOUS / "compiler.args"),
            sha256="ba5504613e4cfbb515f970a5b7f45d5b91294f8ce6089be2358ece08a5c740cd")
TOOLCHAIN = dict(path=str(PREVIOUS / "toolchain.sha256"),
                 sha256="f96bd1f9af1a9d5d1af6361287968d66c8fafed155758282e8a6ac5e3987b6bd")
COMPILER = "/home/sol/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustc"
M = 1 << 20
UNIT = "horizon-172-native-publisher-build-"
READY = ROOT / "NATIVE_PUBLISHER_PHYSICAL_BUILD.json"
CAPS = ("CPUQuota=50%", "MemoryMax=768M", "MemorySwapMax=0", "TasksMax=64", "RuntimeMaxSec=180",
        "ProtectHome=read-only", "ProtectSystem=strict", "PrivateNetwork=yes", "PrivateDevices=yes",
        "NoNewPrivileges=yes", "TemporaryFileSystem=/tmp:rw,nosuid,nodev,exec,noswap,size=128M,mode=1777")


def source_revision():
    revision = git(REPO, "rev-parse", "HEAD").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for file in (Path(__file__).resolve(), Path(prepare172.__file__).resolve(), Path(capacity.__file__).resolve()):
        need(file.read_bytes() == git(REPO, "show", f"{revision}:{file.relative_to(REPO)}"),
             "unpublished publisher build operator")
    return revision


def inputs():
    seal_path = prepare172.OLD / "admission-tools-current-reader-v2/deployment-seal-receipt.json"
    plan = prepare172.prepare(successor_seal=reference(seal_path)["sha256"])
    pins = reference(plan["native_build_include"])
    need(reference(plan["workspace"]["path"]) == plan["workspace"]
         and pins["sha256"] == plan["native_pins_sha256"]
         and reference(ARGS["path"]) == ARGS and reference(TOOLCHAIN["path"]) == TOOLCHAIN,
         "changed publication workspace, pins or compiler recipe")
    return dict(workspace=plan["workspace"], pins=pins, predecessor=plan["predecessor"],
                reader_equivalent_through=plan["source"], cfg=plan["rust_cfg"], arguments=ARGS, toolchain=TOOLCHAIN)


def worker(ticket):
    booking = read(ticket)
    folder = Path(ticket["path"]).parent
    unit = booking["unit"]
    group = Path("/sys/fs/cgroup/system.slice") / unit
    need(Path("/proc/self/cgroup").read_text().strip() == "0::/system.slice/" + unit
         and [(group / key).read_text().strip() for key in ("cpu.max", "memory.max", "memory.swap.max", "pids.max")]
         == ["50000 100000", str(768*M), "0", "64"] and booking["fits"]
         and booking["revision"] == source_revision() and booking["inputs"] == inputs(), "different native build ticket")
    need(subprocess.check_output(["findmnt", "-T", "/tmp", "-n", "-o", "FSTYPE"], text=True).strip() == "tmpfs",
         "native publisher compiler workspace is not tmpfs")
    subprocess.run(["/usr/bin/sha256sum", "--quiet", "-c", TOOLCHAIN["path"]], check=True)
    env = dict(os.environ, TMPDIR="/tmp", HORIZON172_PUBLICATION_PINS=booking["inputs"]["pins"]["path"])
    command = [COMPILER, "@" + ARGS["path"], "--check-cfg",
               "cfg(publication_epoch167,publication_epoch167_resume,publication_epoch172,publication_epoch172_current_reader,publication_epoch172_reader_gate,publication_epoch172_reader_gate_v4)",
               "--check-cfg", "cfg(test)"]
    for name in booking["inputs"]["cfg"]:
        command.extend(("--cfg", name))
    command.append(str(HERE / "main.rs"))
    binary, depfile = Path("/tmp/publication"), Path("/tmp/publication.d")
    subprocess.run([*command, "--crate-name", "horizon_172_publication", f"--emit=link,dep-info={depfile}", "-o", binary],
                   env=env, check=True)
    test = "/tmp/publication-tests"
    subprocess.run([*command, "--crate-name", "horizon_172_publication_tests", "--test", "-o", test], env=env, check=True)
    tests = folder / "tests.log"
    with tests.open("xb") as output:
        subprocess.run([test, "--test-threads=1"], env=env, check=True, stdout=output, stderr=subprocess.STDOUT)
    need("test result: ok." in tests.read_text(), "native publisher suite did not complete")
    dependencies = {}
    for name in depfile.read_text().splitlines()[0].partition(": ")[2].split():
        path = Path(name).resolve(strict=True)
        pin = reference(path)
        if pin != booking["inputs"]["pins"]:
            relative = path.relative_to(REPO)
            need(path.read_bytes() == git(REPO, "show", f"{booking['revision']}:{relative}"),
                 "unpublished native publisher build input " + str(relative))
        dependencies[str(path)] = pin["sha256"]
    need(booking["inputs"]["pins"]["path"] in dependencies and str(HERE / "profile172.rs") in dependencies,
         "native publication build omitted its exact epoch profile")
    artifact = folder / "publication"
    with binary.open("rb") as source, artifact.open("xb") as output:
        shutil.copyfileobj(source, output)
        os.fchmod(output.fileno(), 0o555)
        output.flush()
        os.fsync(output.fileno())
    return save(folder / "BUILD.json", dict(booking=ticket, invocation=os.environ["INVOCATION_ID"],
                source=booking["revision"], dependencies=dependencies, tests=reference(tests), artifact=reference(artifact)))


def finish(api, built, ticket):
    receipt, booking = read(built), read(ticket)
    exit_record = api["successful"](booking["unit"])
    need(receipt["booking"] == ticket and receipt["invocation"] == exit_record["INVOCATION_ID"]
         and reference(receipt["artifact"]["path"]) == receipt["artifact"], "different native compiler exit")
    destination = ROOT / "admission-tools-v2"
    plan = Path(built["path"]).with_name("PLAN.json")
    deployment = seal(destination, {"publication": (Path(receipt["artifact"]["path"]), 0o555)}, plan)
    binary = destination / "publication"
    state = json.loads(subprocess.check_output([binary, "inspect-owner"], text=True, timeout=30))
    need(state["operator"] == deployment and state["epoch"] == 172, "different sealed publisher owner")
    return save(READY, dict(build=built, deployment=deployment, artifact=reference(binary), terminal=exit_record,
                           publisher_started=False))


def build():
    api = capacity.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if READY.exists():
            pin = reference(READY)
            report = read(pin)
            for field in ("build", "deployment", "artifact"):
                need(reference(report[field]["path"]) == report[field], "changed qualified publisher")
            return pin
        revision, prepared = source_revision(), inputs()
        for path in sorted(ROOT.glob("admission-build-*/BUILD.json"), reverse=True):
            built = reference(path)
            ticket = read(built)["booking"]
            booking = read(ticket)
            if (booking["revision"], booking["inputs"]) == (revision, prepared):
                return finish(api, built, ticket)

        def check_owner(roster, _):
            owner = roster["publication167_allocation"]["owner"]
            need(owner["phase"] == "closed" and owner["closure"] == prepared["predecessor"]
                 and roster["closed172_compute_return"]["approved"], "different serial publisher or completed 172 scan")

        fit, roster = capacity.quote(api, 64*M, 768*M, 500_000, time_needed=240,
                                     owner_check=check_owner, intake=SimpleNamespace(base=ROOT))
        need(fit["fits"], "epoch 172 publisher build does not fit the current roster or observation window")
        stamp = str(time.time_ns())
        unit = UNIT + stamp + ".service"
        folder = ROOT / ("admission-build-" + stamp)
        folder.mkdir(mode=0o700)
        ticket = save(folder / "BOOKING.json", dict(unit=unit, revision=revision, inputs=prepared, fits=True,
                      quote=fit, roster=save(folder / "ROSTER.json", roster)))
        subprocess.run(["systemd-run", "--quiet", "--wait", "--pipe", "--service-type=exec", "--unit=" + unit,
                        *("--property=" + prop for prop in (*CAPS, "ReadWritePaths=" + str(folder))),
                        "--", sys.executable, "-IB", __file__, "worker", ticket["path"], ticket["sha256"]], check=True)
        return finish(api, reference(folder / "BUILD.json"), ticket)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "build", "worker"))
    parser.add_argument("ticket", nargs="*")
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the native publisher build owner")
    result = (inputs() if args.mode == "check" else build() if args.mode == "build"
              else worker(dict(zip(("path", "sha256"), args.ticket, strict=True))))
    print(json.dumps(result, sort_keys=True), flush=True)
