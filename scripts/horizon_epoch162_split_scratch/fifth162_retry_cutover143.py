"""Bind the epoch 143 retry if its guard crossed the last completed fleet head."""

def current_143(fleet, active, closed):
    from types import SimpleNamespace
    import ram_retry143
    import third_hourly143 as third

    scope = third.telemetry.scope_data(third.telemetry.immutable, third.RETRY_SCOPE)
    profile = third.current_profile()
    unit = profile.unit
    if profile is third.PROFILE:
        need(closed.get(unit) == third.telemetry.OLD_IID and unit not in active,
             "original third 143 is not closed")
        return
    ref = bound(profile.base/"HELD_OWNER.json")
    actor = checked(ref)
    iid = actor["producer_invocation_id"]
    head = bound(max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns))
    need(fleet == checked(head) and actor["retry_scope"] == third.RETRY_SCOPE
         and ref["path"] == scope["held"] and iid != third.telemetry.OLD_IID, "foreign epoch 143 retry")
    context = SimpleNamespace(fleet=fleet,fleet_ref=head,sample_ref=fleet["observer"])
    row = third.census(context,fleet.get(ram_retry143.PROFILE.field))
    need(row and row["held_owner"] == ref and row["actor"] == actor and row["unit"]["Id"] == unit
         and row["retained_postguard_refusal"] == third.RETRY_SCOPE, "unregistered epoch 143 guard")
    third.recheck(row,profile)
    if closed.get(unit) == third.telemetry.OLD_IID:
        need(fleet[third.PROFILE.field]["held_owner"] == scope["history"]["receipts"]["owner"],
             "different recorded 143 predecessor")
        del closed[unit]
    if row["phase"] == "terminal":
        need(unit not in active and closed.get(unit,iid) == iid and row["native_terminal"]["invocation_id"] == iid,
             "different 143 retry terminal")
        closed[unit] = iid
    else:
        native=dict(unit=unit,iid=iid,pid=row["unit"]["MainPID"],intent=ref)
        need(row["phase"] in ("held","bootstrap","worker") and row["guard"] and row["unit"]["InvocationID"] == iid
             and unit not in closed and active.get(unit,native) == native,"different live 143 retry")
        active[unit] = native
