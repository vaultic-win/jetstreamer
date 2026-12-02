"""Derive the sole V178 writer from V177 and the qualified same-unit retry receiver."""
from pathlib import Path
import re

from derive_ram170_writer import once
from following_prepare import need, read
import retry73868047_receiver as receiver
from stage_next_hourly170_cadence import lift, read_package

HERE = Path(__file__).resolve().parent
PREFIX = receiver.PREFIX
STATUS = PREFIX + "_status"
RETRY = "retry73868047_status"
ENROLL = "--enroll-retry-170-from-73868047"
WRITERS = receiver.ROOT.parent / "survivor172-cadence-20261122-v1"
PARENT = WRITERS / "tools-cold168-retry5-failed166-v177-entry146"
DESTINATION = PARENT.with_name("tools-cold168-retry5-failed166-v178-entry146")
OWNER = dict(path=str(WRITERS / "FAILED166_CADENCE_V177_ACTIVE.json"),
             sha256="f18deaef39141f56806c39da6c393136bb5666eeefbac517d04ed63664fec98f")
PACKAGE = dict(path=str(PARENT / "deployment-seal-receipt.json"),
               sha256="0260778e2b5a0bb1faf58eee18480639e86a74050d7cfecb1fd4447e25426ed4")


def cycle(source):
    code = lift(source, 177, 178)
    original_import, = re.finditer(r"^( *)import " + STATUS + "$", code, re.M)
    indent = original_import[1]
    code = once(code, original_import[0], original_import[0] + "\n" + indent + "if FAILED166_VERSION >= 178:\n"
                + indent + f"    import {RETRY} as {STATUS}")
    call = f"        {STATUS}.install(fleet,c.{PREFIX})"
    code = once(code, call, f"        if FAILED166_VERSION >= 178:\n"
                f"            {STATUS}.install(fleet, c.{PREFIX}, getattr(c, 'retry73868047_previous', None))\n"
                f"        else:\n    {call}")
    check = f"need(ready['{PREFIX}_interface'] == {STATUS}.INTERFACE, 'unregistered private 170 receiver')"
    code = once(code, check, f"key = '{PREFIX}_retry_interface' if FAILED166_VERSION >= 178 else '{PREFIX}_interface'\n"
                f"                need(ready[key] == {STATUS}.INTERFACE, 'unregistered private 170 receiver')")
    modules = f"modules += [{STATUS},{STATUS}.contract,{STATUS}.gap,{STATUS}.gap.workspace]"
    line, = re.finditer(r"^( *)" + re.escape(modules) + "$", code, re.M)
    code = once(code, line[0], line[0] + "\n" + line[1] + "if FAILED166_VERSION >= 178:\n" + line[1]
                + f"    modules.extend([{STATUS}.history, {STATUS}.history.contract, {STATUS}.history.gap])")
    first = "    if FAILED166_VERSION >= 176 and len(sys.argv) == 4 and sys.argv[1] == '--enroll-170-from-73868047':"
    code = once(code, first, first.replace(">= 176", ">= 178").replace("--enroll-170-from-73868047", ENROLL) + """
        head = dict(path=str(Path(sys.argv[2])), sha256=sys.argv[3])
        os.umask(0o077)
        writer = bound(ROOT / f'FAILED166_CADENCE_V{FAILED166_VERSION}_ACTIVE.json')
        print(json.dumps(hourly170_from_73868047_status.enroll(globals(), head, writer)))
        return
""" + first.replace("FAILED166_VERSION >= 176", "176 <= FAILED166_VERSION <= 177"))
    return code


def derive(files, owner, package, active, modules):
    ready = read(active["ready"])
    need(owner == OWNER and package == PACKAGE and active == read(owner)
         and active["new"]["program"] == str(PARENT / "status_cycle.py")
         and ready["package"] == package and ready[PREFIX + "_interface"] == receiver.OLD
         and PREFIX + "_retry_interface" not in ready and PREFIX + "_retry_drain" not in ready
         and ready["publication167"] and ready["publication168"] and ready["publication172"]
         and ready["checkpoint169_73430871_interface"] and ready["thirteenth_hourly143_contract"]
         and ready["twentyfifth162_interface"], "different V177 registered cadence")
    need(modules == receiver.members(), "different qualified same-unit receiver members")
    updates = {name: body for name, (body, _) in modules.items()}
    updates["status_cycle.py"] = cycle(files["status_cycle.py"][0].decode()).encode()
    updates["transition_v178.py"] = (HERE / "retry73868047_transition.py").read_bytes()
    # V58 reads the current observer config. Validate and strip the retry's one entry
    # before its historical 170 checks inspect the active diagnostics.
    text = files["transition_v58.py"][0].decode()
    old = "    fleet, config = sixteenth170.preceding_handoff(fleet, config)"
    text = once(text, old, """    import retry73868047_status as same_unit
    current = fleet.get(same_unit.FIELD)
    if current and current["interface"] == same_unit.INTERFACE:
        config = same_unit.history_config(fleet, config)
        fleet = same_unit.legacy_fleet(fleet)
    else:
    """ + old)
    updates["transition_v58.py"] = text.encode()
    # PID 1's native idle check applies to the original only until the unit is reused.
    text = files["transition_v176.py"][0].decode()
    old = "    row = fleet.get(route.FIELD)"
    text = once(text, old, old + """
    import retry73868047_status as same_unit
    if row and row["interface"] == same_unit.INTERFACE:
        row = same_unit.contract.require_failed(fleet[same_unit.FAILED_FIELD])""")
    old = '            need(row["native_terminal"] == route.gap.terminal(row["actor"]),"different next-hourly terminal")'
    text = once(text, old, """            if iid == same_unit.contract.FAILURE_IID and same_unit.gap.ACTOR.exists():
                same_unit.contract.require_failed(row)
            else:
    """ + old)
    updates["transition_v176.py"] = text.encode()
    old_package = read(read(ready["old_owner"])["ready"])["package"]
    cutover = re.sub(r"(cutover|[vV])(176|177)(?!\d)", lambda m: m[1]+str(int(m[2])+1),
                     files["cutover177.py"][0].decode())
    cutover = once(cutover, old_package["sha256"], package["sha256"])
    cutover = once(cutover, 'dropin = directory / ("z" + predecessor.name.replace("-v177-", "-v178-"))',
                   'version = int(NEW.name.split("-v", 1)[1].split("-", 1)[0])\n'
                   '    dropin = directory / f"~horizon-{version:08d}-v{version}-entry146.conf"\n'
                   '    need(dropin.name > predecessor.name, "candidate drop-in precedes the installed writer")')
    updates["cutover178.py"] = once(cutover, ready["old_owner"]["sha256"], owner["sha256"]).encode()
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        body = files[name][0].decode()
        anchor = repr(PARENT.name) + ")"
        need(anchor in body, "missing V177 program allowlist in " + name)
        updates[name] = body.replace(anchor, repr(PARENT.name) + ", " + repr(DESTINATION.name) + ")").encode()
    for name, body in updates.items():
        compile(body, name, "exec")
    return DESTINATION, updates


def build(files, owner, package, active, sealed, before):
    need(before == 177 and sealed["path"] == str(receiver.DESTINATION / "deployment-seal-receipt.json"),
         "different writer version or retry receiver")
    modules = read_package(receiver.DESTINATION, sealed["sha256"])
    return derive(files, owner, package, active, modules)
