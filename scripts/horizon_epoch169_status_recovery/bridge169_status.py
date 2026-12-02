"""Carry the authenticated bridge forecast through the native cadence."""

from evidence import checked, need
from evidence import utc


def applies(sample, prior_receipt):
    return sample and sample["phase"] in ("replaying", "awaiting-terminal", "closed") and (
        prior_receipt.get("bridge169_status") or prior_receipt.get("original_receipt")
        and "protected_progress" in prior_receipt.get("owner_evidence", {}))


def forecast(context, live, sample, original, old):
    from bridge169_cadence import identity

    previous = old["after_status"]
    if binding := old.get("bridge169_status"):
        owner = binding
    else:
        event = old["owner_evidence"]
        owner = dict(unit=event["actual_current_producer_unit"],
                     invocation=event["actual_current_producer_invocation_id"],
                     grant=event["grant"], booking=sample["booking"], event=original)
    need(old["authenticated_readback"] and previous["epoch"] == 169
         and owner["unit"] == sample["unit"] and owner["booking"] == sample["booking"]
         and identity(live) == identity(sample), "bridge status no longer matches the sampled owner")
    phase = previous["phase"]
    if sample["phase"] == "replaying":
        need(sample["invocation"] == owner["invocation"] and sample["grant"] == owner["grant"]
             and checked(sample["guard"])["producer_invocation_id"] == owner["invocation"],
             "bridge status has a different guarded invocation")
        phase = "replay"
    elif sample["phase"] == "closed":
        need(checked(sample["terminal"])["invocation"] == owner["invocation"],
             "bridge status has a different closed invocation")
        phase = "verification"
    age = round((context.now - utc(previous["sampled_at_utc"])).total_seconds() * 1000)
    need(age >= 0, "bridge status follows the observation")
    remaining = previous["estimated_remaining_millis"] - age
    if remaining <= 0:
        remaining = 1_800_000
        model = "Planning estimate until the next observation."
    else:
        model = "Carry the authenticated bridge landing forecast to this observation."
    return dict(previous, sampled_at_utc=context.stamp, phase=phase,
                elapsed_execution_millis=previous["elapsed_execution_millis"] + age,
                estimated_remaining_millis=remaining), dict(
        bridge169_status=owner, bridge169_sampled_progress=sample.get("progress"),
        producer_invocation_id=None, measured_canonical_progress=False, current_repair_owner="/root",
        estimate_model=model)
