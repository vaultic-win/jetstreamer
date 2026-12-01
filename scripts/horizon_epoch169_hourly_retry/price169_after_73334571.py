"""Extend the latest complete price by one 169 checkpoint while retaining sibling accounts."""
import json
from pathlib import Path

from checkpoint169_registration import json_bytes, need, read
from checkpoint169_retry_price import change
from following169_price import substitutions
from following169_writer import function
from registered169_after_73327837 import price_target


def next_interval(source, contract):
    route = contract.route
    old, info = getattr(contract, "template", contract.old), contract.info
    old_bank, new_bank = old["first_slot"]-1, route.first-1
    former_bank = read(old["previous_interface"])["first_slot"]-1
    KEY, OLD_KEY = route.key, route.previous_key
    ACCOUNT, OLD_ACCOUNT = route.account, route.previous_account
    before, archive = read(old["previous"])["archive"], contract.end["archive"]
    names = {
        f"checkpoint169_{former_bank}": OLD_KEY, f"checkpoint_169_{former_bank}": OLD_ACCOUNT,
        OLD_KEY: KEY, OLD_KEY.upper(): KEY.upper(), OLD_ACCOUNT: ACCOUNT,
        f"private169_from_{former_bank}": f"private169_from_{old_bank}",
        f"private169_from_{old_bank}": f"private169_from_{new_bank}",
        f"from-{former_bank}-20261130-v1": f"from-{old_bank}-20261130-v1",
        f"from-{old_bank}-20261130-v1": route.base.name.removeprefix("epoch169-"),
        f"{old['first_slot']-1:_}": f"{info['first_slot']-1:_}",
        f"{old['first_slot']:_}": f"{info['first_slot']:_}",
        f"{old['last_slot']:_}": f"{info['last_slot']:_}",
        f"{old_bank:,}": f"{new_bank:,}", f"checkpoint-{old_bank}-": f"checkpoint-{new_bank}-",
        f"completed_{old_bank}_report": f"completed_{new_bank}_report",
        route.former_parent_iid: route.previous_iid,
        contract.pins["index_qualification"]["sha256"]: contract.additional["held_index_access"]["sha256"],
        f"{before['bytes']:_}": f"{archive['bytes']:_}",
        before["sha256"]: archive["sha256"], before["manifest_sha256"]: archive["manifest_sha256"],
        old["previous"]["sha256"]: contract.previous["sha256"],
        old["previous_interface"]["sha256"]: info["previous_interface"]["sha256"],
        info["previous_interface"]["sha256"]: contract.interface["sha256"],
    }
    if any(getattr(contract, phase, False) for phase in ("after_73389294", "after_73396174", "after_73403037", "after_73410088", "after_73417069", "after_73423877", "after_73430871")):
        names[f"from-{former_bank}-20261130-v1"] = route.previous_root.name.removeprefix("epoch169-")
        names[f"from-{old_bank}-20261201-v1"] = route.base.name.removeprefix("epoch169-")
    if any(getattr(contract, phase, False) for phase in ("after_73396174", "after_73403037", "after_73410088", "after_73417069", "after_73423877", "after_73430871")):
        names[f"from-{former_bank}-20261201-v1"] = route.previous_root.name.removeprefix("epoch169-")
    for field in ("provider", "reader", "guard", "previous_held", "previous_grant", "previous_lease"):
        names[old[field]["sha256"]] = info[field]["sha256"]
    if getattr(contract, "after_73368852", False):
        original_key, original_account = f"checkpoint169_{old_bank}", f"checkpoint_169_{old_bank}"
        names.update({
            original_key: KEY, original_key.upper(): KEY.upper(), original_account: ACCOUNT,
            f"private169_from_{former_bank}": f"private169_from_{old_bank}_retry",
            f"from-{former_bank}-20261130-v1": f"from-{old_bank}-20261130-v2",
            f"completed_{old_bank}_report": f"completed_{old_bank}_retry_report",
            contract.template_indexes["sha256"]: contract.additional["held_index_access"]["sha256"],
            contract.template_interface["sha256"]: contract.interface["sha256"],
            old["previous_interface"]["sha256"]: info["previous_interface"]["sha256"],
        })
    if getattr(contract, "after_73375639", False):
        names.update({
            f"checkpoint169_{former_bank}_retry": OLD_KEY,
            f"checkpoint_169_{former_bank}_retry": OLD_ACCOUNT,
            f"private169_from_{former_bank}_retry": f"private169_from_{old_bank}",
            f"from-{former_bank}-20261130-v2": f"from-{old_bank}-20261130-v1",
            f"completed_{former_bank}_retry_report": f"completed_{old_bank}_report",
        })
    return substitutions(source, names)


def runways(source, contract):
    route = contract.route
    new_bank = route.first-1
    KEY, OLD_KEY = route.key, route.previous_key
    ACCOUNT, OLD_ACCOUNT = route.account, route.previous_account
    old = "    successor=whole[" + repr(OLD_ACCOUNT + "_accounting") + "]"
    info = contract.info
    source = change(source, old, old + f"""
    need(successor['charged'] and successor['phase']=='terminal' and successor['owner']['actor']=={info["previous_held"]!r}
         and successor['owner']['lease']=={info["previous_lease"]!r} and successor['owner']['invocation_id']=={route.previous_iid!r}
         and successor['additional_home']==4*G+CONTROL and successor['resident_bytes']==successor['additional_ram']==successor['additional_cpu']==0,
         'previous 169 image and controls are not retained')
    successor=whole[{ACCOUNT+"_accounting"!r}]""")
    old = "def protect170(candidate,whole):\n    lane = whole[" + repr(OLD_ACCOUNT+"_accounting") + "]"
    source = change(source, old, old.replace(OLD_ACCOUNT, ACCOUNT))
    source = change(source, repr(OLD_KEY+"_joint_guard_requirement"), repr(KEY+"_joint_guard_requirement"), 2)
    marker = "def report169(whole, bound):"
    before, previous = source.split(marker)
    if getattr(contract, "after_73368852", False):
        template = function(before, "original_twelfth_report").split("\n", 1)[1]
        return (before + f"def completed_{route.previous_first - 1}_retry_report(whole, bound):" + previous
                + "\n\n" + marker + "\n" + next_interval(template, contract) + "\n")
    closed_bank = route.previous_first - 1 if getattr(contract, "after_73375639", False) else new_bank
    report = next_interval(previous, contract)
    if any(getattr(contract, phase, False) for phase in ("after_73382400", "after_73389294", "after_73396174", "after_73403037", "after_73410088", "after_73417069", "after_73423877", "after_73430871")):
        closed_bank = route.previous_first - 1
        former_bank = read(contract.old["previous_interface"])["first_slot"] - 1
        report = change(report, f"previous = completed_{former_bank}_report(whole,bound)",
                        f"previous = completed_{closed_bank}_report(whole,bound)")
    return before + f"def completed_{closed_bank}_report(whole, bound):" + previous + "\n\n" + marker + report


def derive(files, parent_pin, revision, contract):
    route = contract.route
    old_bank, new_bank = route.previous_first-1, route.first-1
    old_tag = f"{old_bank}_retry" if getattr(contract, "after_73368852", False) else str(old_bank)
    template_key = f"checkpoint169_{old_bank}"
    KEY, OLD_KEY = route.key, route.previous_key
    ACCOUNT, OLD_ACCOUNT = route.account, route.previous_account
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
        put(KEY+suffix, next_interval(get(template_key+suffix), contract))
    # Keep the shared predecessor helper byte-identical for its existing callers.
    model_name = f"physical169_{new_bank}.py"
    model = get(f"physical169_{old_bank}.py")
    model = change(model, f"BANK={old_bank:_}", f"BANK={new_bank:_}")
    model = change(model, f"LAST={new_bank:_}", f"LAST={route.last:_}")
    need("duplicate live 170 charge for the same invocation" in model, "missing registered 170 startup accounting")
    put(model_name, model)
    edit(KEY+"_price.py", repr(f"physical169_{old_bank}.py"), repr(model_name))
    put("fifth162_runways.py", runways(get("fifth162_runways.py"), contract))

    name = "following_peers.py"
    point = f"    bank{old_tag} = runpy.run_path(str(Path(__file__).with_name('{OLD_KEY}_peer.py')))"
    edit(name, point, point + "\n" + point.replace(f"bank{old_tag} =", f"bank{new_bank} =").replace(OLD_KEY,KEY))
    point = f"bank{old_tag}['prior_fleet'](peer162,full)"
    edit(name, point, f"bank{old_tag}['prior_fleet'](peer162,bank{new_bank}['prior_fleet'](peer162,full))", 2)
    point = f"    earlier{old_tag}_view = bank{old_tag}['prior_fleet'](peer162,fleet)"
    edit(name, point, f"    earlier{new_bank}_view = bank{new_bank}['prior_fleet'](peer162,fleet)\n" + point.replace("peer162,fleet",f"peer162,earlier{new_bank}_view"))
    point = f"    bank{old_tag}_before = bank{old_tag}['sample'](peer162,fleet,writer)"
    edit(name, point, point.replace("peer162,fleet",f"peer162,earlier{new_bank}_view") + f"\n    bank{new_bank}_before = bank{new_bank}['sample'](peer162,fleet,writer)")
    point = OLD_ACCOUNT + f"=bank{old_tag}_before,"
    edit(name, point, point + " " + ACCOUNT + f"=bank{new_bank}_before,")

    name = "after_stop.py"
    point = f'    bank{old_tag} = runpy.run_path(str(directory/"{OLD_KEY}_peer.py"))'
    edit(name, point, point + "\n" + point.replace(f"bank{old_tag} =", f"bank{new_bank} =").replace(OLD_KEY,KEY))
    point = f'    earlier{old_tag}_fleet=bank{old_tag}["prior_fleet"](operations[2],fleet)'
    edit(name, point, f'    earlier{new_bank}_fleet=bank{new_bank}["prior_fleet"](operations[2],fleet)\n' + point.replace("operations[2],fleet", f"operations[2],earlier{new_bank}_fleet"))
    point = f'    census169 = bank{old_tag}["live"](first["{OLD_ACCOUNT}"])'
    edit(name, point, f'    core.need(not bank{old_tag}["live"](first["{OLD_ACCOUNT}"]) and first["{OLD_ACCOUNT}"]["phase"]=="terminal", "occupied 169 predecessor")\n'
         + f'    census169 = bank{new_bank}["live"](first["{ACCOUNT}"])')
    point = f'    last_bank{old_tag} = bank{old_tag}["sample"](operations[2],fleet,first["writer"])'
    edit(name, point, point.replace("operations[2],fleet", f"operations[2],earlier{new_bank}_fleet"))
    point = f'    bank{old_tag}["apply"](native,first["{OLD_ACCOUNT}"],last_bank{old_tag})'
    edit(name, point, point + f'\n    last_bank{new_bank} = bank{new_bank}["sample"](operations[2],fleet,first["writer"])\n'
         f'    bank{new_bank}["apply"](native,first["{ACCOUNT}"],last_bank{new_bank})')

    point = repr(route.previous_unit) + ")"
    edit("successor_price.py", point, repr(route.previous_unit)+", "+repr(route.unit)+")", 2)
    point = '"' + OLD_ACCOUNT + '_owner",'
    edit("price143_floor_retry.py", point, point+' "'+ACCOUNT+'_owner",')
    point = repr(OLD_KEY+"_price.py")+","
    new_members = (KEY+"_peer.py", KEY+"_price.py", model_name)
    edit("capacity.py", point, point+"".join(repr(name)+"," for name in new_members))
    point = OLD_KEY+"=False,"
    edit("capacity.py", point, point+" "+KEY+"=False,")
    point = f'    bank{old_tag}["checked_reserve"](custody,'+OLD_KEY+')'
    edit("capacity.py", point, point + f'\n    bank{new_bank}=runpy.run_path(str(STOPPED.parent/{KEY+"_peer.py"!r}))\n'
         + f'    bank{new_bank}["checked_reserve"](custody,{KEY})')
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
