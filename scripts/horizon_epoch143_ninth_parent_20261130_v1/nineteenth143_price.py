"""Charge the next epoch 143 checkpoint against its retained compute and live disk."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nineteenth143_prefix as intake
import eighteenth143_prefix as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_891_316, 61_898_774
ACCOUNT = "b4fa96c258af16137200c809649c1844b3d684179be9b956dc428a0894229d2d"
RUNWAY = "7459effb5f56ce443672b338c45634a508374fcd76847b2a10838425e2107941"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified eighteenth checkpoint")
    owner, runway = (files[name][0] for name in ("eighteenth143_account.py", "eighteenth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different eighteenth replay owner or runway")
    names = {"eighteenth": "nineteenth", "seventeenth": "eighteenth",
             "EIGHTEENTH": "NINETEENTH", "SEVENTEENTH": "EIGHTEENTH"}

    def advance(body):
        source = re.sub("|".join(names), lambda match: names[match[0]], body.decode())
        return one(source, previous.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_884_020, 61_891_315)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "nineteenth143_room.py" in files and "nineteenth143_account.py" not in files,
         "missing booked compiler or repeated replay enrollment")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"nineteenth143_account.py": (owner, 0o444), "nineteenth143_runway.py": (runway, 0o444),
                "nineteenth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'eighteenth143_account.py','eighteenth143_guard.py','eighteenth143_runway.py'"
    edit(table, anchor, anchor + ",'nineteenth143_account.py','nineteenth143_guard.py','nineteenth143_runway.py'")
    edit(table, "eighteenth143=None, active143_for_retry=False):",
         "eighteenth143=None, nineteenth143=None, active143_for_retry=False):")
    edit(table, "def eighteenth143_roster():", '''def nineteenth143_roster():
    return complete_roster(False, nineteenth143="prestart")


def nineteenth143_held_quote():
    return complete_roster(False, nineteenth143="postguard")


def eighteenth143_roster():''')
    body, mode = out[table]
    suffix = b"or seventeenth143 or eighteenth143)"
    need(body.count(suffix) == 15, "different compiler and replay exclusion checks")
    out[table] = body.replace(suffix, b"or seventeenth143 or eighteenth143 or nineteenth143)"), mode
    anchor = '    if whole["publication172_allocation"]["charged"]:\n        helper = Path(__file__).with_name("resume167_price.py")'
    edit(table, anchor, '''    nineteenth_owner = runpy.run_path(str(Path(__file__).with_name("nineteenth143_account.py")))
    nineteenth_price = runpy.run_path(str(Path(__file__).with_name("nineteenth143_runway.py")))
    whole = nineteenth_price["account"](whole, base["native"]["raw"]["nineteenth_hourly_143_owner"],
                                         nineteenth_owner["native"](), nineteenth143, nineteenth_owner)
''' + anchor)
    loader = "runpy.run_path(str(Path(__file__).with_name('nineteenth143_account.py')))"
    anchor = "    effective143 = eighteenth['select'](effective143,eighteenth143)"
    edit("continuation_price.py", anchor, anchor + "\n    nineteenth = " + loader
         + "\n    nineteenth143 = nineteenth['native']()\n    effective143 = nineteenth['select'](effective143,nineteenth143)")
    anchor = "eighteenth_hourly_143_owner=eighteenth143,"
    edit("continuation_price.py", anchor, anchor + " nineteenth_hourly_143_owner=nineteenth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['eighteenth_hourly_143_owner'] or raw['seventeenth_hourly_143_owner']"
        edit(name, anchor, "raw['nineteenth_hourly_143_owner'] or " + anchor)
    anchor = "    current = eighteenth_replay['select'](current,eighteenth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    nineteenth_replay = " + loader
         + "\n    nineteenth_owner = nineteenth_replay['native']()\n    current = nineteenth_replay['select'](current,nineteenth_owner)")
    anchor = "(eighteenth_replay if eighteenth_owner else seventeenth_replay if seventeenth_owner"
    edit("idle143_compute_return.py", anchor, anchor.replace("(", "(nineteenth_replay if nineteenth_owner else ", 1))
    edit("production_account.py", 'geometry = whole.get("eighteenth143_physical")',
         'geometry = whole.get("nineteenth143_physical") or whole.get("eighteenth143_physical")')

    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, nineteenth_hourly143_contract=static["contract"],
                   nineteenth_hourly143_inputs=static["inputs"], nineteenth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
