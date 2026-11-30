"""Restore the eleventh epoch 162 bootstrap from its generation-pinned Bank evidence."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_read import ROUTE_SHA
from eleventh162_source import ELEVENTH, reference, verified_inputs
from tenth162_terminal_operator import CAP, MIB, PRICER, PRICER_SHA, ROUTE, RT, funding

RESTORE_SHA = "38a2b4bf9d3e854694e114caaf04ca92599dc131ce2db4d407962c190d7c325a"
RESTORE_RAM = 768 * MIB


def validate_restore(api, unit, receipt, source, digest, destination, boot_slot):
    result = api["read"](receipt)
    file = result["file"]
    st = destination.lstat()
    api["need"](result["destination"] == str(destination) and result["versioned_uri"] == source["storage_url"]
        and result["generation"] == int(source["generation"]) and result["snapshot_slot"] == boot_slot
        and not result["r2_mutations"] and not result["remote_mutations"]
        and result["script_sha256"] == RESTORE_SHA and destination.is_file() and not destination.is_symlink()
        and st.st_nlink == 1 and st.st_mode & 0o777 == 0o600
        and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_uid)
            == tuple(file[key] for key in ("device","inode","size","mtime_ns","uid"))
        and file["size"] == source["size"] and file["sha256"] == digest
        and file["crc32c_base64"] == source["crc32c_hash"] and file["md5_base64"] == source["md5_hash"],
        "different restored bootstrap custody")
    return api["successful"](unit)


def restore_quote(api, pair, interval, pricer=funding):
    original, roster = pricer(api,pair,previous=interval.previous,invocation=interval.invocation)
    length = pair["bootstrap"]["size"]
    budget = ((length + 4095) // 4096) * 4096 + 128 * MIB
    caps = dict(home=budget,ram=RESTORE_RAM,cpu=CAP["cpu"])
    margins = dict(original["margins"],home=original["margins"]["home"] + CAP["home"] - caps["home"],
                   ram=original["margins"]["ram"] + CAP["ram"] - caps["ram"])
    return dict(original,caps=caps,margins=margins,
                fits=original["fits"] and min(margins.values()) >= 0), roster


def restore(api, pair, route, restorer, quote, roster, interval):
    state = RT / interval.packet.name
    ref, need, save = (api[key] for key in ("ref","need","save"))
    boot = pair["bootstrap"]
    caps, margins = quote["caps"], quote["margins"]
    need(quote["fits"], "bootstrap restore does not fit the current fleet")
    stamp = time.time_ns()
    unit = f"horizon-162-{interval.name}-bootstrap-{stamp}.service"
    out = interval.packet / "incoming"
    if not out.exists():
        out.mkdir(mode=0o700)
        os.chown(out,1001,1003)
    st = out.lstat()
    need(out.is_dir() and not out.is_symlink() and (st.st_uid,st.st_gid,st.st_mode & 0o777) == (1001,1003,0o700)
         and not any(out.iterdir()), "bootstrap destination already has custody")
    target = out / Path(boot["name"]).name
    receipt = out / "BOOTSTRAP_CUSTODY.json"
    booking = dict(unit=unit, source=pair, restorer=restorer, caps=caps, margins=margins,
                   roster=save(state / f"BOOTSTRAP_ROSTER_{stamp}.json",roster),
                   exclusive_lock_through_exit=True, resource_credit_bytes=0)
    if "physical" in quote:
        booking.update({key:quote[key] for key in ("physical","floor","previous_floor","available_home","fits")})
    plan = save(state / f"BOOTSTRAP_BOOKING_{stamp}.json", booking)
    print(json.dumps(dict(booking=plan,margins=margins),sort_keys=True),flush=True)
    with tempfile.TemporaryDirectory(prefix="bootstrap-auth-",dir=interval.packet) as temp:
        private = Path(temp)
        os.chown(private,1001,1003)
        config = private / "config"
        config.mkdir(mode=0o700)
        os.chown(config,1001,1003)
        token = private / "token"
        with token.open("xb") as out_token:
            subprocess.run(["/usr/sbin/runuser","-u","sol","--","/usr/bin/env",
                "CLOUDSDK_CONFIG=/home/sol/.config/gcloud","CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true",
                "CLOUDSDK_CORE_DISABLE_PROMPTS=1",route["gcloud_bin"],"auth","print-access-token",
                "--account",route["gcloud_account"]],stdout=out_token,stderr=subprocess.DEVNULL,
                check=True,timeout=25)
            need(out_token.tell() > 20, "the configured GCS identity produced no access token")
        token.chmod(0o400)
        os.chown(token,1001,1003)
        need(quote["observer_deadline"] - time.time() > 285, "bootstrap lost its cadence window")
        properties = ["User=sol","Group=horizon","MemoryMax=768M","MemorySwapMax=0","CPUQuota=50%",
            "TasksMax=128","RuntimeMaxSec=240","TimeoutStopSec=20","ProtectSystem=strict","ProtectHome=read-only",
            "PrivateDevices=yes","PrivateTmp=yes","NoNewPrivileges=yes","UMask=0077",
            f"LimitFSIZE={boot['size']}",f"ReadWritePaths={out} {config}"]
        env = {"CLOUDSDK_CONFIG":config,"CLOUDSDK_AUTH_ACCESS_TOKEN_FILE":token,
               "CLOUDSDK_CORE_DISABLE_FILE_LOGGING":"true","CLOUDSDK_CORE_DISABLE_PROMPTS":"1",
               "CLOUDSDK_STORAGE_PROCESS_COUNT":"1","CLOUDSDK_STORAGE_THREAD_COUNT":"1",
               "CLOUDSDK_STORAGE_SLICED_OBJECT_DOWNLOAD_THRESHOLD":"0"}
        command = ["systemd-run","--quiet","--wait","--service-type=exec","--unit="+unit,
           *["--property="+item for item in properties], *[f"--setenv={k}={v}" for k,v in env.items()],
           "--","/usr/bin/python3","-IB",restorer["path"],"--gcloud-bin",route["gcloud_bin"],
           "--gcloud-account",route["gcloud_account"],"--billing-project",route["billing_project"],
           "--versioned-uri",boot["storage_url"],"--destination",str(target),"--expected-size",str(boot["size"]),
           "--expected-crc32c",boot["crc32c_hash"],"--expected-md5",boot["md5_hash"],
           "--expected-sha256",pair["bootstrap_sha256"],"--receipt",str(receipt),"--filesystem","/home/sol",
           "--minimum-free-bytes",str(quote["floor"] + (82 + 128) * MIB)]
        subprocess.run(command,check=True,timeout=270)
    pin = ref(receipt)
    pid1 = validate_restore(api,unit,pin,boot,pair["bootstrap_sha256"],target,interval.boot)
    return save(state / "BOOTSTRAP_READ_COMPLETE.json",
                dict(intent=plan,unit=unit,pid1=pid1,receipt=pin,source=boot,exit=0))


def run(mode, interval=ELEVENTH, pricer=funding):
    state = RT / interval.packet.name
    os.umask(0o077)
    if os.geteuid() != 0 or reference(PRICER)["sha256"] != PRICER_SHA:
        raise ValueError("different roster adapter or operator")
    api = runpy.run_path(str(PRICER))
    need, ref, read = (api[key] for key in ("need","ref","read"))
    restorer = ref(api["RESTORE"])
    route = api["fixed"](ROUTE,ROUTE_SHA)
    need(restorer["sha256"] == RESTORE_SHA and ref(Path(route["gcloud_bin"]))["sha256"] == route["gcloud_bin_sha256"],
         "different generation-pinned restore or GCS client")
    pair = verified_inputs(interval)
    need(read(ref(interval.packet / "VERIFIED_INPUTS.json")) == pair, "different verified checkpoint pair")
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        complete = state / "BOOTSTRAP_READ_COMPLETE.json"
        if complete.exists():
            result = ref(complete)
            past = read(result)
            boot = pair["bootstrap"]
            target = interval.packet / "incoming" / Path(boot["name"]).name
            need(past["exit"] == 0 and past["source"] == boot
                 and validate_restore(api,past["unit"],past["receipt"],boot,pair["bootstrap_sha256"],target,interval.boot) == past["pid1"],
                 "different earlier bootstrap completion")
        else:
            boot = pair["bootstrap"]
            out = interval.packet / "incoming"
            target = out / Path(boot["name"]).name
            receipt = out / "BOOTSTRAP_CUSTODY.json"
            if mode == "restore" and receipt.is_file() and target.is_file():
                bookings = sorted(state.glob("BOOTSTRAP_BOOKING_*.json"))
                need(bool(bookings), "restored bytes have no native booking")
                intent = ref(bookings[-1])
                booking = read(intent)
                need(booking["source"] == pair and booking["restorer"] == restorer,
                     "different interrupted bootstrap attempt")
                unit = booking["unit"]
                pin = ref(receipt)
                pid1 = validate_restore(api,unit,pin,boot,pair["bootstrap_sha256"],target,interval.boot)
                result = api["save"](complete,dict(intent=intent,unit=unit,pid1=pid1,receipt=pin,source=boot,exit=0))
                print(json.dumps(result,sort_keys=True),flush=True)
                return
            quote, roster = restore_quote(api,pair,interval,pricer)
            result = quote if mode == "quote" else restore(api,pair,route,restorer,quote,roster,interval)
        print(json.dumps(result,sort_keys=True),flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("quote","restore"))
    run(cli.parse_args().mode)
