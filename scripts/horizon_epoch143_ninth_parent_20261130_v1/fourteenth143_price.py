"""Account for the fourteenth epoch 143 replay and the current publication owner."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fourteenth143_prefix as intake
import thirteenth143_prefix as previous
from sixth143_parent import one
from sixth143_price import section

need, read, reference = intake.need, intake.read, intake.reference
FIRST, LAST = 61_855_655, 61_862_719
ACCOUNT = "6fb82685c19a0301d8381d92ef4204eef6475c41503e1717f713142021f7fc02"
RUNWAY = "5cf300d5c7e0b9b4b4982545d4d63927bd1079058fddc3bb98aa55418d3864c7"


def controls(files, contract):
    accepted = reference(intake.READER.acceptance)
    closed = read(accepted)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == intake.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified thirteenth checkpoint")
    owner, runway = (files[name][0] for name in ("thirteenth143_account.py", "thirteenth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different thirteenth replay owner or runway")
    ordinals = {"thirteenth": "fourteenth", "twelfth": "thirteenth",
                "THIRTEENTH": "FOURTEENTH", "TWELFTH": "THIRTEENTH"}

    def advance(body):
        source = re.sub("|".join(ordinals), lambda match: ordinals[match[0]], body.decode())
        return one(source, previous.READER.invocation, intake.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), reference(previous.READER.acceptance)["sha256"], accepted["sha256"])
    runway = one(runway, "(61_848_378, 61_855_654)", f"({FIRST:_}, {LAST:_})")
    original = '        budget, priced = physical["physical_admission"](whole, phase, current, remaining, contract["runtime_max_seconds"])'
    runway = one(runway, original, '''        publisher = whole["publication172_allocation"]
        writes = {}
        if publisher["charged"]:
            need(publisher["epoch"] == 172 and publisher["metadata_bytes"] == publisher["additional_home"] > 0
                 and not publisher["archive_scratch_bytes"], "unbound epoch 172 publication metadata")
            writes[publisher["unit"]] = publisher["metadata_bytes"]
        budget, priced = physical["physical_admission"](whole, phase, current, remaining,
                                                          contract["runtime_max_seconds"], reserved_writes=writes)''')
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "fourteenth143_room.py" in files and "fourteenth143_account.py" not in files,
         "missing fourteenth compiler enrollment or duplicate replay admission")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"fourteenth143_account.py": (owner, 0o444), "fourteenth143_runway.py": (runway, 0o444),
                "fourteenth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'thirteenth143_account.py','thirteenth143_guard.py','thirteenth143_runway.py'"
    edit(table, anchor, anchor + ",'fourteenth143_account.py','fourteenth143_guard.py','fourteenth143_runway.py'")
    edit(table, "thirteenth143=None, active143_for_retry=False):",
         "thirteenth143=None, fourteenth143=None, active143_for_retry=False):")
    edit(table, "def thirteenth143_roster():", '''def fourteenth143_roster():
    return complete_roster(False, fourteenth143="prestart")


def fourteenth143_held_quote():
    return complete_roster(False, fourteenth143="postguard")


def thirteenth143_roster():''')
    body, mode = out[table]
    exclusions = ("third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or "
                  "ninth143 or tenth143 or eleventh143 or twelfth143 or thirteenth143")
    need(body.count(exclusions.encode()) == 10, "changed compiler and replay exclusion checks")
    out[table] = body.replace(exclusions.encode(), (exclusions + " or fourteenth143").encode()), mode
    # Debit publisher funding first. Measure its current replay peers after adding the new owner.
    anchor = '    if whole["publication172_allocation"]["charged"]:'
    edit(table, anchor, '''    fourteenth_owner = runpy.run_path(str(Path(__file__).with_name("fourteenth143_account.py")))
    fourteenth_price = runpy.run_path(str(Path(__file__).with_name("fourteenth143_runway.py")))
    whole = fourteenth_price["account"](whole, base["native"]["raw"]["fourteenth_hourly_143_owner"],
                                        fourteenth_owner["native"](), fourteenth143, fourteenth_owner)
''' + anchor)
    edit("fifth143_runway.py", "def physical_admission(whole,phase,later,remaining,seconds):",
         "def physical_admission(whole,phase,later,remaining,seconds,*,reserved_writes=None):")
    anchor = '    auxiliary = physical["named_writes"](whole)'
    edit("fifth143_runway.py", anchor, anchor + '''
    for unit, amount in (reserved_writes or {}).items():
        need(auxiliary.setdefault(unit, amount) == amount, "conflicting publication metadata reservation")''')
    loader = "runpy.run_path(str(Path(__file__).with_name('fourteenth143_account.py')))"
    anchor = "    effective143 = thirteenth['select'](effective143,thirteenth143)"
    edit("continuation_price.py", anchor, anchor + "\n    fourteenth = " + loader
         + "\n    fourteenth143 = fourteenth['native']()\n    effective143 = fourteenth['select'](effective143,fourteenth143)")
    anchor = "thirteenth_hourly_143_owner=thirteenth143,"
    edit("continuation_price.py", anchor, anchor + " fourteenth_hourly_143_owner=fourteenth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['thirteenth_hourly_143_owner'] or raw['twelfth_hourly_143_owner']"
        edit(name, anchor, "raw['fourteenth_hourly_143_owner'] or " + anchor)
    anchor = "    current = thirteenth['select'](current,thirteenth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    fourteenth_replay = " + loader
         + "\n    fourteenth_owner = fourteenth_replay['native']()\n    current = fourteenth_replay['select'](current,fourteenth_owner)")
    edit("idle143_compute_return.py", "(thirteenth if thirteenth_owner else twelfth if twelfth_owner",
         "(fourteenth_replay if fourteenth_owner else thirteenth if thirteenth_owner else twelfth if twelfth_owner")
    edit("production_account.py", 'geometry = whole.get("thirteenth143_physical")',
         'geometry = whole.get("fourteenth143_physical") or whole.get("thirteenth143_physical")')
    for old, new in (
        ("different thirteenth 143 physical requirement", "different epoch 143 physical requirement"),
        ("unaccounted active 147 geometry in thirteenth 143 admission", "unaccounted active 147 geometry in epoch 143 admission"),
        ("unaccounted idle 147 reserve in thirteenth 143 admission", "unaccounted idle 147 reserve in epoch 143 admission"),
    ):
        edit("production_account.py", old, new)
    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, fourteenth_hourly143_contract=static["contract"],
                   fourteenth_hourly143_inputs=static["inputs"], fourteenth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
