"""Extend the sealed shared roster with one 169 borrower and its separate output reserve."""
import json
from pathlib import Path

from checkpoint169_registration import json_bytes, need, read
from checkpoint169_retry_price import change
from following169_price import substitutions
from registered169_after_73279774 import (
    ACCOUNT, KEY, NORMAL_ACCOUNT, NORMAL_KEY, OLD_ACCOUNT, OLD_KEY, ROUTE, op, PRICE_PARENT_SHA,
)


def rename_normal(text, contract):
    """Translate only the successful predecessor template. Historical keys remain in the parent."""
    return substitutions(text, {
        NORMAL_KEY: KEY, NORMAL_KEY.upper(): KEY.upper(), NORMAL_ACCOUNT: ACCOUNT,
        "checkpoint_169_73265924_third": OLD_ACCOUNT,
        "from-73265924-20261128-v3": "from-73272879-20261128-v2",
        "from-73272879-20261128-v1": "from-73279774-20261129-v1",
        "current_private169_from_73265924_third": contract.old["field"],
        "current_private169_from_73272879": op.FIELD,
        "73_272_879": "73_279_774", "73_272_880": "73_279_775", "73_279_774": "73_286_733",
        "checkpoint-73272879-": "checkpoint-73279774-",
    })


def peer(template, contract):
    info = contract.info
    archived = read(contract.old["previous"])["archive"]
    retained = contract.end["archive"]
    body = rename_normal(template[template.index("def custody("):], contract)
    body = substitutions(body, {f"{archived['bytes']:_}": f"{retained['bytes']:_}",
                               archived["sha256"]: retained["sha256"], archived["manifest_sha256"]: retained["manifest_sha256"]})
    body = change(body, '    need(spec["schema"]', f'    need(spec["held_index_access"] == ready[{KEY+"_held_index_access"!r}] == '
                  f'{contract.additional["held_index_access"]!r} and spec["schema"]')
    compact, = [line for line in template.splitlines() if line.startswith("ORIGINAL_COMPACT_INTERFACE = ")]
    pins = dict(INTERFACE=contract.interface, PROVIDER=info["provider"], READER=info["reader"],
                OLD_INTERFACE=info["previous_interface"], OLD_UNIT=ROUTE.previous_unit, OLD_IID=ROUTE.previous_iid,
                UNIT=ROUTE.unit, FIELD=op.FIELD, TERMINAL=contract.previous,
                HELD=info["previous_held"], GRANT=info["previous_grant"], DONOR=info["previous_lease"])
    return (template[:template.index("ROOT = Path(")] + f"ROOT = Path({str(ROUTE.base)!r})\nPKG = ROOT/{ROUTE.pkg.name!r}\n"
            + compact + "\n" + "".join(f"{key} = {value!r}\n" for key, value in pins.items()) + "\n" + body)


def price(template, postguard, contract):
    body = rename_normal(template, contract)
    # The normal successful-turnover template binds the immediately previous grant and physical output.
    for name in ("previous_held", "previous_lease"):
        old = rename_normal(repr(contract.old[name]), contract)
        body = change(body, old, repr(contract.info[name]))
    body = change(body, "'46762b8bc63547f480b93ce7a436ad17'", repr(ROUTE.previous_iid))
    start = '    result=policy["budget"]'
    stop = "    return dict(result,protected_143_remaining="
    body = change(body, body[body.index(start):body.index(stop)],
                  postguard[postguard.index("    comparison=fair"):postguard.index(stop)])
    anchor = '    whole=engine["complete_roster"]'
    body = change(body, anchor, f'    need(spec["held_index_access"] == {contract.additional["held_index_access"]!r},'
                  f' "different 169 held indexes")\n' + anchor)
    return body


def runways(source, contract):
    info = contract.info
    point = "    runway169 = successor['remaining_output'] if successor['charged'] and successor['phase'] != 'terminal' else 0"
    source = change(source, point, f"""    need(successor['charged'] and successor['phase']=='terminal' and successor['owner']['actor']=={info["previous_held"]!r}
         and successor['owner']['lease']=={info["previous_lease"]!r} and successor['owner']['invocation_id']=={ROUTE.previous_iid!r}
         and successor['additional_home']==4*G+CONTROL and successor['resident_bytes']==successor['additional_ram']==successor['additional_cpu']==0,
         'previous 169 image and controls are not retained')
    successor=whole[{ACCOUNT+"_accounting"!r}]
"""+point)
    source = change(source, repr(OLD_KEY + "_joint_guard_requirement"), repr(KEY + "_joint_guard_requirement"), 2)
    point = "def protect170(candidate,whole):\n    lane = whole[" + repr(OLD_ACCOUNT + "_accounting") + "]"
    source = change(source, point, point.replace(OLD_ACCOUNT, ACCOUNT))
    point = "def report169(whole, bound):"
    before, previous_report = source.split(point)
    source = before + "def completed_73279774_report(whole, bound):" + previous_report
    actor = previous_report[previous_report.index("    owner = lane['owner']"):]
    actor = change(actor, "epoch169-from-73272879-20261128-v2", ROUTE.base.name)
    actor = change(actor, "horizon-qualify-169-from-73272879-20261128-v2.service", ROUTE.unit)
    actor = change(actor, repr(contract.old["previous_lease"]), repr(info["previous_lease"]))
    actor = change(actor, "iid not in ('c573f4d2190c4a00aedd0c8ac581ad2d','46762b8bc63547f480b93ce7a436ad17')",
                  f"iid != {ROUTE.previous_iid!r}")
    return source + "\n\n" + point + f"""
    previous = completed_73279774_report(whole,bound)
    lane = whole[{ACCOUNT+"_accounting"!r}]
    custody = lane['previous']
    need(previous['phase']=='terminal' and previous['invocation_id']==custody['previous_invocation']=={ROUTE.previous_iid!r}
         and previous['grant']==custody['grant']=={info['previous_grant']!r} and previous['held']==custody['held']=={info['previous_held']!r}
         and previous['lease']==custody['lease']=={info['previous_lease']!r} and custody['terminal']==lane['predecessor']=={contract.previous!r}
         and bound(custody['terminal'])['grant']==previous['grant'], 'different completed 169 checkpoint')
""" + actor


def derive(files, parent_pin, revision, contract):
    parent = Path(parent_pin["path"]).parent
    need(parent.name == "issued-price-v68" and parent_pin["sha256"] == PRICE_PARENT_SHA, "different P68 price parent")
    target = parent.with_name("issued-price-v69")
    result = {n: (b.replace(bytes(parent),bytes(target)) if n.endswith(".py") else b,mode)
              for n,(b,mode) in files.items() if n != "SHA256SUMS"}
    def get(name):
        return result[name][0].decode()
    def put(name, source):
        result[name] = (source.encode(), result.get(name, (None, 0o444))[1])
    def edit(name, old, new, count=1):
        put(name, change(get(name), old, new, count))
    def append(name, point, addition):
        edit(name, point, point + "\n" + addition)

    put(KEY+"_peer.py", peer(get(NORMAL_KEY+"_peer.py"), contract))
    put(KEY+"_price.py", price(get(NORMAL_KEY+"_price.py"), get(OLD_KEY+"_price.py"), contract))
    put("fifth162_runways.py", runways(get("fifth162_runways.py"), contract))

    filename = "following_peers.py"
    point = f"    postguard = runpy.run_path(str(Path(__file__).with_name('{OLD_KEY}_peer.py')))"
    append(filename, point, f"    following169 = runpy.run_path(str(Path(__file__).with_name('{KEY}_peer.py')))")
    point = "postguard['prior_fleet'](peer162,full)"
    edit(filename, point, "postguard['prior_fleet'](peer162,following169['prior_fleet'](peer162,full))", 2)
    point = "    following_view = postguard['prior_fleet'](peer162,fleet)"
    edit(filename, point, "    postguard_view = following169['prior_fleet'](peer162,fleet)\n" + point.replace("peer162,fleet","peer162,postguard_view"))
    point = "    postguard_before = postguard['sample'](peer162,fleet,writer)"
    edit(filename, point, point.replace("peer162,fleet","peer162,postguard_view") + "\n    following169_before = following169['sample'](peer162,fleet,writer)")
    point = OLD_ACCOUNT + "=postguard_before,"
    edit(filename, point, point + " " + ACCOUNT + "=following169_before,")

    filename = "after_stop.py"
    point = f'    postguard = runpy.run_path(str(directory/"{OLD_KEY}_peer.py"))'
    append(filename, point, f'    following169 = runpy.run_path(str(directory/"{KEY}_peer.py"))')
    point = '    following_fleet=postguard["prior_fleet"](operations[2],fleet)'
    edit(filename, point, '    postguard_fleet=following169["prior_fleet"](operations[2],fleet)\n' +
         point.replace("operations[2],fleet", "operations[2],postguard_fleet"))
    point = f'    census169 = postguard["live"](first["{OLD_ACCOUNT}"])'
    edit(filename, point, f'    core.need(not postguard["live"](first["{OLD_ACCOUNT}"]) and first["{OLD_ACCOUNT}"]["phase"]=="terminal", "occupied 169 predecessor")\n'
         + f'    census169 = following169["live"](first["{ACCOUNT}"])')
    point = '    last_postguard = postguard["sample"](operations[2],fleet,first["writer"])'
    edit(filename, point, point.replace("operations[2],fleet", "operations[2],postguard_fleet"))
    point = f'    postguard["apply"](native,first["{OLD_ACCOUNT}"],last_postguard)'
    append(filename, point, f'    last_following169 = following169["sample"](operations[2],fleet,first["writer"])\n'
           f'    following169["apply"](native,first["{ACCOUNT}"],last_following169)')
    edit("successor_price.py", repr(ROUTE.previous_unit)+")", repr(ROUTE.previous_unit)+", "+repr(ROUTE.unit)+")", 2)
    point = '"'+OLD_ACCOUNT+'_owner",'
    edit("price143_floor_retry.py", point, point+' "'+ACCOUNT+'_owner",')
    point = repr(OLD_KEY+"_price.py")+","
    edit("capacity.py",point, point+repr(KEY+"_peer.py")+","+repr(KEY+"_price.py")+",")
    edit("capacity.py", OLD_KEY+"=False,", OLD_KEY+"=False, "+KEY+"=False,")
    point = '    postguard["checked_reserve"](custody,'+OLD_KEY+')'
    append("capacity.py", point, f'    following169=runpy.run_path(str(STOPPED.parent/{KEY+"_peer.py"!r}))\n'
           f'    following169["checked_reserve"](custody,{KEY})')
    point = repr(OLD_KEY+"_joint_guard_requirement")+")"
    edit("fourth143_account.py", point, point[:-1]+","+repr(KEY+"_joint_guard_requirement")+")")
    ledger = json.loads(get("SOURCE.json"))
    need(ledger[OLD_KEY+"_interface"] == contract.info["previous_interface"] and KEY+"_interface" not in ledger,
         "unknown or duplicate 169 price lineage")
    ledger.update(revision=revision, prior_shared_price=parent_pin)
    for field,value in dict(interface=contract.interface, predecessor=contract.previous, donor=contract.info["previous_lease"],
                            provider=contract.info["provider"], **contract.additional).items():
        ledger[KEY+"_"+field] = value
    result["SOURCE.json"] = json_bytes(ledger), 0o444
    return target,result
