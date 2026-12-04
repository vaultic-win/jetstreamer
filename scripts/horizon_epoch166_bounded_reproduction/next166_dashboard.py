"""Join the guarded epoch 166 replay and its append log to the Anza cadence."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import re
import stat

INTERVALS = (
    (72_004_310, 72_010_490, "20261202", "horizon-166-successor-append-log-v1"),
    (72_010_490, 72_016_542, "20261202", "horizon-166-observer-log-prepared-v1"),
    (72_016_542, 72_022_913, "20261203", "horizon-166-observer-log-prepared-v1"),
    (72_022_913, 72_029_823, "20261203", "horizon-166-observer-log-prepared-v1"),
    (72_029_823, 72_036_831, "20261203", "horizon-166-observer-log-prepared-v1"),
    (72_036_831, 72_043_593, "20261203", "horizon-166-observer-log-prepared-v1"),
    (72_043_593, 72_050_466, "20261203", "horizon-166-observer-log-prepared-v1"),
    (72_050_466, 72_057_246, "20261203", "horizon-166-observer-log-prepared-v1"),
    (72_057_246, 72_064_215, "20261204", "horizon-166-observer-log-prepared-v1"),
    (72_064_215, 72_070_826, "20261204", "horizon-166-observer-log-prepared-v1"),
)


def interval_unit(interval):
    boot, _, date, _ = interval
    return f"horizon-qualify-166-from-{boot}-{date}-v1.service"


def stdout_binding(actor, log):
    proc = Path("/proc") / str(actor["producer_pid"])
    path = Path(log["path"])
    stdout = proc / "fd/1"
    info = stdout.stat()
    flags = dict(line.split(":", 1) for line in (proc / "fdinfo/1").read_text().splitlines())
    ticks = int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19])
    return (
        stdout.readlink() == path and path.is_absolute() and path.resolve(strict=True) == path
        and (path.stat().st_dev, path.stat().st_ino) == (info.st_dev, info.st_ino) == (log["device"], log["inode"])
        and stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o077
        and int(flags["flags"], 8) & os.O_APPEND and ticks == actor["start_ticks"]
        and (proc / "cgroup").read_text().strip() == f"0::/system.slice/{actor['unit']}"
    )


def released_log(owner, interval, read_receipt):
    """Bind the admitted actor and its root-owned append log."""
    _, _, _, schema = interval
    try:
        actor = owner["actor"]
        unit = owner["unit"]
        grant = read_receipt(owner["grant"])
        post = read_receipt(grant["postguard"])
        log = read_receipt(owner["evidence"]["append_log"])
        if not (
            owner["epoch"] == 166 and unit["Id"] == actor["unit"] == interval_unit(interval)
            and actor["invocation_id"] == actor["producer_invocation_id"] == unit["InvocationID"]
            and re.fullmatch(r"[0-9a-f]{32}", unit["InvocationID"])
            and str(actor["producer_pid"]) == unit["MainPID"] and unit["ActiveState"] == "active"
            and post["candidate"] == actor and grant["start_intent"] == actor["start_intent"]
            and post["phase"] == "post-guard" and post["fits"] is True
            and owner["resource_credit_bytes"] == grant["resource_credit_bytes"] == 0
            and log["schema"] == schema and log["initial_size"] == 0
            and log["successor_root"] == actor["root"] == owner["evidence"]["successor_root"]
            and log["guard_qualification"] == owner["evidence"]["guard_qualification"]
            and type(grant["recorded_unix_seconds"]) is int and grant["recorded_unix_seconds"] > 0
            and all(type(log[key]) is int and log[key] > 0 for key in ("device", "inode"))
        ):
            return None
        return log, grant["recorded_unix_seconds"]
    except (KeyError, OSError, TypeError, ValueError):
        return None


def running_interval(owners):
    units = {interval_unit(interval): interval for interval in INTERVALS}
    running = [(owner, units[unit]) for owner in owners if owner and owner.get("phase") == "running"
               and (unit := (owner.get("unit") or {}).get("Id")) in units]
    if len(running) == 1:
        return running[0]
    return None


def observer_assignment(owner, interval, read_receipt):
    authenticated = released_log(owner, interval, read_receipt)
    if authenticated is None:
        return None
    log, _ = authenticated
    try:
        root = Path(read_receipt(log["successor_root"])["root"])
        boot, _, date, _ = interval
        if (root.name != f"bounded-from-{boot}-{date}-v1"
                or Path(log["path"]) != root / "producer.log" or not stdout_binding(owner["actor"], log)):
            return None
    except (KeyError, OSError, TypeError, ValueError):
        return None
    unit, iid = (owner["unit"][key] for key in ("Id", "InvocationID"))
    return dict(range="166", controller_unit=unit, producer_unit=unit,
                expected_controller_invocation_id=iid, expected_producer_invocation_id=iid,
                scratch_path=str(root / "scratch"), worker_executable_basename="historical-worker",
                append_log={key: log[key] for key in ("path", "device", "inode")})


def covers_epoch166(row):
    start, _, end = row["range"].partition("-")
    return int(start) <= 166 <= int(end or start)


def register_observer(config, owners, read_receipt):
    """Carry the admitted interval into the existing observer's next configuration."""
    units = {interval_unit(interval) for interval in INTERVALS}
    rows = config["diagnostic_replays"]
    tracked = [row for row in rows if row["range"] == "166" and row["producer_unit"] in units
               and row["controller_unit"] == row["producer_unit"]]
    if len(tracked) > 1:
        raise ValueError("duplicate epoch 166 diagnostic registration")
    others = [row for row in rows if row not in tracked]
    candidate = running_interval(owners)
    assignment = observer_assignment(*candidate, read_receipt) if candidate else None
    if assignment and any(covers_epoch166(row) for row in [*config["replays"], *others]):
        raise ValueError("overlapping epoch 166 diagnostic registration")
    if tracked == [assignment] or not tracked and not assignment:
        return config
    return dict(config, diagnostic_replays=[*others, *([assignment] if assignment else [])])


def sampled_progress(row, owner, log, boot, last, sample, grant_time):
    subject = owner["unit"]
    observation = row.get("observation") or {}
    work = observation.get("useful_work") or {}
    evidence = work.get("append_log_evidence") or {}
    first, end = (work.get(key) or {} for key in ("first", "last"))
    begin, finish = first.get("slot"), end.get("slot")
    t0, t1 = (point.get("realtime_microseconds") for point in (first, end))
    cutoff = int(sample.timestamp())
    until = work.get("until_unix_seconds")
    since = work.get("since_unix_seconds")
    producer = observation.get("producer_after") or {}
    worker = observation.get("worker_after") or {}
    if (row.get("status") == "observed" and row.get("producer_unit") == producer.get("unit") == subject["Id"]
            and row.get("expected_producer_invocation_id") == work.get("journal_invocation_id")
            == producer.get("invocation_id") == subject["InvocationID"]
            and producer.get("main_pid") == evidence.get("producer_main_pid") == owner["actor"]["producer_pid"]
            and observation.get("invocation_binding_stable") is True
            and worker.get("matching_workers") == 1 and worker.get("executable_beneath_bound_scratch") is True
            and evidence.get("stdout_append_binding_verified") is True
            and all(evidence.get(key) == log[key] for key in ("path", "device", "inode"))
            and all(type(value) is int for value in (begin, finish, t0, t1, since, until))
            and boot < begin < finish < last and first.get("terminal_slot") == end.get("terminal_slot") == last
            and 0 <= cutoff - until <= 1 and (cutoff - 300) * 1_000_000 <= t1 <= cutoff * 1_000_000
            and max(grant_time, since) * 1_000_000 <= t0 < t1
            and work.get("counter_resets") == 0 and work.get("slot_delta") == finish - begin):
        return dict(slot=finish, terminal_slot=last, slot_delta=finish - begin)
    return None


def admitted_progress(fleet, sample, read_receipt, read_log, markers, sampled_rows=()):
    """Return measured progress from the accepted sample or its bound live log."""
    candidate = running_interval(fleet.get(f"current_private166_from_{i[0]}") for i in INTERVALS)
    if candidate is None:
        return None
    owner, interval = candidate
    boot, last, _, _ = interval
    authenticated = released_log(owner, interval, read_receipt)
    if authenticated is None:
        return None
    log, grant_time = authenticated
    if not grant_time < sample.timestamp():
        return None
    native = [row for row in sampled_rows if row.get("range") == "166"]
    if native:
        # A registered sample owns the measurement, including zero advance and refusal.
        progress = sampled_progress(native[0], owner, log, boot, last, sample, grant_time) if len(native) == 1 else None
    else:
        try:
            actor = owner["actor"]
            data = read_log(log) if stdout_binding(actor, log) else None
            if not data or b"\n" not in data or not stdout_binding(actor, log):
                return None
            earliest = max(sample - timedelta(minutes=3), datetime.fromtimestamp(grant_time, timezone.utc))
            progress = markers(data.rsplit(b"\n", 1)[0], 166, earliest, sample)
            if (progress and (progress.get("work") or progress["terminal_slot"] != last
                             or not boot < progress["slot"] - progress["slot_delta"] < progress["slot"] < last)):
                progress = None
        except (KeyError, OSError, TypeError, ValueError):
            return None
    return (owner, progress, boot + 1, last) if progress else None


def add_lane(projection, details, fleet, telemetry):
    if any(row["epoch"] == 166 for row in details):
        return projection, details
    sample = datetime.fromisoformat(fleet["sampled_at_utc"])
    observed = telemetry.evidence(fleet["observer"])
    if observed["recorded_at_utc"] != fleet["sampled_at_utc"]:
        return projection, details
    result = admitted_progress(fleet, sample, telemetry.evidence, telemetry.append_log_tail,
                               telemetry.progress_markers, observed["diagnostic_replays"])
    if result is None:
        candidate = running_interval(fleet.get(f"current_private166_from_{interval[0]}") for interval in INTERVALS)
        if candidate is None:
            return projection, details
        owner, interval = candidate
        authenticated = released_log(owner, interval, telemetry.evidence)
        if authenticated is None or not authenticated[1] < sample.timestamp():
            return projection, details
        first, last = interval[0] + 1, interval[1]
        progress = {}
    else:
        owner, progress, first, last = result
    forecast = next((row for row in projection["forecast_epochs"] if row["epoch"] == 166), {})
    lane = dict(epoch=166, state="Progressing" if progress else "Stalled", work="Interval replay",
                slot=progress.get("slot"), through=last,
                eta=None if forecast.get("overdue") else forecast.get("eta"))
    started = telemetry.lane_started(owner)
    if started is not None and started <= sample.timestamp():
        started_at = datetime.fromtimestamp(started, timezone.utc).isoformat()
        duration = int(sample.timestamp() - started)
    else:
        started_at = duration = None
    detail = dict(lane, invocation_id=owner["unit"]["InvocationID"],
                  started_at=started_at, elapsed_seconds=duration,
                  progress_first=first, progress_last=last, slot_delta=progress.get("slot_delta"),
                  executing_replay=bool(progress))
    lanes = sorted([*projection["lanes"], lane], key=lambda row: row["epoch"])
    details = sorted([*details, detail], key=lambda row: row["epoch"])
    advancing = sum(row.get("executing_replay") is True for row in details)
    widgets = [dict(widget, value=advancing) if widget["id"] == "active_lanes" else widget
               for widget in projection["board"]["widgets"]]
    board = dict(projection["board"], widgets=widgets)
    return dict(projection, lanes=lanes, board=board), details
