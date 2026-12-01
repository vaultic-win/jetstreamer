"""Account for the next epoch 143 replay on its existing guarded allocation."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_prefix as intake
import tenth143_inputs as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_834_191, 61_841_193
ACCOUNT = "2f7010903c403783c805e85f1717d7755166a86397e660c025dc382a631275b0"
RUNWAY = "297404421c8e9e5f4b18de03fecd930318a700c6afa322b4d35a922705344b5a"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified tenth checkpoint")
    owner, runway = (files[name][0] for name in ("tenth143_account.py", "tenth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different tenth replay owner or runway")
    ordinals = {"tenth": "eleventh", "ninth": "tenth", "TENTH": "ELEVENTH", "NINTH": "TENTH"}

    def advance(body):
        source = re.sub("|".join(ordinals), lambda match: ordinals[match[0]], body.decode())
        source = source.replace("eleventh-hourly-20261130-v1", "eleventh-hourly-20261201-v1")
        return one(source, previous.prefix.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), previous.ACCEPTED["sha256"], accepted["sha256"])
    runway = one(runway, "(61_832_752, 61_834_190)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "eleventh143_room.py" in files and "eleventh143_account.py" not in files,
         "missing eleventh compiler enrollment or duplicate replay admission")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"eleventh143_account.py": (owner, 0o444), "eleventh143_runway.py": (runway, 0o444),
                "eleventh143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'tenth143_account.py','tenth143_guard.py','tenth143_runway.py'"
    edit(table, anchor, anchor + ",'eleventh143_account.py','eleventh143_guard.py','eleventh143_runway.py'")
    edit(table, "tenth143=None, active143_for_retry=False):",
         "tenth143=None, eleventh143=None, active143_for_retry=False):")
    edit(table, "def tenth143_roster():", '''def eleventh143_roster():
    return complete_roster(False, eleventh143="prestart")


def eleventh143_held_quote():
    return complete_roster(False, eleventh143="postguard")


def tenth143_roster():''')
    body, mode = out[table]
    active = "third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or ninth143 or tenth143)"
    need(body.count(active.encode()) == 7, "changed compiler and replay exclusion checks")
    out[table] = body.replace(active.encode(), active.replace("tenth143)", "tenth143 or eleventh143)").encode()), mode
    anchor = '    return room["account"](debited, compiler, ' + active.replace("tenth143)", "tenth143 or eleventh143)")
    edit(table, anchor, anchor.replace("return ", "debited = ") + '''
    eleventh_owner = runpy.run_path(str(Path(__file__).with_name("eleventh143_account.py")))
    eleventh_price = runpy.run_path(str(Path(__file__).with_name("eleventh143_runway.py")))
    return eleventh_price["account"](debited, base["native"]["raw"]["eleventh_hourly_143_owner"], eleventh_owner["native"](), eleventh143, eleventh_owner)''')
    loader = "runpy.run_path(str(Path(__file__).with_name('eleventh143_account.py')))"
    anchor = "    effective143 = tenth['select'](effective143,tenth143)"
    edit("continuation_price.py", anchor, anchor + "\n    eleventh = " + loader
         + "\n    eleventh143 = eleventh['native']()\n    effective143 = eleventh['select'](effective143,eleventh143)")
    anchor = "tenth_hourly_143_owner=tenth143,"
    edit("continuation_price.py", anchor, anchor + " eleventh_hourly_143_owner=eleventh143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['tenth_hourly_143_owner'] or raw['ninth_hourly_143_owner']"
        edit(name, anchor, "raw['eleventh_hourly_143_owner'] or " + anchor)
    anchor = "    current = tenth['select'](current,tenth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    eleventh = " + loader
         + "\n    eleventh_owner = eleventh['native']()\n    current = eleventh['select'](current,eleventh_owner)")
    edit("idle143_compute_return.py", "(tenth if tenth_owner else ninth if ninth_owner",
         "(eleventh if eleventh_owner else tenth if tenth_owner else ninth if ninth_owner")
    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, eleventh_hourly143_contract=static["contract"],
                   eleventh_hourly143_inputs=static["inputs"], eleventh_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
