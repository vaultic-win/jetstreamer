"""Admit the generation-pinned bootstrap for the next private epoch 264 window."""
import json
import os
from pathlib import Path
import runpy
import sys
import time

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon264-114086812-successor-bootstrap-intake-v1"
SOURCE = BASE / "horizon264-114114098-successor-source-v1"
DEST = Path("/home/ubuntu/.jetstreamer-private/epoch264-114086812-single-copy-bootstrap-intake-v1")
UNIT = "foundation-264-114086812-successor-bootstrap-intake-v1.service"
GCLOUD = "/home/linuxbrew/.linuxbrew/share/google-cloud-sdk/bin/gcloud"
CPUS = {28, 29}
PHYSICAL = CPUS | {92, 93}
RAM = 4 << 30
EVIDENCE = 128 << 20
RUNTIME = 900


def main():
    assert os.geteuid() == 0 and __debug__ and sys.argv[1:] in (["quote"], ["admit"])
    os.umask(0o077)
    common = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
    ops = runpy.run_path(str(common))
    ref, bound, publish, props, run = (ops[key] for key in ("reference", "bound", "publish", "props", "run"))
    assert ref(common)["sha256"] == "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"
    source_ref = ref(SOURCE / "metadata.json")
    source = bound(source_ref)
    assert source_ref["sha256"] == "b88f25a8f3ebebd4e117cbbe2c891c6f5cb1f2d28fc31736660f970148cf374f"
    finalized = ref(SOURCE / "finalized-source.json")
    census_source = bound(finalized)
    assert finalized["sha256"] == "8d31b6a11ac909bcd7754135fe16f31d92217109194a397df0a909070d810a88"
    assert census_source["metadata"] == source_ref
    assert (census_source["first_slot"], census_source["last_slot"], census_source["finalized_blocks"]) == (114086813, 114114098, 25600)
    assert source["intake_admitted"] is source["publication_authorized"] is False
    assert bound(source["verified_predecessor_poh"])["terminal"] == source["terminal_predecessor"]
    terminal = bound(source["terminal_predecessor"])
    assert terminal["state"] == "checkpoint-verified" and terminal["producer_drained"] and terminal["guard_drained"]
    assert terminal["last_slot"] == 114086812 and terminal["publication_authorized"] is False
    identity = source["bootstrap"]
    size = int(identity["size"])
    assert (identity["generation"], size) == ("1641252995124737", 15345349647)
    assert identity["storage_url"] == f"gs://{identity['bucket']}/{identity['name']}#{identity['generation']}"
    receiver = ref(BASE / "horizon296-128258593-single-copy-intake-preparation-v1/restore_single_copy.py")
    assert receiver["sha256"] == "e27f8b7b6a0a7989a294837c90c7ab1c1c63ea25b57699289ef128486d00a69e"
    cadence = ops["CADENCE"]
    manager = props(cadence, ops["CADENCE_FIELDS"])
    assert (manager["ActiveState"], manager["Job"], manager["Result"]) == ("inactive", "", "success")
    _, release_ref, release = ops["live_release"](manager)
    folder = BASE / f"horizon262-foundation-roster-264-114086812-successor-intake-{time.time_ns()}"
    census = json.loads(run(release["roster"]["path"], str(folder), "--active-census-ready-226", timeout=75))
    assert census == ref(folder / "roster.json")
    roster = bound(census)
    support = ops["support_tools"]()
    with ops["cycle_lock"]():
        assert props(cadence, ops["CADENCE_FIELDS"]) == manager
        assert ops["live_release"](manager)[1] == release_ref
        owner_book = {"qa-229-hourly-98978313-token-trial-controller-v1.service":
            (BASE / "horizon229-98978313-token-trial-fleet-v1/controller-launch.json", "owner", 128 << 20)}
        owners, guards, supplemental, extra_disk, extra_ram = support["live_scope"](roster, owner_book)
        assert all(support["cpus"](owner["AllowedCPUs"]).isdisjoint(PHYSICAL) for owner in owners.values())
        assert all(support["cpus"](props(guard, "AllowedCPUs")["AllowedCPUs"]).isdisjoint(PHYSICAL) for guard in guards)
        for cpu in CPUS:
            path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert support["cpus"](path.read_text()) == {cpu, cpu + 64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                assert len(mask) == os.cpu_count() or mask.isdisjoint(PHYSICAL) or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        capacity = roster["capacity"]
        assert capacity["fits"] and capacity["protected_226_suffix_state"] == "verified-closed"
        assert STATE.stat().st_dev == DEST.parent.stat().st_dev == roster["filesystem_device"]
        fs = os.statvfs(STATE)
        available = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
        floor = capacity["required_disk_bytes"] + extra_disk + EVIDENCE
        margins = {
            "home": min(fs.f_bavail * fs.f_frsize, capacity["available_disk_bytes"]) - floor - size,
            "hard_ram": capacity["host_total_memory_bytes"] - capacity["required_hard_memory_bytes"] - extra_ram - RAM,
            "live_ram": min(available, capacity["available_memory_bytes"]) - capacity["required_remaining_memory_bytes"] - extra_ram - RAM,
        }
        support["assert_same_running"](owners, roster)
        seconds = ops["time_to_cadence"]()
        fit = {"census": census, "release": release_ref, "margins": margins, "supplemental": supplemental,
               "cpus": sorted(CPUS), "ram_bytes": RAM, "home_bytes": size + EVIDENCE,
               "fits": min(margins.values()) >= 0 and seconds > RUNTIME + 90,
               "cadence_seconds_remaining": seconds, "publication_authorized": False}
        if sys.argv[1] == "quote":
            print(json.dumps(fit))
            return
        assert fit["fits"] and not DEST.exists()
        assert props(UNIT, "ActiveState,LoadState,Job") == {"ActiveState": "inactive", "LoadState": "not-found", "Job": ""}
        account, billing = (run("runuser", "-u", "ubuntu", "--", GCLOUD, "config", "get-value", key, "--quiet")
                            for key in ("account", "billing/quota_project"))
        assert all(value and value != "(unset)" for value in (account, billing))
        DEST.mkdir(mode=0o700)
        os.chown(DEST, 1000, 1000)
        local = DEST / Path(identity["name"]).name
        receipt = DEST / "gcs-restore.json"
        uri = identity["storage_url"]
        admission = publish(STATE / "admission.json", fit | {
            "schema": "foundation-epoch264-114086812-single-copy-bootstrap-intake-admission-v1",
            "source": source_ref, "finalized_source": finalized, "receiver": receiver,
            "identity": identity | {"crc32c": identity["crc32c_hash"], "md5Hash": identity["md5_hash"]},
            "versioned_uri": uri, "destination": str(local), "receipt": str(receipt),
            "minimum_free_bytes": floor, "maximum_elapsed_seconds": RUNTIME, "replay_admitted": False,
        })
        properties = ("AllowedCPUs=28-29", "CPUAffinity=28-29", "MemoryMax=4G", "MemorySwapMax=0",
                      "TasksMax=128", f"RuntimeMaxSec={RUNTIME}", f"LimitFSIZE={size}",
                      "User=ubuntu", "Group=ubuntu", "ProtectSystem=strict", "ProtectHome=read-only",
                      f"ReadWritePaths={DEST} /home/ubuntu/.config/gcloud", "NoNewPrivileges=yes",
                      "UMask=0077", "OOMPolicy=kill", "Restart=no", f"StandardOutput=append:{STATE}/intake.log",
                      f"StandardError=append:{STATE}/intake.log")
        run("systemd-run", "--quiet", "--service-type=exec", "--unit="+UNIT,
            *("--property="+item for item in properties),
            "--setenv=CLOUDSDK_CORE_DISABLE_PROMPTS=1", "--setenv=CLOUDSDK_CORE_DISABLE_FILE_LOGGING=1",
            "--setenv=CLOUDSDK_CONFIG=/home/ubuntu/.config/gcloud",
            "--setenv=CLOUDSDK_STORAGE_PROCESS_COUNT=1", "--setenv=CLOUDSDK_STORAGE_THREAD_COUNT=4",
            "--", "/usr/bin/python3", "-IB", receiver["path"], "--gcloud-bin", GCLOUD,
            "--gcloud-account", account, "--billing-project", billing, "--versioned-uri", uri,
            "--destination", str(local), "--expected-size", str(size), "--expected-crc32c", identity["crc32c_hash"],
            "--expected-md5", identity["md5_hash"], "--receipt", str(receipt), "--filesystem", "/",
            "--minimum-free-bytes", str(floor))
        owner = props(UNIT, ops["OWNER"])
        expected_group = f"/system.slice/{UNIT}"
        assert owner["Id"] == UNIT and owner["ActiveState"] == "active"
        assert len(owner["InvocationID"]) == 32 and int(owner["MainPID"]) > 1
        assert owner["AllowedCPUs"] == "28-29" and owner["MemoryMax"] == str(RAM) and owner["MemorySwapMax"] == "0"
        assert owner["ControlGroup"] == expected_group
        assert Path(f"/proc/{owner['MainPID']}/cgroup").read_text().strip() == f"0::{expected_group}"
        print(json.dumps(publish(STATE / "launch.json", {"admission": admission, "owner": owner})))


if __name__ == "__main__":
    main()
