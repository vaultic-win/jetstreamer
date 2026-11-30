"""Extend the latest complete price by one 169 checkpoint while retaining sibling accounts."""
import json
from pathlib import Path

from checkpoint169_registration import json_bytes, need, read
from checkpoint169_retry_price import change
from following169_price import substitutions
from registered169_after_73327837 import ACCOUNT, KEY, OLD_ACCOUNT, OLD_KEY, ROUTE, PRIOR_INDEX_SHA, price_target, prior


def next_interval(source, contract):
    old, info = contract.old, contract.info
    before, archive = read(old["previous"])["archive"], contract.end["archive"]
    names = {
        prior.OLD_KEY: OLD_KEY, prior.OLD_ACCOUNT: OLD_ACCOUNT,
        OLD_KEY: KEY, OLD_KEY.upper(): KEY.upper(), OLD_ACCOUNT: ACCOUNT,
        "private169_from_73314141": "private169_from_73320933",
        "private169_from_73320933": "private169_from_73327837",
        "from-73314141-20261130-v1": "from-73320933-20261130-v1",
        "from-73320933-20261130-v1": "from-73327837-20261130-v1",
        f"{old['first_slot']-1:_}": f"{info['first_slot']-1:_}",
        f"{old['first_slot']:_}": f"{info['first_slot']:_}",
        f"{old['last_slot']:_}": f"{info['last_slot']:_}",
        "73,320,933": "73,327,837", "checkpoint-73320933-": "checkpoint-73327837-",
        "completed_73320933_report": "completed_73327837_report",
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
    return before + "def completed_73327837_report(whole, bound):" + previous + "\n\n" + marker + next_interval(previous, contract)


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
    # Keep the shared predecessor helper byte-identical for its existing callers.
    model_name = "physical169_73327837.py"
    model = get("physical169_73320933.py")
    model = change(model, "BANK=73_320_933", "BANK=73_327_837")
    model = change(model, "LAST=73_327_837", "LAST=73_334_571")
    # During the short interval between startup and release, use the registered
    # actor that owns the observed unit. The older shared helper stays sealed.
    line = "    binding = q['hourly170_from_73794079_accounting']"
    model = change(model, line, """    bindings = [row for key, row in q.items()
                if key.startswith('hourly170_from_') and key.endswith('_accounting')
                and isinstance(row, dict) and isinstance(row.get('actor'), dict)
                and row['actor']['unit'] == actor['unit']
                and row['actor']['invocation'] == actor['invocation_id']]
    if not bindings:
        return common['live_budget'](actor,q,fleet,now,span)
    need(len(bindings) == 1, 'duplicate live 170 charge for the same invocation')
    binding = bindings[0]""")
    put(model_name, model)
    edit(KEY+"_price.py", repr("physical169_73320933.py"), repr(model_name))
    put("fifth162_runways.py", runways(get("fifth162_runways.py"), contract))

    name = "following_peers.py"
    point = f"    bank73320933 = runpy.run_path(str(Path(__file__).with_name('{OLD_KEY}_peer.py')))"
    edit(name, point, point + "\n" + point.replace("bank73320933 =", "bank73327837 =").replace(OLD_KEY,KEY))
    point = "bank73320933['prior_fleet'](peer162,full)"
    edit(name, point, "bank73320933['prior_fleet'](peer162,bank73327837['prior_fleet'](peer162,full))", 2)
    point = "    earlier73320933_view = bank73320933['prior_fleet'](peer162,fleet)"
    edit(name, point, "    earlier73327837_view = bank73327837['prior_fleet'](peer162,fleet)\n" + point.replace("peer162,fleet","peer162,earlier73327837_view"))
    point = "    bank73320933_before = bank73320933['sample'](peer162,fleet,writer)"
    edit(name, point, point.replace("peer162,fleet","peer162,earlier73327837_view") + "\n    bank73327837_before = bank73327837['sample'](peer162,fleet,writer)")
    point = OLD_ACCOUNT + "=bank73320933_before,"
    edit(name, point, point + " " + ACCOUNT + "=bank73327837_before,")

    name = "after_stop.py"
    point = f'    bank73320933 = runpy.run_path(str(directory/"{OLD_KEY}_peer.py"))'
    edit(name, point, point + "\n" + point.replace("bank73320933 =", "bank73327837 =").replace(OLD_KEY,KEY))
    point = '    earlier73320933_fleet=bank73320933["prior_fleet"](operations[2],fleet)'
    edit(name, point, '    earlier73327837_fleet=bank73327837["prior_fleet"](operations[2],fleet)\n' + point.replace("operations[2],fleet", "operations[2],earlier73327837_fleet"))
    point = f'    census169 = bank73320933["live"](first["{OLD_ACCOUNT}"])'
    edit(name, point, f'    core.need(not bank73320933["live"](first["{OLD_ACCOUNT}"]) and first["{OLD_ACCOUNT}"]["phase"]=="terminal", "occupied 169 predecessor")\n'
         + f'    census169 = bank73327837["live"](first["{ACCOUNT}"])')
    point = '    last_bank73320933 = bank73320933["sample"](operations[2],fleet,first["writer"])'
    edit(name, point, point.replace("operations[2],fleet", "operations[2],earlier73327837_fleet"))
    point = f'    bank73320933["apply"](native,first["{OLD_ACCOUNT}"],last_bank73320933)'
    edit(name, point, point + f'\n    last_bank73327837 = bank73327837["sample"](operations[2],fleet,first["writer"])\n'
         f'    bank73327837["apply"](native,first["{ACCOUNT}"],last_bank73327837)')

    point = repr(ROUTE.previous_unit) + ")"
    edit("successor_price.py", point, repr(ROUTE.previous_unit)+", "+repr(ROUTE.unit)+")", 2)
    point = '"' + OLD_ACCOUNT + '_owner",'
    edit("price143_floor_retry.py", point, point+' "'+ACCOUNT+'_owner",')
    point = repr(OLD_KEY+"_price.py")+","
    new_members = (KEY+"_peer.py", KEY+"_price.py", model_name)
    edit("capacity.py", point, point+"".join(repr(name)+"," for name in new_members))
    point = OLD_KEY+"=False,"
    edit("capacity.py", point, point+" "+KEY+"=False,")
    point = '    bank73320933["checked_reserve"](custody,'+OLD_KEY+')'
    edit("capacity.py", point, point + f'\n    bank73327837=runpy.run_path(str(STOPPED.parent/{KEY+"_peer.py"!r}))\n'
         + f'    bank73327837["checked_reserve"](custody,{KEY})')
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
