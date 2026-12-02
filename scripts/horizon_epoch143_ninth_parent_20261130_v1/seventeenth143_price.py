"""Charge the next epoch 143 checkpoint against its retained compute and live disk."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import seventeenth143_prefix as intake
import sixteenth143_prefix as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_877_091, 61_884_019
ACCOUNT = "2cb576b0cfe16b73f3c8a37f3e16fdcb3eba28dc14ea890d1e8438da4234b8d6"
RUNWAY = "3a8b44fad83ed77ba26ec6cd964aca3091114566102a5b141074e42d1b42cd63"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified sixteenth checkpoint")
    owner, runway = (files[name][0] for name in ("sixteenth143_account.py", "sixteenth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different sixteenth replay owner or runway")
    names = {"sixteenth": "seventeenth", "fifteenth": "sixteenth",
             "SIXTEENTH": "SEVENTEENTH", "FIFTEENTH": "SIXTEENTH"}

    def advance(body):
        source = re.sub("|".join(names), lambda match: names[match[0]], body.decode())
        return one(source, previous.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_869_845, 61_877_090)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "seventeenth143_room.py" in files and "seventeenth143_account.py" not in files,
         "missing booked compiler or repeated replay enrollment")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"seventeenth143_account.py": (owner, 0o444), "seventeenth143_runway.py": (runway, 0o444),
                "seventeenth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'sixteenth143_account.py','sixteenth143_guard.py','sixteenth143_runway.py'"
    edit(table, anchor, anchor + ",'seventeenth143_account.py','seventeenth143_guard.py','seventeenth143_runway.py'")
    edit(table, "sixteenth143=None, active143_for_retry=False):",
         "sixteenth143=None, seventeenth143=None, active143_for_retry=False):")
    edit(table, "def sixteenth143_roster():", '''def seventeenth143_roster():
    return complete_roster(False, seventeenth143="prestart")


def seventeenth143_held_quote():
    return complete_roster(False, seventeenth143="postguard")


def sixteenth143_roster():''')
    body, mode = out[table]
    suffix = b"or fifteenth143 or sixteenth143)"
    need(body.count(suffix) == 13, "different compiler and replay exclusion checks")
    out[table] = body.replace(suffix, b"or fifteenth143 or sixteenth143 or seventeenth143)"), mode
    anchor = '    if whole["publication172_allocation"]["charged"]:\n        helper = Path(__file__).with_name("resume167_price.py")'
    edit(table, anchor, '''    seventeenth_owner = runpy.run_path(str(Path(__file__).with_name("seventeenth143_account.py")))
    seventeenth_price = runpy.run_path(str(Path(__file__).with_name("seventeenth143_runway.py")))
    whole = seventeenth_price["account"](whole, base["native"]["raw"]["seventeenth_hourly_143_owner"],
                                         seventeenth_owner["native"](), seventeenth143, seventeenth_owner)
''' + anchor)
    loader = "runpy.run_path(str(Path(__file__).with_name('seventeenth143_account.py')))"
    anchor = "    effective143 = sixteenth['select'](effective143,sixteenth143)"
    edit("continuation_price.py", anchor, anchor + "\n    seventeenth = " + loader
         + "\n    seventeenth143 = seventeenth['native']()\n    effective143 = seventeenth['select'](effective143,seventeenth143)")
    anchor = "sixteenth_hourly_143_owner=sixteenth143,"
    edit("continuation_price.py", anchor, anchor + " seventeenth_hourly_143_owner=seventeenth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['sixteenth_hourly_143_owner'] or raw['fifteenth_hourly_143_owner']"
        edit(name, anchor, "raw['seventeenth_hourly_143_owner'] or " + anchor)
    anchor = "    current = sixteenth_replay['select'](current,sixteenth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    seventeenth_replay = " + loader
         + "\n    seventeenth_owner = seventeenth_replay['native']()\n    current = seventeenth_replay['select'](current,seventeenth_owner)")
    anchor = "(sixteenth_replay if sixteenth_owner else fifteenth_replay if fifteenth_owner"
    edit("idle143_compute_return.py", anchor, anchor.replace("(", "(seventeenth_replay if seventeenth_owner else ", 1))
    edit("production_account.py", 'geometry = whole.get("sixteenth143_physical")',
         'geometry = whole.get("seventeenth143_physical") or whole.get("sixteenth143_physical")')

    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, seventeenth_hourly143_contract=static["contract"],
                   seventeenth_hourly143_inputs=static["inputs"], seventeenth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
