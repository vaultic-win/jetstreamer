"""Include the adjacent private epoch 170 owner in the existing complete roster."""
import ast
import json
from pathlib import Path

import hourly170_from_73780397 as route
from adjacent_hourly170_receiver import OLD_SEAL, PREFIX
from derive_ram170_writer import once
from following_prepare import need, read

ROSTER = PREFIX + "_roster.py"
OLD_ROSTER = "next_hourly170_roster.py"


def roster(source, scope, receiver):
    old = route.SCOPE
    text = once(source, "SCOPE = " + repr(old), "SCOPE = " + repr(scope))
    text = once(text, "RECEIVER = " + repr(OLD_SEAL), "RECEIVER = " + repr(receiver))
    text = text.replace("next_hourly170", PREFIX).replace(route.PREVIOUS.name, route.ROOT.name)
    text = once(text, "from-73773645-ram-20261128-v1.service", "from-73780397-ram-20261128-v1.service")
    text = once(text, 'old = whole["after_floor170_accounting"]', 'old = whole["next_hourly170_accounting"]')
    text = once(text, 'old["replacement_selected"]', '''old["producer_booking_reused"] and old["additional_home"] == old["additional_ram"] == 0
                  and old["actor"]["invocation"] == ''' + repr(route.IID) + '''
                  and old["actor"]["interface"] == scope["previous_interface"]''')
    text = once(text, 'and native["after_floor170_residency"]["realized_bytes"]', '''and native["next_hourly170_residency"]["realized_bytes"] == 0
              and native["after_floor170_residency"]["realized_bytes"]''')
    return text


def derive(files, prior, revision, scope, receiver):
    old = Path(prior["path"]).parent
    version = int(old.name.removeprefix("issued-price-v"))
    new = old.with_name(f"issued-price-v{version+1}")
    history = json.loads(files["SOURCE.json"][0])
    need(version >= 44 and history["next_hourly170_interface"] == route.SCOPE
         and history["next_hourly170_receiver"] == OLD_SEAL and history["successor169_interface"]
         and history["fourth162_interface"] and history["private_scan_167"] and ROSTER not in files
         and read(scope)["previous_interface"] == route.SCOPE
         and read(receiver)["destination"] == str(route.ROOT / "observer-modules-v1"),
         "different complete roster, predecessor or adjacent observer")
    result = {name: (body.replace(bytes(old),bytes(new)) if name.endswith(".py") else body, mode)
              for name, (body, mode) in files.items() if name not in ("SHA256SUMS", "SOURCE.json")}

    def change(name, anchor, replacement):
        raw, mode = result[name]
        result[name] = once(raw.decode(), anchor, replacement).encode(), mode

    def append(name, anchor, added):
        change(name, anchor, anchor + "\n" + added)

    after = "after_stop.py"
    anchor = "    effective = active_next_hourly or active_hourly or live_successor"
    change(after, anchor, """    adjacent170_ops = runpy.run_path(str(directory/'adjacent_hourly170_roster.py'))
    adjacent170 = adjacent170_ops['owner'](core,fleet)
    active_adjacent170 = adjacent170 if adjacent170 and adjacent170['phase'] != 'terminal' else None
    core.need(not adjacent170 or (next_hourly and next_hourly['phase'] == 'terminal'
              and not active_hourly and not live_successor), 'overlapping adjacent hourly 170 owners')
    effective = active_adjacent170 or active_next_hourly or active_hourly or live_successor""")
    append(after, "    next_hourly_before = residency['sample'](core,next_view,next_hourly)",
           "    adjacent170_view = {'receiver': adjacent170_ops['receiver']}\n"
           "    adjacent170_before = residency['sample'](core,adjacent170_view,adjacent170)")
    append(after, "    native['next_hourly170'] = next_hourly", "    native['adjacent_hourly170'] = adjacent170")
    append(after, "    next_hourly_ops['apply_residency'](core,native,residency,next_hourly_before,next_hourly_after)",
           "    adjacent170_after = residency['sample'](core,adjacent170_view,adjacent170)\n"
           "    adjacent170_ops['apply_residency'](core,native,residency,adjacent170_before,adjacent170_after)")
    append(after, "              and next_hourly_ops['stable'](next_hourly_ops['owner'](core,fleet))==next_hourly_ops['stable'](next_hourly)",
           "              and adjacent170_ops['stable'](adjacent170_ops['owner'](core,fleet))==adjacent170_ops['stable'](adjacent170)")
    change("price143_floor_retry.py", '"after_floor170", "next_hourly170")',
           '"after_floor170", "next_hourly170", "adjacent_hourly170")')
    change("price143_floor_retry.py", 'newer = native.get("next_hourly170")',
           'newer = native.get("adjacent_hourly170") or native.get("next_hourly170")')
    ancestor = route.prior.UNIT
    anchor = f'        if gap170 and gap170["unit"] == "{ancestor}" and gap170["phase"] in ("worker","bootstrap"):'
    change("successor_price.py", anchor, '''        if gap170 and gap170["unit"] == "''' + route.UNIT + '''" and gap170["phase"] in ("worker","bootstrap"):
            need(phase == "start" and live_tree_bounds is None, "mixed guarded adjacent 170 scopes")
            module = runpy.run_path(str(Path(__file__).with_name("adjacent_hourly170_roster.py")))
            after_ram_tree = module["guarded_bounds"](gap170,TREE,bound,state,cmd,Path(__file__).parent)
            old_lower, old_upper = after_ram_tree["bounds"]
        el''' + anchor.lstrip())
    change("successor_price.py", repr(ancestor) + "):", repr(ancestor) + ", " + repr(route.UNIT) + "):")
    change("capacity.py", "'next_hourly170_roster.py',", "'next_hourly170_roster.py','adjacent_hourly170_roster.py',")
    append("capacity.py", "    registered = runpy.run_path(str(STOPPED.parent/'next_hourly170_roster.py'))['register'](core,finished)",
           "    registered = runpy.run_path(str(STOPPED.parent/'adjacent_hourly170_roster.py'))['register'](core,registered)")
    result[ROSTER] = roster(files[OLD_ROSTER][0].decode(), scope, receiver).encode(), 0o444
    history.update(revision=revision, prior_shared_price=prior,
                   adjacent_hourly170_interface=scope, adjacent_hourly170_receiver=receiver)
    result["SOURCE.json"] = (json.dumps(history, indent=2, sort_keys=True)+"\n").encode(), 0o444
    for name, (body, _) in result.items():
        if name.endswith(".py"):
            ast.parse(body, filename=name)
    return result
