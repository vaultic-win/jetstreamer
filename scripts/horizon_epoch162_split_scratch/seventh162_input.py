"""Book and reconcile the two exact seventh-interval epoch 162 snapshot reads."""

import argparse
import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import time

HOME = Path("/home/sol/.jetstreamer-private")
RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
INPUT = HOME / "epoch162-seventh-input-20261129.KfbCgcNa"
STATE = RUNTIME / "epoch162-seventh-input-20261129-v1"
PACKAGE = STATE / "input-operator-v2"
STREAM = STATE / "stream-v1"
ALIAS = "/run/horizon-162-seventh-stream-v1"
COMMON = RUNTIME / "epoch169-from-73279774-20261129-v1/input-operator-v2/stage.py"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
PHASE_TIMEOUT = {"terminal": 360, "bootstrap": 720}
OUTPUT_DIR = {"terminal": "bank", "bootstrap": "incoming"}
RECEIPT_NAME = {"terminal": "TERMINAL_BANK_WITNESS.json", "bootstrap": "BOOTSTRAP_CUSTODY.json"}


def common():
    with COMMON.open("rb") as script:
        if file_digest(script, "sha256").hexdigest() != "753af6543aaf74981dbd7787330ae03905789cde61b1af70ca36feeca669e9fa":
            raise ValueError("different common input pricing")
    return runpy.run_path(str(COMMON))


def inputs(api):
    fixed, need = api["fixed"], api["need"]
    pair_ref = {"path": str(INPUT / "CHECKPOINT_PAIR.json"),
                "sha256": "2cbffb322af7856dd620d9284d90519ea8d12039d984390fc2c75fcc49b836c4"}
    pair = api["read"](pair_ref)
    end = api["read"](pair["predecessor_custody"])
    held = api["read"](end["held"])
    previous = api["read"](pair["prior_native_bank"])
    stream = api["package"](STREAM)
    need(stream["sha256"] == "95e3f99314f6560b19f1820dd947f95bc91812983d8111fc288f094022edf2e1",
         "different terminal stream package")
    need((pair["epoch"], pair["first"], pair["last"], pair["positions"]) ==
         (162, 70025975, 70032960, 6986)
         and end["private_checkpoint_matched"] and not end["canonical_writes"]
         and held["producer_invocation_id"] == pair["sixth_iid"] and pair["bootstrap"] == previous["source"]
         and fixed(STREAM / "GENERATION_70032960.json", "7d880a102b0cf6d0f6ab542b2013b06dcb339cb30e455698e72a2c965034e229") == pair["terminal"],
         "different seventh interval or bootstrap provenance")
    creds = fixed(HOME / "epoch162-second-hourly-20261128-v1/BOOTSTRAP_CUSTODY.json",
                  "d4b8475ba06485a5123df5b88f37e00ad76fb106a0b23be484a127aa58f97b16")
    need(api["ref"](Path(creds["gcloud_bin"]))["sha256"] == creds["gcloud_bin_sha256"]
         and api["ref"](api["RESTORE"])["sha256"] == "38a2b4bf9d3e854694e114caaf04ca92599dc131ce2db4d407962c190d7c325a",
         "different authorized GCS restore route")
    return pair_ref, pair, previous, creds, stream


def profile(api, phase, pair, witness, creds, room):
    selected = api["profile"](phase, pair, creds, witness, room)
    folder = INPUT / OUTPUT_DIR[phase]
    result = folder / RECEIPT_NAME[phase]
    selected["folder"], selected["result"] = str(folder), str(result)
    selected["properties"] = [
        p for p in selected["properties"]
        if not p.startswith(("BindReadOnlyPaths=", "ReadWritePaths=", "RuntimeMaxSec="))
    ] + [f"ReadWritePaths={folder} /home/sol/.config/gcloud",
         f"RuntimeMaxSec={PHASE_TIMEOUT[phase]}s"]
    if phase == "terminal":
        selected["properties"].append(f"BindReadOnlyPaths={STREAM}:{ALIAS}")
        selected["command"] = [api["BUNDLED"], "-IB", f"{ALIAS}/read_terminal.py"]
    else:
        pin = pair["bootstrap"]
        destination = folder / Path(pin["name"]).name
        selected["command"] = [
            "/usr/bin/python3", "-IB", str(api["RESTORE"]),
            "--gcloud-bin", creds["gcloud_bin"], "--gcloud-account", creds["gcloud_account"],
            "--billing-project", creds["billing_project"], "--versioned-uri", pin["storage_url"],
            "--destination", str(destination), "--expected-size", str(pin["size"]),
            "--expected-crc32c", pin["crc32c_hash"], "--expected-md5", pin["md5_hash"],
            "--expected-sha256", witness["raw_archive_readback"]["sha256"],
            "--receipt", str(result), "--filesystem", "/home/sol",
            "--minimum-free-bytes", str(room["protected_floor"] + (128 << 20)),
        ]
    return selected



def serial_room(api, roster, room, memory, iid):
    """A capped phase can occupy part of the existing idle 162 producer loan."""
    if room["ram_after_other_bookings"] >= memory:
        return room, None

    loan = roster["prospective_162_interval_two"]
    effective = roster["base_169"]["native"]["fourth162_effective_cap"]
    closed = roster["sixth_162_accounting"]
    actors = roster["base_169"]["observed_actors"]
    scope = api["read"](api["read"](closed["enrollment"])["interface"])["scope"]
    compact = api["read"](scope)["kernel_qualification"]
    api["need"](
        roster["fits"] and roster["realized_162_ram"] == 0
        and loan["producer_and_guard_already_charged"] is True
        and not loan["live_owner_admitted"] and loan["additional_compute"] == 0
        and loan["donor"] == roster["donor"] and effective["selected"]
        and effective["qualification"] == compact
        and effective["producer_max"] == 54 << 30 and effective["guard_max"] == 1 << 30
        and effective["donor_ram"] == 63 << 30 and effective["replaced_reserved_bytes"] == 8 << 30
        and effective["resource_credit_bytes"] == 0 and not roster["resource_credit_bytes"]
        and closed["phase"] == "terminal" and closed["owner"]["invocation_id"] == iid
        and closed["additional_ram"] == 0 and not closed["owner"]["unit"]["ControlGroup"]
        and not any(actor["epoch"] in (162, 166) for actor in actors)
        and 0 < memory <= 768 << 20
        and room["ram_after_other_bookings"] + effective["producer_max"] >= memory,
        "the exclusive, still-charged epoch 162 producer loan is unavailable",
    )
    # Keep every sibling charge and the guard's reservation. The adjustment is
    # usable only by this one bounded phase under the existing operation lock.
    return dict(room, ram_after_other_bookings=memory), dict(
        idle_producer_ram_bytes=effective["producer_max"], borrowed_bytes=memory,
        continuing_guard_ram_bytes=effective["guard_max"], donor=loan["donor"],
        prior_invocation=iid, ordinary_ram_margin=room["ram_after_other_bookings"],
        exclusive_until_exit=True, resource_credit_bytes=0)


def complete(api, phase, intent, pair, previous):
    need, read, ref = api["need"], api["read"], api["ref"]
    record = read(intent)
    event = api["successful"](record["unit"])
    pin = pair[phase]
    result = ref(INPUT / OUTPUT_DIR[phase] / RECEIPT_NAME[phase])
    w = read(result)
    if phase == "terminal":
        bank, raw = w["bank"], w["raw_archive_readback"]
        need(w["invocation_id"] == event["INVOCATION_ID"] and w["source"] == pin
             and bank["slot"] == pair["last"] and bank["epoch"] == 162
             and bank["tick_height"] == bank["max_tick_height"] and bank["slot_complete"]
             and raw["bytes"] == pin["size"] and not w["payload_stored"]
             and all(raw[k] == pin[k] for k in ("md5_hash", "crc32c_hash")),
             "terminal witness differs from the authorized generation")
    else:
        destination = INPUT / OUTPUT_DIR[phase] / Path(pin["name"]).name
        st = destination.lstat()
        raw = w["file"]
        need(w["destination"] == str(destination) and destination.resolve(strict=True) == destination
             and stat.S_ISREG(st.st_mode) and st.st_nlink == 1
             and (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_uid) ==
             tuple(raw[k] for k in ("device", "inode", "size", "mtime_ns", "uid"))
             and w["generation"] == int(pin["generation"]) and w["versioned_uri"] == pin["storage_url"]
             and not w["r2_mutations"] and not w["remote_mutations"]
             and raw["size"] == pin["size"] and raw["crc32c_base64"] == pin["crc32c_hash"]
             and raw["md5_base64"] == pin["md5_hash"]
             and raw["sha256"] == previous["raw_archive_readback"]["sha256"],
             "bootstrap custody differs from the independent witness")
    return api["save"](STATE / f"{phase.upper()}_READ_COMPLETE.json",
                       dict(intent=intent, unit=record["unit"], pid1=event,
                            receipt=result, source=pin, exit=0))


def book(api, action):
    need, read, ref, save = (api[k] for k in ("need", "read", "ref", "save"))
    package = api["package"](PACKAGE)
    pair_ref, pair, previous, creds, stream = inputs(api)
    if action == "validate":
        return dict(package=package, pair=pair_ref, terminal_stream=stream, transfers_started=False)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if action != "quote":
            completed = STATE / f"{action.upper()}_READ_COMPLETE.json"
            if completed.exists():
                receipt = ref(completed)
                return complete(api, action, read(receipt)["intent"], pair, previous)
            for attempt in sorted(STATE.glob(f"{action.upper()}_INTENT_*.json"), reverse=True):
                intent = ref(attempt)
                unit = read(intent)["unit"]
                state = subprocess.check_output(["systemctl", "show", unit, "-p", "ActiveState", "--value"], text=True).strip()
                need(state in ("inactive", "failed"), "same input phase is still running")
                evidence = subprocess.check_output(["journalctl", "-q", "--no-pager", "-o", "cat",
                    "_PID=1", "_UID=0", "UNIT="+unit, "MESSAGE_ID="+api["SUCCESS"]])
                if evidence.strip():
                    return complete(api, action, intent, pair, previous)
        _, custody169, _, _ = api["inputs"]()
        roster, room = api["funding"](custody169)
        closed = roster["sixth_162_accounting"]
        need(closed["phase"] == "terminal" and closed["owner"]["invocation_id"] == pair["sixth_iid"],
             "different drained predecessor in the live roster")
        versions = {}
        borrowed = {}
        for key in PHASE_TIMEOUT:
            ordinary = profile(api, key, pair, previous, creds, room)
            adjusted, loan = (serial_room(api, roster, room, ordinary["memory_max"], pair["sixth_iid"])
                              if action == key else (room, None))
            versions[key] = profile(api, key, pair, previous, creds, adjusted)
            borrowed[key] = loan
        stamp = str(time.time_ns())
        quote = save(STATE / f"SEVENTH_INPUT_FIT_{stamp}.json", dict(
            package=package, pair=pair_ref, stream=stream, roster_fits=roster["fits"], room=room, borrowed=borrowed,
            roster=save(STATE / f"INPUT_ROSTER_{stamp}.json", roster),
            profiles={key: {name: phase[name] for name in ("peak_home", "cpu_micros", "memory_max", "margin", "within_limits")}
                      for key, phase in versions.items()}))
        print(json.dumps(dict(quote=quote, fit=roster["fits"], margin={k:v["margin"] for k,v in versions.items()})), flush=True)
        if action == "quote":
            return quote
        p = versions[action]
        need(roster["fits"] and p["within_limits"], "input phase does not fit the current full roster")
        timer = read(room["fleet"])["sole_next_timer"]
        due = subprocess.check_output(["systemctl", "show", timer, "-p", "NextElapseUSecRealtime", "--value"], text=True).strip()
        deadline = int(subprocess.check_output(["date", "-u", "-d", due, "+%s"], text=True))
        need(deadline - time.time() > PHASE_TIMEOUT[action] + 90, "input window overlaps the scheduled observer")
        folder = Path(p["folder"])
        folder.mkdir(mode=0o700, exist_ok=True)
        m = folder.lstat()
        need(stat.S_ISDIR(m.st_mode) and not m.st_mode & 0o077, "bad input directory")
        os.chown(folder, 1001, 1003)
        need(not os.path.lexists(p["result"]), "unbound input receipt requires recovery")
        unit = f"jetstreamer-162-seventh-{action}-{stamp}.service"
        intent = save(STATE / f"{action.upper()}_INTENT_{stamp}.json", dict(
            unit=unit, quote=quote, source=pair[action], properties=p["properties"],
            seal=package, serial_162_loan=borrowed[action], exclusive_lock_through_exit=True))
        env = {"CLOUDSDK_CONFIG": "/home/sol/.config/gcloud", "CLOUDSDK_CORE_DISABLE_PROMPTS": "1",
               "CLOUDSDK_CORE_DISABLE_FILE_LOGGING": "true", "CLOUDSDK_STORAGE_PROCESS_COUNT": "1",
               "CLOUDSDK_STORAGE_THREAD_COUNT": "1", "CLOUDSDK_STORAGE_SLICED_OBJECT_DOWNLOAD_THRESHOLD": "0"}
        subprocess.run(["systemd-run", "--quiet", "--wait", "--service-type=exec", "--unit="+unit,
            *["--property="+value for value in p["properties"]],
            *["--setenv="+key+"="+value for key,value in env.items()], "--", *p["command"]], check=True)
        return complete(api, action, intent, pair, previous)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("validate", "quote", "terminal", "bootstrap"))
    args = parser.parse_args()
    if os.geteuid() != 0 or not __debug__ or Path(__file__).resolve() != PACKAGE / "seventh162_input.py":
        raise ValueError("use the sealed root input operator")
    os.umask(0o077)
    print(json.dumps(book(common(), args.action)), flush=True)
