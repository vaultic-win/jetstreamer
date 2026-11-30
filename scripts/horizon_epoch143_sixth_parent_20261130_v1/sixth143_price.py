"""Enroll the sixth 143 interval in the current shared price, preserving existing owners."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horizon_epoch143_bounded_entry_20261126_v1/writer"))
from fourth143_operator import once, section
from sixth143_inputs import IID, need

ACCOUNT = "502c6de1e78ca52930705437337bedb8922f2ebfc7d744a358df7d2fe05cf408"
RUNWAY = "a3048b57116d31b81ade305474ed0ca9abadb0eb426670cb8636c919dee7b6ce"


def owner_reader(raw, contract):
    need(sha256(raw).hexdigest() == ACCOUNT, "different fifth 143 account")
    # Apply the ordinal substitutions together so each name advances once.
    words = {"fourth":"fifth", "fifth":"sixth", "FOURTH":"FIFTH", "FIFTH":"SIXTH"}
    text = re.sub("|".join(words), lambda match: words[match[0]], raw.decode())
    text = text.replace("sixth-hourly-20261129", "sixth-hourly-20261130")
    text = section(text, "CONTRACT = {", "def need(", f"CONTRACT = {contract!r}\n\n\n")
    return once(text, "FIFTH_IID = '379ae43bb99f4d03bdd925547a831ab5'", "FIFTH_IID = " + repr(IID))


def derive(files, parent, static, revision, guard):
    old = Path(parent["path"]).parent
    match = re.fullmatch(r"issued-price-v([1-9][0-9]*)", old.name)
    need(match and "sixth143_account.py" not in files and sha256(files["fifth143_runway.py"][0]).hexdigest() == RUNWAY,
         "duplicate sixth enrollment or different price")
    new = old.with_name(f"issued-price-v{int(match[1])+1}")
    out = {key:(body.replace(bytes(old), bytes(new)) if key.endswith(".py") else body, mode)
           for key,(body,mode) in files.items() if key != "SHA256SUMS"}

    def edit(name, anchor, updated):
        raw, mode = out[name]
        out[name] = once(raw.decode(), anchor, updated).encode(), mode

    out["sixth143_account.py"] = owner_reader(files["fifth143_account.py"][0], static["contract"]).encode(), 0o444
    out["sixth143_guard.py"] = guard.encode(), 0o444
    out["sixth143_runway.py"] = (HERE / "sixth143_runway.py").read_bytes(), 0o444
    table = "capacity.py"
    anchor = "'fifth143_runway.py','held_guard_floors.py'"
    edit(table, anchor, "'sixth143_account.py','sixth143_guard.py','sixth143_runway.py'," + anchor)
    edit(table, "fifth143=None, active143_for_retry=False):", "fifth143=None, sixth143=None, active143_for_retry=False):")
    edit(table, "def fifth143_roster():", """def sixth143_roster():
    return complete_roster(False, sixth143="prestart")


def sixth143_held_quote():
    return complete_roster(False, sixth143="postguard")


def fifth143_roster():""")
    anchor = '    return room["account"](debited, sixth, third143 or fourth143 or fifth143)'
    edit(table, anchor, '''    debited = room["account"](debited, sixth, third143 or fourth143 or fifth143 or sixth143)
    owner = runpy.run_path(str(Path(__file__).with_name("sixth143_account.py")))
    pricing = runpy.run_path(str(Path(__file__).with_name("sixth143_runway.py")))
    return pricing["account"](debited, base["native"]["raw"]["sixth_hourly_143_owner"], owner["native"](), sixth143, owner)''')
    anchor = "compiler143['account'](whole,third143 or fourth143 or locals().get('fifth143'))"
    edit(table, anchor, "compiler143['account'](whole,third143 or fourth143 or fifth143 or sixth143)")
    loader = "runpy.run_path(str(Path(__file__).with_name('sixth143_account.py')))"
    anchor = "    effective143 = fifth['select'](effective143,fifth143)"
    edit("continuation_price.py", anchor, anchor+"\n    sixth = "+loader+
         "\n    sixth143 = sixth['native']()\n    effective143 = sixth['select'](effective143,sixth143)")
    anchor = "fifth_hourly_143_owner=fifth143,"
    edit("continuation_price.py", anchor, anchor+" sixth_hourly_143_owner=sixth143,")
    for name in ("after_stop.py", "price143_floor_retry.py"):
        anchor = "raw['fifth_hourly_143_owner'] or raw['fourth_hourly_143_owner']"
        edit(name, anchor, "raw['sixth_hourly_143_owner'] or "+anchor)
    anchor = "    current = fifth['select'](current,successor)"
    edit("idle143_compute_return.py", anchor, anchor+"\n    sixth = "+loader+
         "\n    latest = sixth['native']()\n    current = sixth['select'](current,latest)")
    edit("idle143_compute_return.py", "(fifth if successor else fourth if following else third)",
         "(sixth if latest else fifth if successor else fourth if following else third)")
    history = json.loads(out["SOURCE.json"][0])
    history.update(revision=revision, prior_shared_price=parent, sixth_hourly143_contract=static["contract"],
                   sixth_hourly143_inputs=static["inputs"], sixth_hourly143_operator=static["operator"])
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2)+"\n").encode(), 0o444
    for name,(body,_) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return new, out
