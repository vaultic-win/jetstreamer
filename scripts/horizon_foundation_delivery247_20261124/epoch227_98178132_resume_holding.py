"""Resume authenticated readback of the existing encrypted epoch 227 archive."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
ROOT = BASE / "horizon227-98178132-archive-custody-v1"
PREVIOUS_ATTEMPT = ROOT.with_name(ROOT.name + "-timed-out-c55ba14d")
RELEASE = BASE / "horizon230-99625903-retained-fleet-v1/acceptance.json"
HOLDING = BASE / "horizon-foundation-closed-private-holding-v1"
TOOL = BASE / "horizon264-114058310-scratch384-controls-build-v1/output/jetstreamer-r2"
TOOL_SHA = "d240d46a4bbee13d81be651cdb570183a0dccb3965c9798470899999ce140121"
CHECK = BASE / "horizon227-98178132-readback-retry-link-v5/check-98178132.json"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
UNIT = "foundation-227-98178132-archive-custody-v1.service"
RUNTIME = 3300
MEMORY = 11 << 30
DISK = 64 << 20
CPUS = {14, 15, 78, 79}
FIELDS = "Id,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,ActiveState"
SELECTOR = "qa-foundation-296-restored-prefix-selection-v2.service"
READER = "qa-foundation-reader-indexed-prefix-48aac1aea-v1.service"
ACTORS = {
    SELECTOR: BASE / "horizon296-virtual-assembly-inputs-v1/prefix-selection-run-v2/launch.json",
    READER: BASE / "horizon-foundation-reader-indexed-prefix-48aac1aea-v1/launch.json",
}


class Waiting(Exception):
    """A protected owner or the standing cadence temporarily prevents admission."""


assert hashlib.sha256(HELPER.read_bytes()).hexdigest() == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
ops = runpy.run_path(str(HELPER))
ref, bound, props, run, seal, cpus = (ops[name] for name in ("ref", "bound", "props", "run", "seal", "cpus"))


def staged():
    image = ref(TOOL)
    assert image["sha256"] == TOOL_SHA
    compiled = bound(ref(TOOL.parent / "build.json"))
    assert compiled["artifacts"]["jetstreamer-r2"] == image
    assert compiled["revision"] == "bfff8832de49a2cef82e7fe6244799b6081dd58a"
    old = bound(ref(ROOT / "timeout-v5.json"))
    assert old["schema"] == "foundation-epoch227-98178132-range-fallback-timeout-v5"
    assert old["manager"]["Result"] == "timeout" and old["manager"]["InvocationID"] == "c55ba14d5a2c4bbf9073844158294950"
    assert old["last_reported_ciphertext_bytes"] == 4_362_076_160 and old["expected_ciphertext_bytes"] == 7_017_149_363
    assert old["whole_readback_verified"] is old["publication_authorized"] is False
    plan = bound(old["plan"])
    custody_key = bound(old["live_key_proof"])["key"]
    assert ref(custody_key["path"]) == custody_key and custody_key["path"] == str(ROOT / "archive-custody.key")
    assert custody_key["sha256"] == ref(ROOT / "archive-custody.key")["sha256"]
    authority = ref(CHECK)
    check_plan = bound(authority)
    assert check_plan.get("admission") is None and check_plan.get("existing_ciphertext") is None
    checked = subprocess.run(
        [image["path"], "holding-foundation-227-98178132-check", authority["path"],
         "--spec-sha256", authority["sha256"], "--self-sha256", image["sha256"]],
        check=False, capture_output=True, text=True, timeout=45,
    )
    if checked.returncode:
        if "Resource temporarily unavailable" in checked.stderr:
            raise Waiting("native custody preflight could not acquire its resources")
        raise RuntimeError(checked.stderr.strip())
    observation = json.loads(checked.stdout)
    assert observation["archive"] == old["local_source"] and observation["remote_mutations"] is False
    assert observation["retirement_authorized"] is False and observation["tmpfs_bytes"] == 8 << 30
    assert observation["ram_bytes"] == MEMORY and observation["source_identity"]["inode"] == old["source_identity"]["inode"]
    assert plan["existing_ciphertext"] == {
        "etag": "b678541881521b5ec6d3e813e2e8b353-105", "length": 7_017_149_363,
        "sha256": "f8097f40c5bab4ee0d4a21ed59bd5f8b4b8f272c5e9186955d6ae6355f6b182e",
    }
    return image, old, plan, custody_key, authority, observation


def admit(context):
    image, old, plan, custody_key, authority, observation = context
    cadence = props(ops["CADENCE"], "ActiveState,Result,ExecStart,Job")
    if cadence["ActiveState"] != "inactive" or cadence["Result"] != "success" or cadence["Job"]:
        raise Waiting("standing observation is active")
    release_ref = ref(RELEASE)
    release = bound(release_ref)
    assert release["binding"]["path"] + " run" in cadence["ExecStart"]
    assert release["roster"] == ref(release["roster"]["path"])
    request = BASE / f"horizon262-foundation-roster-227-custody-resume-{time.time_ns()}"
    roster = json.loads(run(release["roster"]["path"], str(request), "--archive227-98178132-custody-quote", timeout=85))
    assert roster == ref(request / "roster.json")
    scope = bound(roster)
    capacity = scope["capacity"]
    if not capacity["fits"]:
        raise Waiting(f"native custody capacity gate {roster}")
    assert not scope["admission_issued"] and not scope["publication_authorized"]
    assert capacity["protected_226_suffix_state"] == "verified-closed"
    assert capacity["candidate_disk_bytes"] == DISK and capacity["candidate_total_memory_bytes"] == MEMORY
    candidate = scope["epoch227_retained_archive_custody_quote"]
    assert candidate["candidate"]["artifact"] == observation["archive"] and candidate["tmpfs_bytes"] == (8 << 30)
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Waiting("standing observation acquired its lock") from None
        if props(ops["CADENCE"], "ActiveState,Result,ExecStart,Job") != cadence:
            raise Waiting("standing observation changed during this quote")
        assert props(ops["TIMER"], "ActiveState,InvocationID") == {
            "ActiveState": "active", "InvocationID": ops["TIMER_IID"],
        }
        if not 0 <= time.time() - scope["recorded_unix_seconds"] <= 90:
            raise Waiting("native custody roster aged before it could be admitted")
        owners = {name: props(name) for name in scope["owners"]}
        if any(row != {k:scope["owners"][name]["systemd"][k] for k in row} for name, row in owners.items()):
            raise Waiting("an existing native owner changed during this quote")
        guards = {}
        for recorded in scope["periodic_guards"].values():
            assert props(recorded["timer"], "ActiveState,InvocationID,Unit") == {
                "ActiveState": "active", "InvocationID": recorded["timer_invocation_id"], "Unit": recorded["unit"],
            }
            guards[recorded["unit"]] = props(recorded["unit"], "AllowedCPUs")
        live = {line.split()[0] for line in run(
            "systemctl", "list-units", "--type=service", "--state=running,activating", "--plain", "--no-pager",
            "--no-legend").splitlines()
            if line.startswith(("epoch", "qa-", "foundation-", "horizon-", "archive-", "jetstreamer-", "gent-foundation"))}
        support = ops["supplemental"](live - ACTORS.keys(), owners, guards)
        for name in live.intersection(ACTORS) - owners.keys():
            receipt = ref(ACTORS[name])
            status = bound(receipt)
            terms = bound(status["admission"])
            recorded = status["owner"] if name == SELECTOR else status["actor"]
            actor = props(name)
            if actor != recorded:
                raise Waiting(f"{name} changed during the custody quote")
            memory, disk = (8 << 30, 64 << 20) if name == SELECTOR else (28 << 30, 512 << 20)
            assert terms.get("ram_bytes", terms.get("memory_bytes")) == memory
            assert terms.get("disk_bytes", terms.get("home_bytes")) == disk
            assert actor["MemoryMax"] == str(memory) and actor["MemorySwapMax"] == "0"
            support[name] = {"owner": actor, "disk_bytes": disk, "receipt": receipt}
        if any(not cpus(row["AllowedCPUs"]).isdisjoint(CPUS)
               for row in (*owners.values(), *guards.values(), *(x["owner"] for x in support.values()))):
            raise Waiting("custody CPUs are occupied")
        for cpu in (14, 15):
            siblings = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()
            assert cpus(siblings) == {cpu, cpu + 64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                assert len(mask) == os.cpu_count() or mask.isdisjoint(CPUS) or not (task / "cmdline").read_bytes()
            except (FileNotFoundError, ProcessLookupError):
                continue
        fs = os.statvfs(ROOT)
        assert ROOT.stat().st_dev == scope["filesystem_device"]
        auxiliary_disk = sum(row["disk_bytes"] for row in support.values())
        auxiliary_ram = sum(int(row["owner"]["MemoryMax"]) for row in support.values())
        margins = {
            "home": min(capacity["available_disk_bytes"], fs.f_bavail * fs.f_frsize)
                - capacity["required_disk_bytes"] - auxiliary_disk,
            "hard_ram": capacity["host_total_memory_bytes"] - capacity["required_hard_memory_bytes"] - auxiliary_ram,
            "live_ram": capacity["available_memory_bytes"] - capacity["required_remaining_memory_bytes"] - auxiliary_ram,
        }
        if min(margins.values()) < 0:
            raise Waiting(f"live custody capacity gate {margins}")
        previous_owner = props(UNIT, "ActiveState,Job,MainPID,ControlPID,ControlGroup,Result,InvocationID")
        assert all(previous_owner[key] == old["manager"][key] for key in previous_owner)
        assert previous_owner["MainPID"] == previous_owner["ControlPID"] == "0" and not previous_owner["ControlGroup"]
        assert not Path("/sys/fs/cgroup/system.slice", UNIT).exists() and not PREVIOUS_ATTEMPT.exists()
        for entry in ("launch", "live_key_proof", "plan", "park_log"):
            assert ref(old[entry]["path"]) == old[entry]
        assert ref(ROOT / "archive-custody.key") == custody_key
        with (HOLDING / "transition.lock").open("rb") as transition:
            fcntl.flock(transition, fcntl.LOCK_EX | fcntl.LOCK_NB)
            run("systemctl", "reset-failed", UNIT, timeout=15)
            assert props(UNIT, "LoadState,ActiveState,MainPID,ControlGroup,Job") == {
                "LoadState": "not-found", "ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": "",
            }
            ROOT.rename(PREVIOUS_ATTEMPT)
            ROOT.mkdir(0o700)
            key_source = PREVIOUS_ATTEMPT / "archive-custody.key"
            with (ROOT / "archive-custody.key").open("xb") as stream:
                stream.write(key_source.read_bytes())
                os.fchmod(stream.fileno(), 0o400)
                stream.flush()
                os.fsync(stream.fileno())
            assert ref(ROOT / "archive-custody.key") == custody_key
            for directory in (ROOT, BASE):
                descriptor = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
            admission = seal(ROOT / "admission.json", {
                "schema": "foundation-epoch227-retained-archive-custody-admission-v1",
                "unit": UNIT, "roster": roster, "binary": image, "candidate": candidate["candidate"],
                "qualification": plan["qualification"], "existing_ciphertext": plan["existing_ciphertext"],
                "timeout": ref(PREVIOUS_ATTEMPT / "timeout-v5.json"), "checked_plan": authority,
                "release": release_ref, "margins": margins, "supplemental_controls": support,
                "retirement_authorized": False, "publication_authorized": False,
            })
            spec = seal(ROOT / "park.json", plan | {"admission": admission})
        options = (
            "AllowedCPUs=14-15", "CPUAffinity=14-15", f"MemoryMax={MEMORY}", "MemorySwapMax=0",
            f"RuntimeMaxSec={RUNTIME}", "TasksMax=256", "OOMPolicy=kill", "UMask=0077", "LimitCORE=0", "NoNewPrivileges=yes",
            "ProtectSystem=strict", "ProtectHome=read-only", "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6",
            "TemporaryFileSystem=/tmp/foundation-227-98178132-custody:rw,noswap,nodev,nosuid,noexec,size=8G,mode=0700",
            f"ReadWritePaths={ROOT} {HOLDING}", f"StandardOutput=append:{ROOT / 'park.log'}",
            "StandardError=inherit", "EnvironmentFile=/etc/jetstreamer/horizon-r2-upload.env",
        )
        run("systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
            *("--property=" + option for option in options), "--",
            image["path"], "holding-foundation-227-98178132-park", spec["path"],
            "--spec-sha256", spec["sha256"], "--self-sha256", image["sha256"], timeout=20)
        actor = props(UNIT, FIELDS)
        assert actor["ActiveState"] == "active" and actor["AllowedCPUs"] == "14-15"
        assert actor["MemoryMax"] == str(MEMORY) and actor["MemorySwapMax"] == "0"
        return seal(ROOT / "launch.json", {
            "schema": "foundation-epoch227-retained-archive-custody-launch-v1",
            "actual": actor, "admission": admission, "plan": spec, "local_retirement_authorized": False,
        })


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    assert sys.argv[1:] in (["--check"], ["--await"])
    if sys.argv[1:] == ["--check"]:
        print(json.dumps(staged()[-1]), flush=True)
        return
    if (ROOT / "verified-custody-drain.json").is_file():
        print(json.dumps(ref(ROOT / "verified-custody-drain.json")), flush=True)
        return
    if not (ROOT / "timeout-v5.json").is_file():
        assert PREVIOUS_ATTEMPT.is_dir()
        finish(ref(ROOT / "launch.json"))
        return
    context = None
    deadline = time.monotonic() + 3600
    last = None
    while time.monotonic() < deadline:
        try:
            if context is None:
                if props(ops["CADENCE"], "ActiveState")["ActiveState"] != "inactive":
                    raise Waiting("standing observation is active")
                context = staged()
            launched = admit(context)
        except Waiting as issue:
            if last != str(issue):
                print(str(issue), flush=True)
                last = str(issue)
            time.sleep(15)
        else:
            print(json.dumps(launched), flush=True)
            finish(launched)
            return
    raise TimeoutError("No complete protected epoch 227 readback fit")


def finish(launched):
    record = bound(launched)
    invocation = record["actual"]["InvocationID"]
    deadline = time.monotonic() + RUNTIME + 30
    while props(UNIT, "ActiveState")["ActiveState"] in ("active", "activating", "deactivating"):
        assert time.monotonic() < deadline
        time.sleep(15)
    _, cursor = ops["closed"](UNIT, invocation)
    custody = ref(HOLDING / "receipts" / f"archive227-98178132-custody-{record['plan']['sha256']}.json")
    proof = bound(custody)
    assert proof["schema"] == "foundation-epoch227-encrypted-retained-archive-custody-v1"
    assert proof["invocation_id"] == invocation and proof["plan"] == record["plan"] and proof["admission"] == record["admission"]
    assert proof["remote_authenticated_decryption_verified"] and proof["restored_plaintext_reread_verified"]
    assert proof["local_source_revalidated"] and not proof["retirement_authorized"] and not proof["publication_authorized"]
    print(json.dumps(seal(ROOT / "verified-custody-drain.json", {
        "launch": launched, "custody": custody, "pid1_success_cursor": cursor, "retirement_authorized": False,
        "publication_authorized": False,
    })), flush=True)


if __name__ == "__main__":
    main()
