"""Charge the next epoch 143 checkpoint against its retained compute and live disk."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twentieth143_prefix as intake
import nineteenth143_prefix as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_898_775, 61_906_103
ACCOUNT = "e5d14bc9a6d9f3bdb22324b15c27556d1af6690844184777105428edce8a750a"
RUNWAY = "96bf9a5bb405fefd4f9139e949f2dd06636b9fbd3b9bde9939237b80968f517c"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified nineteenth checkpoint")
    owner, runway = (files[name][0] for name in ("nineteenth143_account.py", "nineteenth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different nineteenth replay owner or runway")
    names = {"nineteenth": "twentieth", "eighteenth": "nineteenth",
             "NINETEENTH": "TWENTIETH", "EIGHTEENTH": "NINETEENTH"}

    def advance(body):
        source = re.sub("|".join(names), lambda match: names[match[0]], body.decode())
        return one(source, previous.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_891_316, 61_898_774)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "twentieth143_room.py" in files and "twentieth143_account.py" not in files,
         "missing booked compiler or repeated replay enrollment")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"twentieth143_account.py": (owner, 0o444), "twentieth143_runway.py": (runway, 0o444),
                "twentieth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'nineteenth143_account.py','nineteenth143_guard.py','nineteenth143_runway.py'"
    edit(table, anchor, anchor + ",'twentieth143_account.py','twentieth143_guard.py','twentieth143_runway.py'")
    edit(table, "nineteenth143=None, active143_for_retry=False):",
         "nineteenth143=None, twentieth143=None, active143_for_retry=False):")
    edit(table, "def nineteenth143_roster():", '''def twentieth143_roster():
    return complete_roster(False, twentieth143="prestart")


def twentieth143_held_quote():
    return complete_roster(False, twentieth143="postguard")


def nineteenth143_roster():''')
    body, mode = out[table]
    suffix = b"or eighteenth143 or nineteenth143)"
    need(body.count(suffix) == 16, "different compiler and replay exclusion checks")
    out[table] = body.replace(suffix, b"or eighteenth143 or nineteenth143 or twentieth143)"), mode
    anchor = '    if whole["publication172_allocation"]["charged"]:\n        helper = Path(__file__).with_name("resume167_price.py")'
    edit(table, anchor, '''    twentieth_owner = runpy.run_path(str(Path(__file__).with_name("twentieth143_account.py")))
    twentieth_price = runpy.run_path(str(Path(__file__).with_name("twentieth143_runway.py")))
    whole = twentieth_price["account"](whole, base["native"]["raw"]["twentieth_hourly_143_owner"],
                                         twentieth_owner["native"](), twentieth143, twentieth_owner)
''' + anchor)
    loader = "runpy.run_path(str(Path(__file__).with_name('twentieth143_account.py')))"
    anchor = "    effective143 = nineteenth['select'](effective143,nineteenth143)"
    edit("continuation_price.py", anchor, anchor + "\n    twentieth = " + loader
         + "\n    twentieth143 = twentieth['native']()\n    effective143 = twentieth['select'](effective143,twentieth143)")
    anchor = "nineteenth_hourly_143_owner=nineteenth143,"
    edit("continuation_price.py", anchor, anchor + " twentieth_hourly_143_owner=twentieth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['nineteenth_hourly_143_owner'] or raw['eighteenth_hourly_143_owner']"
        edit(name, anchor, "raw['twentieth_hourly_143_owner'] or " + anchor)
    anchor = "    current = nineteenth_replay['select'](current,nineteenth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    twentieth_replay = " + loader
         + "\n    twentieth_owner = twentieth_replay['native']()\n    current = twentieth_replay['select'](current,twentieth_owner)")
    anchor = "(nineteenth_replay if nineteenth_owner else eighteenth_replay if eighteenth_owner"
    edit("idle143_compute_return.py", anchor, anchor.replace("(", "(twentieth_replay if twentieth_owner else ", 1))
    edit("production_account.py", 'geometry = whole.get("nineteenth143_physical")',
         'geometry = whole.get("twentieth143_physical") or whole.get("nineteenth143_physical")')

    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, twentieth_hourly143_contract=static["contract"],
                   twentieth_hourly143_inputs=static["inputs"], twentieth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
