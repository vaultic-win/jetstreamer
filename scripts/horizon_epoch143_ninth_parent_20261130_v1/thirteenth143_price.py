"""Account for the next epoch 143 replay on its existing guarded allocation."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import thirteenth143_prefix as intake
import twelfth143_prefix as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_848_378, 61_855_654
ACCOUNT = "0f79717572e6dd338932558323ec0703a31d78454e60c3ba00a976fd49ff9c98"
RUNWAY = "87a95e7252adab2ec6d37f3b43e3ea5e19c24134d483d320e9153937a4632f11"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified twelfth checkpoint")
    owner, runway = (files[name][0] for name in ("twelfth143_account.py", "twelfth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different twelfth replay owner or runway")
    ordinals = {"twelfth": "thirteenth", "eleventh": "twelfth", "TWELFTH": "THIRTEENTH", "ELEVENTH": "TWELFTH"}

    def advance(body):
        source = re.sub("|".join(ordinals), lambda match: ordinals[match[0]], body.decode())
        return one(source, previous.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_841_194, 61_848_377)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "thirteenth143_room.py" in files and "thirteenth143_account.py" not in files,
         "missing thirteenth compiler enrollment or duplicate replay admission")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"thirteenth143_account.py": (owner, 0o444), "thirteenth143_runway.py": (runway, 0o444),
                "thirteenth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'twelfth143_account.py','twelfth143_guard.py','twelfth143_runway.py'"
    edit(table, anchor, anchor + ",'thirteenth143_account.py','thirteenth143_guard.py','thirteenth143_runway.py'")
    edit(table, "twelfth143=None, active143_for_retry=False):",
         "twelfth143=None, thirteenth143=None, active143_for_retry=False):")
    edit(table, "def twelfth143_roster():", '''def thirteenth143_roster():
    return complete_roster(False, thirteenth143="prestart")


def thirteenth143_held_quote():
    return complete_roster(False, thirteenth143="postguard")


def twelfth143_roster():''')
    body, mode = out[table]
    active = ("third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or "
              "ninth143 or tenth143 or eleventh143 or twelfth143)")
    need(body.count(active.encode()) == 9, "changed compiler and replay exclusion checks")
    out[table] = body.replace(active.encode(), active.replace("twelfth143)", "twelfth143 or thirteenth143)").encode()), mode
    anchor = '''    priced = room["account"](priced, compiler, third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or ninth143 or tenth143 or eleventh143 or twelfth143 or thirteenth143)
    return priced'''
    edit(table, anchor, anchor.removesuffix("    return priced") + """
    thirteenth_owner = runpy.run_path(str(Path(__file__).with_name("thirteenth143_account.py")))
    thirteenth_price = runpy.run_path(str(Path(__file__).with_name("thirteenth143_runway.py")))
    return thirteenth_price["account"](priced, base["native"]["raw"]["thirteenth_hourly_143_owner"],
                                        thirteenth_owner["native"](), thirteenth143, thirteenth_owner)""")
    loader = "runpy.run_path(str(Path(__file__).with_name('thirteenth143_account.py')))"
    anchor = "    effective143 = twelfth['select'](effective143,twelfth143)"
    edit("continuation_price.py", anchor, anchor + "\n    thirteenth = " + loader
         + "\n    thirteenth143 = thirteenth['native']()\n    effective143 = thirteenth['select'](effective143,thirteenth143)")
    anchor = "twelfth_hourly_143_owner=twelfth143,"
    edit("continuation_price.py", anchor, anchor + " thirteenth_hourly_143_owner=thirteenth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['twelfth_hourly_143_owner'] or raw['eleventh_hourly_143_owner']"
        edit(name, anchor, "raw['thirteenth_hourly_143_owner'] or " + anchor)
    anchor = "    current = twelfth['select'](current,twelfth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    thirteenth = " + loader
         + "\n    thirteenth_owner = thirteenth['native']()\n    current = thirteenth['select'](current,thirteenth_owner)")
    edit("idle143_compute_return.py", "(twelfth if twelfth_owner else eleventh if eleventh_owner",
         "(thirteenth if thirteenth_owner else twelfth if twelfth_owner else eleventh if eleventh_owner")
    marker = "    result = dict(whole, production147_allocation=charge,"
    edit("production_account.py", marker, '''    home_charge = DISK
    geometry = whole.get("thirteenth143_physical")
    if geometry is not None:
        lanes = [lane for lane in geometry["active"] if lane["epoch"] == 147]
        auxiliary = geometry["auxiliaries"]["epoch147_first_hourly"]
        need(geometry["required"] == whole["required_home"], "different thirteenth 143 physical requirement")
        if owner:
            need(len(lanes) == 1 and lanes[0]["guard"] == owner["guard_plan"]
                 and lanes[0]["unit"] == UNIT and lanes[0]["invocation"] == owner["invocation_id"]
                 and lanes[0]["cap"] == WORKSPACE_CAP and auxiliary == CONTROL_CAP,
                 "unaccounted active 147 geometry in thirteenth 143 admission")
        else:
            need(not lanes and auxiliary == DISK, "unaccounted idle 147 reserve in thirteenth 143 admission")
        home_charge = 0
''' + marker)
    edit("production_account.py", 'required_home=whole["required_home"] + DISK',
         'required_home=whole["required_home"] + home_charge')
    edit("production_account.py", 'home_margin=whole["home_margin"] - DISK',
         'home_margin=whole["home_margin"] - home_charge')
    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, thirteenth_hourly143_contract=static["contract"],
                   thirteenth_hourly143_inputs=static["inputs"], thirteenth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
