"""Check every inherited budget and detect a single change of authenticated fleet during pricing."""
import json

G = 1 << 30
LINEAGE = ("interface", "charged_167", "return140", "booking140", "loan140", "producer_allowance",
           "guard_sibling_allowance", "producer_quota_micros")


class FleetChangedDuringPrice(ValueError):
    def __init__(self, evidence):
        self.evidence = evidence
        super().__init__("fleet changed during the complete price: " + json.dumps(evidence, sort_keys=True))


def check_protection(assembly, raw, first, previous, paid):
    joint = raw["joint"]
    checks = {
        "168_terminal": (assembly["native_terminal"]["INVOCATION_ID"], "f097aed2a8f647398854fa6139f02d32"),
        "170_previous_actor": (raw["priced_170_invocation"], None),
        "168_state": (raw["assembly168"]["state"], "queued-or-drained"),
        "170_first_phase": (raw["phase170_first"], None),
        "resource_credit": (raw["resource_credit_bytes"], 0),
        "joint_resource_credit": (joint["resource_credit_bytes"], 0),
        "candidate_170_growth": (raw["candidate_170_growth_bytes"], 36*G),
        "required_above_guard": (raw["required_home"]-raw["guard_floor"], 36*G),
        "concurrent_143_growth": (raw["concurrent_143_growth_bytes"], raw["guarded_hourly_remaining"]),
        **{key:(joint[key],previous[key]) for key in LINEAGE},
    }
    minimum = paid["old_six_owner_lineage"]["bounded_167_base"]
    funded = joint["required_ram"] + joint["resident_lower_bytes"]
    failed = {k:{"observed":a,"expected":b} for k,(a,b) in checks.items() if a != b}
    if funded < minimum:
        failed["protected_167_ram"] = {"observed":funded, "minimum":minimum}
    if failed:
        raise ValueError("changed protected future work: " + json.dumps(failed, sort_keys=True))
    if raw["fleet"] != first["fleet"]:
        raise FleetChangedDuringPrice(dict(outer=first["fleet"],inner=raw["fleet"]))
    return dict(checked=list(checks), protected_167_ram=funded, minimum_167_ram=minimum, fleet=first["fleet"])


def adjacent_fleet(bound, earlier, newer):
    if earlier == newer:
        return False
    current = bound(newer)
    if (current["previous_Root_operational_review"] != earlier or not current["all_active_status_reports_authenticated_readback"]
            or current["resource_credit_bytes"] or current["all_reservation_ending_bytes"]):
        raise ValueError("different fleet lineage at the held gate")
    bound(earlier)
    return True


def validate_turnover(layout, pre, post):
    if pre["fleet"] == post["fleet"]:
        return
    adjacent_fleet(layout.bound, pre["fleet"], post["fleet"])
    def peers(q):
        names = q["whole_roster"]["base_169"]["native"]["observed_actors"]
        return sorted((r["epoch"],r["unit"],r["invocation_id"]) for r in names if r["epoch"] != 162)
    if (pre["writer"] != post["writer"] or pre["enrollment"] != post["enrollment"] or pre["donor"] != post["donor"]
            or pre["whole_roster"]["package"] != post["whole_roster"]["package"] or peers(pre) != peers(post)
            or pre["peers"]["169"]["invocation_id"] != post["peers"]["169"]["invocation_id"]):
        raise ValueError("protected owners changed during the fleet turnover")


def held_quote(layout, full_quote, invocation, enrollment, spec):
    """Retry only an independently authenticated, direct fleet turnover. Price all owners again."""
    import traceback
    from pathlib import Path
    held,actor=layout.pinned(layout.DATA/"HELD_OWNER.json")
    pre,pre_ref=layout.pinned(layout.DATA/"PRESTART.json")
    manifest=layout.bound(spec["whole_roster"])
    source={m['name']:m['sha256'] for m in manifest['members'] if m['name'] in
            ('after_stop.py','fifth162_gate_census.py','successor_price.py','capacity.py','fifth162_third_price.py','continuation_price.py','assembly_reservation.py','following_peers.py')}
    layout.need(set(source)=={'after_stop.py','fifth162_gate_census.py','successor_price.py','capacity.py','fifth162_third_price.py','continuation_price.py','assembly_reservation.py','following_peers.py'}
                and held["producer_invocation_id"]==invocation and pre["enrollment"]==enrollment,"different held budget or source")
    for attempt in range(2):
        try:
            return full_quote()
        except Exception as error:
            record=dict(phase="postguard",owner=actor,invocation=invocation,enrollment=enrollment,provider=spec["whole_roster"],
                        lane_provider=spec["capacity"],source=source,prestart=pre_ref,attempt=attempt+1,quote_returned=False,
                        error_type=type(error).__name__,error=str(error),trace=traceback.format_exc(),operands=getattr(error,"evidence",None))
            if attempt==0 and type(error).__name__=="FleetChangedDuringPrice" and record["operands"]:
                pins=record["operands"]
                latest=max(layout.RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns)
                if (pins["outer"]==pre["fleet"] and pins["inner"]==layout.pinned(latest)[1]
                        and adjacent_fleet(layout.bound,pins["outer"],pins["inner"])):
                    layout.save(layout.DATA/"POST_GUARD_FLEET_RETRY.json",record,0o400)
                    continue
            layout.save(layout.DATA/"POST_GUARD_PROVIDER_ERROR.json",record,0o400)
            raise


def current_release(layout, post):
    latest=max(layout.RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns)
    whole=post["whole_roster"]
    peer=post["peers"]["169"]
    row=whole["checkpoint_169_73265924_third_accounting"]["owner"]
    layout.need(layout.pinned(latest)[1]==post["fleet"]==whole["fleet"] and row and peer["invocation_id"]==row["invocation_id"]
                and peer["unit"]==row["unit"]["Id"] and peer["held"]==row["actor"] and peer["lease"]==row["lease"]
                and peer["guard_plan"]==row["guard_plan"] and peer["phase"]==row["phase"],"different epoch 169 owner or superseded fleet")
    if peer["phase"]!="terminal":
        actual=layout.manager(peer["unit"])
        layout.need(actual["InvocationID"]==peer["invocation_id"] and actual["MainPID"]==row["unit"]["MainPID"]
                    and actual["ActiveState"]=="active" and not actual["Job"],"epoch 169 crossed its charged invocation")
