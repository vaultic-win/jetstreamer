"""Carry the sole observing clock and both same-unit epoch 170 attempts."""
import os
import subprocess
from pathlib import Path

from evidence import BASE, bound, checked, need
from transition import clock
import transition_v105 as prior
import retry73794079_status as route

V105_OWNER = None
V105_PACKAGE = None
V105_READY = None
V105_SHA = V105_SEAL = None
assembly, adopt167_169 = prior.assembly, prior.adopt167_169


def native_assignments(fleet):
    active, closed = prior.native_assignments(route.legacy_fleet(fleet))
    node = route.gap
    unit = route.UNIT
    need(unit not in active and closed[unit] == route.contract.FAILURE_IID, "original 170 gate terminal missing")
    if not node.ACTOR.exists():
        return active, closed
    scope = route.interface()
    actor_ref, actor = node.read_actor()
    row = fleet[route.FIELD]
    if row["interface"] == route.INTERFACE:
        need(row["actor_ref"] == actor_ref and row["actor"] == actor, "retry changed admitted actor")
    iid = actor["producer_invocation_id"]
    state = node.native.props(unit, node.PROPS)
    if state["ActiveState"] in ("inactive", "failed"):
        event = node.terminal(actor)
        need(row["interface"] != route.INTERFACE or row["phase"] != "terminal" or row["native_terminal"] == event,
             "retry terminal changed on handoff")
        closed[unit] = iid
    else:
        _, release = node.release(scope, actor_ref, actor, route.contract.checkpoint(scope))
        need(release, "retry is crossing its guarded release")
        _, worker, phase = node.live(scope,state,actor,True)
        need(phase != "held", "retry gate has not entered the released state")
        node.guard(scope, actor, worker, release)
        del closed[unit]
        active[unit] = dict(unit=unit, iid=iid, pid=state["MainPID"], intent=actor_ref)
    return active, closed


def drained_guard_timer():
    timer = route.gap.GUARD_TIMER
    expected = dict(Id=timer, LoadState="not-found", ActiveState="inactive", SubState="dead",
                    InvocationID="", Job="", Triggers="", TriggeredBy="", NextElapseUSecRealtime="",
                    NextElapseUSecMonotonic="infinity")
    output = subprocess.run(["/usr/bin/systemctl", "show", "--all", "-p", ",".join(expected), "--", timer],
                            capture_output=True, text=True, timeout=15)
    fields = dict(line.split("=", 1) for line in output.stdout.splitlines())
    need(output.returncode in (0, 4) and fields == expected
         and not os.path.lexists(Path("/sys/fs/cgroup/system.slice")/timer),
         "retry guard timer still installed, queued or scheduled")


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p:p.stat().st_mtime_ns)
    old = Path(V105_PACKAGE["path"]).parent
    current = api["CURRENT"].parent
    active = checked(V105_OWNER)
    inherited = checked(active["ready"])
    need(head == bound(latest) and active["new"]["program"] == str(old/"status_cycle.py")
         and active["ready"]["sha256"] == V105_READY and inherited["package"] == V105_PACKAGE
         and inherited["hourly170_from_73794079_interface"] == route.contract.original.INTERFACE
         and route.contract.READY_KEY not in inherited
         and all(inherited[key] == value for key, value in prior.route.ready_fields(old).items())
         and all(inherited[key] == value for key, value in prior.prior.publication167.ready_fields(old).items()),
         "different V105 writer, 169 admission or 167 registration")
    fleet = checked(head)
    route.contract.require_failed(fleet[route.FIELD])
    scope = route.interface()
    need(not any(os.path.lexists(scope[key]) for key in ("actor_path", "release_path", "plan_path", "enrollment_path", "barrier")),
         "retry already has startup or release authority")
    for unit in (route.UNIT, route.gap.GUARD_UNIT):
        route.gap.native.idle(unit)
    drained_guard_timer()
    protected, closed = native_assignments(fleet)
    cfg, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](cfg), timer, cfg)
    copies = {key:bound(current/Path(value["path"]).name) for key,value in inherited.items()
              if key != "package" and isinstance(value,dict) and "path" in value and Path(value["path"]).parent==old}
    return inherited | copies | dict(package=seal, old_owner=V105_OWNER, fleet=head, config=cfg, timer=timer,
        completed_sample=sample, protected_private_assignments=protected, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        hourly170_from_73794079_retry_interface=route.INTERFACE,
        hourly170_from_73794079_retry_drain=route.contract.FAILURE)


def validate(api, proposed, seal):
    actual = ready(api, proposed["fleet"], seal)
    need(actual == proposed or proposed["completed_sample"] is None and actual["completed_sample"] is not None
         and dict(actual, completed_sample=None) == proposed, "observer or roster changed across V106")
