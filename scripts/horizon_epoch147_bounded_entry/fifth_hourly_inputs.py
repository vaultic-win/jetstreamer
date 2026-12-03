"""Bind epoch 147's fourth hourly inputs and the exact fourth-hourly exit."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from successor_inputs import (
    ALIAS, DECODER, DONE, NODE_SHA, PRIVATE, RT, WORKER_SHA, exact_file, identity,
    metadata, need, pin, read, signed_vote,
)
from following_prepare import git, save

NAME = "fifth-hourly"
PREVIEW = PRIVATE / "anza-147-fifth-source-20261203.PJStL1V7"
BASE = RT / "epoch147-fifth-hourly-input-20261203-v1"
PACKET = PRIVATE / BASE.name
RUN = PRIVATE / "epoch147-fifth-hourly-20261203-v1"
PRIOR_RUN = PRIVATE / "epoch147-fourth-hourly-20261202-v1"
PRIOR_CONTROL = PRIOR_RUN.with_name(PRIOR_RUN.name + "-control-v1")
UNIT = "horizon-qualify-147-fourth-hourly-20261202-v1.service"
NEXT_UNIT = "horizon-qualify-147-fifth-hourly-20261203-v1.service"
TIMER = "horizon-guard-147-fourth-hourly-20261202-v1.timer"
GUARD = TIMER.removesuffix(".timer") + ".service"
TIMER_INVOCATION = "8d40e65c180b486c8582f51223e66d6b"
PREDECESSOR = "18369f9e6dd74706acdf65d9052b9a4d"
PID = 1141931
BOOT_ID = "763ea84ca81f4dddad364b1ea2ba36dd"
FIRST, BOOT, LAST = 63_529_678, 63_536_691, 63_543_815
BOOT_ACCOUNT = "H2ADkwwaC2BTnRBGB391MXtcqx2KoSw8iqDXTQFHguoz"
LAST_ACCOUNT = "6zWFRfJkV4MpCGHJ7zNRj1B9aZHamt13837ym7Dkm3ZD"
ACTOR = pin(PRIOR_CONTROL / "HELD_OWNER.json", "6aa78bf2df410a69c4d0920390167269defb149eeb8b823e720fc1656858b5e6")
PROFILE = pin(PRIOR_CONTROL / "PRODUCTION_PROFILE_V1.json", "8fd4e89f188749beeb8b721877f3820a38ff9bb668ae696a87e56e602e305ff8")
PERMIT = pin(PRIOR_CONTROL / "control-v1/PERMIT.json", "9b7ef2e6bee0353fd25c3887a74e1ec3f1d84f029b8e671746d5b5d413f3d28b")
PRIOR_BOOTSTRAP = pin(RT / "epoch147-fourth-hourly-input-20261202-v1/BOOTSTRAP_ACCEPTED.json",
                      "ef5a6adb597d82b9626214ea20570f21e902aa12569ca74c8a9b4335ee3385d3")
BOOT_METADATA = pin(RT / "epoch147-fourth-hourly-preview-20261202-v1/GENERATION_63536691.json",
                    "00141942674d45006cf5409f067ddf86029f581225dba416ecf1e8e505cb1c38")
LAST_METADATA = pin(PREVIEW / "GENERATION_63543815.json",
                    "587554f7ca255c9bfc39909d77ab221c0535a4539386788b6f93f83d65af3bee")
BOOT_VOTE = pin(PRIVATE / "anza-147-fourth-vote-20261202.V9ct30/votes/reference-63536691.json",
                "2432bdead113cdbfab9857a4f27fd248fd8c825088fc86fe9d418cfb2d9c953c")
LAST_VOTE = pin(PREVIEW / "votes/reference-63543815.json",
                "99eda5e7edb0ed35febcf13df4b1d32242f057b86cb98dc742b67b3ec237b534")


SIGNED_PREVIEW = pin(PREVIEW / "FIFTH_WINDOW_PREVIEW.json",
                     "5b4debbe9384ad57eaa0bac97b580d87e445f86d510134eb925eb2730fcdd59d")


def source():
    preview = read(SIGNED_PREVIEW)
    need(preview["schema"] == "anza-147-signed-fifth-window-preview-v1"
         and (preview["epoch"], preview["first"], preview["last"], preview["positions"]) == (147, BOOT + 1, LAST, LAST - BOOT)
         and preview["previous_profile"] == PROFILE and preview["previous_held"] == ACTOR
         and preview["previous_permit"] == PERMIT and preview["bootstrap_metadata"] == BOOT_METADATA
         and preview["terminal_metadata"] == LAST_METADATA and preview["bootstrap_vote"] == BOOT_VOTE
         and preview["terminal_vote"] == LAST_VOTE and preview["predecessor_terminal_verified"] is False
         and preview["admission_authorized"] is False and preview["publication_authorized"] is False,
         "different signed epoch 147 fifth-window preview")
    profile, owner, permit = map(read, (PROFILE, ACTOR, PERMIT))
    actor = owner["actor"]
    guard = read(owner["guard_plan"])
    need(actor["unit"] == guard["unit"] == profile["unit"] == UNIT
         and actor["invocation"] == guard["invocation_id"] == PREDECESSOR and actor["pid"] == PID
         and actor["profile_sha256"] == PROFILE["sha256"] and permit["actor"] == actor
         and permit["held_owner"] == ACTOR and permit["production_reservation_current"] is True
         and permit["archive_publication_authorized"] is False and profile["archive_publication_authorized"] is False
         and permit["guard_plan_sha256"] == owner["guard_plan"]["sha256"]
         and owner["guard_timer"]["Id"] == TIMER and owner["guard_timer"]["InvocationID"] == TIMER_INVOCATION
         and owner["guard_timer"]["BindsTo"] == UNIT and guard["worker_root"] == profile["root"] == str(PRIOR_RUN)
         and profile["epoch"] == 147 and (profile["first"], profile["last"]) == (FIRST, BOOT),
         "different epoch 147 fourth-hourly guarded predecessor")
    prior = read(PRIOR_BOOTSTRAP)
    receipt = read(prior["restore"])
    snapshot = receipt["destination"]
    projected = profile["mounts"][str(ALIAS / Path(snapshot).name)]
    need(receipt["snapshot_slot"] == FIRST - 1 and receipt["file"] == prior["file"]
         and projected["source"] == snapshot and projected["identity"] == [prior["file"][key]
             for key in ("device", "inode", "size")] and not prior["replay_launch_authorized"],
         "different bootstrap for the fourth-hourly replay")
    need(exact_file(DECODER["path"]) == DECODER, "different finalized Vote decoder")
    checks, names = [], []
    for slot, accounts, generation, size, crc, md5, obj, vote in (
        (BOOT, BOOT_ACCOUNT, "1634786840867078", 3_279_534_449, "FW8NGg==", "rJmWy6Cfyb/7qnp/Vb/Otg==", BOOT_METADATA, BOOT_VOTE),
        (LAST, LAST_ACCOUNT, "1634786864315793", 3_107_252_657, "U/rLxw==", "i+y4PqS3VWQRZS1nYtdnOw==", LAST_METADATA, LAST_VOTE),
    ):
        described = metadata(obj, slot, accounts, generation, size)
        need((described["crc32c_hash"], described["md5_hash"]) == (crc, md5), "different GCS snapshot integrity")
        signed = signed_vote(vote, slot)
        names.append(Path(described["name"]).name)
        checks.append(dict(slot=slot, bank=signed["bank_hash"], last_blockhash=signed["last_blockhash"],
                           accounts=accounts, generation=generation))
    need([check["bank"] for check in checks] == preview["bank_hashes"]
         and [check["last_blockhash"] for check in checks] == preview["blockhashes"]
         and exact_file(preview["terminal_prefix"]["path"]) == preview["terminal_prefix"],
         "different fifth-window signed Bank or generation prefix")
    node, worker = (exact_file(profile["mounts"][str(ALIAS / name)]["source"])
                    for name in ("jetstreamer-node", "jetstreamer-historical-worker-v1-4-25"))
    need(node["sha256"] == NODE_SHA and worker["sha256"] == WORKER_SHA, "different qualified replay executables")
    return dict(schema="horizon-147-fifth-hourly-authenticated-sources-v1", epoch=147,
                start=BOOT + 1, terminal=LAST, positions=LAST - BOOT, predecessor=ACTOR,
                predecessor_unit=UNIT, predecessor_invocation=PREDECESSOR, previous_profile=PROFILE,
                previous_permit=PERMIT, previous_bootstrap=PRIOR_BOOTSTRAP, next_unit=NEXT_UNIT, workspace=str(RUN), bootstrap_source=BOOT_METADATA,
                terminal_source=LAST_METADATA, bootstrap_vote=BOOT_VOTE, terminal_vote=LAST_VOTE, decoder=DECODER,
                checks=checks, native_hashes="\n".join(names) + "\n", node=node, worker=worker,
                preview=SIGNED_PREVIEW, admission_authorized=False, publication_authorized=False)


def drain():
    states = {}
    for unit, invocation in ((UNIT, PREDECESSOR), (TIMER, TIMER_INVOCATION), (GUARD, None)):
        fields = "Id,InvocationID,ActiveState,Job,MainPID,ControlPID,ControlGroup"
        result = subprocess.run(["/usr/bin/systemctl", "show", "--all", "-p", fields, unit],
                                capture_output=True, text=True, timeout=15)
        need(result.returncode in (0, 4), "cannot inspect predecessor unit " + unit)
        state = dict(line.split("=", 1) for line in result.stdout.splitlines())
        need(state["Id"] == unit and state["ActiveState"] == "inactive" and not state["Job"]
             and (invocation is None or state["InvocationID"] in ("", invocation)),
             "predecessor unit has not drained: " + unit)
        if unit.endswith(".service"):
            need(state["MainPID"] == state["ControlPID"] == "0" and not state["ControlGroup"]
                 and not Path("/sys/fs/cgroup/system.slice", unit).exists(), "predecessor cgroup still present: " + unit)
        states[unit] = state
    return states


def bootstrap_digest(contents, profile):
    prior = read(PRIOR_BOOTSTRAP)
    file = prior["file"]
    recorded = contents["bootstrap_archive_sha256"]
    if recorded is not None:
        need(recorded == file["sha256"], "different bootstrap digest in the fourth-hourly archive")
        return dict(source="manifest", sha256=recorded)

    # The retained v1.4.25 writer can omit this optional manifest field. Recheck
    # the exact accepted file projected into the already-bound producer's argv.
    receipt = read(prior["restore"])
    snapshot = Path(receipt["destination"])
    mounted = str(ALIAS / snapshot.name)
    pin = dict(path=str(snapshot), sha256=file["sha256"])
    before = snapshot.lstat()
    expected = [file[key] for key in ("device", "inode", "size")]
    need(profile["argv"].count("--snapshot-archive=" + mounted) == 1
         and profile["mounts"][mounted] == dict(source=str(snapshot), identity=expected)
         and receipt["snapshot_slot"] == FIRST - 1 and receipt["file"] == file
         and list(identity(before)[:3]) == expected and before.st_mtime_ns == file["mtime_ns"]
         and exact_file(snapshot) == pin and identity(snapshot.lstat()) == identity(before),
         "the fourth-hourly snapshot does not match the accepted guarded mount")
    return dict(source="guarded-bootstrap-custody", snapshot=pin, receipt=PRIOR_BOOTSTRAP)


def predecessor_terminal(packet):
    need(packet["predecessor"] == ACTOR and packet["predecessor_invocation"] == PREDECESSOR
         and packet["previous_profile"] == PROFILE and packet["previous_permit"] == PERMIT,
         "foreign fourth-hourly predecessor")
    states = drain()
    output = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                                      f"_BOOT_ID={BOOT_ID}", f"UNIT={UNIT}", f"INVOCATION_ID={PREDECESSOR}",
                                      f"MESSAGE_ID={DONE}"], text=True, timeout=20)
    event, = (json.loads(line) for line in output.splitlines())
    need(event["UNIT"] == UNIT and event["INVOCATION_ID"] == PREDECESSOR and event["_BOOT_ID"] == BOOT_ID
         and event["MESSAGE_ID"] == DONE and event["_PID"] == "1" and event["_UID"] == "0"
         and event["__CURSOR"], "different fourth-hourly PID 1 exit")
    boot, _ = packet["checks"]
    need(boot["slot"] == BOOT and boot["accounts"] == BOOT_ACCOUNT, "different fourth-hourly boundary")
    checkpoint = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "cat",
                                          f"_SYSTEMD_UNIT={UNIT}", f"_SYSTEMD_INVOCATION_ID={PREDECESSOR}",
                                          f"_BOOT_ID={BOOT_ID}", f"_PID={PID}",
                                          f"--grep=historical checkpoint slot={BOOT} "], text=True, timeout=30)
    exact = (f"historical checkpoint slot={BOOT} bank_hash={boot['bank']} accounts_hash={BOOT_ACCOUNT} "
             f"last_blockhash={boot['last_blockhash']} ")
    checkpoints = checkpoint.splitlines()
    need(checkpoints and all(exact in line and " complete=true " in line for line in checkpoints),
         "missing invocation-bound terminal Bank")
    path = PRIOR_RUN / "output/epoch-147.diagnostic.jet"
    manifest_path = path.with_suffix(".jet.segment.json")
    profile = read(PROFILE)
    need(profile["argv"].count(f"--horizon-output={path}") == 1, "different retained archive path")
    paths = (path, manifest_path)
    before = [member.lstat() for member in paths]
    need(all((info.st_uid, info.st_gid) == (1001, 1003) and info.st_size > 0 for info in before)
         and not path.with_suffix(".jet.sha256").exists(), "different private archive custody")
    archive, manifest = map(exact_file, paths)
    contents = read(manifest)
    terminal = contents["terminal"]
    need(contents["epoch"] == 147 and contents["schema_version"] == 1 and contents["bootstrap"]["slot"] == FIRST - 1
         and contents["output_slot_start"] == FIRST and contents["output_slot_count"] == BOOT - FIRST + 1
         and contents["runtime"]["runtime_profile"] == "solana-v1.4.25"
         and contents["archive_sha256"] == archive["sha256"] and contents["worker_executable_sha256"] == WORKER_SHA
         and terminal["slot"] == BOOT and terminal["bank_hash"] == boot["bank"]
         and terminal["accounts_hash"] == BOOT_ACCOUNT and terminal["last_blockhash"] == boot["last_blockhash"]
         and terminal["slot_complete"] is True
         and [identity(member.lstat()) for member in paths] == [identity(info) for info in before]
         and drain() == states, "fourth-hourly archive differs from the signed terminal")
    bootstrap = bootstrap_digest(contents, profile)
    need([identity(member.lstat()) for member in paths] == [identity(info) for info in before]
         and drain() == states, "fourth-hourly terminal changed during bootstrap readback")
    return dict(source=packet, pid1=event, checkpoint=checkpoints[-1], archive=archive, manifest=manifest, drained=states,
                bootstrap_digest_evidence=bootstrap, independent_reader_required=True,
                admission_authorized=False, publication_authorized=False)


def seal_terminal(packet):
    path = Path(__file__).resolve()
    repo = path.parents[2]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for member in (path, path.with_name("successor_inputs.py")):
        need(git(repo, "show", f"{revision}:{member.relative_to(repo)}") == member.read_bytes(),
             "unpublished epoch 147 terminal input " + member.name)
    record = predecessor_terminal(packet)
    BASE.mkdir(mode=0o700, exist_ok=True)
    info = BASE.lstat()
    need(BASE.resolve() == BASE and stat.S_ISDIR(info.st_mode) and info.st_uid == 0
         and stat.S_IMODE(info.st_mode) == 0o700 and info.st_dev == Path("/home/sol").stat().st_dev,
         "different epoch 147 terminal workspace")
    return save(BASE / "PREFIX_TERMINAL.json", record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "terminal", "seal-terminal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 147 evidence reader")
    os.umask(0o077)
    packet = source()
    if args.action == "check":
        result = packet
    elif args.action == "terminal":
        result = predecessor_terminal(packet)
    else:
        result = seal_terminal(packet)
    print(json.dumps(result, sort_keys=True))
