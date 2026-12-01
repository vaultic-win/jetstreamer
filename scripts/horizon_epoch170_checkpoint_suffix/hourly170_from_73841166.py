"""Bind the next private epoch 170 replay to the collected checkpoint at 73,841,166."""
import os
from pathlib import Path
import runpy

import hourly170_from_73834369 as prior
import prepare_73841166_bootstrap as restore
from installed_physical import compiler_disk
from following_prepare import need, read, reference

PREVIOUS = restore.reader.ROOT
ROOT = DEST = PREVIOUS.with_name("epoch170-from-73841166-ram-20261130-v1")
PREPARATION = restore.PRIVATE
SCOPE, IID, PAIR = restore.reader.SCOPE, restore.reader.IID, restore.PAIR
PACKAGE = dict(path=str(PREVIOUS / "package/deployment-seal-receipt.json"),
               sha256="36ebd8c95e94e8a99347fcbca0daaac8ba900b77f2a21679390417b4817be2de")
SLOTS = (73_841_166, 73_847_915)
GENERATIONS, LENGTHS = restore.GENERATIONS, restore.LENGTHS
ALIAS, OLD_ALIAS = "/run/horizon-170-from-73841166-v1", prior.ALIAS
UNIT = "horizon-qualify-170-from-73841166-ram-20261130-v1.service"
PREVIOUS_ACCOUNT = "hourly170_from_73834369"
CHECKPOINT_PROOFS = True
PACKAGE_SOURCES = (*prior.PACKAGE_SOURCES, "hourly170_from_73834369.py", "prepare_73841166_bootstrap.py",
                   "hourly_73834369_reader_build.py", "installed_physical.py")
stage_log = prior.stage_log


def input_ref():
    pair, bindings, credentials = restore.sources()
    closure = restore.predecessor(pair, bindings)
    return restore.restore.accepted(pair["bootstrap"], credentials, closure, PREPARATION, PAIR)


def source():
    packet = read(read(SCOPE)["source_packet"])
    layout = read(packet["staged_layout"])
    static = layout["static_guard"]
    need(static == reference(PREVIOUS / "STATIC_GUARD_READY.json"),
         "collected predecessor does not name its original static guard")
    return prior.shared.checked_source(restore, input_ref(), SCOPE, PACKAGE, SLOTS, GENERATIONS, LENGTHS, UNIT, ALIAS,
                                       predecessor_static=static)


def service(packet, snapshot_path):
    return prior.service_template.hourly_service(packet, snapshot_path, SCOPE, PACKAGE, OLD_ALIAS, PREVIOUS, ROOT)


def predecessor(comparison, endpoint):
    pair, bindings, _ = restore.sources()
    closure = restore.predecessor(pair, bindings)
    custody = read(closure["custody"])
    closed = read(comparison)
    point = custody["actual_terminal"]
    need(comparison == custody["comparison"] and endpoint == pair["bootstrap"]
         and closed["interface"] == SCOPE and closed["actor"] == bindings["actor"]
         and closed["release"] == bindings["release"] and point == closed["checkpoints"][-1]
         and custody["native_producer"]["bindings"] == bindings
         and custody["archive"] == closed["evidence"]["closed_segment"]
         and not closed["canonical_publication_authorized"], "different collected predecessor comparison")
    return {key: point[key] for key in prior.signed_template.preceding.shared.BANK_FIELDS}


def local_bootstrap(custody, endpoint):
    verified = read(input_ref())
    need(custody == verified["custody"], "different bootstrap custody")
    result = prior.signed_template.preceding.shared.local_bootstrap(custody, endpoint, generation=GENERATIONS[0])
    need(result["sha256"] == verified["sha256"], "different bootstrap digest")
    return result


def namespace_report(unit, properties, parent, program, info, service):
    return prior.shared.namespace_report(unit, properties, parent, program, info, service, ROOT)


def guard_fixture(source):
    return prior.shared.guard_fixture(source, input_ref(), IID)


def disk_headroom(whole):
    root = ROOT.parent
    need(root.stat().st_dev == Path("/home/sol").stat().st_dev, "different evidence filesystem")
    physical = compiler_disk({"need": need, "ref": reference, "read": read},
                             Path(whole["package"]["path"]).parent, whole)
    fs = os.statvfs(root)
    available = min(whole["available_home"], fs.f_bavail * fs.f_frsize)
    required = physical["required"] + whole["closed_167_suballocations"]["checksum_read"]["home_evidence_bytes"]
    return dict(available=available, required_floor=required, margin=available-required, physical=physical)


def workerless_capacity(memory, home):
    need(reference(restore.CONTROL)["sha256"] == restore.CONTROL_SHA, "different fleet reader")
    api = runpy.run_path(str(restore.CONTROL))
    whole, parents = api["shared"]()
    closure = read(input_ref())["predecessor"]
    lane = restore.booking(whole, closure["bindings"], closure)
    return prior.shared.physical_capacity(dict(api, disk_headroom=disk_headroom), whole, parents,
                                          lane, closure, lane["intent"], memory, home)
