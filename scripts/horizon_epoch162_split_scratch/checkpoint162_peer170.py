"""Reconcile a sampled epoch 170 replay that exits before writer cutover."""
from datetime import datetime


def reconcile(fleet, active, closed, checked, need, peer=None):
    if peer is None:
        import hourly170_from_73827564_status as peer

    row = fleet.get(peer.FIELD)
    unit = peer.UNIT
    if row is None or unit not in active:
        return

    current = peer.gap.native.props(unit, peer.gap.PROPS)
    if current["ActiveState"] not in ("inactive", "failed"):
        return

    actor = row["actor"]
    invocation = actor["producer_invocation_id"]
    need(row["phase"] in ("bootstrap", "worker")
         and row["interface"] == peer.INTERFACE
         and checked(row["actor_ref"]) == actor
         and row["unit"]["InvocationID"] == invocation
         and active[unit] == dict(unit=unit, iid=invocation,
                                  pid=row["unit"]["MainPID"], intent=row["actor_ref"])
         and unit not in closed, "different sampled epoch 170 owner")
    terminal = peer.gap.terminal(actor)
    sampled = datetime.fromisoformat(fleet["sampled_at_utc"])
    need(terminal["INVOCATION_ID"] == invocation and terminal["UNIT"] == unit
         and int(terminal["__REALTIME_TIMESTAMP"]) > int(sampled.timestamp() * 1_000_000),
         "epoch 170 terminal does not follow the accepted sample")
    del active[unit]
    closed[unit] = invocation
