"""Bind epoch 147's fourth hourly inputs and the exact third-hourly exit."""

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

NAME = "fourth-hourly"
PREVIEW = RT / "epoch147-fourth-hourly-preview-20261202-v1"
BASE = RT / "epoch147-fourth-hourly-input-20261202-v1"
PACKET = PRIVATE / BASE.name
RUN = PRIVATE / "epoch147-fourth-hourly-20261202-v1"
PRIOR_RUN = PRIVATE / "epoch147-third-hourly-20261202-v1"
PRIOR_CONTROL = PRIOR_RUN.with_name(PRIOR_RUN.name + "-control-v1")
UNIT = "horizon-qualify-147-third-hourly-20261202-v1.service"
NEXT_UNIT = "horizon-qualify-147-fourth-hourly-20261202-v1.service"
TIMER = "horizon-guard-147-third-hourly-20261202-v1.timer"
GUARD = TIMER.removesuffix(".timer") + ".service"
TIMER_INVOCATION = "22a0e59d7f2a4acea3848aaabf4f0316"
PREDECESSOR = "5478f8d96b204de3a233217b84a00007"
PID = 338887
BOOT_ID = "763ea84ca81f4dddad364b1ea2ba36dd"
FIRST, BOOT, LAST = 63_522_672, 63_529_677, 63_536_691
BOOT_ACCOUNT = "8wtHERHZiJD3ywBZKKmaUhWecbtnt2nqMgraGdTxeCcf"
LAST_ACCOUNT = "H2ADkwwaC2BTnRBGB391MXtcqx2KoSw8iqDXTQFHguoz"
ACTOR = pin(PRIOR_CONTROL / "HELD_OWNER.json", "21035226b57467d3e713260766c28725f678615841ed1ea7e8fc619b9361991b")
PROFILE = pin(PRIOR_CONTROL / "PRODUCTION_PROFILE_V1.json", "6d893feea9f471271f1b8a6fb9a57081a7d7be3b6a4ab33cc58a3f98da9e6579")
PERMIT = pin(PRIOR_CONTROL / "control-v1/PERMIT.json", "5b87f2f7f6b7e56de3d24f9fd6572dab1248384a839d7141f1681bc571473a84")
PRIOR_BOOTSTRAP = pin(RT / "epoch147-third-hourly-input-20261202-v1/BOOTSTRAP_ACCEPTED.json",
                      "0413ab084a5d75b2478f377e9b105ec39c68f4bc764e427d410870dba4747a2a")
BOOT_METADATA = pin(RT / "epoch147-third-hourly-preview-20261202-v1/GENERATION_63529677.json",
                    "383023a78ee596e353626c7afba4cc543fc14be0124fd589fe9502cf9525a5bf")
LAST_METADATA = pin(PREVIEW / "GENERATION_63536691.json",
                    "00141942674d45006cf5409f067ddf86029f581225dba416ecf1e8e505cb1c38")
BOOT_VOTE = pin(PRIVATE / "anza-147-third-preview.eohdAs75/votes/reference-63529677.json",
                "9eaeac825629af42f6f0051a3d7ffdd69afbbcd1f4ec5336fdc91d74a37d5aee")
LAST_VOTE = pin(PRIVATE / "anza-147-fourth-vote-20261202.V9ct30/votes/reference-63536691.json",
                "2432bdead113cdbfab9857a4f27fd248fd8c825088fc86fe9d418cfb2d9c953c")


def source():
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
         "different epoch 147 third-hourly guarded predecessor")
    prior = read(PRIOR_BOOTSTRAP)
    receipt = read(prior["restore"])
    snapshot = receipt["destination"]
    projected = profile["mounts"][str(ALIAS / Path(snapshot).name)]
    need(receipt["snapshot_slot"] == FIRST - 1 and receipt["file"] == prior["file"]
         and projected["source"] == snapshot and projected["identity"] == [prior["file"][key]
             for key in ("device", "inode", "size")] and not prior["replay_launch_authorized"],
         "different bootstrap for the third-hourly replay")
    need(exact_file(DECODER["path"]) == DECODER, "different finalized Vote decoder")
    checks, names = [], []
    for slot, accounts, generation, size, crc, md5, obj, vote in (
        (BOOT, BOOT_ACCOUNT, "1634786835808562", 2_913_936_058, "yrLP4g==", "yW97hJN066N+wfwU0u6z3w==", BOOT_METADATA, BOOT_VOTE),
        (LAST, LAST_ACCOUNT, "1634786840867078", 3_279_534_449, "FW8NGg==", "rJmWy6Cfyb/7qnp/Vb/Otg==", LAST_METADATA, LAST_VOTE),
    ):
        described = metadata(obj, slot, accounts, generation, size)
        need((described["crc32c_hash"], described["md5_hash"]) == (crc, md5), "different GCS snapshot integrity")
        signed = signed_vote(vote, slot)
        names.append(Path(described["name"]).name)
        checks.append(dict(slot=slot, bank=signed["bank_hash"], last_blockhash=signed["last_blockhash"],
                           accounts=accounts, generation=generation))
    node, worker = (exact_file(profile["mounts"][str(ALIAS / name)]["source"])
                    for name in ("jetstreamer-node", "jetstreamer-historical-worker-v1-4-25"))
    need(node["sha256"] == NODE_SHA and worker["sha256"] == WORKER_SHA, "different qualified replay executables")
    return dict(schema="horizon-147-fourth-hourly-authenticated-sources-v1", epoch=147,
                start=BOOT + 1, terminal=LAST, positions=LAST - BOOT, predecessor=ACTOR,
                predecessor_unit=UNIT, predecessor_invocation=PREDECESSOR, previous_profile=PROFILE,
                previous_permit=PERMIT, previous_bootstrap=PRIOR_BOOTSTRAP, next_unit=NEXT_UNIT, workspace=str(RUN), bootstrap_source=BOOT_METADATA,
                terminal_source=LAST_METADATA, bootstrap_vote=BOOT_VOTE, terminal_vote=LAST_VOTE, decoder=DECODER,
                checks=checks, native_hashes="\n".join(names) + "\n", node=node, worker=worker,
                admission_authorized=False, publication_authorized=False)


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
        need(recorded == file["sha256"], "different bootstrap digest in the third-hourly archive")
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
         "the third-hourly snapshot does not match the accepted guarded mount")
    return dict(source="guarded-bootstrap-custody", snapshot=pin, receipt=PRIOR_BOOTSTRAP)


def predecessor_terminal(packet):
    need(packet["predecessor"] == ACTOR and packet["predecessor_invocation"] == PREDECESSOR
         and packet["previous_profile"] == PROFILE, "foreign third-hourly predecessor")
    states = drain()
    output = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                                      f"_BOOT_ID={BOOT_ID}", f"UNIT={UNIT}", f"INVOCATION_ID={PREDECESSOR}",
                                      f"MESSAGE_ID={DONE}"], text=True, timeout=20)
    event, = (json.loads(line) for line in output.splitlines())
    need(event["UNIT"] == UNIT and event["INVOCATION_ID"] == PREDECESSOR and event["_BOOT_ID"] == BOOT_ID
         and event["MESSAGE_ID"] == DONE and event["_PID"] == "1" and event["_UID"] == "0"
         and event["__CURSOR"], "different third-hourly PID 1 exit")
    boot, _ = packet["checks"]
    need(boot["slot"] == BOOT and boot["accounts"] == BOOT_ACCOUNT, "different third-hourly boundary")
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
         and drain() == states, "third-hourly archive differs from the signed terminal")
    bootstrap = bootstrap_digest(contents, profile)
    need([identity(member.lstat()) for member in paths] == [identity(info) for info in before]
         and drain() == states, "third-hourly terminal changed during bootstrap readback")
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
