"""Extend the sole V93 observer and guarded launcher to the next 170 checkpoint."""
from pathlib import Path

import adjacent_hourly170_writer as writer
import hourly170_from_73794079 as route
import registration_73794079 as registration
from derive_ram170_writer import once
from following_prepare import need, read

HERE = Path(__file__).resolve().parent
OLD = route.PREVIOUS / "operator-v1"
OLD_SEAL = "1e785dbd6a3a24208e476ded3a4b9fd45c5b07d5218aad304f2a9f8776112846"


def build(files, owner, package, active, receiver, before):
    ready = read(active["ready"])
    need(before==93 and owner["sha256"]==registration.PARENT_WRITER
         and ready[registration.OLD_PREFIX+"_interface"]==route.SCOPE and all(ready[k] for k in registration.PEERS),
         "different registered cadence parents")
    settings = dict(old=registration.OLD_PREFIX,old_prior="slot73787145_prior",predecessor="adjacent_hourly170",
                    old_version=90,old_enroll=registration.OLD_ENROLL,prefix=registration.PREFIX,
                    newest_prior="slot73794079_prior",enroll=registration.ENROLL)
    dest, changes = writer.build(files,owner,package,active,receiver,before,prefix=registration.PREFIX,
        preceding=registration.OLD_PREFIX,cycle_options=settings)
    name = "transition_v58.py"
    body = files[name][0].decode()
    anchor = "    import hourly170_from_73787145_status as latest"
    changes[name] = once(body,anchor,'''    import hourly170_from_73794079_status as successor
    current = fleet.get(successor.FIELD)
    if current:
        config = successor.history_config(fleet,config)
        actor = checked(current["actor_ref"])
        need(current["actor"] == actor and current["interface"] == successor.INTERFACE,
             "wrong registered 170 checkpoint or actor")
        if successor.active(current):
            active = [row for row in fleet["actual_active_private_diagnostics"] if row["epoch"] == 170]
            iid = actor["producer_invocation_id"]
            need(active == [current] and current["unit"]["Id"] == successor.UNIT
                 and current["unit"]["InvocationID"] == iid and int(current["unit"]["MainPID"]) == actor["producer_pid"]
                 and current["phase"] in ("worker","bootstrap") and current["release"] == bound(Path(successor.interface()["release_path"])),
                 "different live 170 checkpoint or guarded release")
            fleet = dict(fleet, actual_active_private_diagnostics=[row for row in fleet["actual_active_private_diagnostics"] if row != current])
''' + anchor).encode()
    return dest,changes


def members(files):
    old = registration.OLD_PREFIX+"_issuer"
    new = registration.PREFIX+"_issuer"
    body = files[old+".py"][0].decode()
    body = body.replace(registration.OLD_PREFIX,registration.PREFIX)
    body = body.replace("adjacent_hourly170_interface",registration.OLD_PREFIX+"_interface")
    body = once(body,registration.OLD_ENROLL,registration.ENROLL)
    body = once(body,repr(route.preceding.preceding.UNIT),repr(route.preceding.UNIT))
    anchor = '             and source["'+registration.PREFIX+'_receiver"] == BINDING["receiver"]'
    body = once(body,anchor,'             and all(source[key] == predecessor[key] for key in PEERS)\n'+anchor)
    anchor = '    anchor = None\n    for n,p in ancestors:'
    body = once(body,anchor,'    predecessor = checked(BINDING["preceding_writer"])\n'
                '    predecessor = checked(predecessor["ready"])\n    PEERS = '+repr(registration.PEERS)+'\n'+anchor)
    result = {new+".py":body.encode()}
    for name in ("bounded_successor.py","continuation_progress.py"):
        text = once(files[name][0].decode(),route.PREVIOUS.name,route.ROOT.name)
        if name=="bounded_successor.py":
            text = once(text,'q = load("'+old+'")','q = load("'+new+'")')
        result[name] = text.encode()
    for name in ("continuation_dispatch.py","ram170_workspace.py","closed_successor.py"):
        result[name] = files[name][0]
    for name in ("next_hourly170_price","runways_73787145","next_hourly170","following_prepare","hourly170_from_73780397",
                 "hourly170_from_73787145","hourly170_from_73794079","runways_73794079"):
        result[name+".py"] = (HERE/(name+".py")).read_bytes()
    return result
