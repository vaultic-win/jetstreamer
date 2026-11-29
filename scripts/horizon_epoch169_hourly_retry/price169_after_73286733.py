"""Extend P72's retained 169 accounts and current two-sided census by one checkpoint."""
import json
from pathlib import Path

from checkpoint169_registration import json_bytes, need, read
from checkpoint169_retry_price import change
from following169_price import substitutions
from registered169_after_73286733 import ACCOUNT, KEY, OLD_ACCOUNT, OLD_KEY, PRICE_PARENT_SHA, ROUTE, prior


def next_interval(source, contract):
    """Translate a single newest-interval template; leave earlier modules intact."""
    old, info = contract.old, contract.info
    before = read(old["previous"])["archive"]
    archive = contract.end["archive"]
    names = {
        prior.OLD_KEY: OLD_KEY, prior.OLD_ACCOUNT: OLD_ACCOUNT,
        OLD_KEY: KEY, OLD_KEY.upper(): KEY.upper(), OLD_ACCOUNT: ACCOUNT,
        "current_private169_from_73272879_postguard": old["field"],
        "private169_from_73272879_postguard_": "private169_from_73279774_",
        "private169_from_73279774": "private169_from_73286733",
        "from-73272879-20261128-v2": "from-73279774-20261129-v1",
        "from-73279774-20261129-v1": "from-73286733-20261129-v1",
        "73_279_774": "73_286_733", "73_279_775": "73_286_734", "73_286_733": "73_293_577",
        "73,279,774": "73,286,733", "checkpoint-73279774-": "checkpoint-73286733-",
        "completed_73279774_report": "completed_73286733_report",
        prior.ROUTE.previous_iid: ROUTE.previous_iid,
        prior.INDEX_SHA: contract.additional["held_index_access"]["sha256"],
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
    return before + "def completed_73286733_report(whole, bound):" + previous + "\n\n" + marker + next_interval(previous, contract)


def derive(files, parent_pin, revision, contract):
    parent = Path(parent_pin["path"]).parent
    need(parent.name == "issued-price-v72" and parent_pin["sha256"] == PRICE_PARENT_SHA, "different P72 parent")
    target = parent.with_name("issued-price-v73")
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
    put("fifth162_runways.py", runways(get("fifth162_runways.py"), contract))

    name = "following_peers.py"
    point = f"    following169 = runpy.run_path(str(Path(__file__).with_name('{OLD_KEY}_peer.py')))"
    edit(name, point, point + "\n" + point.replace("following169 =", "next169_bank =").replace(OLD_KEY,KEY))
    point = "following169['prior_fleet'](peer162,full)"
    edit(name, point, "following169['prior_fleet'](peer162,next169_bank['prior_fleet'](peer162,full))", 2)
    point = "    postguard_view = following169['prior_fleet'](peer162,fleet)"
    edit(name, point, "    completed169_view = next169_bank['prior_fleet'](peer162,fleet)\n" + point.replace("peer162,fleet","peer162,completed169_view"))
    point = "    following169_before = following169['sample'](peer162,fleet,writer)"
    edit(name, point, point.replace("peer162,fleet","peer162,completed169_view") + "\n    next169_before = next169_bank['sample'](peer162,fleet,writer)")
    point = OLD_ACCOUNT + "=following169_before,"
    edit(name, point, point + " " + ACCOUNT + "=next169_before,")

    name = "after_stop.py"
    point = f'    following169 = runpy.run_path(str(directory/"{OLD_KEY}_peer.py"))'
    edit(name, point, point + "\n" + point.replace("following169 =", "next169_bank =").replace(OLD_KEY,KEY))
    point = '    postguard_fleet=following169["prior_fleet"](operations[2],fleet)'
    edit(name, point, '    completed169_fleet=next169_bank["prior_fleet"](operations[2],fleet)\n' + point.replace("operations[2],fleet", "operations[2],completed169_fleet"))
    point = f'    census169 = following169["live"](first["{OLD_ACCOUNT}"])'
    edit(name, point, f'    core.need(not following169["live"](first["{OLD_ACCOUNT}"]) and first["{OLD_ACCOUNT}"]["phase"]=="terminal", "occupied 169 predecessor")\n'
         + f'    census169 = next169_bank["live"](first["{ACCOUNT}"])')
    point = '    last_following169 = following169["sample"](operations[2],fleet,first["writer"])'
    edit(name, point, point.replace("operations[2],fleet", "operations[2],completed169_fleet"))
    point = f'    following169["apply"](native,first["{OLD_ACCOUNT}"],last_following169)'
    edit(name, point, point + f'\n    last_next169 = next169_bank["sample"](operations[2],fleet,first["writer"])\n'
         f'    next169_bank["apply"](native,first["{ACCOUNT}"],last_next169)')

    point = repr(ROUTE.previous_unit) + ")"
    edit("successor_price.py", point, repr(ROUTE.previous_unit)+", "+repr(ROUTE.unit)+")", 2)
    point = '"' + OLD_ACCOUNT + '_owner",'
    edit("price143_floor_retry.py", point, point+' "'+ACCOUNT+'_owner",')
    point = repr(OLD_KEY+"_price.py")+","
    edit("capacity.py", point, point+repr(KEY+"_peer.py")+","+repr(KEY+"_price.py")+",")
    point = OLD_KEY+"=False,"
    edit("capacity.py", point, point+" "+KEY+"=False,")
    point = '    following169["checked_reserve"](custody,'+OLD_KEY+')'
    edit("capacity.py", point, point + f'\n    next169_bank=runpy.run_path(str(STOPPED.parent/{KEY+"_peer.py"!r}))\n'
         + f'    next169_bank["checked_reserve"](custody,{KEY})')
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
