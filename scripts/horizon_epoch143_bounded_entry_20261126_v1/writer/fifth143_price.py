"""Extend the installed shared census with the fifth 143 native owner and measured runway."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re

import fifth143_launch as route
from fourth143_operator import once, section

ACCOUNT = route.RT / "epoch162-first-hourly-completion-20261127-v2/issued-price-v60/fourth143_account.py"
ACCOUNT_SHA = "24ecc212c51d1879803f572dfa8ecabdee2805c2f8de5cc3dffccd83f68404f0"


def owner_reader(static):
    raw = ACCOUNT.read_bytes()
    if sha256(raw).hexdigest() != ACCOUNT_SHA:
        raise ValueError("changed qualified fourth 143 account")
    source = route.rename(raw.decode().split("def select(third, fourth):")[0]).replace("THIRD_IID","FOURTH_IID")
    source = section(source,"CONTRACT = {","def need(",f"CONTRACT = {static['contract']!r}\n\n\n")
    source = section(source,"FOURTH_IID = ","def native():",f"FOURTH_IID = {route.PREVIOUS!r}\n\n\n")
    source = once(source,"and plan['maximum_root_physical_bytes'] == TREE",
                  "and plan['archive_inventory'] == booking['archive_inventory']\n         and plan['maximum_root_physical_bytes'] == TREE")
    source = once(source,"physical=lowest)", "physical=lowest, guard_plan=actor['guard_plan'], invocation_id=iid)")
    return source + """
def select(fourth, fifth):
    need(fourth and fourth['phase']=='drained' and fourth['iid']==FOURTH_IID, 'fourth 143 still owns compute')
    if fifth:
        need(fifth['unit']==UNIT and fifth['phase'] in ('held','released','drained') and
             re.fullmatch(r'[0-9a-f]{32}',fifth['iid']) and fifth['iid'] not in ('0'*32,FOURTH_IID),
             'foreign fifth registration')
    return fifth or fourth
"""


def derive(files, parent, static, revision, guard):
    old = Path(parent["path"]).parent
    match = re.fullmatch(r"issued-price-v(\d+)",old.name)
    if not match:
        raise ValueError("unknown complete-roster package")
    new = old.with_name("issued-price-v"+str(int(match[1])+1))
    out = {k:(v.replace(bytes(old),bytes(new)) if k.endswith(".py") else v,m)
           for k,(v,m) in files.items() if k != "SHA256SUMS"}
    def get(k): return out[k][0].decode()
    def put(k,v): out[k] = (v.encode(),out.get(k,(None,0o444))[1])
    def edit(k,a,b): put(k,once(get(k),a,b))
    put("fifth143_account.py",owner_reader(static))
    put("fifth143_guard.py",guard)
    put("fifth143_runway.py",Path(__file__).with_name("fifth143_runway.py").read_text())
    loader = "runpy.run_path(str(Path(__file__).with_name('fifth143_account.py')))"
    name = "capacity.py"
    edit(name,"'fourth143_account.py','fourth143_guard.py'", "'fourth143_account.py','fourth143_guard.py','fifth143_account.py','fifth143_guard.py','fifth143_runway.py'")
    edit(name,"fourth143=False, active143_for_retry=False):","fourth143=False, fifth143=None, active143_for_retry=False):")
    edit(name,"def fourth143_roster():","def fifth143_roster():\n    return complete_roster(False,fifth143='prestart')\n\n\n"
         "def fifth143_held_quote():\n    return complete_roster(False,fifth143='postguard')\n\n\ndef fourth143_roster():")
    old_return = '    closed172["confirm"](json.loads(debit.stdout),core)\n    return json.loads(debit.stdout)'
    edit(name,old_return,'    debited = json.loads(debit.stdout)\n    closed172["confirm"](debited,core)\n'
         '    fifth = '+loader+"\n    calculator = runpy.run_path(str(Path(__file__).with_name('fifth143_runway.py')))\n"
         "    return calculator['account'](debited,base['native']['raw']['fifth_hourly_143_owner'],fifth['native'](),fifth143,fifth)")
    anchor = "    effective143 = fourth['select'](hourly143,following143)"
    edit("continuation_price.py",anchor,anchor+"\n    fifth = "+loader+"\n    fifth143 = fifth['native']()\n    effective143 = fifth['select'](effective143,fifth143)")
    edit("continuation_price.py","fourth_hourly_143_owner=following143,","fourth_hourly_143_owner=following143, fifth_hourly_143_owner=fifth143,")
    edit("continuation_price.py","prepare['measure'](following143)","prepare['measure'](following143,fifth143)")
    edit("fourth143_account.py","prepare['measure'](later) == prepared",
         "prepare['measure'](later,whole['base_169']['native']['raw']['fifth_hourly_143_owner']) == prepared")
    edit("fifth143_preparation.py","def measure(owner):","def measure(owner,fifth=None):")
    anchor = "    units = (UNIT, GUARD + '.service', GUARD + '.timer', NEXT)"
    edit("fifth143_preparation.py",anchor,anchor+"\n    if fifth and fifth['phase'] in ('held','released'):\n"
         "        need(fifth['unit']==NEXT and fifth['guard_plan'] and fifth['invocation_id']==fifth['iid'], 'unregistered fifth owner')\n"
         "        units = units[:-1]")
    for name in ("after_stop.py","price143_floor_retry.py"):
        anchor = "raw['fourth_hourly_143_owner'] or raw['third_hourly_143_owner']"
        edit(name,anchor,"raw['fifth_hourly_143_owner'] or "+anchor)
    anchor = "                          'unbound third 143 price')"
    edit("price143_floor_retry.py",anchor,anchor+"\n                if raw['fifth_hourly_143_owner'] is not None:\n"
         "                    guard = core.bound(third143['guard_plan'])\n"
         "                    core.need(guard['unit']==unit and guard['invocation_id']==invocation and\n"
         "                              guard['minimum_free_bytes']==third143['floor']>0, 'unbound fifth guard floor')\n"
         "                    checked.append(third143['floor'])\n"
         "                    observed_guards.append((epoch,unit,invocation,third143['floor']))")
    anchor = "    current = fourth['select'](previous,following)"
    edit("idle143_compute_return.py",anchor,anchor+"\n    fifth = "+loader+"\n    successor = fifth['native']()\n    current = fifth['select'](current,successor)")
    edit("idle143_compute_return.py","(fourth if following else third)","(fifth if successor else fourth if following else third)")
    ledger = json.loads(get("SOURCE.json"))
    ledger.update(revision=revision,prior_shared_price=parent,fifth_hourly143_contract=static["contract"],
                  fifth_hourly143_inputs=static["inputs"],fifth_hourly143_operator=static["operator"])
    put("SOURCE.json",json.dumps(ledger,sort_keys=True,indent=2)+"\n")
    for name,(body,_) in out.items():
        if name.endswith(".py"):
            ast.parse(body,filename=name)
    return new,out
