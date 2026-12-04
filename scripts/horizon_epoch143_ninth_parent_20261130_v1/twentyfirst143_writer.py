"""Enroll epoch 143’s twentyfirst replay in the current observer and status writer."""

from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twentyfirst143_prefix as intake
import twentieth143_writer as previous
from sixth143_parent import one

shared_writer = previous.shared_writer
read, reference, need = intake.read, intake.reference, intake.need
BASE = intake.BASE.with_name("epoch143-twentyfirst-hourly-20261204-v1")
FIRST, LAST = 61_906_104, 61_913_346
READER_SHA = "1662069a01a652b274e2965e76fa3fad662d58fd975c1d304ce751db9328c3ac"


def advance(source):
    names = {"twentieth": "twentyfirst", "nineteenth": "twentieth"}
    return re.sub("twentieth|nineteenth", lambda match: names[match[0]], source)


def reader(body, contract):
    need(sha256(body).hexdigest() == READER_SHA, "different twentieth cadence reader")
    source = advance(body.decode())
    old_contract = read(intake.ACTOR)["contract"]
    for before, after in (
        ("Bank 61,898,774", f"Bank {FIRST - 1:,}"),
        ("bootstrap=61_898_774, terminal=61_906_103", f"bootstrap={FIRST - 1:_}, terminal={LAST:_}"),
        ("twentyfirst-hourly-20261203-v1", "twentyfirst-hourly-20261204-v1"),
        ('interval="twentyfirst", date="20261203"', 'interval="twentyfirst", date="20261204"'),
        (old_contract["sha256"], contract["sha256"]),
        (previous.intake.READER.invocation, intake.READER.invocation),
        (reference(previous.intake.READER.acceptance)["sha256"], reference(intake.READER.acceptance)["sha256"]),
    ):
        source = one(source, before, after)
    return source


def transition(version, owner, active, ready, static):
    sixteenth = previous.previous.previous.previous.previous.transition_source()
    seventeenth = previous.previous.previous.previous.advance(sixteenth)
    eighteenth = previous.previous.previous.advance(seventeenth)
    nineteenth = previous.previous.advance(eighteenth)
    source = advance(previous.advance(nineteenth))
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
         and ready["twentieth_hourly143_contract"] == read(intake.ACTOR)["contract"]
         and "twentyfirst_hourly143_contract" not in ready and "twentyfirst_hourly143.py" not in files
         and static["contract"]["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready) == ("publication172.py" in files), "different or repeated twentyfirst enrollment")
    return shared_writer.derive_next(files, owner, active, ready, static, revision, guard,
                                     preceding="twentieth", upcoming="twentyfirst", next_reader=reader, make_transition=transition)
