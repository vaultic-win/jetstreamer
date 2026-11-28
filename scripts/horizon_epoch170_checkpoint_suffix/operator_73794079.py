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
    fleet, config = successor.preceding_handoff(fleet, config)
''' + anchor).encode()
    name = "cutover94.py"
    audit = dict(path=str(registration.P61_PATH),sha256=registration.PARENT_PRICE)
    code = changes[name].decode()
    prior, = [line for line in code.splitlines() if line.startswith("AUDIT_PROVIDER = ")]
    code = once(code,prior,"AUDIT_PROVIDER = "+repr(audit))
    audit_members = '("verification157.py", "serial157_operator.py", "scan167_price.py")'
    code = once(code,audit_members,audit_members[:-1]+', "fifth162_capture_account.py")')
    changes[name] = code.encode()
    name = "transition_v94.py"
    code = changes[name].decode()
    anchor = "    row = fleet.get(route.FIELD)\n"
    code = once(code,anchor,anchor+'''    if row is None and route.gap.ACTOR.exists():
        # The registered gate can reach a protected worker or a native terminal between clock ticks.
        who, actor = route.gap.read_actor()
        unit, iid = route.UNIT, actor["producer_invocation_id"]
        state = route.gap.native.props(unit,route.gap.PROPS)
        need(unit not in active and unit not in closed and iid != route.contract.PREVIOUS,
             "overlapping or reused 170 invocation")
        if state["ActiveState"] in ("inactive","failed"):
            need(route.gap.terminal(actor)["INVOCATION_ID"] == iid,"wrong inter-tick 170 native terminal")
            closed[unit] = iid
        else:
            scope = route.interface()
            _, grant = route.gap.release(scope,who,actor,route.contract.checkpoint(scope))
            need(grant,"170 is crossing its guarded release")
            _, worker, _ = route.gap.live(scope,state,actor,True)
            route.gap.guard(scope,actor,worker,grant)
            active[unit] = dict(unit=unit,iid=iid,pid=state["MainPID"],intent=who)
''')
    changes[name] = code.encode()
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
    body = once(body,anchor,'             and all(source[key] == predecessor[key] for key in PEERS)\n'
                +'             and source["fifth162_exit_recorder"] == '+repr(registration.WITNESS)+'\n'
                +'             and source["fifth162_exit_booking"] == '+repr(registration.BOOKING)+'\n'+anchor)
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
