"""Account for the sixteenth epoch 143 replay and the current publication owner."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sixteenth143_prefix as intake
import fifteenth143_prefix as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_869_845, 61_877_090
ACCOUNT = "c170d756ada79410554adfee5d8f360d534376d7069e242373a042191c950b0a"
RUNWAY = "96653cd5b2b01c3e7a1670b34d8cce57613ff821008e9bc4fa2b2eb0114ccc3d"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified fifteenth checkpoint")
    owner, runway = (files[name][0] for name in ("fifteenth143_account.py", "fifteenth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different fifteenth replay owner or runway")
    names = {"fifteenth": "sixteenth", "fourteenth": "fifteenth",
             "FIFTEENTH": "SIXTEENTH", "FOURTEENTH": "FIFTEENTH"}

    def advance(body):
        source = re.sub("|".join(names), lambda match: names[match[0]], body.decode())
        return one(source, previous.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_862_720, 61_869_844)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def defer_publisher_geometry(source):
    start = '    if whole["publication172_allocation"]["charged"]:\n'
    end = '    whole = runpy.run_path(str(Path(__file__).with_name("mixed_assembly170_cadence.py"))'
    geometry, rest = source.split(start)
    compute, following = rest.split(end)
    source = geometry + end + following
    begin = '    return sixteenth_price["account"]('
    source = one(source, begin, '    whole = sixteenth_price["account"](')
    closing = '                                        sixteenth_owner["native"](), sixteenth143, sixteenth_owner)\n'
    return one(source, closing, closing + start + compute + '    return whole\n')


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "sixteenth143_room.py" in files and "sixteenth143_account.py" not in files,
         "missing sixteenth compiler enrollment or duplicate replay admission")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"sixteenth143_account.py": (owner, 0o444), "sixteenth143_runway.py": (runway, 0o444),
                "sixteenth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'fifteenth143_account.py','fifteenth143_guard.py','fifteenth143_runway.py'"
    edit(table, anchor, anchor + ",'sixteenth143_account.py','sixteenth143_guard.py','sixteenth143_runway.py'")
    edit(table, "fifteenth143=None, active143_for_retry=False):",
         "fifteenth143=None, sixteenth143=None, active143_for_retry=False):")
    edit(table, "def fifteenth143_roster():", """def sixteenth143_roster():
    return complete_roster(False, sixteenth143="prestart")


def sixteenth143_held_quote():
    return complete_roster(False, sixteenth143="postguard")


def fifteenth143_roster():""")
    body, mode = out[table]
    exclusions = ("third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or "
                  "ninth143 or tenth143 or eleventh143 or twelfth143 or thirteenth143 or fourteenth143 or fifteenth143")
    need(body.count(exclusions.encode()) == 12, "changed compiler and replay exclusion checks")
    out[table] = body.replace(exclusions.encode(), (exclusions + " or sixteenth143").encode()), mode
    anchor = '    return runpy.run_path(str(Path(__file__).with_name("bridge169_cadence.py")))["account"](whole)'
    edit(table, anchor, """    # Price the physical runway after the scalar debits. The shared physical
    # floor independently accounts for the same native write owners.
    whole = runpy.run_path(str(Path(__file__).with_name("bridge169_cadence.py")))["account"](whole)
    sixteenth_owner = runpy.run_path(str(Path(__file__).with_name("sixteenth143_account.py")))
    sixteenth_price = runpy.run_path(str(Path(__file__).with_name("sixteenth143_runway.py")))
    return sixteenth_price["account"](whole, base["native"]["raw"]["sixteenth_hourly_143_owner"],
                                        sixteenth_owner["native"](), sixteenth143, sixteenth_owner)
""".rstrip())
    body, mode = out[table]
    out[table] = defer_publisher_geometry(body.decode()).encode(), mode
    loader = "runpy.run_path(str(Path(__file__).with_name('sixteenth143_account.py')))"
    anchor = "    effective143 = fifteenth['select'](effective143,fifteenth143)"
    edit("continuation_price.py", anchor, anchor + "\n    sixteenth = " + loader
         + "\n    sixteenth143 = sixteenth['native']()\n    effective143 = sixteenth['select'](effective143,sixteenth143)")
    anchor = "fifteenth_hourly_143_owner=fifteenth143,"
    edit("continuation_price.py", anchor, anchor + " sixteenth_hourly_143_owner=sixteenth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['fifteenth_hourly_143_owner'] or raw['fourteenth_hourly_143_owner']"
        edit(name, anchor, "raw['sixteenth_hourly_143_owner'] or " + anchor)
    anchor = "    current = fifteenth_replay['select'](current,fifteenth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    sixteenth_replay = " + loader
         + "\n    sixteenth_owner = sixteenth_replay['native']()\n    current = sixteenth_replay['select'](current,sixteenth_owner)")
    edit("idle143_compute_return.py", "(fifteenth_replay if fifteenth_owner else fourteenth_replay if fourteenth_owner",
         "(sixteenth_replay if sixteenth_owner else fifteenth_replay if fifteenth_owner else fourteenth_replay if fourteenth_owner")
    edit("production_account.py", 'geometry = whole.get("fifteenth143_physical")',
         'geometry = whole.get("sixteenth143_physical") or whole.get("fifteenth143_physical")')

    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, sixteenth_hourly143_contract=static["contract"],
                   sixteenth_hourly143_inputs=static["inputs"], sixteenth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
