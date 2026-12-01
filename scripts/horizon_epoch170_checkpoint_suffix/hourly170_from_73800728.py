"""Bind the guarded epoch 170 successor to the fifth attempt's closed Bank at 73,800,728."""
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess

import hourly170_from_73794079 as prior
import prepare_73800728_bootstrap as restore
from following_prepare import need, read, reference

PREVIOUS = restore.reader.ROOT
ROOT = DEST = PREVIOUS.parent.with_name("epoch170-from-73800728-ram-20261130-v1")
PREPARATION = restore.PRIVATE
SCOPE, IID, PAIR = restore.reader.SCOPE, restore.reader.IID, restore.PAIR
PACKAGE = dict(path=str(PREVIOUS.parent / "package/deployment-seal-receipt.json"),
               sha256="eeba9997accb0bcf0bee6d513a2717e76790e5b405a8dd5e9ee03b8d486e4fd4")
INPUT = dict(path=str(PREPARATION / "VERIFIED_BOOTSTRAP.json"),
             sha256="a006646b62ca1e12cd6007531bb046725251988c5b97c90cae266c6ddc78be7b")
SLOTS = (73_800_728, 73_807_326)
GENERATIONS = (1_634_787_465_426_889, 1_634_787_466_089_390)
LENGTHS = (2_158_306_842, 2_160_441_113)
ALIAS = "/run/horizon-170-from-73800728-v1"
OLD_ALIAS = prior.ALIAS
UNIT = "horizon-qualify-170-from-73800728-ram-20261130-v1.service"
PREVIOUS_ACCOUNT = "hourly170_from_73794079"
CHECKPOINT_PROOFS = True
PACKAGE_SOURCES = ("hourly170_from_73794079.py", "prepare_73800728_bootstrap.py",
                   "hourly_73794079_reader_build.py", "hourly_73773645_reader_build.py")


def input_ref():
    return INPUT


def source():
    return checked_source(restore, INPUT, SCOPE, PACKAGE, SLOTS, GENERATIONS, LENGTHS, UNIT, ALIAS)


def checked_source(restore, intake_ref, scope_ref, package_ref, slots, generations, lengths, unit, alias,
                   *, predecessor_static=None, object_prefixes=("73439777/hourly/",) * 2):
    pair, bindings, _ = restore.sources()
    closure = restore.predecessor(pair, bindings)
    intake = read(intake_ref)
    scope = read(scope_ref)
    profile = scope["profile"]
    start, end = pair["bootstrap"], pair["terminal"]
    actual = read(closure["custody"])["actual_terminal"]
    expected_static = predecessor_static if predecessor_static is not None else scope["source_packet"]
    need(pair["predecessor_static"] == expected_static and
         intake["source"] == restore.PAIR and intake["predecessor"] == closure and
         (intake["generation"], intake["bytes"]) == (generations[0], lengths[0]) and
         profile["sealed_package"] == package_ref and profile["checkpoints"] == [start["name"]] and
         start["name"] == f"snapshot-{actual['slot']}-{actual['accounts_hash']}.tar.zst" and
         (start["slot"], end["slot"]) == slots and scope["last"] == slots[0],
         "different sealed predecessor, matched Bank or single-copy bootstrap")
    prior.preceding.checked_vote_endpoints((start, end), generations, lengths, object_prefixes=object_prefixes)
    run = Path(scope["run"]).with_name(f"from-{slots[0]}-to-{slots[1]}-ram-v1")
    return dict(schema="horizon-170-next-private-hourly-source-v1", previous=scope_ref, pins=restore.PAIR,
                preceding_invocation=restore.reader.IID, route=unit, run=str(run), alias=alias, first=pair["first"],
                last=pair["last"], positions=pair["positions"], endpoints=[start,end],
                producer_memory=profile["producer_memory_bytes"], guard_memory=profile["guard_memory_bytes"],
                scratch_noswap_tmpfs=profile["scratch_noswap_tmpfs_bytes"], home_tree_cap=profile["new_home_total_bytes"],
                control_home=profile["new_control_bytes"], archive_publication_authorized=False, replay_launch_authorized=False)


def service(packet, snapshot_path):
    return prior.preceding.preceding.hourly_service(packet,snapshot_path,SCOPE,PACKAGE,OLD_ALIAS,PREVIOUS.parent,ROOT)


def predecessor(comparison, endpoint):
    return prior.predecessor(comparison, endpoint, scope_ref=SCOPE, previous=PREVIOUS, iid=IID, slot=SLOTS[0])


def local_bootstrap(custody, endpoint):
    verified = read(INPUT)
    need(custody == verified["custody"], "different bootstrap custody")
    result = prior.preceding.shared.local_bootstrap(custody, endpoint, generation=GENERATIONS[0])
    need(result["sha256"] == verified["sha256"], "bootstrap digest changed after restore")
    return result


def stage_log(run):
    """Pre-create the live stdout inode in the root-owned, non-writable run directory."""
    directory = run.lstat()
    need(run.resolve(strict=True) == run and directory.st_uid == directory.st_gid == 0
         and stat.S_ISDIR(directory.st_mode) and stat.S_IMODE(directory.st_mode) == 0o555,
         "different epoch 170 run directory")
    log = run / "producer.log"
    if not os.path.lexists(log):
        fd = os.open(log, os.O_CREAT | os.O_NOFOLLOW | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        fd = os.open(run, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    info = log.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_dev == directory.st_dev
         and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode), info.st_nlink, info.st_size)
         == (0, 0, 0o600, 1, 0), "different or occupied epoch 170 append log")
    # The full-fleet reader loads a separately sealed module with this basename.
    workspace = runpy.run_path(str(Path(__file__).with_name("ram170_workspace.py")))
    return dict(path=str(log), identity=list(workspace["identity"](info)))


def namespace_report(unit, properties, parent, program, info, service, root=ROOT):
    staged = read(reference(root / "STAGED_LAYOUT.json"))["append_log"]
    log = Path(staged["path"])
    option = "StandardOutput=append:" + str(log)
    need(log == Path(info["run"]) / "producer.log" and stage_log(log.parent) == staged
         and service.read_text().splitlines().count(option) == 1,
         "service stdout differs from the staged append log")
    anchor = "print(json.dumps(dict(scratch=scratch,"
    need(program.count(anchor) == 1, "different namespace fixture report")
    check = """import fcntl
fd = os.fstat(1)
assert identity(fd) == identity(Path(args['log']).lstat())
assert list(identity(fd)) == args['append_log'] and fd.st_nlink == 1
assert fcntl.fcntl(1, fcntl.F_GETFL) & os.O_APPEND
sys.stdout = sys.stderr
"""
    program = program.replace(anchor, check + anchor.replace("dict(", "dict(append_log=list(identity(fd)),"))
    info = dict(info, log=str(log), append_log=staged["identity"])
    properties = [*properties, option, "StandardError=journal", "SyslogIdentifier=" + unit]
    subprocess.run(["/usr/bin/systemd-run", "--wait", "--quiet", "--collect", "--service-type=exec",
                    "--unit=" + unit, "--slice=" + parent, *("--property=" + p for p in properties),
                    "--", "/usr/bin/python3", "-IB", "-c", program, json.dumps(info)], check=True, timeout=150)
    journal = subprocess.check_output(["/usr/bin/journalctl", "--no-pager", "-q", "-o", "json",
                                      "_SYSTEMD_UNIT=" + unit + ".service", "SYSLOG_IDENTIFIER=" + unit], text=True)
    event, = [json.loads(line) for line in journal.splitlines()]
    report = json.loads(event["MESSAGE"])
    need(report["invocation"] == event["_SYSTEMD_INVOCATION_ID"] and event["_UID"] == "1001"
         and event["_GID"] == "1003" and report["unit"] == unit
         and report["append_log"] == stage_log(log.parent)["identity"] == staged["identity"],
         "epoch 170 namespace did not reproduce the producer's append descriptor")
    return report


def guard_fixture(source, intake=None, iid=IID):
    # Use the closed invocation's inventory for the static fixture. The actual plan uses its fresh admission.
    closed = read(INPUT if intake is None else intake)["predecessor"]
    actual = read(read(closed["drain"])["guard_plan"])
    cap = source["home_tree_cap"] - source["control_home"]
    need(actual["invocation_id"] == iid and actual["maximum_worker_vmas"] == 3_500_000 and
         actual["maximum_root_physical_bytes"] == cap == (8 << 30) - (64 << 20),
         "wrong predecessor guard profile")
    read(actual["archive_inventory"])
    return dict(archive_inventory=actual["archive_inventory"], minimum_free_bytes=actual["minimum_free_bytes"],
                maximum_root_physical_bytes=cap)


def workerless_capacity(memory, home):
    need(reference(restore.CONTROL)["sha256"] == restore.CONTROL_SHA, "different installed roster reader")
    api = runpy.run_path(str(restore.CONTROL))
    whole, parents = api["shared"]()
    lane = whole[PREVIOUS_ACCOUNT + "_accounting"]
    closure = read(INPUT)["predecessor"]
    end, drain = read(closure["custody"]), read(closure["drain"])
    original = read(read(end["reader_start"])["fit"])["funded_read"]
    actor = lane["actor"]
    intent = read(lane["retry_intent"])
    limits = read(read(actor["release"])["post_guard_capacity"])["runway"]
    need(lane["scope"] == actor["interface"] == intent["interface"] == SCOPE and
         actor["phase"] == "terminal" and actor["invocation"] == IID and
         actor["actor"] == end["bindings"]["actor"] and actor["release"] == end["bindings"]["release"] and
         actor["native_terminal"] == end["native_producer"]["producer"] and actor["guard_plan"] == drain["guard_plan"] and
         drain["guard_drained"] and drain["scratch_released"] and drain["producer_drained"] and
         drain["classifier_sublease_returned"] and not drain["resource_credit_bytes"] and
         original["fits"] and original["original_intent"] == lane["retry_intent"] and original["original_price"] == intent["price"] and
         lane["producer_booking_reused"] and not lane["resident_credit"] and
         limits["producer_memory_max"] == lane["producer_memory"] == original["retired_producer_bytes"] == 56 << 30 and
         limits["guard_memory_max"] == lane["guard_memory"] == original["guard_still_charged"] == 1 << 30 and
         limits["producer_cpu_quota_micros"] == 6_000_000 and lane["home_growth"] == 8 << 30,
         "different retired epoch 170 booking, guard, or output custody")
    return physical_capacity(api, whole, parents, lane, closure, lane["retry_intent"], memory, home)


def physical_capacity(api, whole, parents, lane, closure, intent, memory, home):
    active = subprocess.check_output(["systemctl","list-units","--no-legend","--plain","--type=service",
        "--state=running,activating,deactivating","horizon-qualify-170-*","horizon-170-hourly-closed-read-*",
        "horizon-170-hourly-reader-*","horizon-170-next-*","horizon-input-170-*"],text=True)
    need(not active.strip(), "another epoch 170 phase owns the retired producer allowance: " + active)
    disk = api["disk_headroom"](whole)
    live = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
                if line.startswith("MemAvailable:"))
    ram = min(live,whole["available_ram"]) - whole["required_ram"] + lane["producer_memory"] - memory
    available = disk["margin"] - home
    return whole, parents, dict(fits=min(available,ram)>=0, retired_producer=intent, predecessor=closure,
            retired_ram=lane["producer_memory"], guard_still_charged=lane["guard_memory"], memory=memory,
            cpu_quota_micros=500_000, future_home=home, disk=disk, home_margin=available, ram_margin=ram, resource_credit_bytes=0)
