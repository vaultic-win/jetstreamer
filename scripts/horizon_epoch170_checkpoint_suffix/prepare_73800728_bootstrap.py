"""Restore the next epoch 170 bootstrap after the fifth attempt reaches its matched checkpoint."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73794079_reader_build as reader
from following_prepare import git, need, read, reference, save

PRIVATE = Path("/home/sol/.jetstreamer-private/epoch170-after-73800728-20261130-v1")
PAIR = dict(path=str(PRIVATE / "NEXT_CHECKPOINT_INPUTS.json"),
            sha256="24efe6613161b9d99e89d542a2d3e96190f9bb1244940a03c7f0ceac15fdc13e")
CONTROL = reader.ROOT / "reader-control-v1/custody.py"
CONTROL_SHA = "b5fd3ada6d4070909e3df1dcc9c8361734526bce78d6c93ff31856586269394d"
DOWNLOADER = Path("/usr/local/lib/jetstreamer/restore-bound-gcs-snapshot-20261011-v2.py")
RESTORE_SHA = "38a2b4bf9d3e854694e114caaf04ca92599dc131ce2db4d407962c190d7c325a"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
MIB = 1 << 20


def sources(reader=reader, packet=PAIR, bounds=(73_800_729, 73_807_326, 6598),
            generations=(1634787465426889, 1634787466089390), sizes=(2_158_306_842, 2_160_441_113),
            control=CONTROL, control_sha=CONTROL_SHA):
    pair = read(packet)
    bindings = reader.bindings()
    need(pair["authenticated_generation_check"] and (pair["first"], pair["last"], pair["positions"]) ==
         bounds and pair["predecessor_iid"] == bindings["invocation"] == reader.IID
         and pair["predecessor_actor"] == bindings["actor"] and pair["predecessor_interface"] == reader.SCOPE
         and pair["first_protected_progress"] == bindings["progress"], "different predecessor or input interval")
    for key, generation, size, fresh in zip(("bootstrap", "terminal"), generations, sizes, pair["fresh_metadata"], strict=True):
        item = pair[key]
        metadata, vote = read(item["metadata"]), read(item["vote"])
        attested = read(vote["native_decode"])
        read(vote["finalized_transaction"])
        need(read(fresh) == metadata and int(metadata["generation"]) == item["generation"] == generation
             and int(metadata["size"]) == item["length"] == size and Path(metadata["name"]).name == item["name"]
             and metadata["storage_url"] == item["storage_url"] and metadata["crc32c_hash"] == item["crc32c"]
             and metadata["md5_hash"] == item["md5"] and vote["slot"] == item["slot"]
             and vote["bank_hash"] == item["bank_hash"] and vote["last_blockhash"] == item["last_blockhash"]
             and vote["vote_signature"] and attested["sigverifyStatus"] == ["pass"], "different authenticated input")
    credentials = read(pair["credential_binding"])
    need(reference(DOWNLOADER)["sha256"] == credentials["script_sha256"] == RESTORE_SHA
         and reference(Path(credentials["gcloud_bin"]))["sha256"] == credentials["gcloud_bin_sha256"]
         and reference(control)["sha256"] == control_sha, "different restore or admission tooling")
    return pair, bindings, credentials


def predecessor(pair, bindings, reader=reader):
    end = reference(reader.ROOT / "HOURLY_TERMINAL_AND_CUSTODY.json")
    drain = reference(reader.ROOT / "HOURLY_GUARD_DRAIN.json")
    terminal, stopped = read(end), read(drain)
    actual = terminal["actual_terminal"]
    bootstrap = pair["bootstrap"]
    need(terminal["bindings"] == stopped["bindings"] == bindings and stopped["custody"] == end
         and all(stopped[k] for k in ("producer_drained", "guard_drained", "scratch_released"))
         and actual["slot"] == bootstrap["slot"] == pair["first"] - 1 and actual["slot_complete"]
         and actual["bank_hash"] == bootstrap["bank_hash"] and actual["last_blockhash"] == bootstrap["last_blockhash"]
         and not terminal["archive_publication_authorized"] and not stopped["resource_credit_bytes"],
         "invalid predecessor custody, checkpoint, or drain")
    return dict(custody=end, drain=drain, bindings=bindings)


def accepted(bootstrap, credential, evidence, private=PRIVATE, packet=PAIR):
    receipt = reference(private / "intake/BOOTSTRAP_CUSTODY.json")
    payload = private / "intake" / bootstrap["name"]
    data, st = read(receipt), payload.lstat()
    identity = data["file"]
    need(stat.S_ISREG(st.st_mode) and payload.resolve(strict=True) == payload and st.st_nlink == 1
         and st.st_dev == private.stat().st_dev and st.st_size == bootstrap["length"]
         and [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns] ==
         [identity[k] for k in ("device", "inode", "size", "mtime_ns")]
         and data["generation"] == bootstrap["generation"] and data["snapshot_slot"] == bootstrap["slot"]
         and data["destination"] == str(payload) and data["versioned_uri"] == bootstrap["storage_url"]
         and data["script_sha256"] == RESTORE_SHA and data["gcloud_bin_sha256"] == credential["gcloud_bin_sha256"]
         and identity["crc32c_base64"] == bootstrap["crc32c"] and identity["md5_base64"] == bootstrap["md5"]
         and len(identity["sha256"]) == 64 and not data["remote_mutations"] and not data["r2_mutations"],
         "wrong single-copy bootstrap or restore receipt")
    intent = reference(private / "BOOTSTRAP_INTENT.json")
    booked = read(intent)
    need(booked["source"] == packet and booked["predecessor"] == evidence
         and booked["destination"] == str(payload) and booked["restore"] == reference(DOWNLOADER),
         "different bootstrap booking")
    path = private / "VERIFIED_BOOTSTRAP.json"
    result = dict(source=packet, predecessor=evidence, custody=receipt, intent=intent,
                  generation=bootstrap["generation"], sha256=identity["sha256"], bytes=st.st_size)
    if path.is_file():
        binding = reference(path)
        need(read(binding) == result, "different accepted bootstrap record")
        return binding
    return save(path, result)


def previous_booking(whole, bindings, prior):
    lane = whole["hourly170_from_73794079_accounting"]
    actor = lane["actor"]
    need(actor["phase"] == "terminal" and actor["invocation"] == reader.IID and actor["actor"] == bindings["actor"]
         and actor["release"] == bindings["release"] and actor["interface"] == reader.SCOPE
         and lane["producer_booking_reused"] and lane["producer_memory"] == 56 << 30 and not lane["resident_credit"],
         "missing retired 170 donor or changed accounting")
    limits = read(read(bindings["release"])["post_guard_capacity"])["runway"]
    need(limits["producer_memory_max"] == lane["producer_memory"] and limits["producer_cpu_quota_micros"] == 6_000_000
         and read(prior["custody"])["reader_start"] and read(prior["drain"])["classifier_sublease_returned"],
         "prior reader or replay booking changed")
    return lane


def execute(source=sources, predecessor_check=predecessor, private=PRIVATE, packet=PAIR,
            controller=CONTROL, booking=previous_booking, driver=__file__, *, admission=None):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in {Path(__file__).resolve(), Path(driver).resolve()}:
        need(git(repo, "show", revision + ":" + str(path.relative_to(repo))) == path.read_bytes(),
             "different deployed 170 restore source " + path.name)
    pair, bindings, credentials = source()
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        prior = predecessor_check(pair, bindings)
        boot = pair["bootstrap"]
        intake = private / "intake"
        payload = intake / boot["name"]
        if (intake / "BOOTSTRAP_CUSTODY.json").is_file():
            return accepted(boot, credentials, prior, private, packet)
        control = runpy.run_path(str(controller)) if admission is None else admission
        whole, parents = control["shared"]()
        lane = booking(whole, bindings, prior)
        disk = control["disk_headroom"](whole)
        mem = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
                   if line.startswith("MemAvailable:"))
        remaining_ram = min(mem, whole["available_ram"]) - whole["required_ram"]
        # The existing native launcher checks the object twice and moves the verified inode into place.
        allowance = 128*MIB
        required = boot["length"] + allowance
        margin = disk["margin"] - required
        ram_margin = remaining_ram + lane["producer_memory"] - 768*MIB
        stamp = time.time_ns()
        roster = save(private / f"BOOTSTRAP_ROSTER_{stamp}.json", whole)
        price = save(private / f"BOOTSTRAP_FIT_{stamp}.json", dict(source=packet, revision=revision, predecessor=prior,
                     roster=roster, parents=parents, disk=disk, disk_margin=margin, ram_margin=ram_margin,
                     reserved_bytes=required, retired_producer_ram=lane["producer_memory"], fits=min(margin,ram_margin)>=0))
        need(min(margin,ram_margin) >= 0, "bootstrap exceeds protected disk or retired producer RAM: "+str(price))
        intake.mkdir(mode=0o700, exist_ok=True)
        need(intake.resolve(strict=True) == intake and intake.stat().st_dev == private.stat().st_dev
             and not any(intake.iterdir()) and not os.path.lexists(private / "BOOTSTRAP_INTENT.json"),
             "existing 170 restore attempt requires reconciliation")
        os.chown(intake, 1001, 1003)
        unit = f"horizon-input-170-{boot['slot']}-{stamp}.service"
        cmd = ["/usr/bin/python3","-IB",str(DOWNLOADER),"--gcloud-bin",credentials["gcloud_bin"],"--gcloud-account",
               credentials["gcloud_account"],"--billing-project",credentials["billing_project"],"--versioned-uri",boot["storage_url"],
               "--destination",str(payload),"--expected-size",str(boot["length"]),"--expected-crc32c",boot["crc32c"],
               "--expected-md5",boot["md5"],"--receipt",str(intake/"BOOTSTRAP_CUSTODY.json"),"--filesystem","/home/sol",
               "--minimum-free-bytes",str(disk["required_floor"]+allowance)]
        properties = ["User=sol","Group=horizon","CPUQuota=50%","MemoryMax=768M","MemorySwapMax=0","TasksMax=96",
                      "RuntimeMaxSec=15min","Restart=no","UMask=0077","NoNewPrivileges=yes","PrivateTmp=yes","PrivateDevices=yes",
                      "ProtectSystem=strict","ProtectHome=read-only","LimitFSIZE="+str(boot["length"]),
                      "ReadWritePaths="+str(intake)+" /home/sol/.config/gcloud","StandardOutput=append:"+str(private/f"RESTORE_{stamp}.log"),
                      "StandardError=inherit"]
        environment = ["CLOUDSDK_CONFIG=/home/sol/.config/gcloud","CLOUDSDK_CORE_DISABLE_PROMPTS=1",
                       "CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true","CLOUDSDK_STORAGE_PROCESS_COUNT=1",
                       "CLOUDSDK_STORAGE_THREAD_COUNT=1","CLOUDSDK_STORAGE_SLICED_OBJECT_DOWNLOAD_THRESHOLD=0"]
        save(private/"BOOTSTRAP_INTENT.json",dict(source=packet, price=price, predecessor=prior, unit=unit,
             destination=str(payload),restore=reference(DOWNLOADER)))
        subprocess.run(["systemd-run","--quiet","--wait","--service-type=exec","--unit="+unit,
                        *["--property="+s for s in properties],*["--setenv="+s for s in environment],"--",*cmd],check=True)
        return accepted(boot, credentials, prior, private, packet)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check","restore"))
    args=parser.parse_args()
    os.umask(0o077)
    need(os.geteuid()==0, "root required for retained evidence")
    if args.mode=="check":
        s = sources()[0]
        print(json.dumps(dict(source=PAIR,first=s["first"],last=s["last"],bootstrap_bytes=s["bootstrap"]["length"])))
    else:
        print(json.dumps(execute()))
