"""Extend the latest complete price by one 169 checkpoint while retaining sibling accounts."""
import json
from pathlib import Path

from checkpoint169_registration import json_bytes, need, read
from checkpoint169_retry_price import change
from following169_price import substitutions
from registered169_after_73314141 import ACCOUNT, KEY, OLD_ACCOUNT, OLD_KEY, ROUTE, PRIOR_INDEX_SHA, price_target, prior


def next_interval(source, contract):
    old, info = contract.old, contract.info
    before, archive = read(old["previous"])["archive"], contract.end["archive"]
    names = {
        prior.OLD_KEY: OLD_KEY, prior.OLD_ACCOUNT: OLD_ACCOUNT,
        OLD_KEY: KEY, OLD_KEY.upper(): KEY.upper(), OLD_ACCOUNT: ACCOUNT,
        "private169_from_73300335": "private169_from_73307237",
        "private169_from_73307237": "private169_from_73314141",
        "from-73300335-20261130-v1": "from-73307237-20261130-v1",
        "from-73307237-20261130-v1": "from-73314141-20261130-v1",
        "73_307_237": "73_314_141", "73_307_238": "73_314_142", "73_314_141": "73_320_933",
        "73,307,237": "73,314,141", "checkpoint-73307237-": "checkpoint-73314141-",
        "completed_73307237_report": "completed_73314141_report",
        prior.ROUTE.previous_iid: ROUTE.previous_iid,
        PRIOR_INDEX_SHA: contract.additional["held_index_access"]["sha256"],
        f"{before['bytes']:_}": f"{archive['bytes']:_}",
        before["sha256"]: archive["sha256"], before["manifest_sha256"]: archive["manifest_sha256"],
        old["previous"]["sha256"]: contract.previous["sha256"],
        old["previous_interface"]["sha256"]: info["previous_interface"]["sha256"],
        info["previous_interface"]["sha256"]: contract.interface["sha256"],
    }
    for field in ("provider", "reader", "guard", "previous_held", "previous_grant", "previous_lease"):
        names[old[field]["sha256"]] = info[field]["sha256"]
    return substitutions(source, names)


def runways(source, contract):
    old = "    successor=whole[" + repr(OLD_ACCOUNT + "_accounting") + "]"
    info = contract.info
    source = change(source, old, old + f"""
    need(successor['charged'] and successor['phase']=='terminal' and successor['owner']['actor']=={info["previous_held"]!r}
         and successor['owner']['lease']=={info["previous_lease"]!r} and successor['owner']['invocation_id']=={ROUTE.previous_iid!r}
         and successor['additional_home']==4*G+CONTROL and successor['resident_bytes']==successor['additional_ram']==successor['additional_cpu']==0,
         'previous 169 image and controls are not retained')
    successor=whole[{ACCOUNT+"_accounting"!r}]""")
    old = "def protect170(candidate,whole):\n    lane = whole[" + repr(OLD_ACCOUNT+"_accounting") + "]"
    source = change(source, old, old.replace(OLD_ACCOUNT, ACCOUNT))
    source = change(source, repr(OLD_KEY+"_joint_guard_requirement"), repr(KEY+"_joint_guard_requirement"), 2)
    marker = "def report169(whole, bound):"
    before, previous = source.split(marker)
    return before + "def completed_73314141_report(whole, bound):" + previous + "\n\n" + marker + next_interval(previous, contract)


def derive(files, parent_pin, revision, contract):
    parent = Path(parent_pin["path"]).parent
    target = price_target(parent_pin)
    result = {n:(b.replace(bytes(parent),bytes(target)) if n.endswith(".py") else b,m)
              for n,(b,m) in files.items() if n != "SHA256SUMS"}

    def get(name):
        return result[name][0].decode()

    def put(name, source):
        result[name] = source.encode(), result.get(name, (None, 0o444))[1]

    def edit(name, point, replacement, count=1):
        put(name, change(get(name), point, replacement, count))

    for suffix in ("_peer.py", "_price.py"):
        put(KEY+suffix, next_interval(get(OLD_KEY+suffix), contract))
    physical = Path(__file__).resolve().parent / "physical169_checkpoint.py"
    upstream = physical.parent.parent / "horizon_epoch170_checkpoint_suffix"
    for file in (physical, upstream/"physical170_price.py", upstream/"following_prepare.py"):
        value = (file.read_bytes(), 0o444)
        need(file.name not in result or result[file.name] == value, "different enrolled helper "+file.name)
        result[file.name] = value
    price_name=KEY+"_price.py"
    code=get(price_name)
    cut=code.index('    raw=native["raw"]')
    last=code.index('\n\ndef quote(',cut)
    code=code[:cut]+"""    if physical is None:
        layout=runpy.run_path(str(ROOT/"operator-48-v1/layout.py"))
        module=physical_module()
        physical=module["current"](whole,layout["scope"](),remaining,phase,iid)
    return physical_module()["evaluate"](physical,whole,free,available_ram,installed,phase)


def physical_module():
    import sys
    folder=str(Path(__file__).resolve().parent)
    if folder not in sys.path:
        sys.path.insert(0,folder)
    return runpy.run_path(str(Path(folder)/"physical169_checkpoint.py"))
"""+code[last:]
    code=change(code,"*,proposal=False):","*,proposal=False,physical=None):")
    put(price_name,code)
    put("fifth162_runways.py", runways(get("fifth162_runways.py"), contract))

    name = "following_peers.py"
    point = f"    bank73307237 = runpy.run_path(str(Path(__file__).with_name('{OLD_KEY}_peer.py')))"
    edit(name, point, point + "\n" + point.replace("bank73307237 =", "bank73314141 =").replace(OLD_KEY,KEY))
    point = "bank73307237['prior_fleet'](peer162,full)"
    edit(name, point, "bank73307237['prior_fleet'](peer162,bank73314141['prior_fleet'](peer162,full))", 2)
    point = "    earlier73307237_view = bank73307237['prior_fleet'](peer162,fleet)"
    edit(name, point, "    earlier73314141_view = bank73314141['prior_fleet'](peer162,fleet)\n" + point.replace("peer162,fleet","peer162,earlier73314141_view"))
    point = "    bank73307237_before = bank73307237['sample'](peer162,fleet,writer)"
    edit(name, point, point.replace("peer162,fleet","peer162,earlier73314141_view") + "\n    bank73314141_before = bank73314141['sample'](peer162,fleet,writer)")
    point = OLD_ACCOUNT + "=bank73307237_before,"
    edit(name, point, point + " " + ACCOUNT + "=bank73314141_before,")

    name = "after_stop.py"
    point = f'    bank73307237 = runpy.run_path(str(directory/"{OLD_KEY}_peer.py"))'
    edit(name, point, point + "\n" + point.replace("bank73307237 =", "bank73314141 =").replace(OLD_KEY,KEY))
    point = '    earlier73307237_fleet=bank73307237["prior_fleet"](operations[2],fleet)'
    edit(name, point, '    earlier73314141_fleet=bank73314141["prior_fleet"](operations[2],fleet)\n' + point.replace("operations[2],fleet", "operations[2],earlier73314141_fleet"))
    point = f'    census169 = bank73307237["live"](first["{OLD_ACCOUNT}"])'
    edit(name, point, f'    core.need(not bank73307237["live"](first["{OLD_ACCOUNT}"]) and first["{OLD_ACCOUNT}"]["phase"]=="terminal", "occupied 169 predecessor")\n'
         + f'    census169 = bank73314141["live"](first["{ACCOUNT}"])')
    point = '    last_bank73307237 = bank73307237["sample"](operations[2],fleet,first["writer"])'
    edit(name, point, point.replace("operations[2],fleet", "operations[2],earlier73314141_fleet"))
    point = f'    bank73307237["apply"](native,first["{OLD_ACCOUNT}"],last_bank73307237)'
    edit(name, point, point + f'\n    last_bank73314141 = bank73314141["sample"](operations[2],fleet,first["writer"])\n'
         f'    bank73314141["apply"](native,first["{ACCOUNT}"],last_bank73314141)')

    point = repr(ROUTE.previous_unit) + ")"
    edit("successor_price.py", point, repr(ROUTE.previous_unit)+", "+repr(ROUTE.unit)+")", 2)
    point = '"' + OLD_ACCOUNT + '_owner",'
    edit("price143_floor_retry.py", point, point+' "'+ACCOUNT+'_owner",')
    point = repr(OLD_KEY+"_price.py")+","
    new_members = (KEY+"_peer.py", KEY+"_price.py", "physical169_checkpoint.py", "physical170_price.py", "following_prepare.py")
    edit("capacity.py", point, point+"".join(repr(name)+"," for name in new_members))
    point = OLD_KEY+"=False,"
    edit("capacity.py", point, point+" "+KEY+"=False,")
    point = '    bank73307237["checked_reserve"](custody,'+OLD_KEY+')'
    edit("capacity.py", point, point + f'\n    bank73314141=runpy.run_path(str(STOPPED.parent/{KEY+"_peer.py"!r}))\n'
         + f'    bank73314141["checked_reserve"](custody,{KEY})')
    point = repr(OLD_KEY+"_joint_guard_requirement")+")"
    edit("fourth143_account.py", point, point[:-1]+","+repr(KEY+"_joint_guard_requirement")+")")
    ledger = json.loads(get("SOURCE.json"))
    need(ledger[OLD_KEY+"_interface"] == contract.info["previous_interface"] and KEY+"_interface" not in ledger,
         "unknown or duplicate new 169 price lineage")
    ledger.update(revision=revision, prior_shared_price=parent_pin)
    for field, pin in dict(interface=contract.interface, predecessor=contract.previous, donor=contract.info["previous_lease"],
                           provider=contract.info["provider"], **contract.additional).items():
        ledger[KEY+"_"+field] = pin
    result["SOURCE.json"] = json_bytes(ledger), 0o444
    return target, result
