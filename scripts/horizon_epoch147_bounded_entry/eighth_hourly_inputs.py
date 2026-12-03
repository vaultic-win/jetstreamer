"""Bind epoch 147's released seventh replay to the signed eighth window."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

import seventh_hourly_inputs as seventh
from successor_inputs import ALIAS, DECODER, DONE, NODE_SHA, PRIVATE, RT, WORKER_SHA
from successor_inputs import exact_file, identity, metadata, need, pin, read, signed_vote

NAME = "eighth-hourly"
PREVIEW = PRIVATE / "anza-147-eighth-source-20261203-v1" / "sealed"
PREVIEW_PIN = pin(PREVIEW / "SUCCESSOR_PREVIEW.json",
                  "a09f6047b66726cae57ef7e2e3420758f82595798d39c3b74007c6a154cf85af")
BASE = RT / "epoch147-eighth-hourly-input-20261203-v1"
PACKET = PRIVATE / BASE.name
RUN = PRIVATE / "epoch147-eighth-hourly-20261203-v1"
PRIOR_RUN = seventh.RUN
PRIOR_CONTROL = PRIOR_RUN.with_name(PRIOR_RUN.name + "-control-v1")
UNIT = seventh.NEXT_UNIT
NEXT_UNIT = UNIT.replace("seventh", "eighth")
TIMER = UNIT.replace("-qualify-", "-guard-").removesuffix(".service") + ".timer"
GUARD = TIMER.removesuffix(".timer") + ".service"
FIRST, BOOT, LAST = seventh.BOOT + 1, seventh.LAST, 63_564_781
BOOT_ACCOUNT = seventh.LAST_ACCOUNT
LAST_ACCOUNT = "5u3U8zuT74HX2NCYNLUrVpwMB7o9KSYGyhMAUz1VzaQE"
BOOT_METADATA = seventh.LAST_METADATA
PRIOR_SOURCE = pin(seventh.BASE / "SOURCE.json",
                   "1ec461be4f13f4d8bd8abcaf992ab9ec88866139fca1e74946bc38a6232c7985")
BOUND_FIELDS = ("ACTOR", "PROFILE", "PREDECESSOR", "PID", "BOOT_ID")


def root_pin(path, mode=0o400):
    info = path.lstat()
    need((info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, 0, mode),
         f"different sealed receipt custody: {path}")
    result = exact_file(path)
    need(identity(path.lstat()) == identity(info), f"sealed receipt changed: {path}")
    return result


def preview():
    """Authenticate both snapshot descriptions, prefixes and finalized vote envelopes."""
    need(root_pin(Path(PREVIEW_PIN["path"])) == PREVIEW_PIN, "different sealed eighth preview")
    document = read(PREVIEW_PIN)
    prior_source = read(PRIOR_SOURCE)
    need(read(document["preceding_source"]) == prior_source
         and document["schema"] == "horizon-147-eighth-hourly-source-preview-v1"
         and (document["epoch"], document["start"], document["terminal"], document["positions"])
         == (147, BOOT + 1, LAST, LAST - BOOT)
         and document["predecessor_closed_and_verified"] is False
         and document["replay_admitted"] is False and document["publication_authorized"] is False
         and exact_file(DECODER["path"]) == DECODER, "different eighth preview scope or native decoder")
    boot, last = document["bootstrap"], document["terminal_source"]
    need((boot["metadata"], boot["prefix"], boot["vote"])
         == (prior_source["terminal_source"], prior_source["terminal_prefix"], prior_source["terminal_vote"]),
         "eighth bootstrap differs from the sealed seventh terminal")
    checks, urls, names = [], [], []
    for row, slot, accounts, generation, size, crc, md5, signers in (
        (boot, BOOT, BOOT_ACCOUNT, "1634786849167887", 3_408_926_378,
         "fT3uXA==", "BvibXrf0rU7qtri6qruhVQ==", 2),
        (last, LAST, LAST_ACCOUNT, "1634786882342634", 3_527_803_029,
         "aXc/qw==", "+Q41lStOKix6AdQs+nda9A==", 1),
    ):
        obj = metadata(row["metadata"], slot, accounts, generation, size)
        prefix = Path(row["prefix"]["path"]).read_bytes()
        vote = signed_vote(row["vote"], slot, signers=signers)
        need((obj["crc32c_hash"], obj["md5_hash"]) == (crc, md5)
             and len(prefix) == 4096 and prefix.startswith(bytes.fromhex("28b52ffd"))
             and sha256(prefix).hexdigest() == row["prefix"]["sha256"]
             and (vote["bank_hash"], vote["last_blockhash"]) == (row["bank_hash"], row["last_blockhash"]),
             f"different authenticated snapshot or vote at {slot}")
        urls.append(obj["storage_url"])
        names.append(Path(obj["name"]).name)
        checks.append(dict(slot=slot, bank=vote["bank_hash"], last_blockhash=vote["last_blockhash"],
                           accounts=accounts, generation=generation))
    catalog = Path(document["catalog"]["path"]).read_bytes()
    need(sha256(catalog).hexdigest() == document["catalog"]["sha256"]
         and catalog.decode().splitlines() == urls and prior_source["checks"][-1] == checks[0],
         "eighth generations are not the adjacent sealed objects")
    return dict(schema="horizon-147-eighth-hourly-authenticated-sources-v1", epoch=147,
                start=BOOT + 1, terminal=LAST, positions=LAST - BOOT, preview=PREVIEW_PIN,
                previous_source=PRIOR_SOURCE, predecessor_unit=UNIT, next_unit=NEXT_UNIT, workspace=str(RUN),
                bootstrap_source=boot["metadata"], terminal_source=last["metadata"],
                bootstrap_vote=boot["vote"], terminal_vote=last["vote"],
                bootstrap_prefix=boot["prefix"], terminal_prefix=last["prefix"], catalog=document["catalog"],
                decoder=DECODER, checks=checks, native_hashes="\n".join(names) + "\n",
                admission_authorized=False, publication_authorized=False)


def system_id(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{32}", value) is not None and int(value, 16) != 0


def validate_grant(actor, profile, permit, guard, sample, timer, boot_id):
    invocation, pid, ticks = (actor[key] for key in ("invocation", "pid", "start_ticks"))
    need(system_id(invocation) and system_id(timer["InvocationID"]) and system_id(boot_id)
         and timer["InvocationID"] != invocation and type(pid) is int and pid > 1
         and type(ticks) is int and ticks > 0
         and actor["unit"] == profile["unit"] == guard["unit"] == UNIT
         and invocation == guard["invocation_id"] == sample["producer_invocation_id"]
         == sample["producer"]["invocation_id"] and pid == sample["producer"]["pid"]
         and sample["producer"]["cgroup"] == "/system.slice/" + UNIT
         and guard["worker_root"] == profile["root"] == str(PRIOR_RUN)
         and guard["receipt_directory"] == str(PRIOR_CONTROL / "guard-receipts")
         and profile["epoch"] == 147 and (profile["first"], profile["last"]) == (FIRST, BOOT)
         and timer == dict(Id=TIMER, InvocationID=timer["InvocationID"], BindsTo=UNIT, ActiveState="active")
         and sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
         and sample["producer_stop_enabled"] is True and sample["trip_reason"] is None
         and permit["schema"] == "horizon-147-guarded-permit-v1" and permit["actor"] == actor
         and permit["production_reservation_current"] is True
         and permit["archive_publication_authorized"] is profile["archive_publication_authorized"] is False,
         "different released seventh-hourly guarded replay")


def binding():
    actor_pin = root_pin(PRIOR_CONTROL / "HELD_OWNER.json")
    profile_pin = root_pin(PRIOR_CONTROL / "PRODUCTION_PROFILE_V1.json", 0o444)
    permit_pin = root_pin(PRIOR_CONTROL / "control-v1/PERMIT.json", 0o444)
    guard_pin = root_pin(PRIOR_CONTROL / "GUARD_PLAN.json")
    accepted = root_pin(PRIOR_CONTROL / "control-v1/GUARD_ACCEPTED.json", 0o444)
    owner, profile, permit, guard = map(read, (actor_pin, profile_pin, permit_pin, guard_pin))
    sample_path = Path(owner["guard_sample"]["path"])
    need(sample_path.parent == PRIOR_CONTROL / "guard-receipts"
         and re.fullmatch(r"sample-[0-9a-f]{32}\.json", sample_path.name), "different seventh guard receipt path")
    sample_pin = root_pin(sample_path, 0o600)
    sample = read(sample_pin)
    actor, timer = owner["actor"], owner["guard_timer"]
    boot_id = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    validate_grant(actor, profile, permit, guard, sample, timer, boot_id)
    need(actor["profile_sha256"] == profile_pin["sha256"] and permit["held_owner"] == actor_pin
         and guard_pin == owner["guard_plan"] and permit["guard_plan_sha256"] == guard_pin["sha256"]
         and sample_pin == owner["guard_sample"] and sample["plan"] == guard_pin["path"]
         and sample["plan_sha256"] == guard_pin["sha256"]
         and sample_pin["sha256"] == permit["guard_sample_sha256"] == accepted["sha256"],
         "seventh permit does not bind the exact profile and no-trip guard receipt")

    booked_path = Path(owner["booking"]["path"])
    need(booked_path.parent == PRIOR_CONTROL and re.fullmatch(r"PRODUCTION_BOOKING_[0-9]+\.json", booked_path.name),
         "different seventh booking path")
    booked_pin = root_pin(booked_path)
    static_qa = root_pin(PRIOR_CONTROL / "PRODUCTION_GUARD_QA_V1.json")
    booked = read(booked_pin)
    need(booked_pin == owner["booking"] and booked["profile"] == profile_pin and booked["unit"] == UNIT
         and booked["guard_qa"] == static_qa and read(static_qa)["profile"] == profile_pin
         and booked["fits"] is True and booked["production_reserved"] is True and booked["resource_credit_bytes"] == 0,
         "seventh grant does not match the guarded reservation")

    prior_bootstrap = root_pin(seventh.BASE / "BOOTSTRAP_ACCEPTED.json")
    prior = read(prior_bootstrap)
    restored = read(prior["restore"])
    file = prior["file"]
    snapshot = Path(restored["destination"])
    mounted = str(ALIAS / snapshot.name)
    need(prior["source"] == PRIOR_SOURCE and prior["predecessor_invocation"] == seventh.PREDECESSOR
         and prior["replay_launch_authorized"] is False and restored["snapshot_slot"] == FIRST - 1
         and restored["file"] == file and snapshot.parent == seventh.PACKET / "intake"
         and profile["argv"].count("--snapshot-archive=" + mounted) == 1
         and profile["mounts"][mounted] == dict(source=str(snapshot),
                                               identity=[file[key] for key in ("device", "inode", "size")]),
         "seventh guarded mount does not match its accepted bootstrap")
    return SimpleNamespace(WINDOW="seventh-hourly", UNIT=UNIT, TIMER=TIMER, GUARD=GUARD, FIRST=FIRST,
                           BOOT=BOOT, BOOT_ACCOUNT=BOOT_ACCOUNT, PRIOR_RUN=PRIOR_RUN,
                           ACTOR=actor_pin, PROFILE=profile_pin, PERMIT=permit_pin, GUARD_PLAN=guard_pin,
                           GUARD_SAMPLE=sample_pin, BOOKING=booked_pin, STATIC_GUARD=static_qa,
                           PRIOR_BOOTSTRAP=prior_bootstrap, BOOT_ID=boot_id,
                           PREDECESSOR=actor["invocation"], PID=actor["pid"], START_TICKS=actor["start_ticks"],
                           TIMER_INVOCATION=timer["InvocationID"])


def __getattr__(name):
    if name in BOUND_FIELDS:
        return getattr(binding(), name)
    raise AttributeError(name)


def source():
    packet = preview()
    bound = binding()
    profile = read(bound.PROFILE)
    node, worker = (exact_file(profile["mounts"][str(ALIAS / name)]["source"])
                    for name in ("jetstreamer-node", "jetstreamer-historical-worker-v1-4-25"))
    prior = read(PRIOR_SOURCE)
    need(node == prior["node"] and worker == prior["worker"]
         and node["sha256"] == NODE_SHA and worker["sha256"] == WORKER_SHA,
         "different qualified seventh replay executables")
    return dict(packet, predecessor=bound.ACTOR, predecessor_invocation=bound.PREDECESSOR,
                predecessor_pid=bound.PID, predecessor_start_ticks=bound.START_TICKS,
                predecessor_boot_id=bound.BOOT_ID, previous_profile=bound.PROFILE, previous_permit=bound.PERMIT,
                previous_bootstrap=bound.PRIOR_BOOTSTRAP, previous_booking=bound.BOOKING,
                previous_guard_qa=bound.STATIC_GUARD, guard_plan=bound.GUARD_PLAN, guard_sample=bound.GUARD_SAMPLE,
                guard_timer_invocation=bound.TIMER_INVOCATION, node=node, worker=worker)


def drain():
    return seventh.drain(binding())


def predecessor_terminal(packet):
    need(packet == source(), "different eighth source packet or seventh release")
    return seventh.predecessor_terminal(packet, binding())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "check", "terminal"))
    action = parser.parse_args().action
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 147 evidence reader")
    if action == "preview":
        result = preview()
    elif action == "check":
        result = source()
    else:
        result = predecessor_terminal(source())
    print(json.dumps(result, sort_keys=True))
