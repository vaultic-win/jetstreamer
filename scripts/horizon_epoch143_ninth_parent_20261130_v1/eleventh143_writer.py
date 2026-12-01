"""Enroll epoch 143’s eleventh replay in the current observer and status writer."""

from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_prefix as intake
import tenth143_writer as previous
from sixth143_parent import one

shared_writer = previous.shared_writer
read, reference, need = intake.read, intake.reference, intake.need
BASE = intake.BASE.with_name("epoch143-eleventh-hourly-20261201-v1")
FIRST, LAST = 61_834_191, 61_841_193
READER_SHA = "3993a2b1a0664cec0a65c5db27b27f4134f4b8d10d33464ad8b8f5e673a219f7"


def advance(source):
    names = {"tenth": "eleventh", "ninth": "tenth"}
    return re.sub("tenth|ninth", lambda match: names[match[0]], source)


def reader(body, contract):
    need(sha256(body).hexdigest() == READER_SHA, "different tenth cadence reader")
    source = advance(body.decode())
    old_contract = read(intake.ACTOR)["contract"]
    for before, after in (
        ("Bank 61,832,751", f"Bank {FIRST - 1:,}"),
        ("bootstrap=61_832_751, terminal=61_834_190", f"bootstrap={FIRST - 1:_}, terminal={LAST:_}"),
        (old_contract["sha256"], contract["sha256"]),
        (previous.prefix.READER.invocation, intake.READER.invocation),
        (previous.ACCEPTED["sha256"], reference(intake.READER.acceptance)["sha256"]),
        ('interval="eleventh", date="20261130"', 'interval="eleventh", date="20261201"'),
        ("epoch143-eleventh-hourly-20261130-v1", BASE.name),
    ):
        source = one(source, before, after)
    return source


def transition_source():
    template = Path(shared_writer.__file__).with_name("sixth143_transition.py").read_text()
    ninth = previous.prior
    source = ninth.prior.advance(ninth.prior.prior.advance(template))
    return advance(previous.advance(ninth.advance(source)))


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
         and ready["tenth_hourly143_contract"] == read(intake.ACTOR)["contract"]
         and "eleventh_hourly143_contract" not in ready and "eleventh_hourly143.py" not in files
         and static["contract"]["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready) == ("publication172.py" in files), "different or repeated eleventh enrollment")
    return shared_writer.derive_next(files, owner, active, ready, static, revision, guard,
                                     preceding="tenth", upcoming="eleventh", next_reader=reader, make_transition=transition)
