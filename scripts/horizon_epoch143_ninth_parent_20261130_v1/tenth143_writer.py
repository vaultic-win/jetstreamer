"""Enroll the tenth guarded epoch 143 replay in the existing cadence."""
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ninth143_writer as prior
import tenth143_prefix as prefix
from sixth143_parent import one
import sixth143_writer as shared_writer
from tenth143_inputs import ACCEPTED, FIRST, LAST, need, read


BASE = prefix.PARENT.with_name("epoch143-tenth-hourly-20261130-v1")
NINTH_READER = "c347d1d83644a9c04a79a28d4009b723dc2109d24cfa6ae19c187fe6e593b1f3"
NINTH_PREFIX = "6674cd9658cc4271585df14110d918e6d4e3ee8a761eac39791bcb1e5e0dc947"


def advance(source):
    names = {"ninth": "tenth", "eighth": "ninth"}
    return re.sub("ninth|eighth", lambda match: names[match[0]], source)


def reader(body, contract):
    need(sha256(body).hexdigest() == NINTH_READER, "different ninth cadence reader")
    source = advance(body.decode())
    for before, after in (
        ("Bank 61,827,172", f"Bank {FIRST - 1:,}"),
        ("bootstrap=61_827_172, terminal=61_832_751", f"bootstrap={FIRST - 1:_}, terminal={LAST:_}"),
        (prefix.CONTRACT["sha256"], contract["sha256"]),
        (prior.IID, prefix.READER.invocation),
        (NINTH_PREFIX, ACCEPTED["sha256"]),
    ):
        source = one(source, before, after)
    return source


def transition(version, owner, active, ready, static):
    template = Path(shared_writer.__file__).with_name("sixth143_transition.py").read_text()
    source = prior.prior.advance(prior.prior.prior.advance(template))
    source = advance(prior.advance(source))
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
         and ready["ninth_hourly143_contract"] == prefix.CONTRACT
         and "tenth_hourly143_contract" not in ready and "tenth_hourly143.py" not in files
         and static["contract"]["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready) == ("publication172.py" in files),
         "different or repeated tenth epoch 143 enrollment")
    return shared_writer.derive_next(files, owner, active, ready, static, revision, guard,
                                     preceding="ninth", upcoming="tenth", next_reader=reader, make_transition=transition)
