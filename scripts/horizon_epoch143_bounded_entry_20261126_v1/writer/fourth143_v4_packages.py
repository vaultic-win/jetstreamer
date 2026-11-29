"""Carry the drained epoch 143 attempts into the scheduler for the node-compatible retry."""
import ast
import json
from pathlib import Path

from fourth143_operator import once
from fourth143_retry_packages import encode, mode_of
from fourth143_v3_packages import cutover_script, transition
import fourth143_v4 as route
from following_prepare import need
from stage_next_hourly170_cadence import lift


def price_members(files, parent, destination, deployed, revision):
    result = {name: (raw.replace(bytes(parent), bytes(destination)) if name.endswith(".py") else raw, mode)
              for name, (raw, mode) in files.items() if name != "SHA256SUMS"}
    name = "fourth143_account.py"
    body = result[name][0].decode().replace(route.prior.UNIT, route.UNIT).replace(route.prior.GUARD, route.GUARD)
    body = once(body, 'ATTEMPT = BASE / "retry-v3"', 'ATTEMPT = BASE / "retry-v4"\nV3_DRAIN = ' + repr(route.V3_DRAIN))
    line, = [line for line in body.splitlines() if line.startswith("CONTRACT = ")]
    body = once(body, line, "CONTRACT = " + repr(deployed["contract"]))
    body = once(body, "    current = guarded_owner(manager(UNIT), ATTEMPT)", f'''    stopped = read(V3_DRAIN)
    later_unit = manager({route.prior.UNIT!r})
    need(stopped["cgroups_drained"] and stopped["output_absent"] and not stopped["worker_progress"]
         and not stopped["resource_credit_bytes"]
         and later_unit["ActiveState"] in ("inactive", "failed") and not later_unit["Job"]
         and later_unit["MainPID"] == later_unit["ControlPID"] == "0" and not later_unit["ControlGroup"],
         "unverified drained native 143 predecessor")
    current = guarded_owner(manager(UNIT), ATTEMPT)''')
    body = once(body, 'and booking["unreleased_guard_scope_failure"] == V2_DRAIN,',
                '''and booking["unreleased_guard_scope_failure"] == V2_DRAIN
             and booking["node_scope_failure"] == V3_DRAIN and current["iid"] != stopped["invocation"],''')
    line, = [line for line in body.splitlines() if 'need(ready["fourth_hourly143_v3_operator"]' in line]
    body = once(body, line, '        need(ready["fourth_hourly143_v4_operator"] == ' + repr(deployed["operator"]))
    body = once(body, 'and ready["fourth_hourly143_v3_contract"] == CONTRACT',
                'and ready["fourth_hourly143_v4_contract"] == CONTRACT')
    body = once(body, 'and ready["fourth_hourly143_v3_drain"] == V2_DRAIN',
                'and ready["fourth_hourly143_v4_drain"] == V3_DRAIN')
    guard = Path(deployed["operator"]["path"]).with_name("fourth143_guard.py")
    for label, text in {name: body, "fourth143_guard.py": guard.read_text()}.items():
        ast.parse(text, filename=label)
        result[label] = (text.encode(), mode_of(files, label))
    origin = json.loads(result["SOURCE.json"][0])
    origin["fourth_hourly143_v4"] = dict(source=revision, operator=deployed["operator"], contract=deployed["contract"],
                                         native=deployed["native"], drain=route.V3_DRAIN)
    result["SOURCE.json"] = (encode(origin), mode_of(files, "SOURCE.json"))
    return result


def observer(text, deployed):
    body = once(text, 'def profile_for(row):\n    return RETRY_PROFILE if row and row["actor"]["unit"] == RETRY_PROFILE.unit else FIRST_PROFILE',
                f'''NODE_PROFILE = copy(FIRST_PROFILE)
NODE_PROFILE.base = Path({str(route.ATTEMPT)!r})
NODE_PROFILE.guard_timer = {route.GUARD + ".timer"!r}
NODE_PROFILE.contract = {deployed["contract"]!r}
NODE_PROFILE.gate = NODE_PROFILE.base / "tools-v1/hold-143"
NODE_PROFILE.guard_directory = telemetry.RECEIPTS
V3_DRAIN = {route.V3_DRAIN!r}


def profile_for(row):
    if row and row["actor"]["contract"] == NODE_PROFILE.contract:
        return NODE_PROFILE
    return RETRY_PROFILE if row and row["actor"]["unit"] == RETRY_PROFILE.unit else FIRST_PROFILE''')
    body = once(body, '    if (RETRY_PROFILE.base / "HELD_OWNER.json").exists():', '''    if (NODE_PROFILE.base / "HELD_OWNER.json").exists():
        stopped = checked(V3_DRAIN)
        prior = context.fleet.get(PROFILE.field)
        if prior and prior["held_owner"] in (closure["owner"], stopped["held"]):
            need(prior["phase"] == "terminal" and prior["actor"] == checked(prior["held_owner"]),
                 "previous attempt still owns the fourth 143 interval")
            context = copy(context)
            context.fleet = {key: value for key, value in context.fleet.items() if key != PROFILE.field}
        row = observe(context, NODE_PROFILE)
        booking = checked(row["actor"]["booking"])
        need(booking["unreleased_predecessor"] == DRAIN and booking["unreleased_guard_scope_failure"] == V2_DRAIN
             and booking["node_scope_failure"] == V3_DRAIN
             and row["actor"]["producer_invocation_id"] not in
                 (closure["invocation"], checked(V2_DRAIN)["invocation"], stopped["invocation"]),
             "fourth 143 replay lacks the drained native predecessors")
    elif (RETRY_PROFILE.base / "HELD_OWNER.json").exists():''')
    return once(body, '    profile = RETRY_PROFILE if actor["unit"] == RETRY_PROFILE.unit else FIRST_PROFILE',
                '    profile = profile_for({"actor": actor})')


def next_transition(before, owner, package, ready, deployed):
    body = transition(before, owner, package, ready, deployed)
    body = body.replace("route.RETRY_PROFILE", "route.NODE_PROFILE").replace("fourth_hourly143_v3_", "fourth_hourly143_v4_")
    body = body.replace("V2_DRAIN", "V3_DRAIN").replace("'unreleased_guard_scope_failure'", "'node_scope_failure'")
    body = body.replace('"unreleased_guard_scope_failure"', '"node_scope_failure"')
    # The prior transition's template names the v2 receipt internally. Pin the v3 native node refusal instead.
    field, = [line for line in body.splitlines() if line.startswith("V3_DRAIN = ")]
    body = once(body, field, "V3_DRAIN = " + repr(route.V3_DRAIN))
    body = once(body, 'and rejected["cgroup_drained"] and rejected["permit_absent"] and rejected["output_absent"]',
                'and rejected["cgroups_drained"] and not rejected["worker_progress"] and rejected["output_absent"]')
    body = once(body, 'and not rejected["resource_credit_bytes"] and closed.get(route.FIRST_PROFILE.unit) == old_failure["invocation"]',
                '''and not rejected["resource_credit_bytes"]
         and (closed.get(route.RETRY_PROFILE.unit) == rejected["invocation"]
              or closed.get(route.FIRST_PROFILE.unit) == old_failure["invocation"])''')
    return once(body, 'and route.NODE_PROFILE.unit not in live and route.NODE_PROFILE.unit not in closed',
                'and route.NODE_PROFILE.unit not in live')


def writer_members(files, owner, active, ready, before, audit, deployed):
    need(active["ready"]["path"].endswith(f"V{before}_READY.json"), "different fourth 143 writer lineage")
    after = before + 1
    old, dest, cut = cutover_script(files, owner, ready, before, audit)
    guard = Path(deployed["operator"]["path"]).with_name("fourth143_guard.py")
    changes = {
        "status_cycle.py": lift(files["status_cycle.py"][0].decode(), before, after),
        f"transition_v{after}.py": next_transition(before, owner, ready["package"], active["ready"], deployed),
        f"cutover{after}.py": cut,
        "fourth_hourly143.py": observer(files["fourth_hourly143.py"][0].decode(), deployed),
        "fourth143_guard.py": guard.read_text(),
    }
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        body = files[name][0].decode()
        anchor = repr(old.name) + ")"
        need(anchor in body, "missing accepted parent in " + name)
        changes[name] = body.replace(anchor, repr(old.name) + ", " + repr(dest.name) + ")")
    result = {name: contents for name, contents in files.items() if name != "SHA256SUMS"}
    for name, text in changes.items():
        ast.parse(text, filename=name)
        result[name] = (text.encode(), mode_of(files, name))
    return dest, result
