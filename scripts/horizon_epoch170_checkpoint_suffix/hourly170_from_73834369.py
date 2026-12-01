"""Bind the next epoch 170 segment to its predecessor's closed Bank at 73,834,369."""
import runpy

import hourly170_from_73827564 as prior
import hourly170_from_73800728 as shared
import hourly170_from_73780397 as service_template
import hourly170_from_73794079 as signed_template
import prepare_73834369_bootstrap as restore
from following_prepare import need, read, reference

PREVIOUS = restore.reader.ROOT
ROOT = DEST = PREVIOUS.with_name("epoch170-from-73834369-ram-20261130-v1")
PREPARATION = restore.PRIVATE
SCOPE, IID, PAIR = restore.reader.SCOPE, restore.reader.IID, restore.PAIR
PACKAGE = dict(path=str(PREVIOUS / "package/deployment-seal-receipt.json"),
               sha256="faf01fe689d00e9cb5b66c4311cf352a07f282e837c70e977dfac741dbb6b9fa")
SLOTS = (73_834_369, 73_841_166)
GENERATIONS, LENGTHS = restore.GENERATIONS, restore.LENGTHS
ALIAS = "/run/horizon-170-from-73834369-v1"
OLD_ALIAS = prior.ALIAS
UNIT = "horizon-qualify-170-from-73834369-ram-20261130-v1.service"
PREVIOUS_ACCOUNT = "hourly170_from_73827564"
CHECKPOINT_PROOFS = True
PACKAGE_SOURCES = (*prior.PACKAGE_SOURCES, "hourly170_from_73827564.py", "prepare_73834369_bootstrap.py",
                   "hourly_73827564_reader_build.py")
stage_log = prior.stage_log


def input_ref():
    pair, bindings, credential = restore.sources()
    closure = restore.predecessor(pair, bindings)
    # Reconcile the source generation, file identity, native custody, and original booking.
    return restore.shared.accepted(pair["bootstrap"], credential, closure, PREPARATION, PAIR)


def source():
    return shared.checked_source(restore, input_ref(), SCOPE, PACKAGE, SLOTS, GENERATIONS, LENGTHS, UNIT, ALIAS)


def service(packet, snapshot_path):
    return service_template.hourly_service(packet, snapshot_path, SCOPE, PACKAGE, OLD_ALIAS, PREVIOUS, ROOT)


def predecessor(comparison, endpoint):
    return signed_template.predecessor(comparison, endpoint, scope_ref=SCOPE, previous=PREVIOUS, iid=IID, slot=SLOTS[0])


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
    need(reference(restore.CONTROL)["sha256"] == restore.CONTROL_SHA, "different fleet reader")
    api = runpy.run_path(str(restore.CONTROL))
    whole, parents = api["shared"]()
    closure = read(input_ref())["predecessor"]
    lane = restore.booking(whole, closure["bindings"], closure)
    return shared.physical_capacity(api, whole, parents, lane, closure, lane["intent"], memory, home)
