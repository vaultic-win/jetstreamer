"""Enroll epoch 143’s fifteenth replay in the current observer and status writer."""

from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fifteenth143_prefix as intake
import fourteenth143_writer as previous
from sixth143_parent import one

shared_writer = previous.shared_writer
read, reference, need = intake.read, intake.reference, intake.need
BASE = intake.BASE.with_name("epoch143-fifteenth-hourly-20261202-v1")
FIRST, LAST = 61_862_720, 61_869_844
READER_SHA = "788fb50d13f0ffd53b60b5f5ce8aa96d1805f4384784962bc0895ad053202965"


def advance(source):
    names = {"fourteenth": "fifteenth", "thirteenth": "fourteenth"}
    return re.sub("fourteenth|thirteenth", lambda match: names[match[0]], source)


def reader(body, contract):
    need(sha256(body).hexdigest() == READER_SHA, "different fourteenth cadence reader")
    source = advance(body.decode()).replace("fifteenth-hourly-20261201", "fifteenth-hourly-20261202")
    source = one(source, 'date="20261201"', 'date="20261202"')
    old_contract = read(intake.ACTOR)["contract"]
    for before, after in (
        ("Bank 61,855,654", f"Bank {FIRST - 1:,}"),
        ("bootstrap=61_855_654, terminal=61_862_719", f"bootstrap={FIRST - 1:_}, terminal={LAST:_}"),
        (old_contract["sha256"], contract["sha256"]),
        (previous.intake.READER.invocation, intake.READER.invocation),
        (reference(previous.intake.READER.acceptance)["sha256"], reference(intake.READER.acceptance)["sha256"]),
    ):
        source = one(source, before, after)
    return source


def transition(version, owner, active, ready, static):
    fourteenth = previous.advance(previous.previous.advance(previous.previous.previous.advance(
        previous.previous.previous.previous.transition_source())))
    source = advance(fourteenth)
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
         and ready["fourteenth_hourly143_contract"] == read(intake.ACTOR)["contract"]
         and "fifteenth_hourly143_contract" not in ready and "fifteenth_hourly143.py" not in files
         and static["contract"]["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready) == ("publication172.py" in files), "different or repeated fifteenth enrollment")
    return shared_writer.derive_next(files, owner, active, ready, static, revision, guard,
                                     preceding="fourteenth", upcoming="fifteenth", next_reader=reader, make_transition=transition)
