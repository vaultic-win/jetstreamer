"""Account for the tenth epoch 143 replay on the existing guarded allocation."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tenth143_prefix as prefix
from ninth143_writer import IID as OLD_IID
from sixth143_parent import one
from sixth143_price import section
from tenth143_inputs import ACCEPTED, FIRST, LAST, need, read
from tenth143_writer import NINTH_PREFIX


ACCOUNT = "00a90d2c60162f1fe36388b11b43e5a1e520ef9defb86163864a7f5e362d694c"
RUNWAY = "161906eca64bc89d6833390dc7030d79503d073a9e2bc476f2447d739d305833"


def controls(files, contract):
    closed = read(ACCEPTED)
    need(closed["reader_drained"] and closed["producer_invocation_id"] == prefix.READER.invocation
         and closed["terminal_slot"] == FIRST - 1 and not closed["publication_authorized"],
         "different verified ninth checkpoint")
    owner, runway = (files[name][0] for name in ("ninth143_account.py", "ninth143_runway.py"))
    need(sha256(owner).hexdigest() == ACCOUNT and sha256(runway).hexdigest() == RUNWAY,
         "different ninth replay owner or runway")
    ordinals = {"ninth": "tenth", "eighth": "ninth", "NINTH": "TENTH", "EIGHTH": "NINTH"}

    def advance(body):
        source = re.sub("|".join(ordinals), lambda match: ordinals[match[0]], body.decode())
        return one(source, OLD_IID, prefix.READER.invocation)

    owner = section(advance(owner), "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    runway = one(advance(runway), NINTH_PREFIX, ACCEPTED["sha256"])
    runway = one(runway, "(61_827_173, 61_832_751)", f"({FIRST:_}, {LAST:_})")
    return owner.encode(), runway.encode()


def derive(files, parent, static, revision, guard):
    directory = Path(parent["path"]).parent
    version = re.fullmatch(r"issued-price-v([1-9][0-9]*)", directory.name)
    need(version and "tenth143_room.py" in files and "tenth143_account.py" not in files,
         "missing tenth compiler enrollment or duplicate replay admission")
    target = directory.with_name(f"issued-price-v{int(version[1]) + 1}")
    out = {name: (body.replace(bytes(directory), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    owner, runway = controls(files, static["contract"])
    out.update({"tenth143_account.py": (owner, 0o444), "tenth143_runway.py": (runway, 0o444),
                "tenth143_guard.py": (guard.encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    table = "capacity.py"
    anchor = "'ninth143_account.py','ninth143_guard.py','ninth143_runway.py'"
    edit(table, anchor, anchor + ",'tenth143_account.py','tenth143_guard.py','tenth143_runway.py'")
    edit(table, "ninth143=None, active143_for_retry=False):",
         "ninth143=None, tenth143=None, active143_for_retry=False):")
    edit(table, "def ninth143_roster():", '''def tenth143_roster():
    return complete_roster(False, tenth143="prestart")


def tenth143_held_quote():
    return complete_roster(False, tenth143="postguard")


def ninth143_roster():''')
    body, mode = out[table]
    active = "third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or ninth143)"
    need(body.count(active.encode()) == 6, "changed compiler and replay exclusion checks")
    out[table] = body.replace(active.encode(), active.replace("ninth143)", "ninth143 or tenth143)").encode()), mode
    anchor = '    return room["account"](debited, compiler, ' + active.replace("ninth143)", "ninth143 or tenth143)")
    edit(table, anchor, anchor.replace("return ", "debited = ") + '''
    tenth_owner = runpy.run_path(str(Path(__file__).with_name("tenth143_account.py")))
    tenth_price = runpy.run_path(str(Path(__file__).with_name("tenth143_runway.py")))
    return tenth_price["account"](debited, base["native"]["raw"]["tenth_hourly_143_owner"], tenth_owner["native"](), tenth143, tenth_owner)''')
    loader = "runpy.run_path(str(Path(__file__).with_name('tenth143_account.py')))"
    anchor = "    effective143 = ninth['select'](effective143,ninth143)"
    edit("continuation_price.py", anchor, anchor + "\n    tenth = " + loader
         + "\n    tenth143 = tenth['native']()\n    effective143 = tenth['select'](effective143,tenth143)")
    anchor = "ninth_hourly_143_owner=ninth143,"
    edit("continuation_price.py", anchor, anchor + " tenth_hourly_143_owner=tenth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['ninth_hourly_143_owner'] or raw['eighth_hourly_143_owner']"
        edit(name, anchor, "raw['tenth_hourly_143_owner'] or " + anchor)
    anchor = "    current = ninth['select'](current,ninth_owner)"
    edit("idle143_compute_return.py", anchor, anchor + "\n    tenth = " + loader
         + "\n    tenth_owner = tenth['native']()\n    current = tenth['select'](current,tenth_owner)")
    edit("idle143_compute_return.py", "(ninth if ninth_owner else eighth if eighth_owner",
         "(tenth if tenth_owner else ninth if ninth_owner else eighth if eighth_owner")
    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, tenth_hourly143_contract=static["contract"],
                   tenth_hourly143_inputs=static["inputs"], tenth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out
