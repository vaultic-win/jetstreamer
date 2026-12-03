"""Charge the next epoch 143 checkpoint against its retained compute and live disk."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eighteenth143_prefix as intake
import seventeenth143_prefix as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_884_020, 61_891_315
ACCOUNT = "f1166c355044f3779d865cfa7eafe80e6ba710f8dd7e8806dfc85a35f69d1462"
RUNWAY = "4f357477e4c0a2e82e7c25c37afd39f6f9755cb53ca06d11beef355114271dda"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified seventeenth checkpoint")
    owner, runway = (files[name][0] for name in ("seventeenth143_account.py", "seventeenth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different seventeenth replay owner or runway")
    names = {"seventeenth": "eighteenth", "sixteenth": "seventeenth",
             "SEVENTEENTH": "EIGHTEENTH", "SIXTEENTH": "SEVENTEENTH"}

    def advance(body):
        source = re.sub("|".join(names), lambda match: names[match[0]], body.decode())
        source = source.replace("eighteenth-hourly-20261202-v1", "eighteenth-hourly-20261203-v1")
        return one(source, previous.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_877_091, 61_884_019)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "eighteenth143_room.py" in files and "eighteenth143_account.py" not in files,
         "missing booked compiler or repeated replay enrollment")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"eighteenth143_account.py": (owner, 0o444), "eighteenth143_runway.py": (runway, 0o444),
                "eighteenth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'seventeenth143_account.py','seventeenth143_guard.py','seventeenth143_runway.py'"
    edit(table, anchor, anchor + ",'eighteenth143_account.py','eighteenth143_guard.py','eighteenth143_runway.py'")
    edit(table, "seventeenth143=None, active143_for_retry=False):",
         "seventeenth143=None, eighteenth143=None, active143_for_retry=False):")
    edit(table, "def seventeenth143_roster():", '''def eighteenth143_roster():
    return complete_roster(False, eighteenth143="prestart")


def eighteenth143_held_quote():
    return complete_roster(False, eighteenth143="postguard")


def seventeenth143_roster():''')
    body, mode = out[table]
    suffix = b"or sixteenth143 or seventeenth143)"
    need(body.count(suffix) == 14, "different compiler and replay exclusion checks")
    out[table] = body.replace(suffix, b"or sixteenth143 or seventeenth143 or eighteenth143)"), mode
    anchor = '    if whole["publication172_allocation"]["charged"]:\n        helper = Path(__file__).with_name("resume167_price.py")'
    edit(table, anchor, '''    eighteenth_owner = runpy.run_path(str(Path(__file__).with_name("eighteenth143_account.py")))
    eighteenth_price = runpy.run_path(str(Path(__file__).with_name("eighteenth143_runway.py")))
    whole = eighteenth_price["account"](whole, base["native"]["raw"]["eighteenth_hourly_143_owner"],
                                         eighteenth_owner["native"](), eighteenth143, eighteenth_owner)
''' + anchor)
    loader = "runpy.run_path(str(Path(__file__).with_name('eighteenth143_account.py')))"
    anchor = "    effective143 = seventeenth['select'](effective143,seventeenth143)"
    edit("continuation_price.py", anchor, anchor + "\n    eighteenth = " + loader
         + "\n    eighteenth143 = eighteenth['native']()\n    effective143 = eighteenth['select'](effective143,eighteenth143)")
    anchor = "seventeenth_hourly_143_owner=seventeenth143,"
    edit("continuation_price.py", anchor, anchor + " eighteenth_hourly_143_owner=eighteenth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['seventeenth_hourly_143_owner'] or raw['sixteenth_hourly_143_owner']"
        edit(name, anchor, "raw['eighteenth_hourly_143_owner'] or " + anchor)
    anchor = "    current = seventeenth_replay['select'](current,seventeenth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    eighteenth_replay = " + loader
         + "\n    eighteenth_owner = eighteenth_replay['native']()\n    current = eighteenth_replay['select'](current,eighteenth_owner)")
    anchor = "(seventeenth_replay if seventeenth_owner else sixteenth_replay if sixteenth_owner"
    edit("idle143_compute_return.py", anchor, anchor.replace("(", "(eighteenth_replay if eighteenth_owner else ", 1))
    edit("production_account.py", 'geometry = whole.get("seventeenth143_physical")',
         'geometry = whole.get("eighteenth143_physical") or whole.get("seventeenth143_physical")')

    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, eighteenth_hourly143_contract=static["contract"],
                   eighteenth_hourly143_inputs=static["inputs"], eighteenth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
