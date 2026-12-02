"""Keep the sole cadence clock and replace only the drained 170 invocation in its census."""
import os
from pathlib import Path
import subprocess

from evidence import BASE, bound, checked, need
from transition import clock
import transition_v177 as prior
import retry73868047_status as route

V177_OWNER = dict(path=str(BASE / "survivor172-cadence-20261122-v1/FAILED166_CADENCE_V177_ACTIVE.json"),
                  sha256="f18deaef39141f56806c39da6c393136bb5666eeefbac517d04ed63664fec98f")
V177_PACKAGE = dict(path=str(Path(V177_OWNER["path"]).parent / "tools-cold168-retry5-failed166-v177-entry146" /
                             "deployment-seal-receipt.json"),
                    sha256="0260778e2b5a0bb1faf58eee18480639e86a74050d7cfecb1fd4447e25426ed4")
V177_READY = "ea1f905fa3a4131d64ef08642ce67c9abb98374f3803f71050c5b8c5ce77e229"
V177_SHA, V177_SEAL = V177_OWNER["sha256"], V177_PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172


def native_assignments(fleet):
    # Keep the full fleet for the sibling readers that compare it to the accepted head.
    active, closed = prior.native_assignments(fleet)
    node = route.gap
    unit = route.UNIT
    row = fleet[route.FIELD]
    retry_row = row["interface"] == route.INTERFACE
    route.contract.require_failed(fleet[route.FAILED_FIELD] if retry_row else row)
    need(unit not in active and closed.get(unit) == route.contract.FAILURE_IID,
         "epoch 170 lost the original unarmed terminal")
    if not node.ACTOR.exists():
        need(not retry_row, "observed retry lost its native actor")
        return active, closed
    scope = route.interface()
    actor_ref, actor = node.read_actor()
    iid = actor["producer_invocation_id"]
    need(iid != route.contract.FAILURE_IID and (not retry_row or
         (row["actor_ref"], row["actor"]) == (actor_ref, actor)), "different same-unit epoch 170 retry")
    state = node.native.props(unit, node.PROPS)
    if state["ActiveState"] in ("inactive", "failed"):
        event = node.terminal(actor)
        need(event["INVOCATION_ID"] == iid and
             (not retry_row or row["phase"] != "terminal" or row["native_terminal"] == event),
             "different native retry terminal")
        closed[unit] = iid
    else:
        _, release = node.release(scope, actor_ref, actor, route.contract.checkpoint(scope))
        need(release, "epoch 170 retry is crossing its release")
        _, worker, phase = node.live(scope, state, actor, True)
        need(phase in ("bootstrap", "worker"), "epoch 170 retry is still held")
        node.guard(scope, actor, worker, release)
        del closed[unit]
        active[unit] = dict(unit=unit, iid=iid, pid=state["MainPID"], intent=actor_ref)
    return active, closed


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda path: path.stat().st_mtime_ns)
    owner = checked(V177_OWNER)
    old = Path(V177_PACKAGE["path"]).parent
    inherited = checked(owner["ready"])
    need(head == bound(latest) and owner["new"]["program"] == str(old / "status_cycle.py")
         and owner["ready"]["sha256"] == V177_READY and inherited["package"] == V177_PACKAGE
         and inherited["hourly170_from_73868047_interface"] == route.contract.original.INTERFACE
         and route.contract.READY_KEY not in inherited and "hourly170_from_73868047_retry_drain" not in inherited
         and all(inherited[key] == value for key, value in prior.route.ready_fields(old).items()),
         "different V177 writer, accepted observation, or registered 169 peer")
    fleet = checked(head)
    route.contract.require_failed(fleet[route.FIELD])
    scope = route.interface()
    route.contract.checkpoint(scope)
    need(not any(os.path.lexists(scope[key]) for key in
                 ("actor_path", "plan_path", "release_path", "enrollment_path", "barrier")),
         "retry already has startup authority")
    for unit in (route.UNIT, route.gap.GUARD_UNIT):
        route.gap.native.idle(unit)
    timer_unit = route.gap.GUARD_TIMER
    # PID 1 returns status 4 with properties for an absent transient timer.
    fields = dict(Id=timer_unit, ActiveState="inactive", Job="", InvocationID="")
    result = subprocess.run(["/usr/bin/systemctl", "show", "--all", "-p", ",".join(fields), "--", timer_unit],
                            capture_output=True, text=True, timeout=15)
    need(result.returncode in (0, 4) and dict(line.split("=", 1) for line in result.stdout.splitlines()) == fields
         and not os.path.lexists(Path("/sys/fs/cgroup/system.slice") / timer_unit), "epoch 170 guard timer is occupied")
    protected, closed = native_assignments(fleet)
    cfg, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](cfg), timer, cfg)
    current = api["CURRENT"].parent
    copies = {key: bound(current / Path(value["path"]).name) for key, value in inherited.items()
              if key != "package" and isinstance(value, dict) and "path" in value and Path(value["path"]).parent == old}
    return inherited | copies | dict(package=seal, old_owner=V177_OWNER, fleet=head, config=cfg, timer=timer,
        completed_sample=sample, protected_private_assignments=protected, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172(), hourly170_from_73868047_retry_interface=route.INTERFACE,
        hourly170_from_73868047_retry_drain=route.contract.FAILURE)


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "observer or roster changed across V178")
