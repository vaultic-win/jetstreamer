"""Account for the next epoch 143 replay on its existing guarded allocation."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twelfth143_prefix as intake
import eleventh143_prefix as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_841_194, 61_848_377
ACCOUNT = "d57bb13a64219bfcdcdc658edc11c3dc7bfb2e27f9af3ec0d284c715ca6257a5"
RUNWAY = "4900c63ea2b9614cd29685afe6c26c2de3d2a9f68b4f55e26ba3a207ca2e959b"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified eleventh checkpoint")
    owner, runway = (files[name][0] for name in ("eleventh143_account.py", "eleventh143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different eleventh replay owner or runway")
    ordinals = {"eleventh": "twelfth", "tenth": "eleventh", "ELEVENTH": "TWELFTH", "TENTH": "ELEVENTH"}

    def advance(body):
        source = re.sub("|".join(ordinals), lambda match: ordinals[match[0]], body.decode())
        return one(source, previous.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_834_191, 61_841_193)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "twelfth143_room.py" in files and "twelfth143_account.py" not in files,
         "missing twelfth compiler enrollment or duplicate replay admission")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"twelfth143_account.py": (owner, 0o444), "twelfth143_runway.py": (runway, 0o444),
                "twelfth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'eleventh143_account.py','eleventh143_guard.py','eleventh143_runway.py'"
    edit(table, anchor, anchor + ",'twelfth143_account.py','twelfth143_guard.py','twelfth143_runway.py'")
    edit(table, "eleventh143=None, active143_for_retry=False):",
         "eleventh143=None, twelfth143=None, active143_for_retry=False):")
    edit(table, "def eleventh143_roster():", '''def twelfth143_roster():
    return complete_roster(False, twelfth143="prestart")


def twelfth143_held_quote():
    return complete_roster(False, twelfth143="postguard")


def eleventh143_roster():''')
    body, mode = out[table]
    active = "third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or ninth143 or tenth143 or eleventh143)"
    need(body.count(active.encode()) == 8, "changed compiler and replay exclusion checks")
    out[table] = body.replace(active.encode(), active.replace("eleventh143)", "eleventh143 or twelfth143)").encode()), mode
    anchor = '    return closed146["settle"](priced, evidence["read"], need)'
    edit(table, anchor, '''    priced = closed146["settle"](priced, evidence["read"], need)
    twelfth_owner = runpy.run_path(str(Path(__file__).with_name("twelfth143_account.py")))
    twelfth_price = runpy.run_path(str(Path(__file__).with_name("twelfth143_runway.py")))
    return twelfth_price["account"](priced, base["native"]["raw"]["twelfth_hourly_143_owner"],
                                    twelfth_owner["native"](), twelfth143, twelfth_owner)''')
    loader = "runpy.run_path(str(Path(__file__).with_name('twelfth143_account.py')))"
    anchor = "    effective143 = eleventh['select'](effective143,eleventh143)"
    edit("continuation_price.py", anchor, anchor + "\n    twelfth = " + loader
         + "\n    twelfth143 = twelfth['native']()\n    effective143 = twelfth['select'](effective143,twelfth143)")
    anchor = "eleventh_hourly_143_owner=eleventh143,"
    edit("continuation_price.py", anchor, anchor + " twelfth_hourly_143_owner=twelfth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['eleventh_hourly_143_owner'] or raw['tenth_hourly_143_owner']"
        edit(name, anchor, "raw['twelfth_hourly_143_owner'] or " + anchor)
    anchor = "    current = eleventh['select'](current,eleventh_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    twelfth = " + loader
         + "\n    twelfth_owner = twelfth['native']()\n    current = twelfth['select'](current,twelfth_owner)")
    edit("idle143_compute_return.py", "(eleventh if eleventh_owner else tenth if tenth_owner",
         "(twelfth if twelfth_owner else eleventh if eleventh_owner else tenth if tenth_owner")
    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, twelfth_hourly143_contract=static["contract"],
                   twelfth_hourly143_inputs=static["inputs"], twelfth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
