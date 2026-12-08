"""Project Foundation's current retained replay and private assembly."""

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gent_dashboard_live_delivery_retained_227 as dashboard

BASE = Path("/var/lib/jetstreamer")
REPLAY = "horizon-qualify-227-v1625-checkpoint-retained-98241655-v1.service"
ASSEMBLY = "foundation-296-v4-private-assembly-v2.service"
ASSEMBLY_LOG = re.compile(r"epoch 296 V4 assembly wrote ([0-9]+) bytes")
previous_rows = dashboard.lane_rows
previous_etas = dashboard.eta_rows
PERIODIC_STATUS = BASE / "horizon-foundation-r2-periodic-status-v1"


def replay_row(fleet, observer, sample):
    owner = next((row for row in fleet["active"] if (row.get("producer") or {}).get("Id") == REPLAY), None)
    if not owner or owner["epoch"] != 227 or owner["bounds"] != [98_217_356, 98_241_655]:
        return None
    producer = owner["producer"]
    invocation = producer["InvocationID"]
    claims = [claim for claim in fleet["diagnostics"] if claim["live"]
              and claim["unit"] == producer and claim["launch_invocation_id"] == invocation]
    evidence = [row["observation"] for row in observer["diagnostic_replays"]
                if row["producer_unit"] == REPLAY and row["status"] == "observed"
                and row["expected_producer_invocation_id"] == invocation]
    if len(claims) != 1 or len(evidence) != 1 or claims[0]["launch_receipt_sha256"] != owner["launch_receipt_sha256"]:
        return None
    observation = evidence[0]
    work = observation["useful_work"]
    first, last = work["first"], work["last"]
    delta = last["slot"] - first["slot"]
    age = sample.timestamp() - last["realtime_microseconds"] / 1_000_000
    if (not observation["invocation_binding_stable"] or work["journal_invocation_id"] != invocation
            or not work["sufficient_for_rates"] or not 0 <= age <= 300
            or not 98_217_356 <= first["slot"] < last["slot"] <= 98_241_655
            or delta <= 0 or delta != work["slot_delta"] or work["slots_per_second"] <= 0):
        return None
    minutes = max(1, round((98_241_655 - last["slot"]) / work["slots_per_second"] / 60))
    return {
        "epoch": 227, "state": "Progressing", "work": "Interval replay", "executing_replay": True,
        "slot": last["slot"], "slot_delta": delta, "through": 98_241_655,
        "progress_first": 98_217_356, "progress_last": 98_241_655,
        "started_at": datetime.fromtimestamp(first["realtime_microseconds"] / 1_000_000, UTC).isoformat(),
        "attention": f"Guarded replay is advancing. Private checkpoint estimate is {minutes} minutes.",
    }


def assembly_row(sample):
    state = BASE / "horizon296-v4-private-assembly-v2"
    if (state / "completion.json").exists() or not (state / "launch.json").exists():
        return None
    path = state / "launch.json"
    launch = dashboard.bound(dashboard.receipt_ref(path))
    owner = launch["owner"]
    if (launch["schema"] != "foundation-epoch296-v4-private-assembly-launch-v2"
            or launch["publication_authorized"] is not False or owner["Id"] != ASSEMBLY
            or owner["ActiveState"] != "active"):
        return None
    invocation = owner["InvocationID"]
    limit = int(sample.timestamp())
    journal = subprocess.run([
        "/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "-n", "32",
        f"--since=@{limit - 300}", f"--until=@{limit + 1}", f"_SYSTEMD_UNIT={ASSEMBLY}",
        f"_SYSTEMD_INVOCATION_ID={invocation}", f"_PID={owner['MainPID']}",
        "--grep=^epoch 296 V4 assembly wrote [0-9]+ bytes$",
    ], timeout=10, text=True, capture_output=True)
    if journal.returncode != 0:
        return None
    points = []
    for line in journal.stdout.splitlines():
        row = json.loads(line)
        when = int(row["__REALTIME_TIMESTAMP"]) / 1_000_000
        if when <= sample.timestamp() and (match := ASSEMBLY_LOG.fullmatch(row["MESSAGE"])):
            points.append((when, int(match[1])))
    if len(points) < 2:
        return None
    points.sort()
    previous_at, previous = points[0]
    latest_at, latest = points[-1]
    if latest_at <= previous_at or latest <= previous:
        return None
    size = max(latest, 230_000_000_000)
    remaining = (size - latest) * (latest_at - previous_at) / (latest - previous)
    return {
        "epoch": 296, "state": "Progressing", "work": "Private archive assembly", "executing_replay": False,
        "slot": None, "verification_delta": latest - previous, "completed_bytes": latest, "total_bytes": size,
        "attention": (f"Assembly estimate is {max(1, round(remaining / 60))} minutes from the measured output rate. "
                      "Full verification follows assembly."),
    }



def periodic_readbacks(fleet, sample, root=PERIODIC_STATUS):
    """Use the exact post-observation R2 readbacks published before this render."""
    sample_tag = sample.strftime("%Y%m%dT%H%M%SZ")
    try:
        paths = sorted(root.glob(f"{sample_tag}-*/summary.json"))
        if len(paths) != 1:
            return {}
        summary = json.loads(paths[0].read_bytes())
        accepted = summary["accepted_observation"]
        if dashboard.bound(accepted["fleet"]) != fleet or summary["publication_authorized"] is not False:
            return {}
    except (KeyError, ValueError, OSError, TypeError):
        return {}

    ready = {row["epoch"] for row in fleet["inventory"]["entries"] if row["sidecar_sha256"] is not None}
    statuses = {}
    for number, outcome in summary["outcomes"].items():
        try:
            epoch = int(number)
            if epoch in ready or not fleet["first_epoch"] <= epoch <= fleet["last_epoch"]:
                continue
            if outcome["outcome"] != "refreshed" or outcome["sidecar_race_detected"] is not False:
                continue
            completion = dashboard.bound(outcome["completion"])
            key = f"epoch-{epoch}.epoch-status.json"
            if (completion["key"] != key or completion["authenticated_exact_byte_readback"] is not True
                    or completion["publication_authorized"] is not False or completion["sidecar_race_detected"] is not False):
                continue
            intent = dashboard.bound(completion["intent"])
            evidence = intent["evidence"]
            if (intent["key"] != key or intent["accepted_observation"] != accepted
                    or intent["payload"]["sha256"] != completion["readback"]["sha256"]
                    or evidence["estimate_through_verified_sidecar"] is not True):
                continue
            payload = dashboard.bound(completion["readback"])
            at = datetime.fromisoformat(payload["sampled_at_utc"])
            remaining = payload["estimated_remaining_millis"]
            if (payload["epoch"] != epoch or not sample <= at <= sample + timedelta(minutes=5)
                    or type(remaining) is not int or remaining <= 0):
                continue
            eta = at + timedelta(milliseconds=remaining)
            statuses[epoch] = (payload, evidence, eta.isoformat())
        except (KeyError, ValueError, OSError, TypeError, OverflowError):
            continue
    return statuses


def publication_readback(fleet, sample):
    claims = [row for row in fleet["active"] if row["epoch"] == 296 and row["phase"] == "upload-readback"]
    if len(claims) != 1:
        return None
    owner = claims[0].get("unit") or {}
    now = datetime.now(UTC)
    for path in sorted(PERIODIC_STATUS.glob("*-event-296-delivery/summary.json"), reverse=True):
        try:
            summary = json.loads(path.read_bytes())
            accepted = summary["accepted_observation"]
            if dashboard.bound(accepted["fleet"]) != fleet or summary["publication_authorized"] is not False:
                continue
            outcome = summary["outcomes"]["296"]
            completion = dashboard.bound(outcome["completion"])
            intent = dashboard.bound(completion["intent"])
            evidence = intent["evidence"]
            payload = dashboard.bound(completion["readback"])
            at = datetime.fromisoformat(payload["sampled_at_utc"])
            remaining = payload["estimated_remaining_millis"]
            current = evidence["owner"]
            if (outcome["outcome"] != "refreshed" or completion["sidecar_race_detected"]
                    or completion["authenticated_exact_byte_readback"] is not True
                    or completion["key"] != "epoch-296.epoch-status.json"
                    or completion["readback"]["sha256"] != intent["payload"]["sha256"]
                    or intent["accepted_observation"] != accepted
                    or evidence["estimate_through_verified_sidecar"] is not True
                    or payload["epoch"] != 296 or not sample <= at <= now < at + timedelta(minutes=5)
                    or type(remaining) is not int or remaining <= 0
                    or any(current[key] != owner[key] for key in ("Id", "InvocationID", "MainPID"))):
                continue
            active = subprocess.check_output([
                "/usr/bin/systemctl", "show", current["Id"],
                "-p", "ActiveState,SubState,InvocationID,MainPID",
            ], timeout=5, text=True)
            props = dict(line.split("=", 1) for line in active.splitlines())
            if any(props[key] != current[key] for key in ("ActiveState","SubState","InvocationID","MainPID")):
                continue
            return payload, evidence, (at + timedelta(milliseconds=remaining)).isoformat()
        except (KeyError, ValueError, OSError, TypeError, subprocess.SubprocessError):
            continue
    return None


def delivery_readbacks(fleet, sample):
    statuses = periodic_readbacks(fleet, sample)
    if (event := publication_readback(fleet, sample)) is not None:
        current = statuses.get(296)
        if current is None or event[0]["sampled_at_utc"] >= current[0]["sampled_at_utc"]:
            statuses[296] = event
    return statuses


def eta_rows(fleet, sample, receipts):
    forecasts = {row["epoch"]: row for row in previous_etas(fleet, sample, receipts)}
    for epoch, (_, _, eta) in delivery_readbacks(fleet, sample).items():
        forecasts[epoch] = {
            "epoch": epoch, "eta": eta, "eta_basis": "Authenticated R2 status through verified sidecar",
        }
    return [forecasts[epoch] for epoch in sorted(forecasts)]


def periodic_lane(epoch, payload, evidence, eta, prior):
    row = dict(prior, epoch=epoch, eta=eta)
    if epoch == 296 and evidence["phase"] in ("R2 upload", "R2 readback", "public playback"):
        delivery = {"epoch": epoch, "eta": eta, "work": evidence["phase"].replace("public playback", "Public playback"),
                    "executing_replay": False, "slot": None, "phase_observed_at": payload["sampled_at_utc"]}
        count, advance, total = evidence.get("completed_bytes"), evidence.get("byte_delta"), payload["jet_size_bytes"]
        if (type(count) is int and type(advance) is int and 0 < advance <= count <= total
                and payload["phase"] in ("upload", "readback")):
            return delivery | {"state": "Progressing", "verification_delta": advance,
                               "completed_bytes": count, "total_bytes": total,
                               "attention": "R2 acknowledged more archive bytes." if payload["phase"] == "upload"
                                            else "Authenticated whole-object readback advanced."}
        return delivery | {"state": "Stalled", "attention": "The live delivery phase has no comparable counter advance yet."}
    if payload["phase"] != "verification":
        return row
    if evidence["phase"] == "actively owned repair":
        if row.get("state") != "Progressing":
            row.update(state="Repairing", work="Repair", executing_replay=False, attention=evidence["active_work"])
        return row
    checks = {
        "strict overlap": "Strict checkpoint overlap",
        "overlap": "Strict checkpoint overlap",
        "poh": "Full checkpoint PoH",
        "full PoH": "Full checkpoint PoH",
        "private V4 verification": "Private V4 verification",
    }
    if evidence["phase"] not in checks or row.get("executing_replay"):
        return row

    for key in ("slot_delta", "verification_delta", "completed_bytes", "total_bytes"):
        row.pop(key, None)
    row.update(work=checks[evidence["phase"]], executing_replay=False, state="Stalled",
               attention="The current verifier is running. This observation has no comparable counter advance.")
    first, last = evidence.get("first_counter"), evidence.get("last_counter")
    if not first or not last or not all(first.get(key) == last.get(key) for key in ("pid", "start_ticks", "stage")):
        return row
    before, after = first.get("position"), last.get("position")
    ticks = last["cpu_ticks"] - first["cpu_ticks"]
    if type(before) is int and type(after) is int and 0 <= before < after <= payload["jet_size_bytes"]:
        row.update(state="Progressing", verification_delta=after - before, completed_bytes=after,
                   total_bytes=payload["jet_size_bytes"], attention="The exact verifier is advancing through the archive.")
    elif ticks > 0:
        row.update(state="Progressing", verification_delta=ticks,
                   attention="CPU time advanced for the exact verifier. Decoded coverage remains estimated.")
    return row

def lane_rows(fleet, observer, sample, forecasts):
    rows = previous_rows(fleet, observer, sample, forecasts)
    for project in (lambda: replay_row(fleet, observer, sample), lambda: assembly_row(sample)):
        try:
            replacement = project()
        except (KeyError, ValueError, OSError, TypeError, subprocess.SubprocessError):
            continue
        if replacement is not None:
            rows = [row for row in rows if row["epoch"] != replacement["epoch"]]
            rows.append(replacement)
    by_epoch = {row["epoch"]: row for row in rows}
    for epoch, (payload, evidence, eta) in delivery_readbacks(fleet, sample).items():
        replacement = periodic_lane(epoch, payload, evidence, eta, by_epoch.get(epoch, {}))
        if "state" in replacement:
            by_epoch[epoch] = replacement
    return list(by_epoch.values())


if __name__ == "__main__":
    dashboard.eta_rows = eta_rows
    dashboard.lane_rows = lane_rows
    dashboard.publish_latest(refresh_render=True)
