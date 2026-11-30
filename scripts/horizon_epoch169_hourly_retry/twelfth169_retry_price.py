"""Extend the installed 169 price for a separate retry of the same checkpoint interval."""
import ast
import json
from pathlib import Path

from checkpoint169_registration import json_bytes, need, read
from checkpoint169_retry_price import change
from following169_price import substitutions
from prepare_twelfth169_retry import ACCOUNT, KEY, OLD_INTERFACE, OLD_ROUTE, Route
from registered169_after_73327837 import price_target

OLD_KEY, OLD_ACCOUNT = OLD_ROUTE.key, OLD_ROUTE.account
MODEL = "physical169_73361960_retry.py"


def retry_names(source, contract, old_indexes):
    old = read(OLD_INTERFACE)
    replacements = {
        OLD_KEY: KEY, OLD_KEY.upper(): KEY.upper(), OLD_ACCOUNT: ACCOUNT,
        OLD_ROUTE.base.name.removeprefix("epoch"): Route.base.name.removeprefix("epoch"),
        OLD_ROUTE.field: Route.field,
        "checkpoint-73361960-fleet-price-v1": "checkpoint-73361960-retry-fleet-price-v1",
        "checkpoint-73361960-enrollment-v1": "checkpoint-73361960-retry-enrollment-v1",
        OLD_INTERFACE["sha256"]: contract.interface["sha256"],
        old["reader"]["sha256"]: contract.info["reader"]["sha256"],
        old["provider"]["sha256"]: contract.info["provider"]["sha256"],
        old_indexes["sha256"]: contract.additional["held_index_access"]["sha256"],
    }
    return substitutions(source, replacements)


def retained_check(expression, closure, failed, *, output="OUTPUT"):
    return f'''    stopped = {expression}
    need(stopped["phase"] == "terminal" and stopped["charged"] and stopped["enrollment"] == {failed["enrollment"]!r}
         and stopped["owner"]["invocation_id"] == {failed["invocation"]!r} and stopped["owner"]["unit"]["Id"] == {OLD_ROUTE.unit!r}
         and stopped["owner"]["actor"] == {failed["held"]!r} and stopped["owner"]["lease"] == {failed["lease"]!r}
         and stopped["owner"]["unreleased_guard_closure"] == {closure!r} and stopped["owner"]["terminal"] == {failed["pid1"]!r}
         and not stopped["owner"]["release"] and stopped["additional_home"] == {output}+CONTROL
         and stopped["resident_bytes"] == stopped["additional_ram"] == stopped["additional_cpu"] == 0,
         "original 169 attempt still occupies compute or lost retained storage")
'''


def retry_peer(source, contract, closure, failed):
    source = change(source, '    stable(before, after)', f'''    stable(before, after)
    original = native[{OLD_ACCOUNT+"_after"!r}]
    need(original["phase"] == "terminal" and original["owner"]["actor"] == {failed["held"]!r}
         and original["owner"]["invocation_id"] == {failed["invocation"]!r} and original["owner"]["lease"] == {failed["lease"]!r}
         and original["owner"]["unreleased_guard_closure"] == {closure!r} and original["enrollment"] == {failed["enrollment"]!r}
         and not native[{OLD_ACCOUNT+"_owner"!r}] and not native[{OLD_ACCOUNT+"_resident_bytes"!r}]
         and (not before["owner"] or before["owner"]["invocation_id"] != {failed["invocation"]!r}), "occupied original 169 loan")''')
    point = '    reserve(whole, prospective)'
    source = change(source, point, retained_check(f'whole[{OLD_ACCOUNT+"_accounting"!r}]',closure,failed) + point)
    point = '    need(spec["held_index_access"]'
    source = change(source, point, f'''    need(scope["retry_predecessors"]["failed_attempt"] == spec["unreleased_attempt"] == ready[{KEY+"_unreleased_attempt"!r}] == {closure!r}
         and scope["original_interface"] == spec["unreleased_interface"] == ready[{KEY+"_unreleased_interface"!r}] == {OLD_INTERFACE!r},
         "different original attempt or interface")
''' + point)
    point = '    previous = custody(peer,fleet)'
    return change(source, point, f'''    failed = peer["bound"]({closure!r})
    original = fleet[{OLD_ROUTE.field!r}]
    image = Path(failed["image_path"])
    node = image.lstat()
    need(failed["no_grant"] and not failed["resource_credit_bytes"] and not failed["canonical_writes"]
         and original["unit"]["Id"] == failed["unit"] == {OLD_ROUTE.unit!r}
         and original["phase"] == "terminal" and original["producer_invocation_id"] == failed["invocation"]
         and original["held_owner"] == failed["held"] and original["terminal"] == failed["pid1"]
         and original["unreleased_guard_closure"] == {closure!r}
         and image == Path({str(OLD_ROUTE.run / "mutable.ext4")!r}) and image.resolve(strict=True) == image
         and stat.S_ISREG(node.st_mode) and node.st_uid == 0 and node.st_nlink == 1 and not node.st_mode & 0o222
         and [node.st_dev,node.st_ino,node.st_size] == failed["retained_image"] and node.st_size == OUTPUT
         and node.st_blocks*512 == failed["physical_bytes"], "changed original 169 closure or retained image")
''' + point)


def runways(source, rename, closure, failed):
    point = "    runway169 = successor['remaining_output'] if successor['charged'] and successor['phase'] != 'terminal' else 0"
    source = change(source, point, retained_check("successor",closure,failed,output="4*G") +
                    f"    successor=whole[{ACCOUNT+'_accounting'!r}]\n" + point)
    source = change(source, repr(OLD_KEY+"_joint_guard_requirement"),repr(KEY+"_joint_guard_requirement"),2)
    point = f"def protect170(candidate,whole):\n    lane = whole[{OLD_ACCOUNT+'_accounting'!r}]"
    source = change(source, point, rename(point))
    marker = "def report169(whole, bound):"
    before, old = source.split(marker)
    head, actor = rename(old).split("    owner = lane['owner']")
    head += f'''    prior_attempt = original_twelfth_report(whole,bound)
    need(prior_attempt["phase"] == "terminal" and prior_attempt["invocation_id"] == {failed["invocation"]!r}
         and prior_attempt["held"] == {failed["held"]!r} and prior_attempt["lease"] == {failed["lease"]!r}
         and prior_attempt["grant"] is None, "different original 169 terminal")
    previous = prior_attempt
'''
    return before + "def original_twelfth_report(whole, bound):" + old + "\n\n" + marker + head + "    owner = lane['owner']" + actor


def derive(files, parent_pin, revision, contract):
    parent = Path(parent_pin["path"]).parent
    target = price_target(parent_pin)
    result = {n:(b.replace(bytes(parent),bytes(target)) if n.endswith(".py") else b,m)
              for n,(b,m) in files.items() if n != "SHA256SUMS"}
    def get(name):
        return result[name][0].decode()
    def put(name, source):
        result[name] = source.encode(), result.get(name,(None,0o444))[1]
    def edit(name, before, after, count=1):
        put(name,change(get(name),before,after,count))

    ledger = json.loads(get("SOURCE.json"))
    need(ledger[OLD_KEY+"_interface"] == contract.original == OLD_INTERFACE and KEY+"_interface" not in ledger
         and contract.info["previous"] == contract.previous == ledger[OLD_KEY+"_predecessor"]
         and contract.info["original_interface"] == contract.original and contract.info["retry_predecessors"] == contract.predecessors,
         "different original 169 or duplicate retry registration")
    closure = contract.predecessors["failed_attempt"]
    failed = read(closure)
    need(closure == contract.additional["unreleased_attempt"] and failed["no_grant"] and failed["unit"] == OLD_ROUTE.unit,
         "missing original no-grant terminal")
    def rename(source):
        return retry_names(source,contract,ledger[OLD_KEY+"_held_index_access"])
    put(KEY+"_peer.py",retry_peer(rename(get(OLD_KEY+"_peer.py")),contract,closure,failed))
    model = get("physical169_73361960.py")
    point = "    now=time.time()"
    model = change(model,point, f'''    need(scope["unit"] == {Route.unit!r} and scope["retry_predecessors"]["failed_attempt"] == {closure!r}
         and scope["previous"] == {contract.previous!r}, "different 169 physical route")
''' + point)
    put(MODEL,model)
    quote = rename(get(OLD_KEY+"_price.py"))
    quote = change(quote,repr("physical169_73361960.py"),repr(MODEL))
    point = '    remaining=lane["remaining_output"]'
    quote = change(quote,point,retained_check(f'whole[{OLD_ACCOUNT+"_accounting"!r}]',closure,failed)+point)
    point = '    whole=engine["complete_roster"]'
    quote = change(quote,point,f'''    need(spec["unreleased_attempt"] == model["retry_predecessors"]["failed_attempt"] == {closure!r}
         and spec["unreleased_interface"] == info["original_interface"] == {OLD_INTERFACE!r}, "different 169 retry custody")
''' + point)
    put(KEY+"_price.py",quote)
    put("fifth162_runways.py",runways(get("fifth162_runways.py"),rename,closure,failed))

    name = "following_peers.py"
    point = f"    bank73361960 = runpy.run_path(str(Path(__file__).with_name('{OLD_KEY}_peer.py')))"
    edit(name, point, point + "\n" + point.replace(f"bank73361960 =", f"bank73361960_retry =").replace(OLD_KEY,KEY))
    point = f"bank73361960['prior_fleet'](peer162,full)"
    edit(name, point, f"bank73361960['prior_fleet'](peer162,bank73361960_retry['prior_fleet'](peer162,full))", 2)
    point = f"    earlier73361960_view = bank73361960['prior_fleet'](peer162,fleet)"
    edit(name, point, f"    earlier73361960_retry_view = bank73361960_retry['prior_fleet'](peer162,fleet)\n" + point.replace("peer162,fleet",f"peer162,earlier73361960_retry_view"))
    point = f"    bank73361960_before = bank73361960['sample'](peer162,fleet,writer)"
    edit(name, point, point.replace("peer162,fleet",f"peer162,earlier73361960_retry_view") + f"\n    bank73361960_retry_before = bank73361960_retry['sample'](peer162,fleet,writer)")
    point = OLD_ACCOUNT + f"=bank73361960_before,"
    edit(name, point, point + " " + ACCOUNT + f"=bank73361960_retry_before,")

    name = "after_stop.py"
    point = f'    bank73361960 = runpy.run_path(str(directory/"{OLD_KEY}_peer.py"))'
    edit(name, point, point + "\n" + point.replace(f"bank73361960 =", f"bank73361960_retry =").replace(OLD_KEY,KEY))
    point = f'    earlier73361960_fleet=bank73361960["prior_fleet"](operations[2],fleet)'
    edit(name, point, f'    earlier73361960_retry_fleet=bank73361960_retry["prior_fleet"](operations[2],fleet)\n' + point.replace("operations[2],fleet", f"operations[2],earlier73361960_retry_fleet"))
    point = f'    census169 = bank73361960["live"](first["{OLD_ACCOUNT}"])'
    edit(name, point, f'    core.need(not bank73361960["live"](first["{OLD_ACCOUNT}"]) and first["{OLD_ACCOUNT}"]["phase"]=="terminal", "occupied 169 predecessor")\n'
         + f'    census169 = bank73361960_retry["live"](first["{ACCOUNT}"])')
    point = f'    last_bank73361960 = bank73361960["sample"](operations[2],fleet,first["writer"])'
    edit(name, point, point.replace("operations[2],fleet", f"operations[2],earlier73361960_retry_fleet"))
    point = f'    bank73361960["apply"](native,first["{OLD_ACCOUNT}"],last_bank73361960)'
    edit(name, point, point + f'\n    last_bank73361960_retry = bank73361960_retry["sample"](operations[2],fleet,first["writer"])\n'
         f'    bank73361960_retry["apply"](native,first["{ACCOUNT}"],last_bank73361960_retry)')

    point = repr(OLD_ROUTE.unit) + ")"
    edit("successor_price.py", point, repr(OLD_ROUTE.unit)+", "+repr(Route.unit)+")", 2)
    point = '"' + OLD_ACCOUNT + '_owner",'
    edit("price143_floor_retry.py", point, point+' "'+ACCOUNT+'_owner",')
    point = repr(OLD_KEY+"_price.py")+","
    new_members = (KEY+"_peer.py", KEY+"_price.py", MODEL)
    edit("capacity.py", point, point+"".join(repr(name)+"," for name in new_members))
    point = OLD_KEY+"=False,"
    edit("capacity.py", point, point+" "+KEY+"=False,")
    point = f'    bank73361960["checked_reserve"](custody,'+OLD_KEY+')'
    edit("capacity.py", point, point + f'\n    bank73361960_retry=runpy.run_path(str(STOPPED.parent/{KEY+"_peer.py"!r}))\n'
         + f'    bank73361960_retry["checked_reserve"](custody,{KEY})')
    point = repr(OLD_KEY+"_joint_guard_requirement")+")"
    edit("fourth143_account.py", point, point[:-1]+","+repr(KEY+"_joint_guard_requirement")+")")
    ledger.update(revision=revision,prior_shared_price=parent_pin)
    for name, value in dict(interface=contract.interface, predecessor=contract.previous, donor=contract.info["previous_lease"],
                            provider=contract.info["provider"], **contract.additional).items():
        ledger[KEY + "_" + name] = value
    result["SOURCE.json"] = json_bytes(ledger), 0o444
    for name,(data,_) in result.items():
        if name.endswith(".py"):
            ast.parse(data,filename=name)
    return target,result
