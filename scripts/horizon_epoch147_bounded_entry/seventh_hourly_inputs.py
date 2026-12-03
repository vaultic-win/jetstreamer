"""Bind epoch 147's sixth-hourly exit to the signed seventh-window inputs."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import stat
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

from successor_inputs import (
    ALIAS, DECODER, DONE, NODE_SHA, PRIVATE, RT, WORKER_SHA, exact_file, identity,
    metadata, need, pin, read, signed_vote,
)
from following_prepare import git, save

NAME = "seventh-hourly"
PREVIEW = PRIVATE / "anza-147-seventh-source-20261203-v1"
BASE = RT / "epoch147-seventh-hourly-input-20261203-v1"
PACKET = PRIVATE / BASE.name
RUN = PRIVATE / "epoch147-seventh-hourly-20261203-v1"
PRIOR_RUN = PRIVATE / "epoch147-sixth-hourly-20261203-v1"
PRIOR_CONTROL = PRIOR_RUN.with_name(PRIOR_RUN.name + "-control-v1")
UNIT = "horizon-qualify-147-sixth-hourly-20261203-v1.service"
NEXT_UNIT = "horizon-qualify-147-seventh-hourly-20261203-v1.service"
TIMER = "horizon-guard-147-sixth-hourly-20261203-v1.timer"
GUARD = TIMER.removesuffix(".timer") + ".service"
TIMER_INVOCATION = "7d070cb2ad6a4093aa3abea7482ceebb"
PREDECESSOR = "754171f5b2534689b509c7cd00b90cdd"
PID = 2642468
BOOT_ID = "763ea84ca81f4dddad364b1ea2ba36dd"
FIRST, BOOT, LAST = 63_543_816, 63_550_812, 63_557_560
BOOT_ACCOUNT = "AQrVRm9sZdTLHsnAGresWZAAjcQXpWF5WXsykgpCkfTm"
LAST_ACCOUNT = "GGR3LLkq5kkYWCxYMBthhfn8M9puhEfCfiZA5VqxVeLd"
ACTOR = pin(PRIOR_CONTROL / "HELD_OWNER.json",
            "9dad6aaa3418721aa31ad40e26a1b4cfc59e3bebcea34eef1ac10eaa9604898c")
PROFILE = pin(PRIOR_CONTROL / "PRODUCTION_PROFILE_V1.json",
              "1f14c1d4b37c5667b20db93b92a27a13644e59519422f5cee98968312088aebe")
PERMIT = pin(PRIOR_CONTROL / "control-v1/PERMIT.json",
             "04ca13ad32c54dc73b24fed071a9f7952603f3672b660d96acc707ca334203da")
GUARD_PLAN = pin(PRIOR_CONTROL / "GUARD_PLAN.json",
                 "a36045b16313a8ddb08b3ddce8575b1133004a33b7ba2b89831597733bc705ab")
GUARD_SAMPLE = pin(PRIOR_CONTROL / "guard-receipts/sample-012ede18c987471cbe2de24e438ddd11.json",
                   "25366563f67e9805d65b380552b4f66d6df7fb60e20afb45ec812c1ebf41e754")
PRIOR_BOOTSTRAP = pin(RT / "epoch147-sixth-hourly-input-20261203-v1/BOOTSTRAP_ACCEPTED.json",
                      "19f41588f1c926fa157858be576b9847ce8728a58a5d998a035e780dd8cd49dc")
PRIOR_PREVIEW = PRIVATE / "anza-147-sixth-source-20261203.N8W6TlxO"
BOOT_METADATA = pin(PRIOR_PREVIEW / "GENERATION_63550812.json",
                    "38769c3f0d28b8e78781ce2493ca773e3bdcb87f7603faa1f137c98c729fc66f")
LAST_METADATA = pin(PREVIEW / "GENERATION_63557560.json",
                    "72ca5a150e67c2b892a6b5c7b228a08276577eaefc002d432332921bb33b0f44")
BOOT_VOTE = pin(PRIOR_PREVIEW / "votes/reference-63550812.json",
                "aebc3252a6f0bc3d7ffd3247ce1e53334375426252cbf8520df4a1ce5b2ddcb6")
LAST_VOTE = pin(PREVIEW / "votes/reference-63557560.json",
                "938d07e14729ec48d70a6b0d6b9dbd7fd29c8b1d51532765a7050a76add4b344")
CATALOG = pin(PREVIEW / "CONTINUATION_VERSIONS.txt",
              "8c68c9f7135b7448d41fa5a4b9fd86d97e8740a9ca26db17f8f6034cab1b3def")
BOOT_PREFIX = pin(PRIVATE / "anza-147-sixth-range.YEEJpETM/PREFIX_63550812.bin",
                  "923e41452a489d990f014e73e4c2f83bfb59a3ff96cdf22aa077b05beb4b342a")
LAST_PREFIX = pin(PREVIEW / "PREFIX_63557560.bin",
                  "22d826986025ae8c2c5b1557364eae0d2d074a7cd45434cdc5c105283fd746b4")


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
         "different epoch 147 sixth-hourly guarded predecessor")
    prior = read(PRIOR_BOOTSTRAP)
    receipt = read(prior["restore"])
    snapshot = receipt["destination"]
    projected = profile["mounts"][str(ALIAS / Path(snapshot).name)]
    need(receipt["snapshot_slot"] == FIRST - 1 and receipt["file"] == prior["file"]
         and projected["source"] == snapshot and projected["identity"] == [prior["file"][key]
             for key in ("device", "inode", "size")] and not prior["replay_launch_authorized"],
         "different bootstrap for the sixth-hourly replay")
    need(exact_file(DECODER["path"]) == DECODER, "different finalized Vote decoder")
    checks, names, urls = [], [], []
    for slot, accounts, generation, size, crc, md5, obj, vote, prefix, signers in (
        (BOOT, BOOT_ACCOUNT, "1634786844864623", 3_397_605_977, "MjNLTg==", "JhWvf6xCarjiY5JSTBWCnQ==",
         BOOT_METADATA, BOOT_VOTE, BOOT_PREFIX, 2),
        (LAST, LAST_ACCOUNT, "1634786849167887", 3_408_926_378, "fT3uXA==", "BvibXrf0rU7qtri6qruhVQ==",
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
         "seventh-window snapshot generations are not the adjacent reviewed objects")
    node, worker = (exact_file(profile["mounts"][str(ALIAS / name)]["source"])
                    for name in ("jetstreamer-node", "jetstreamer-historical-worker-v1-4-25"))
    need(node["sha256"] == NODE_SHA and worker["sha256"] == WORKER_SHA, "different qualified replay executables")
    return dict(schema="horizon-147-seventh-hourly-authenticated-sources-v1", epoch=147,
                start=BOOT + 1, terminal=LAST, positions=LAST - BOOT, predecessor=ACTOR,
                predecessor_unit=UNIT, predecessor_invocation=PREDECESSOR, previous_profile=PROFILE,
                previous_permit=PERMIT, previous_bootstrap=PRIOR_BOOTSTRAP, next_unit=NEXT_UNIT, workspace=str(RUN), bootstrap_source=BOOT_METADATA,
                terminal_source=LAST_METADATA, bootstrap_vote=BOOT_VOTE, terminal_vote=LAST_VOTE, decoder=DECODER,
                checks=checks, native_hashes="\n".join(names) + "\n", node=node, worker=worker,
                guard_plan=GUARD_PLAN, guard_sample=GUARD_SAMPLE, catalog=CATALOG,
                bootstrap_prefix=BOOT_PREFIX, terminal_prefix=LAST_PREFIX,
                admission_authorized=False, publication_authorized=False)


TERMINAL_SCOPE = SimpleNamespace(
    WINDOW="sixth-hourly", **{name: globals()[name] for name in (
        "UNIT", "PREDECESSOR", "TIMER", "TIMER_INVOCATION", "GUARD", "PRIOR_BOOTSTRAP", "FIRST",
        "BOOT_ID", "PID", "BOOT", "BOOT_ACCOUNT", "PRIOR_RUN", "PROFILE", "ACTOR", "PERMIT",
        "GUARD_PLAN", "GUARD_SAMPLE",
    )},
)

def drain(scope=TERMINAL_SCOPE):
    states = {}
    for unit, invocation in ((scope.UNIT, scope.PREDECESSOR), (scope.TIMER, scope.TIMER_INVOCATION), (scope.GUARD, None)):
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


def bootstrap_digest(contents, profile, scope=TERMINAL_SCOPE):
    prior = read(scope.PRIOR_BOOTSTRAP)
    file = prior["file"]
    recorded = contents["bootstrap_archive_sha256"]
    if recorded is not None:
        need(recorded == file["sha256"], f"different bootstrap digest in the {scope.WINDOW} archive")
        return dict(source="manifest", sha256=recorded)

    # The retained v1.4.25 writer can omit this optional manifest field. Recheck
    # the exact accepted file projected into the bound producer's argv.
    receipt = read(prior["restore"])
    snapshot = Path(receipt["destination"])
    mounted = str(ALIAS / snapshot.name)
    pin = dict(path=str(snapshot), sha256=file["sha256"])
    before = snapshot.lstat()
    expected = [file[key] for key in ("device", "inode", "size")]
    need(profile["argv"].count("--snapshot-archive=" + mounted) == 1
         and profile["mounts"][mounted] == dict(source=str(snapshot), identity=expected)
         and receipt["snapshot_slot"] == scope.FIRST - 1 and receipt["file"] == file
         and list(identity(before)[:3]) == expected and before.st_mtime_ns == file["mtime_ns"]
         and exact_file(snapshot) == pin and identity(snapshot.lstat()) == identity(before),
         f"the {scope.WINDOW} snapshot does not match the accepted guarded mount")
    return dict(source="guarded-bootstrap-custody", snapshot=pin, receipt=scope.PRIOR_BOOTSTRAP)


def predecessor_terminal(packet, scope=TERMINAL_SCOPE):
    need(packet["predecessor"] == scope.ACTOR and packet["predecessor_invocation"] == scope.PREDECESSOR
         and packet["previous_profile"] == scope.PROFILE and packet["previous_permit"] == scope.PERMIT
         and packet["guard_plan"] == scope.GUARD_PLAN and packet["guard_sample"] == scope.GUARD_SAMPLE,
         f"foreign {scope.WINDOW} predecessor")
    states = drain(scope)
    output = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                                      f"_BOOT_ID={scope.BOOT_ID}", f"UNIT={scope.UNIT}", f"INVOCATION_ID={scope.PREDECESSOR}",
                                      f"MESSAGE_ID={DONE}"], text=True, timeout=20)
    event, = (json.loads(line) for line in output.splitlines())
    need(event["UNIT"] == scope.UNIT and event["INVOCATION_ID"] == scope.PREDECESSOR and event["_BOOT_ID"] == scope.BOOT_ID
         and event["MESSAGE_ID"] == DONE and event["_PID"] == "1" and event["_UID"] == "0"
         and event["__CURSOR"], f"different {scope.WINDOW} PID 1 exit")
    boot, _ = packet["checks"]
    need(boot["slot"] == scope.BOOT and boot["accounts"] == scope.BOOT_ACCOUNT, f"different {scope.WINDOW} boundary")
    checkpoint = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "cat",
                                          f"_SYSTEMD_UNIT={scope.UNIT}", f"_SYSTEMD_INVOCATION_ID={scope.PREDECESSOR}",
                                          f"_BOOT_ID={scope.BOOT_ID}", f"_PID={scope.PID}",
                                          f"--grep=historical checkpoint slot={scope.BOOT} "], text=True, timeout=30)
    exact = (f"historical checkpoint slot={scope.BOOT} bank_hash={boot['bank']} accounts_hash={scope.BOOT_ACCOUNT} "
             f"last_blockhash={boot['last_blockhash']} ")
    checkpoints = checkpoint.splitlines()
    need(checkpoints and all(exact in line and " complete=true " in line for line in checkpoints),
         "missing invocation-bound terminal Bank")
    path = scope.PRIOR_RUN / "output/epoch-147.diagnostic.jet"
    manifest_path = path.with_suffix(".jet.segment.json")
    profile = read(scope.PROFILE)
    need(profile["argv"].count(f"--horizon-output={path}") == 1, "different retained archive path")
    paths = (path, manifest_path)
    before = [member.lstat() for member in paths]
    need(all((info.st_uid, info.st_gid) == (1001, 1003) and info.st_size > 0 for info in before)
         and not path.with_suffix(".jet.sha256").exists(), "different private archive custody")
    archive, manifest = map(exact_file, paths)
    contents = read(manifest)
    terminal = contents["terminal"]
    need(contents["epoch"] == 147 and contents["schema_version"] == 1 and contents["bootstrap"]["slot"] == scope.FIRST - 1
         and contents["output_slot_start"] == scope.FIRST and contents["output_slot_count"] == scope.BOOT - scope.FIRST + 1
         and contents["runtime"]["runtime_profile"] == "solana-v1.4.25"
         and contents["archive_sha256"] == archive["sha256"] and contents["worker_executable_sha256"] == WORKER_SHA
         and terminal["slot"] == scope.BOOT and terminal["bank_hash"] == boot["bank"]
         and terminal["accounts_hash"] == scope.BOOT_ACCOUNT and terminal["last_blockhash"] == boot["last_blockhash"]
         and terminal["slot_complete"] is True
         and [identity(member.lstat()) for member in paths] == [identity(info) for info in before]
         and drain(scope) == states, f"{scope.WINDOW} archive differs from the signed terminal")
    bootstrap = bootstrap_digest(contents, profile, scope)
    need([identity(member.lstat()) for member in paths] == [identity(info) for info in before]
         and drain(scope) == states, f"{scope.WINDOW} terminal changed during bootstrap readback")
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
