"""Enroll epoch 143’s eighteenth replay in the current observer and status writer."""

from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eighteenth143_prefix as intake
import seventeenth143_writer as previous
from sixth143_parent import one

shared_writer = previous.shared_writer
read, reference, need = intake.read, intake.reference, intake.need
BASE = intake.BASE.with_name("epoch143-eighteenth-hourly-20261203-v1")
FIRST, LAST = 61_884_020, 61_891_315
READER_SHA = "c2dd16824e166de60bf71dad9e6121abbcbabcc541d91058b27a2ab1efb24e9f"


def advance(source):
    names = {"seventeenth": "eighteenth", "sixteenth": "seventeenth"}
    return re.sub("seventeenth|sixteenth", lambda match: names[match[0]], source)


def reader(body, contract):
    need(sha256(body).hexdigest() == READER_SHA, "different seventeenth cadence reader")
    source = advance(body.decode())
    source = one(source, "eighteenth-hourly-20261202-v1", "eighteenth-hourly-20261203-v1")
    source = one(source, 'interval="eighteenth", date="20261202"', 'interval="eighteenth", date="20261203"')
    old_contract = read(intake.ACTOR)["contract"]
    for before, after in (
        ("Bank 61,877,090", f"Bank {FIRST - 1:,}"),
        ("bootstrap=61_877_090, terminal=61_884_019", f"bootstrap={FIRST - 1:_}, terminal={LAST:_}"),
        (old_contract["sha256"], contract["sha256"]),
        (previous.intake.READER.invocation, intake.READER.invocation),
        (reference(previous.intake.READER.acceptance)["sha256"], reference(intake.READER.acceptance)["sha256"]),
    ):
        source = one(source, before, after)
    return source


def transition(version, owner, active, ready, static):
    seventeenth = previous.advance(previous.previous.transition_source())
    source = advance(seventeenth)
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
         and ready["seventeenth_hourly143_contract"] == read(intake.ACTOR)["contract"]
         and "eighteenth_hourly143_contract" not in ready and "eighteenth_hourly143.py" not in files
         and static["contract"]["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready) == ("publication172.py" in files), "different or repeated eighteenth enrollment")
    return shared_writer.derive_next(files, owner, active, ready, static, revision, guard,
                                     preceding="seventeenth", upcoming="eighteenth", next_reader=reader, make_transition=transition)
