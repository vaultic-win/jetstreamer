"""Bind epoch 147's fifth-hourly exit to the signed sixth-window inputs."""

import argparse
from hashlib import sha256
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

NAME = "sixth-hourly"
PREVIEW = PRIVATE / "anza-147-sixth-source-20261203.N8W6TlxO"
BASE = RT / "epoch147-sixth-hourly-input-20261203-v1"
PACKET = PRIVATE / BASE.name
RUN = PRIVATE / "epoch147-sixth-hourly-20261203-v1"
PRIOR_RUN = PRIVATE / "epoch147-fifth-hourly-20261203-v1"
PRIOR_CONTROL = PRIOR_RUN.with_name(PRIOR_RUN.name + "-control-v1")
UNIT = "horizon-qualify-147-fifth-hourly-20261203-v1.service"
NEXT_UNIT = "horizon-qualify-147-sixth-hourly-20261203-v1.service"
TIMER = "horizon-guard-147-fifth-hourly-20261203-v1.timer"
GUARD = TIMER.removesuffix(".timer") + ".service"
TIMER_INVOCATION = "b5441c268ea24197b649ed766c32410b"
PREDECESSOR = "59460dbc95bc42b0a638143fbf5fb1b9"
PID = 1801893
BOOT_ID = "763ea84ca81f4dddad364b1ea2ba36dd"
FIRST, BOOT, LAST = 63_536_692, 63_543_815, 63_550_812
BOOT_ACCOUNT = "6zWFRfJkV4MpCGHJ7zNRj1B9aZHamt13837ym7Dkm3ZD"
LAST_ACCOUNT = "AQrVRm9sZdTLHsnAGresWZAAjcQXpWF5WXsykgpCkfTm"
ACTOR = pin(PRIOR_CONTROL / "HELD_OWNER.json",
            "ea783eab3dd789b2c2b5e1ea08652a54abc7a39efa22898ad3b010bdb86ea78c")
PROFILE = pin(PRIOR_CONTROL / "PRODUCTION_PROFILE_V1.json",
              "b1a2b103833f96753d58edeeacafda86f66378a065accee4bdaaedf4d3eceb12")
PERMIT = pin(PRIOR_CONTROL / "control-v1/PERMIT.json",
             "6225bc1066cf3f9c6298df5e56e304cbc7ff1c20c396b93e1c8a950f39cc26f8")
GUARD_PLAN = pin(PRIOR_CONTROL / "GUARD_PLAN.json",
                 "51e3400c38774e28cb44d080a893cf60a688cde129621fb89bc44506c8cce502")
GUARD_SAMPLE = pin(PRIOR_CONTROL / "guard-receipts/sample-ce606318844840fd9d50647cd56fdee0.json",
                   "81a7ce26e10e5f6c0b8c020058e740619f84eb4ba6d2e2f06db12fb72ed2b344")
PRIOR_BOOTSTRAP = pin(RT / "epoch147-fifth-hourly-input-20261203-v1/BOOTSTRAP_ACCEPTED.json",
                      "607e41e7ed4fe82b4cfa054319a5e363dcfb543b70881e8b3bdb9e60bbe9c70c")
PRIOR_PREVIEW = PRIVATE / "anza-147-fifth-source-20261203.PJStL1V7"
BOOT_METADATA = pin(PRIOR_PREVIEW / "GENERATION_63543815.json",
                    "587554f7ca255c9bfc39909d77ab221c0535a4539386788b6f93f83d65af3bee")
LAST_METADATA = pin(PREVIEW / "GENERATION_63550812.json",
                    "38769c3f0d28b8e78781ce2493ca773e3bdcb87f7603faa1f137c98c729fc66f")
BOOT_VOTE = pin(PRIOR_PREVIEW / "votes/reference-63543815.json",
                "99eda5e7edb0ed35febcf13df4b1d32242f057b86cb98dc742b67b3ec237b534")
LAST_VOTE = pin(PREVIEW / "votes/reference-63550812.json",
                "aebc3252a6f0bc3d7ffd3247ce1e53334375426252cbf8520df4a1ce5b2ddcb6")
CATALOG = pin(PREVIEW / "CONTINUATION_VERSIONS.txt",
              "fad7a95787943eda561d70447d570a41171f8e3cce00f57fdb222eb429827a94")
PREFIXES = PRIVATE / "anza-147-sixth-range.YEEJpETM"
BOOT_PREFIX = pin(PREFIXES / "PREFIX_63543815.bin",
                  "ac4b7d92bb421e6d7d4dd82eb4082ca1411371fe57c4c5759a7adfce90abdb58")
LAST_PREFIX = pin(PREFIXES / "PREFIX_63550812.bin",
                  "923e41452a489d990f014e73e4c2f83bfb59a3ff96cdf22aa077b05beb4b342a")


def source():
    profile, owner, permit = map(read, (PROFILE, ACTOR, PERMIT))
    actor = owner["actor"]
    need(owner["guard_plan"] == GUARD_PLAN and owner["guard_sample"] == GUARD_SAMPLE,
         "different epoch 147 guard and initial sample")
    guard, sample = map(read, (GUARD_PLAN, GUARD_SAMPLE))
    need(actor["unit"] == guard["unit"] == profile["unit"] == UNIT
         and actor["invocation"] == guard["invocation_id"] == PREDECESSOR and actor["pid"] == PID
         and actor["profile_sha256"] == PROFILE["sha256"] and permit["actor"] == actor
         and permit["held_owner"] == ACTOR and permit["production_reservation_current"] is True
         and permit["archive_publication_authorized"] is False and profile["archive_publication_authorized"] is False
         and permit["guard_plan_sha256"] == owner["guard_plan"]["sha256"]
         and owner["guard_timer"]["Id"] == TIMER and owner["guard_timer"]["InvocationID"] == TIMER_INVOCATION
         and owner["guard_timer"]["BindsTo"] == UNIT and guard["worker_root"] == profile["root"] == str(PRIOR_RUN)
         and profile["epoch"] == 147 and (profile["first"], profile["last"]) == (FIRST, BOOT)
         and sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
         and sample["producer_stop_enabled"] is True and sample["trip_reason"] is None
         and sample["plan"] == GUARD_PLAN["path"] and sample["plan_sha256"] == GUARD_PLAN["sha256"]
         and sample["producer_invocation_id"] == sample["producer"]["invocation_id"] == PREDECESSOR
         and sample["producer"]["pid"] == PID and sample["producer"]["cgroup"] == "/system.slice/" + UNIT,
         "different epoch 147 fifth-hourly guarded predecessor")
    prior = read(PRIOR_BOOTSTRAP)
    receipt = read(prior["restore"])
    snapshot = receipt["destination"]
    projected = profile["mounts"][str(ALIAS / Path(snapshot).name)]
    need(receipt["snapshot_slot"] == FIRST - 1 and receipt["file"] == prior["file"]
         and projected["source"] == snapshot and projected["identity"] == [prior["file"][key]
             for key in ("device", "inode", "size")] and not prior["replay_launch_authorized"],
         "different bootstrap for the fifth-hourly replay")
    need(exact_file(DECODER["path"]) == DECODER, "different finalized Vote decoder")
    checks, names, urls = [], [], []
    for slot, accounts, generation, size, crc, md5, obj, vote, prefix, signers in (
        (BOOT, BOOT_ACCOUNT, "1634786864315793", 3_107_252_657, "U/rLxw==", "i+y4PqS3VWQRZS1nYtdnOw==",
         BOOT_METADATA, BOOT_VOTE, BOOT_PREFIX, 1),
        (LAST, LAST_ACCOUNT, "1634786844864623", 3_397_605_977, "MjNLTg==", "JhWvf6xCarjiY5JSTBWCnQ==",
         LAST_METADATA, LAST_VOTE, LAST_PREFIX, 2),
    ):
        described = metadata(obj, slot, accounts, generation, size)
        need((described["crc32c_hash"], described["md5_hash"]) == (crc, md5), "different GCS snapshot integrity")
        need(exact_file(prefix["path"]) == prefix and Path(prefix["path"]).stat().st_size == 4096,
             "different authenticated snapshot prefix")
        signed = signed_vote(vote, slot, signers=signers)
        names.append(Path(described["name"]).name)
        urls.append(described["storage_url"])
        checks.append(dict(slot=slot, bank=signed["bank_hash"], last_blockhash=signed["last_blockhash"],
                           accounts=accounts, generation=generation))
    catalog = Path(CATALOG["path"]).read_bytes()
    need(exact_file(CATALOG["path"]) == CATALOG and sha256(catalog).hexdigest() == CATALOG["sha256"]
         and catalog.decode().splitlines()[:2] == urls,
         "sixth-window snapshot generations are not the adjacent reviewed objects")
    node, worker = (exact_file(profile["mounts"][str(ALIAS / name)]["source"])
                    for name in ("jetstreamer-node", "jetstreamer-historical-worker-v1-4-25"))
    need(node["sha256"] == NODE_SHA and worker["sha256"] == WORKER_SHA, "different qualified replay executables")
    return dict(schema="horizon-147-sixth-hourly-authenticated-sources-v1", epoch=147,
                start=BOOT + 1, terminal=LAST, positions=LAST - BOOT, predecessor=ACTOR,
                predecessor_unit=UNIT, predecessor_invocation=PREDECESSOR, previous_profile=PROFILE,
                previous_permit=PERMIT, previous_bootstrap=PRIOR_BOOTSTRAP, next_unit=NEXT_UNIT, workspace=str(RUN), bootstrap_source=BOOT_METADATA,
                terminal_source=LAST_METADATA, bootstrap_vote=BOOT_VOTE, terminal_vote=LAST_VOTE, decoder=DECODER,
                checks=checks, native_hashes="\n".join(names) + "\n", node=node, worker=worker,
                guard_plan=GUARD_PLAN, guard_sample=GUARD_SAMPLE, catalog=CATALOG,
                bootstrap_prefix=BOOT_PREFIX, terminal_prefix=LAST_PREFIX,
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
        need(recorded == file["sha256"], "different bootstrap digest in the fifth-hourly archive")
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
         "the fifth-hourly snapshot does not match the accepted guarded mount")
    return dict(source="guarded-bootstrap-custody", snapshot=pin, receipt=PRIOR_BOOTSTRAP)


def predecessor_terminal(packet):
    need(packet["predecessor"] == ACTOR and packet["predecessor_invocation"] == PREDECESSOR
         and packet["previous_profile"] == PROFILE and packet["previous_permit"] == PERMIT
         and packet["guard_plan"] == GUARD_PLAN and packet["guard_sample"] == GUARD_SAMPLE,
         "foreign fifth-hourly predecessor")
    states = drain()
    output = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                                      f"_BOOT_ID={BOOT_ID}", f"UNIT={UNIT}", f"INVOCATION_ID={PREDECESSOR}",
                                      f"MESSAGE_ID={DONE}"], text=True, timeout=20)
    event, = (json.loads(line) for line in output.splitlines())
    need(event["UNIT"] == UNIT and event["INVOCATION_ID"] == PREDECESSOR and event["_BOOT_ID"] == BOOT_ID
         and event["MESSAGE_ID"] == DONE and event["_PID"] == "1" and event["_UID"] == "0"
         and event["__CURSOR"], "different fifth-hourly PID 1 exit")
    boot, _ = packet["checks"]
    need(boot["slot"] == BOOT and boot["accounts"] == BOOT_ACCOUNT, "different fifth-hourly boundary")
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
         and drain() == states, "fifth-hourly archive differs from the signed terminal")
    bootstrap = bootstrap_digest(contents, profile)
    need([identity(member.lstat()) for member in paths] == [identity(info) for info in before]
         and drain() == states, "fifth-hourly terminal changed during bootstrap readback")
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
