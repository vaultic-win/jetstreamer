"""Account for the fifteenth epoch 143 replay and the current publication owner."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fifteenth143_prefix as intake
import fourteenth143_prefix as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_862_720, 61_869_844
ACCOUNT = "c50e85e2d13f97a04c87ad318e3cd006ce2f7ed04d2a57ee48d0f1cd100aa425"
RUNWAY = "28f2e8596dd90efcc93d6b9eb45b7d306ffa9b5591cebaca0ad09beffb6f6335"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified fourteenth checkpoint")
    owner, runway = (files[name][0] for name in ("fourteenth143_account.py", "fourteenth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different fourteenth replay owner or runway")
    names = {"fourteenth": "fifteenth", "thirteenth": "fourteenth",
             "FOURTEENTH": "FIFTEENTH", "THIRTEENTH": "FOURTEENTH"}

    def advance(body):
        source = re.sub("|".join(names), lambda match: names[match[0]], body.decode())
        source = source.replace("fifteenth-hourly-20261201", "fifteenth-hourly-20261202")
        return one(source, previous.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_855_655, 61_862_719)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "fifteenth143_room.py" in files and "fifteenth143_account.py" not in files,
         "missing fifteenth compiler enrollment or duplicate replay admission")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"fifteenth143_account.py": (owner, 0o444), "fifteenth143_runway.py": (runway, 0o444),
                "fifteenth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'fourteenth143_account.py','fourteenth143_guard.py','fourteenth143_runway.py'"
    edit(table, anchor, anchor + ",'fifteenth143_account.py','fifteenth143_guard.py','fifteenth143_runway.py'")
    edit(table, "fourteenth143=None, active143_for_retry=False):",
         "fourteenth143=None, fifteenth143=None, active143_for_retry=False):")
    edit(table, "def fourteenth143_roster():", """def fifteenth143_roster():
    return complete_roster(False, fifteenth143="prestart")


def fifteenth143_held_quote():
    return complete_roster(False, fifteenth143="postguard")


def fourteenth143_roster():""")
    body, mode = out[table]
    exclusions = ("third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or "
                  "ninth143 or tenth143 or eleventh143 or twelfth143 or thirteenth143 or fourteenth143")
    need(body.count(exclusions.encode()) == 11, "changed compiler and replay exclusion checks")
    out[table] = body.replace(exclusions.encode(), (exclusions + " or fifteenth143").encode()), mode
    anchor = '    if whole["publication172_allocation"]["charged"]:'
    edit(table, anchor, """    fifteenth_owner = runpy.run_path(str(Path(__file__).with_name("fifteenth143_account.py")))
    fifteenth_price = runpy.run_path(str(Path(__file__).with_name("fifteenth143_runway.py")))
    whole = fifteenth_price["account"](whole, base["native"]["raw"]["fifteenth_hourly_143_owner"],
                                        fifteenth_owner["native"](), fifteenth143, fifteenth_owner)
""" + anchor)
    loader = "runpy.run_path(str(Path(__file__).with_name('fifteenth143_account.py')))"
    anchor = "    effective143 = fourteenth['select'](effective143,fourteenth143)"
    edit("continuation_price.py", anchor, anchor + "\n    fifteenth = " + loader
         + "\n    fifteenth143 = fifteenth['native']()\n    effective143 = fifteenth['select'](effective143,fifteenth143)")
    anchor = "fourteenth_hourly_143_owner=fourteenth143,"
    edit("continuation_price.py", anchor, anchor + " fifteenth_hourly_143_owner=fifteenth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['fourteenth_hourly_143_owner'] or raw['thirteenth_hourly_143_owner']"
        edit(name, anchor, "raw['fifteenth_hourly_143_owner'] or " + anchor)
    anchor = "    current = fourteenth_replay['select'](current,fourteenth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    fifteenth_replay = " + loader
         + "\n    fifteenth_owner = fifteenth_replay['native']()\n    current = fifteenth_replay['select'](current,fifteenth_owner)")
    edit("idle143_compute_return.py", "(fourteenth_replay if fourteenth_owner else thirteenth if thirteenth_owner",
         "(fifteenth_replay if fifteenth_owner else fourteenth_replay if fourteenth_owner else thirteenth if thirteenth_owner")
    edit("production_account.py", 'geometry = whole.get("fourteenth143_physical")',
         'geometry = whole.get("fifteenth143_physical") or whole.get("fourteenth143_physical")')

    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, fifteenth_hourly143_contract=static["contract"],
                   fifteenth_hourly143_inputs=static["inputs"], fifteenth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
