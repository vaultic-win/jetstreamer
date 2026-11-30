"""Install the next 170 receiver beside the retained fifth and earlier attempts."""
import ast

import adjacent_hourly170_writer as adjacent
import receiver_73807326 as receiver
from derive_ram170_writer import once
from following_prepare import need, read

PREFIX, OLD = receiver.PREFIX, receiver.OLD
ENROLL = "--enroll-170-from-73807326"


def build(files, owner, package, active, sealed, before):
    ready = read(active["ready"])
    need(ready[receiver.OLD_READY] == receiver.route.SCOPE and
         all(ready["hourly170_from_73794079" + suffix] for suffix in ("_interface", "_retry_interface", "_third_interface", "_fourth_interface")) and
         ready["publication167"] and ready["eleventh162_interface"] and ready["fifth_hourly143_contract"],
         "missing prior 170 attempts or sibling registration")
    settings = dict(old=OLD, old_prior="slot73800728_prior", predecessor="hourly170_from_73794079",
                    old_version=120, enrollment_version=120, old_enroll="--enroll-170-from-73800728",
                    prefix=PREFIX, newest_prior="slot73807326_prior", enroll=ENROLL)
    return next_writer(files, owner, package, active, sealed, before, ready, settings,
                       "    import hourly170_from_73800728_status as current", "next170", "fifth")


def next_writer(files, owner, package, active, sealed, before, ready, settings, preceding_import, alias, ordinal):
    prefix, old = settings["prefix"], settings["old"]
    target, changes = adjacent.build(files, owner, package, active, sealed, before,
                                     prefix=prefix, preceding=old, cycle_options=settings)
    # Validate the new owner's configuration before the historical adapters inspect their own views.
    name = "transition_v58.py"
    previous = files[name][0].decode()
    changes[name] = once(previous, preceding_import, f"    import {prefix}_status as {alias}\n"
                         f"    fleet, config = {alias}.preceding_handoff(fleet, config)\n" + preceding_import).encode()
    version = before + 1
    name = f"transition_v{version}.py"
    body = changes[name].decode()
    body = once(body, "assembly = prior.assembly", "assembly = prior.assembly\nimport adopt167_169\nimport publication167")
    anchor = "    fleet = checked(head)"
    body = once(body, anchor, f'''    need(all(previous[key] == value for key, value in publication167.ready_fields(old).items()),
         "changed epoch 167 publisher")
    if "publication172" in previous:
        import publication172
        need(all(previous[key] == value for key, value in publication172.ready_fields(old).items()),
             "changed epoch 172 publisher")
    need(previous["{old}_interface"] == route.contract.previous.INTERFACE,
         "changed {ordinal} 170 interface")
''' + anchor)
    anchor = "def native_assignments(fleet):"
    body = once(body, anchor, '''def publisher172():
    from datetime import datetime, timezone
    import publication172
    return publication172.sample(datetime.now(timezone.utc))


''' + anchor)
    anchor = "    row = fleet.get(route.FIELD)\n"
    body = once(body,anchor,anchor+'''    if row is None and route.gap.ACTOR.exists():
        actor_ref, actor = route.gap.read_actor()
        unit, iid = route.UNIT, actor["producer_invocation_id"]
        manager = route.gap.native.props(unit, route.gap.PROPS)
        need(unit not in active and unit not in closed and iid != route.contract.PREVIOUS,
             "overlapping or reused epoch 170 invocation")
        if manager["ActiveState"] in ("inactive", "failed"):
            need(route.gap.terminal(actor)["INVOCATION_ID"] == iid, "different inter-tick 170 terminal")
            closed[unit] = iid
        else:
            scope = route.interface()
            _, grant = route.gap.release(scope,actor_ref,actor,route.contract.checkpoint(scope))
            need(grant, "170 is crossing its guarded release")
            _, worker, _ = route.gap.live(scope,manager,actor,True)
            route.gap.guard(scope,actor,worker,grant)
            active[unit] = dict(unit=unit,iid=iid,pid=manager["MainPID"],intent=actor_ref)
''')
    anchor = "    return previous | refs | dict("
    body = once(body, anchor, '''    publishers = dict(protected_167_publisher=adopt167_169.current(fleet))
    if "publication172" in previous:
        publishers["protected_172_publisher"] = publisher172()
    return previous | refs | publishers | dict(''')
    changes[name] = body.encode()
    if "publication172" in ready:
        name = f"cutover{version}.py"
        text = changes[name].decode()
        term = f"publication167=transition_v{version}.adopt167_169.current(fleet)"
        if f"publication172=transition_v{version}.publisher172()" not in text:
            changes[name] = once(text, term, f"publication172=transition_v{version}.publisher172(), " + term).encode()
    for name, raw in changes.items():
        ast.parse(raw, filename=name)
    return target, changes
