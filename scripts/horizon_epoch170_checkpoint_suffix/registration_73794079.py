"""Register the 6,649-position epoch 170 interval on the fifth-162-witness roster."""
import ast
import hashlib
import json
from pathlib import Path

import hourly170_from_73794079 as route
import registration_73787145 as previous
from derive_ram170_writer import once
from following_prepare import need, read

PREFIX = "hourly170_from_73794079"
OLD_PREFIX = previous.PREFIX
OLD_ENROLL = previous.ENROLL
ENROLL = "--enroll-170-from-73794079"
INTERFACE = dict(path=str(route.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
                 sha256="4066a2f6410199f4471eb16ef5a305ea5e20d50e74c929accc6dc8a56d8ec9d9")
OLD = route.PREVIOUS / "observer-modules-v1"
OLD_SEAL = dict(path=str(OLD / "deployment-seal-receipt.json"),
                sha256="af2c46dfb1017b51de4e36f5712a8bc64ff4dcf0cc5c0e89f0b786efab1c7992")
ROSTER = PREFIX + "_roster.py"
PARENT_PRICE = "a1b6546145f3d716db4ce5f93b8d480d2f5f95b956a05e325568cbaccf2c682f"
PARENT_WRITER = "ce8468c98ff7d2834fb3a354a84e76a832382ea3eb11964f0e672eb0432701fb"
P60 = dict(path=str(route.ROOT.parent/"epoch162-first-hourly-completion-20261127-v2/issued-price-v60/deployment-seal-receipt.json"),
           sha256="77bfc5a3384f140c1353ba1a35bac2032fcf5f205b13ceb9af94ee06a42e75f4")
P61_PATH = Path(P60["path"]).parent.with_name("issued-price-v61")/"deployment-seal-receipt.json"
CAPTURE_ROOT = route.ROOT.parent/"epoch162-fifth-replay-20261128-v3/fifth-exit-capture-v1"
WITNESS = dict(path=str(CAPTURE_ROOT/"NATIVE_WATCHER_BOUND.json"),sha256="6faa03f6d01ed6d8c219078bab014f19c348b29afb51b5359844d35351878007")
BOOKING = dict(path=str(CAPTURE_ROOT/"BOOKING_1795906001349756110.json"),sha256="5f359c0b904a68904689d693e4e7889febfc191aee8329f61e4b7705a3730ee2")
RECORDER, RECORDER_SCOPE = previous.RECORDER, previous.RECORDER_SCOPE
PEERS = ("checkpoint169_73272879_interface", "fourth_hourly143_contract", "fourth_hourly143_operator",
         "fifth162_third_interface")


LEGACY_VIEW = '''


def preceding_handoff(fleet, config):
    current = fleet.get(FIELD)
    active = [row for row in fleet["actual_active_private_diagnostics"] if row["epoch"] == 170]
    if current is None:
        need(not any(row["unit"]["Id"] == UNIT for row in active)
             and not any(row["producer_unit"] == UNIT for row in config["diagnostic_replays"]),
             "unregistered 170 successor in the handoff")
        return fleet, config
    projected = history_config(fleet, config)
    actor_ref, actor = gap.read_actor()
    scope = interface()
    need(current["actor_ref"] == actor_ref and current["actor"] == actor and current["interface"] == INTERFACE
         and current["closed_comparison"] == scope["retained_comparison"],
         "wrong registered 170 checkpoint or actor")
    if not gap.active(current):
        return fleet, projected
    iid = actor["producer_invocation_id"]
    release = bound(Path(scope["release_path"]))
    grant = checked(release)
    need(active == [current] and current["unit"]["Id"] == UNIT and current["unit"]["InvocationID"] == iid
         and int(current["unit"]["MainPID"]) == actor["producer_pid"] and iid != contract.PREVIOUS
         and current["phase"] in ("worker", "bootstrap") and current["release"] == release
         and grant["schema"] == gap.RELEASE_SCHEMA and grant["actor"] == actor_ref
         and grant["producer_invocation_id"] == iid and grant["interface"] == INTERFACE
         and grant["closed_comparison"] == current["closed_comparison"] and not grant["archive_publication_authorized"],
         "different live 170 checkpoint or guarded release")
    if current["phase"] == "worker":
        log = Path(scope["log"]).lstat()
        need(current["observer_config"] == dict(range="170", producer_unit=UNIT, controller_unit=UNIT,
             expected_producer_invocation_id=iid, expected_controller_invocation_id=iid,
             scratch_path=str(Path(scope["run"])/"scratch"), worker_executable_basename="historical-worker",
             append_log=dict(path=scope["log"], device=log.st_dev, inode=log.st_ino)),
             "different worker observer, scratch, or log inode")
    else:
        need(current["observer_config"] is None, "premature 170 worker observation")
    return dict(fleet,actual_active_private_diagnostics=[
        row for row in fleet["actual_active_private_diagnostics"] if row != current]), projected
'''


def receiver_files(scope):
    source = read(scope)
    proof = read(source["source_preflight"])
    need(scope == INTERFACE and source["previous_interface"] == route.SCOPE
         and source["expected_producer_unit"] == route.UNIT and source["run"] == route.source()["run"]
         and (source["bootstrap"], source["last"]) == route.SLOTS
         and proof["seal"] == source["profile"]["sealed_package"] and proof["namespace"] == source["profile"]["namespace"]
         and proof["route_accepted"] and not proof["worker_executed"] and not source["publication_authorized"],
         "different 170 interface, preflight or run")
    predecessor = read(source["predecessor"])
    closed, drain = read(predecessor["custody"]), read(predecessor["drain"])
    need(closed["bindings"]["invocation"] == route.IID and source["retained_comparison"] == closed["comparison"]
         and drain["custody"] == predecessor["custody"] and all(drain[k] for k in ("guard_drained","producer_drained","scratch_released")),
         "wrong predecessor terminal or drain")
    seal = read(OLD_SEAL)
    names = {OLD_PREFIX+"_"+part+".py" for part in ("contract","native","status","workspace")}
    need(seal["destination"] == str(OLD) and len(seal["members"])==len(names)
         and {r["name"] for r in seal["members"]}==names, "different previous receiver members")
    result = {}
    for row in seal["members"]:
        name = row["name"]
        raw = (OLD/name).read_bytes()
        need(hashlib.sha256(raw).hexdigest()==row["sha256"], "modified predecessor "+name)
        code = raw.decode()
        if name.endswith("_native.py"):
            code = once(code,read(route.SCOPE)["run"],source["run"])
            code = once(code,route.OLD_ALIAS,route.ALIAS)
        code = code.replace(route.PREVIOUS.name.removeprefix("epoch170-"),route.ROOT.name.removeprefix("epoch170-"))
        code = code.replace("170_from_73787145","170_from_73794079")
        if name.endswith("_contract.py"):
            code = once(code,previous.OLD_PREFIX+"_contract as previous",OLD_PREFIX+"_contract as previous")
            code = once(code,"current_private170_adjacent_hourly","current_private170_from_73787145")
            code = once(code,route.preceding.IID,route.IID)
            code = once(code,repr(route.SCOPE["sha256"]),repr(scope["sha256"]))
            code = once(code,"73_787_145, 73_794_079","73_794_079, 73_800_728")
        if name.endswith("_status.py"):
            code = once(code,'ready["adjacent_hourly170_interface"]','ready["'+OLD_PREFIX+'_interface"]')
            code = once(code,"73,787,146–73,794,079","73,794,080–73,800,728")
            code = once(code,"6,934-position interval","6,649-position interval")
            code += LEGACY_VIEW
        target = name.replace(OLD_PREFIX,PREFIX)
        ast.parse(code,filename=target)
        result[target] = code.encode()
    return result


def roster_module(source, scope, receiver):
    code = once(source,"SCOPE = "+repr(route.SCOPE),"SCOPE = "+repr(scope))
    code = once(code,"RECEIVER = "+repr(OLD_SEAL),"RECEIVER = "+repr(receiver))
    code = code.replace(OLD_PREFIX,PREFIX).replace(route.PREVIOUS.name,route.ROOT.name)
    code = once(code,route.preceding.UNIT,route.UNIT)
    code = once(code,'old = whole["adjacent_hourly170_accounting"]',f'old = whole["{OLD_PREFIX}_accounting"]')
    code = once(code,repr(route.preceding.IID),repr(route.IID))
    check = '              and native["adjacent_hourly170_residency"]["realized_bytes"] == 0'
    return once(code,check,f'              and native["{OLD_PREFIX}_residency"]["realized_bytes"] == 0\n'+check)


def derive(files, prior, revision, scope, receiver):
    old = Path(prior["path"]).parent
    fresh = old.with_name(f"issued-price-v{int(old.name[14:])+1}")
    history = json.loads(files["SOURCE.json"][0])
    need(Path(prior["path"])==P61_PATH and prior["sha256"]==PARENT_PRICE and scope==INTERFACE
         and history["prior_shared_price"]==P60 and history["fifth162_exit_recorder"]==WITNESS
         and history["fifth162_exit_booking"]==BOOKING and "fifth162_capture_account.py" in files
         and history[OLD_PREFIX+"_interface"]==route.SCOPE and history[OLD_PREFIX+"_receiver"]==OLD_SEAL
         and history["third143_replacement_recorder"]==RECORDER and all(history[k] for k in PEERS)
         and PREFIX+"_interface" not in history and ROSTER not in files
         and read(receiver)["destination"]==str(route.ROOT/"observer-modules-v1"), "unrecognized price, witness, peer or receiver")
    out = {k:(b.replace(bytes(old),bytes(fresh)) if k.endswith(".py") else b,mode)
           for k,(b,mode) in files.items() if k not in ("SHA256SUMS","SOURCE.json")}

    def edit(name, anchor, replacement):
        raw,mode = out[name]
        out[name] = once(raw.decode(),anchor,replacement).encode(),mode

    def after(name, anchor, addition):
        edit(name,anchor,anchor+"\n"+addition)

    module = "after_stop.py"
    selected = "    effective = live_slot170 or active_adjacent170 or active_next_hourly or active_hourly or live_successor"
    edit(module,selected,f"""    next_slot_ops = runpy.run_path(str(directory/{ROSTER!r}))
    next_slot = next_slot_ops['owner'](core,fleet)
    live_next_slot = next_slot if next_slot and next_slot['phase'] != 'terminal' else None
    core.need(not next_slot or (slot170 and slot170['phase'] == 'terminal'
              and not (live_slot170 or active_adjacent170 or active_next_hourly or active_hourly or live_successor)),
              'overlapping private 170 owners')
""" + selected.replace("= ","= live_next_slot or "))
    after(module,"    slot170_before = residency['sample'](core,slot170_view,slot170)",
          "    next_slot_view = {'receiver': next_slot_ops['receiver']}\n"
          "    next_slot_before = residency['sample'](core,next_slot_view,next_slot)")
    after(module,f"    native['{OLD_PREFIX}'] = slot170",f"    native['{PREFIX}'] = next_slot")
    after(module,"    slot170_ops['apply_residency'](core,native,residency,slot170_before,slot170_after)",
          "    next_slot_after = residency['sample'](core,next_slot_view,next_slot)\n"
          "    next_slot_ops['apply_residency'](core,native,residency,next_slot_before,next_slot_after)")
    after(module,"              and slot170_ops['stable'](slot170_ops['owner'](core,fleet))==slot170_ops['stable'](slot170)",
          "              and next_slot_ops['stable'](next_slot_ops['owner'](core,fleet))==next_slot_ops['stable'](next_slot)")
    edit("price143_floor_retry.py",f'"{OLD_PREFIX}"):',f'"{OLD_PREFIX}", "{PREFIX}"):')
    edit("price143_floor_retry.py",f'newer = native.get("{OLD_PREFIX}")',
         f'newer = native.get("{PREFIX}") or native.get("{OLD_PREFIX}")')
    anchor = f'        if gap170 and gap170["unit"] == "{route.preceding.UNIT}" and gap170["phase"] in ("worker","bootstrap"):'
    edit("successor_price.py",anchor,f'''        if gap170 and gap170["unit"] == "{route.UNIT}" and gap170["phase"] in ("worker","bootstrap"):
            need(phase == "start" and live_tree_bounds is None, "mixed guarded 170 scopes")
            module = runpy.run_path(str(Path(__file__).with_name("{ROSTER}")))
            after_ram_tree = module["guarded_bounds"](gap170,TREE,bound,state,cmd,Path(__file__).parent)
            old_lower, old_upper = after_ram_tree["bounds"]
        el''' + anchor.lstrip())
    edit("successor_price.py", repr(route.preceding.UNIT)+"):",repr(route.preceding.UNIT)+", "+repr(route.UNIT)+"):")
    name = repr(OLD_PREFIX+"_roster.py")
    edit("capacity.py",name+",",name+","+repr(ROSTER)+",")
    line = "    registered = runpy.run_path(str(STOPPED.parent/"+name+"))['register'](core,registered)"
    after("capacity.py",line,line.replace(name,repr(ROSTER)))
    # The fourth 143 price also consults a concrete 170 guard floor after its own owner is booked.
    line = "    minimum=max(joint['minimum_floor'],floor170,*whole['observed_sibling_guard_floors'])"
    edit("fourth143_account.py",line,f"""    current_170=whole['{PREFIX}_accounting']['actor']
    if current_170 and current_170['phase'] != 'terminal' and current_170['guard_plan']:
        floor170=max(floor170,read(current_170['guard_plan'])['minimum_free_bytes'])
"""+line)
    out[ROSTER] = roster_module(files[OLD_PREFIX+"_roster.py"][0].decode(),scope,receiver).encode(),0o444
    history.update(revision=revision,prior_shared_price=prior)
    history[PREFIX+"_interface"],history[PREFIX+"_receiver"] = scope,receiver
    out["SOURCE.json"] = (json.dumps(history,indent=2,sort_keys=True)+"\n").encode(),0o444
    for name,(raw,_) in out.items():
        if name.endswith(".py"):
            ast.parse(raw,filename=name)
    return out
