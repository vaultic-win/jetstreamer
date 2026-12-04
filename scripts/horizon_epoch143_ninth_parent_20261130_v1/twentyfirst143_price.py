"""Charge the next epoch 143 checkpoint against its retained compute and live disk."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twentyfirst143_prefix as intake
import twentieth143_prefix as previous
from sixth143_parent import one
from sixth143_price import section
from nineteenth143_independent_compiler import propagate_member_hashes

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_906_104, 61_913_346
ACCOUNT = "d37de4bc29ca68543dbb7d6fa50ad516eb386cfd09a0985941bef3ae2b8b399c"
RUNWAY = "37cdac12c470037953650438f04cfc4214a9607fdee23e8f79f5db0808fe9386"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified twentieth checkpoint")
    owner, runway = (files[name][0] for name in ("twentieth143_account.py", "twentieth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different twentieth replay owner or runway")
    names = {"twentieth": "twentyfirst", "nineteenth": "twentieth",
             "TWENTIETH": "TWENTYFIRST", "NINETEENTH": "TWENTIETH"}

    def advance(body):
        source = re.sub("|".join(names), lambda match: names[match[0]], body.decode())
        return one(source, previous.READER.invocation, intake.READER.invocation).replace(
            "twentyfirst-hourly-20261203-v1", "twentyfirst-hourly-20261204-v1")

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_898_775, 61_906_103)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "twentyfirst143_room.py" in files and "twentyfirst143_account.py" not in files,
         "missing booked compiler or repeated replay enrollment")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"twentyfirst143_account.py": (owner, 0o444), "twentyfirst143_runway.py": (runway, 0o444),
                "twentyfirst143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'twentieth143_account.py','twentieth143_guard.py','twentieth143_runway.py'"
    edit(table, anchor, anchor + ",'twentyfirst143_account.py','twentyfirst143_guard.py','twentyfirst143_runway.py'")
    edit(table, "twentieth143=None, active143_for_retry=False):",
         "twentieth143=None, twentyfirst143=None, active143_for_retry=False):")
    edit(table, "def twentieth143_roster():", '''def twentyfirst143_roster():
    return complete_roster(False, twentyfirst143="prestart")


def twentyfirst143_held_quote():
    return complete_roster(False, twentyfirst143="postguard")


def twentieth143_roster():''')
    body, mode = out[table]
    suffix = b"or nineteenth143 or twentieth143)"
    need(body.count(suffix) == 17, "different compiler and replay exclusion checks")
    out[table] = body.replace(suffix, b"or nineteenth143 or twentieth143 or twentyfirst143)"), mode
    anchor = '    if whole["publication172_allocation"]["charged"]:\n        helper = Path(__file__).with_name("resume167_price.py")'
    edit(table, anchor, '''    twentyfirst_owner = runpy.run_path(str(Path(__file__).with_name("twentyfirst143_account.py")))
    twentyfirst_price = runpy.run_path(str(Path(__file__).with_name("twentyfirst143_runway.py")))
    whole = twentyfirst_price["account"](whole, base["native"]["raw"]["twentyfirst_hourly_143_owner"],
                                         twentyfirst_owner["native"](), twentyfirst143, twentyfirst_owner)
''' + anchor)
    loader = "runpy.run_path(str(Path(__file__).with_name('twentyfirst143_account.py')))"
    anchor = "    effective143 = twentieth['select'](effective143,twentieth143)"
    edit("continuation_price.py", anchor, anchor + "\n    twentyfirst = " + loader
         + "\n    twentyfirst143 = twentyfirst['native']()\n    effective143 = twentyfirst['select'](effective143,twentyfirst143)")
    anchor = "twentieth_hourly_143_owner=twentieth143,"
    edit("continuation_price.py", anchor, anchor + " twentyfirst_hourly_143_owner=twentyfirst143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['twentieth_hourly_143_owner'] or raw['nineteenth_hourly_143_owner']"
        edit(name, anchor, "raw['twentyfirst_hourly_143_owner'] or " + anchor)
    anchor = "    current = twentieth_replay['select'](current,twentieth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    twentyfirst_replay = " + loader
         + "\n    twentyfirst_owner = twentyfirst_replay['native']()\n    current = twentyfirst_replay['select'](current,twentyfirst_owner)")
    anchor = "(twentieth_replay if twentieth_owner else nineteenth_replay if nineteenth_owner"
    edit("idle143_compute_return.py", anchor, anchor.replace("(", "(twentyfirst_replay if twentyfirst_owner else ", 1))
    edit("production_account.py", 'geometry = whole.get("twentieth143_physical")',
         'geometry = whole.get("twentyfirst143_physical") or whole.get("twentieth143_physical")')

    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, twentyfirst_hourly143_contract=static["contract"],
                   twentyfirst_hourly143_inputs=static["inputs"], twentyfirst_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    propagate_member_hashes({name: body for name, (body, _) in files.items() if name.endswith(".py")}, out)
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
