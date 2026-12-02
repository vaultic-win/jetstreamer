"""Enroll epoch 143’s seventeenth replay in the current observer and status writer."""

from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import seventeenth143_prefix as intake
import sixteenth143_writer as previous
from sixth143_parent import one

shared_writer = previous.shared_writer
read, reference, need = intake.read, intake.reference, intake.need
BASE = intake.BASE.with_name("epoch143-seventeenth-hourly-20261202-v1")
FIRST, LAST = 61_877_091, 61_884_019
READER_SHA = "4364ebe12c2fbf464c4ad75164c6480f119b7ebcd59889564028cf2c1b248b1f"


def advance(source):
    names = {"sixteenth": "seventeenth", "fifteenth": "sixteenth"}
    return re.sub("sixteenth|fifteenth", lambda match: names[match[0]], source)


def reader(body, contract):
    need(sha256(body).hexdigest() == READER_SHA, "different sixteenth cadence reader")
    source = advance(body.decode())
    # The predecessor observer has an invocation-specific retry adapter.
    # This new interval uses ordinary custody checks for its own held owner.
    for before, after in (
        ("from seventeenth143_abort_observer import observe_retry, status_actor\n", ""),
        ("observe_retry(context, PROFILE)", "observe(context, PROFILE)"),
        ("status_actor(row[ACTOR_FIELD], PROFILE, row.get(PROGRESS_FIELD))", "checked(row[ACTOR_FIELD])"),
        ("status_actor(row['held_owner'], PROFILE, row.get('first_progress'))", "checked(row['held_owner'])"),
    ):
        source = one(source, before, after)
    old_contract = read(intake.ACTOR)["contract"]
    for before, after in (
        ("Bank 61,869,844", f"Bank {FIRST - 1:,}"),
        ("bootstrap=61_869_844, terminal=61_877_090", f"bootstrap={FIRST - 1:_}, terminal={LAST:_}"),
        (old_contract["sha256"], contract["sha256"]),
        (previous.intake.READER.invocation, intake.READER.invocation),
        (reference(previous.intake.READER.acceptance)["sha256"], reference(intake.READER.acceptance)["sha256"]),
    ):
        source = one(source, before, after)
    return source


def transition(version, owner, active, ready, static):
    sixteenth = previous.transition_source()
    source = advance(sixteenth)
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
         and ready["sixteenth_hourly143_contract"] == read(intake.ACTOR)["contract"]
         and "seventeenth_hourly143_contract" not in ready and "seventeenth_hourly143.py" not in files
         and static["contract"]["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready) == ("publication172.py" in files), "different or repeated seventeenth enrollment")
    return shared_writer.derive_next(files, owner, active, ready, static, revision, guard,
                                     preceding="sixteenth", upcoming="seventeenth", next_reader=reader, make_transition=transition)
