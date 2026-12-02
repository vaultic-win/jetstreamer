"""Enroll epoch 143’s sixteenth replay in the current observer and status writer."""

from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sixteenth143_prefix as intake
import fifteenth143_writer as previous
from sixth143_parent import one

shared_writer = previous.shared_writer
read, reference, need = intake.read, intake.reference, intake.need
BASE = intake.BASE.with_name("epoch143-sixteenth-hourly-20261202-v1")
FIRST, LAST = 61_869_845, 61_877_090
READER_SHA = "a4bb3eb6cb74ebf46166c2d252c30335e84abf92cdde77edbf83124db1adf78c"


def advance(source):
    names = {"fifteenth": "sixteenth", "fourteenth": "fifteenth"}
    return re.sub("fifteenth|fourteenth", lambda match: names[match[0]], source)


def reader(body, contract):
    need(sha256(body).hexdigest() == READER_SHA, "different fifteenth cadence reader")
    source = advance(body.decode())
    old_contract = read(intake.ACTOR)["contract"]
    for before, after in (
        ("Bank 61,862,719", f"Bank {FIRST - 1:,}"),
        ("bootstrap=61_862_719, terminal=61_869_844", f"bootstrap={FIRST - 1:_}, terminal={LAST:_}"),
        (old_contract["sha256"], contract["sha256"]),
        (previous.intake.READER.invocation, intake.READER.invocation),
        (reference(previous.intake.READER.acceptance)["sha256"], reference(intake.READER.acceptance)["sha256"]),
    ):
        source = one(source, before, after)
    return source


def transition_source():
    fourteenth = previous.previous.advance(previous.previous.previous.advance(
        previous.previous.previous.previous.advance(previous.previous.previous.previous.previous.transition_source())))
    fifteenth = previous.advance(fourteenth)
    return advance(fifteenth)


def transition(version, owner, active, ready, static):
    source = transition_source()
    source = one(source, "(61_818_362, 61_818_363, 61_819_933)", f"({FIRST - 1:_}, {FIRST:_}, {LAST:_})")
    source = one(source, "import transition_v125 as prior", f"import transition_v{version} as prior")
    source = source.replace("V125_", f"V{version}_")
    for key, value in (("OWNER", owner), ("PACKAGE", ready["package"]), ("READY_SHA", active["ready"]["sha256"]),
                       ("CONTRACT", static["contract"]), ("OPERATOR", static["operator"])):
        source = one(source, key + " = None", f"{key} = {value!r}")
    return source


def derive(files, owner, active, ready, static, revision, guard):
    need(read(owner) == active and read(active["ready"]) == ready
         and active["new"]["program"] == str(Path(ready["package"]["path"]).with_name("status_cycle.py"))
         and ready["fifteenth_hourly143_contract"] == read(intake.ACTOR)["contract"]
         and "sixteenth_hourly143_contract" not in ready and "sixteenth_hourly143.py" not in files
         and static["contract"]["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready) == ("publication172.py" in files), "different or repeated sixteenth enrollment")
    return shared_writer.derive_next(files, owner, active, ready, static, revision, guard,
                                     preceding="fifteenth", upcoming="sixteenth", next_reader=reader, make_transition=transition)
