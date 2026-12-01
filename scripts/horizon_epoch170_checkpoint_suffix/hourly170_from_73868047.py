"""Bind the next private epoch 170 replay to the collected checkpoint at 73,868,047."""
import os
from pathlib import Path

import hourly170_from_73861391 as prior
import hourly170_from_73800728 as shared
import hourly170_from_73780397 as service_template
import hourly170_from_73794079 as signed_template
import prepare_73868047_bootstrap as restore
from following_prepare import need, read, reference

PREVIOUS = restore.reader.ROOT
ROOT = DEST = PREVIOUS.with_name("epoch170-from-73868047-ram-20261201-v1")
PREPARATION = restore.PRIVATE
SCOPE, IID, PAIR = restore.reader.SCOPE, restore.reader.IID, restore.PAIR
PACKAGE = dict(path=str(PREVIOUS / "package/deployment-seal-receipt.json"),
               sha256="130241e067747baa3886a6e779073138473fff2fbc57e3301bc85a1c28745c31")
SLOTS = (73_868_047, 73_871_796)
GENERATIONS = (1_634_787_467_637_945, 1_634_787_497_096_150)
LENGTHS = (2_170_067_773, 2_174_332_007)
ALIAS, OLD_ALIAS = "/run/horizon-170-from-73868047-v1", prior.ALIAS
UNIT = "horizon-qualify-170-from-73868047-ram-20261201-v1.service"
PREVIOUS_ACCOUNT = "hourly170_from_73861391"
CHECKPOINT_PROOFS = True
USE_RETIRED_PRODUCER_FOR_NATIVE_BUILD = True
PACKAGE_SOURCES = (*prior.PACKAGE_SOURCES, "hourly170_from_73861391.py", "prepare_73868047_bootstrap.py",
                   "hourly_73861391_reader_build.py")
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
    return shared.checked_source(restore, input_ref(), SCOPE, PACKAGE, SLOTS, GENERATIONS, LENGTHS, UNIT, ALIAS,
                                 predecessor_static=static, object_prefixes=("73439777/hourly/", "73871796/"))


def service(packet, snapshot_path):
    return service_template.hourly_service(packet, snapshot_path, SCOPE, PACKAGE, OLD_ALIAS, PREVIOUS, ROOT)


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
    return {key: point[key] for key in signed_template.preceding.shared.BANK_FIELDS}


def local_bootstrap(custody, endpoint):
    verified = read(input_ref())
    need(custody == verified["custody"], "different bootstrap custody")
    result = signed_template.preceding.shared.local_bootstrap(custody, endpoint, generation=GENERATIONS[0])
    need(result["sha256"] == verified["sha256"], "different bootstrap digest")
    return result


def namespace_report(unit, properties, parent, program, info, service):
    return shared.namespace_report(unit, properties, parent, program, info, service, ROOT)


def guard_fixture(source):
    return shared.guard_fixture(source, input_ref(), IID)


def workerless_capacity(memory, home):
    whole, parents = restore.shared()
    closure = read(input_ref())["predecessor"]
    lane = restore.booking(whole, closure["bindings"], closure)
    need(read(SCOPE)["profile"]["producer_cpu_quota_micros"] == 6_000_000,
         "different retained epoch 170 compute allocation")
    return shared.physical_capacity({"disk_headroom": restore.disk_headroom}, whole, parents,
                                    lane, closure, lane["intent"], memory, home)
