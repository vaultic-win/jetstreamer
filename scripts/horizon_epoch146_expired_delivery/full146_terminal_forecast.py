"""Keep the authenticated terminal 146 status usable when its old forecast expires."""


from datetime import datetime


EXPIRED = "full 146 terminal requires a current repair or verified delivery estimate"


def forecast(original, c, prior, old, delivery, observed_archive):
    try:
        return original(c, prior, old, delivery, observed_archive)
    except ValueError as error:
        row = c.full146
        if str(error) != EXPIRED or row["phase"] != "terminal" or row["measured_progress"]:
            raise

    size = prior["jet_size_bytes"]
    tail = delivery(c, 146, size)
    previous = datetime.fromisoformat(prior["sampled_at_utc"])
    age = round((c.now - previous).total_seconds() * 1000)
    after = dict(prior, sampled_at_utc=c.stamp, phase="verification", jet_size_bytes=size,
                 elapsed_execution_millis=prior["elapsed_execution_millis"] + age,
                 estimated_remaining_millis=tail["total_millis"] + 1_800_000)
    evidence = dict(archive_sample=None, full146_enrollment=row["enrollment"], full146_observation=row,
                    delivery_forecast=tail,
                    estimate_model="Planning estimate from the delivery baseline and one 30-minute reassessment.",
                    measured_canonical_progress=False, producer_invocation_id=None, current_repair_owner="/root")
    return after, evidence
