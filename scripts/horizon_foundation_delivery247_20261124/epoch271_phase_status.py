"""Keep the Foundation 271 status ETA aligned with its live delivery projection."""

from datetime import UTC, datetime, timedelta
import fcntl
import importlib.util
import math
from pathlib import Path
import sys

from ordinary249.delivery248 import D, V, bound, funds, props, ref
import seven_status


CONTROL = V / "horizon-seven-publication-controller-v222"
STATE = V / "horizon271-current-reader-delivery-v1"
CORRECTION = V / "horizon271-local-playback-status-v1"
UNIT = "horizon-upload-271-current-reader-v1.service"
KEY = "epoch-271.epoch-status.json"
CLAIM = {
    "path": str(STATE / "pipeline-claim.json"),
    "sha256": "b73564bbc73e2a778a41ebb20d3a70b0c60b58c4aed55f50ce4a3687ae524555",
}
PROJECTOR = V / (
    "horizon-foundation-gent-dashboard-v1/scripts/horizon_foundation_delivery247_20261124/"
    "gent_dashboard_live_delivery.py"
)
ORIGINAL_ESTIMATE = seven_status.rate_estimate


def forecast(row, sample):
    """Return a wire phase and landing forecast from an invocation-bound projection."""
    if row is None or row["epoch"] != 271:
        return None
    observed = datetime.fromisoformat(row["phase_observed_at"])
    work = row["work"]
    phase = {"R2 upload": "upload", "R2 readback": "readback"}.get(work, "verification")
    basis = row.get("eta_basis")
    if row.get("eta"):
        landing = datetime.fromisoformat(row["eta"])
    elif type(row.get("estimated_remaining_seconds")) is int and row["estimated_remaining_seconds"] > 0:
        landing = observed + timedelta(seconds=row["estimated_remaining_seconds"])
        basis = f"Estimated from the measured {work} rate and remaining delivery checks."
    elif work == "Public playback" and row.get("phase_started_at"):
        started = datetime.fromisoformat(row["phase_started_at"])
        landing = started + timedelta(seconds=row["phase_expected_seconds"])
        basis = "Estimated from the public playback start and comparable playback plus publication duration."
        if landing <= observed:
            landing = observed + timedelta(minutes=30)
            basis = "The comparable playback duration elapsed. Reestimate the remaining work at the next check-in."
    else:
        return None
    seconds = math.ceil(landing.timestamp() - sample)
    if seconds <= 0:
        return None
    return {"phase": phase, "eta": seconds, "basis": basis, "live_projection": row,
            "landing_at": landing.isoformat()}


def estimate(epoch, length, sample, claim, observer):
    if epoch == 271 and claim == CLAIM:
        spec = importlib.util.spec_from_file_location("foundation_gent_delivery", PROJECTOR)
        dashboard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dashboard)
        row = dashboard.live_271_delivery(None)
        if report := forecast(row, sample):
            assert bound(claim)["unit"] == UNIT and ref(STATE / "pipeline-claim.json") == claim
            return report | {"claim": claim, "observer": observer, "archive_bytes": length,
                             "projector": ref(PROJECTOR)}
    return ORIGINAL_ESTIMATE(epoch, length, sample, claim, observer)


def enable(statuses):
    path = CORRECTION / "271/completion.json"
    if 271 in statuses and path.is_file():
        updated = ref(path)
        receipt = bound(updated)
        intent = bound(receipt["intent"])
        if statuses[271] == intent["previous"]:
            before = bound(statuses[271])
            after = bound(receipt["readback"])
            assert receipt["authenticated_exact_byte_readback"] and receipt["key"] == before["key"] == KEY
            assert intent["owner"] == {"claim": CLAIM, "unit": UNIT, "invocation_id": bound(CLAIM)["invocation_id"]}
            assert after == intent["payload"] and after["epoch"] == 271
            assert after["sampled_at_utc"] > bound(before["readback"])["sampled_at_utc"]
            statuses[271] = updated
    seven_status.rate_estimate = estimate


def correct(previous_path, observer):
    """Conditionally update one accepted status without resampling the fleet."""
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        controller = props("foundation-publication-cadence-v222.service", ["ActiveState", "Job"])
        assert controller == {"ActiveState": "inactive", "Job": ""}
        previous = ref(previous_path)
        before = bound(bound(previous)["readback"])
        clock = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        sample = datetime.fromisoformat(clock).timestamp()
        report = estimate(271, before["jet_size_bytes"], sample, CLAIM, ref(observer))
        assert report["live_projection"]["work"] == "Local archive playback"
        assert report["phase"] == "verification" and report["eta"] * 1000 < before["estimated_remaining_millis"]
        # The same captured projection drives the guarded status refresh below.
        seven_status.rate_estimate = lambda *_: report
        context = {"roster": {271: CLAIM}, "out": CORRECTION, "record": funds.put, "ref": ref,
                   "obs": observer, "dtval": lambda value: datetime.fromisoformat(value).timestamp()}
        seven_status.refresh(271, previous, {"recorded_at_utc": clock}, context,
                             archive_length=before["jet_size_bytes"], status_clock=clock)


if __name__ == "__main__":
    assert len(sys.argv) == 2 and sys.argv[1] == "correct-v646"
    correct(D / "horizon-foundation-seven-lane-v646/271/completion.json",
            D / "horizon-resume-observer-20261120-v646.json")
