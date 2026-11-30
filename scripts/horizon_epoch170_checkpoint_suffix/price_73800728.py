"""Extend the installed roster with the next 170 owner and its existing replay reservation."""
import ast
import json
from pathlib import Path

import receiver_73800728 as receiver
from derive_ram170_writer import once
from following_prepare import need, read, reference

route, PREFIX, OLD = receiver.route, receiver.PREFIX, receiver.OLD
ROSTER = PREFIX + "_roster.py"
LEGACY = route.ROOT.parent / "epoch162-first-hourly-completion-20261127-v2/issued-price-v62" / (OLD + "_roster.py")
LEGACY_SHA = "0c6842555c60d8def751bf79fb43d048a16916f19fd8da1dc45acb5b66f9cd99"
INTERFACE = dict(path=str(receiver.INTERFACE),sha256="23698aef0e46cb7d8795d57b647b5dd13bc3bd1f7cd0dcaa4f079341ae10cc91")
QA = dict(path=str(route.ROOT / "OBSERVER_QA.json"),sha256="f1b1c9a9ffa4872982c6b46f2fa264217707ebeecb7e4cc78d180ede231e9955")


def roster():
    need(reference(LEGACY)["sha256"] == LEGACY_SHA, "different original adjacent owner")
    qa = read(QA)
    need(qa["interface"] == INTERFACE and qa["predecessor"] == route.SCOPE and
         qa["predecessor_terminal"]["INVOCATION_ID"] == route.IID, "different fifth terminal or receiver")
    text = LEGACY.read_text()
    original = reference(route.prior.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json")
    text = once(text, "SCOPE = " + repr(original), "SCOPE = " + repr(INTERFACE))
    text = once(text, "RECEIVER = " + repr(receiver.ORDINARY), "RECEIVER = " + repr(qa["package"]))
    text = receiver.names(text)
    text = once(text, '"hourly170_from_73787145_accounting"', repr(OLD + "_accounting"))
    text = once(text, repr(route.prior.IID), repr(route.IID))
    anchor = '              and native["hourly170_from_73787145_residency"]["realized_bytes"] == 0'
    text = once(text, anchor, '              and native["'+OLD+'_residency"]["realized_bytes"] == 0\n' + anchor)
    return text


def derive(files, parent, revision):
    qa = read(QA)
    directory = Path(parent["path"]).parent
    version = int(directory.name.removeprefix("issued-price-v"))
    destination = directory.with_name(f"issued-price-v{version+1}")
    ledger = json.loads(files["SOURCE.json"][0])
    need(ledger[receiver.OLD_READY] == route.SCOPE and ledger[OLD+"_fifth_receiver"] == receiver.PHYSICAL
         and PREFIX+"_interface" not in ledger and ROSTER not in files and qa["interface"] == INTERFACE,
         "different or already registered fifth 170 lineage")
    output = {k:(b.replace(bytes(directory),bytes(destination)) if k.endswith(".py") else b,m)
              for k,(b,m) in files.items() if k not in ("SOURCE.json", "SHA256SUMS")}

    def edit(file, before, after):
        raw, mode = output[file]
        output[file] = once(raw.decode(), before, after).encode(), mode

    def append(file, before, after):
        edit(file, before, before + "\n" + after)

    module = "after_stop.py"
    anchor = "    effective = live_next_slot or live_slot170 or active_adjacent170 or active_next_hourly or active_hourly or live_successor"
    edit(module, anchor, f"""    current170_ops = runpy.run_path(str(directory/{ROSTER!r}))
    current170 = current170_ops['owner'](core,fleet)
    live_current170 = current170 if current170 and current170['phase'] != 'terminal' else None
    core.need(not current170 or (next_slot and next_slot['phase'] == 'terminal'
              and next_slot['interface'] == {route.SCOPE!r} and next_slot['invocation'] == {route.IID!r}
              and not (live_next_slot or live_slot170 or active_adjacent170 or active_next_hourly or active_hourly or live_successor)),
              'overlapping or unrelated private 170 owners')
""" + anchor.replace("= ", "= live_current170 or "))
    anchor = "    next_slot_before = residency['sample'](core,next_slot_view,next_slot)"
    append(module,anchor,"    current170_view = {'receiver': current170_ops['receiver']}\n"
                         "    current170_before = residency['sample'](core,current170_view,current170)")
    append(module, f"    native['{OLD}'] = next_slot", f"    native['{PREFIX}'] = current170")
    anchor = "    next_slot_ops['apply_residency'](core,native,residency,next_slot_before,next_slot_after)"
    append(module,anchor,"    current170_after = residency['sample'](core,current170_view,current170)\n"
                         "    current170_ops['apply_residency'](core,native,residency,current170_before,current170_after)")
    anchor = "              and next_slot_ops['stable'](next_slot_ops['owner'](core,fleet))==next_slot_ops['stable'](next_slot)"
    append(module,anchor,"              and current170_ops['stable'](current170_ops['owner'](core,fleet))==current170_ops['stable'](current170)")

    edit("price143_floor_retry.py", f'"{OLD}"):', f'"{OLD}", "{PREFIX}"):')
    edit("price143_floor_retry.py", f'newer = native.get("{OLD}")', f'newer = native.get("{PREFIX}") or native.get("{OLD}")')
    previous = f'        if gap170 and gap170["unit"] == "{route.prior.UNIT}" and gap170["phase"] in ("worker","bootstrap"):'
    edit("successor_price.py", previous, f'''        if gap170 and gap170["unit"] == "{route.UNIT}" and gap170["phase"] in ("worker","bootstrap"):
            need(phase == "start" and live_tree_bounds is None, "mixed guarded 170 scopes")
            module = runpy.run_path(str(Path(__file__).with_name("{ROSTER}")))
            after_ram_tree = module["guarded_bounds"](gap170,TREE,bound,state,cmd,Path(__file__).parent)
            old_lower, old_upper = after_ram_tree["bounds"]
        el''' + previous.lstrip())
    edit("successor_price.py", repr(route.prior.UNIT)+"):", repr(route.prior.UNIT)+", "+repr(route.UNIT)+"):")
    old_roster = repr(OLD + "_roster.py")
    edit("capacity.py", old_roster+",", old_roster+","+repr(ROSTER)+",")
    register = f"    registered = runpy.run_path(str(STOPPED.parent/{old_roster}))['register'](core,registered)"
    append("capacity.py",register,register.replace(old_roster,repr(ROSTER)))
    old_actor = f"whole['{OLD}_accounting']['actor']"
    edit("fourth143_account.py", "    current_170="+old_actor,
         f"    current_170=whole['{PREFIX}_accounting']['actor'] or "+old_actor)
    output[ROSTER] = roster().encode(), 0o444
    ledger.update(revision=revision, prior_shared_price=parent)
    ledger[PREFIX+"_interface"] = INTERFACE
    ledger[PREFIX+"_receiver"] = qa["package"]
    ledger[PREFIX+"_terminal"] = read(INTERFACE)["predecessor"]
    output["SOURCE.json"] = (json.dumps(ledger,indent=2,sort_keys=True)+"\n").encode(), 0o444
    for name, (raw, _) in output.items():
        if name.endswith(".py"):
            ast.parse(raw, filename=name)
    return destination, output
