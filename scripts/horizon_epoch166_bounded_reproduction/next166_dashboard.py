"""Join the guarded epoch 166 replay and its append log to the Anza cadence."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import stat

FIELD = "current_private166_from_72004310"
UNIT = "horizon-qualify-166-from-72004310-20261202-v1.service"
FIRST, LAST = 72_004_311, 72_010_490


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
        and (proc / "cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    )


def admitted_progress(fleet, sample, read_receipt, read_log, markers):
    """Return active slot evidence for this exact replay in an accepted fleet."""
    owner = fleet.get(FIELD)
    if not owner or owner["phase"] != "running":
        return None
    try:
        actor = owner["actor"]
        unit = owner["unit"]
        grant = read_receipt(owner["grant"])
        post = read_receipt(grant["postguard"])
        log = read_receipt(owner["evidence"]["append_log"])
        if not (
            owner["epoch"] == 166 and unit["Id"] == actor["unit"] == UNIT
            and actor["invocation_id"] == actor["producer_invocation_id"] == unit["InvocationID"]
            and str(actor["producer_pid"]) == unit["MainPID"] and unit["ActiveState"] == "active"
            and post["candidate"] == actor and grant["start_intent"] == actor["start_intent"]
            and post["phase"] == "post-guard" and post["fits"] is True
            and owner["resource_credit_bytes"] == grant["resource_credit_bytes"] == 0
            and log["schema"] == "horizon-166-successor-append-log-v1" and log["initial_size"] == 0
            and log["successor_root"] == actor["root"] == owner["evidence"]["successor_root"]
            and log["guard_qualification"] == owner["evidence"]["guard_qualification"]
            and 0 < grant["recorded_unix_seconds"] < sample.timestamp()
            and stdout_binding(actor, log)
        ):
            return None
        data = read_log(log)
        if not data or not stdout_binding(actor, log):
            return None
        progress = markers(data, 166, sample - timedelta(minutes=3), sample)
        if (not progress or progress["terminal_slot"] != LAST
                or not FIRST <= progress["slot"] < LAST):
            return None
        return owner, progress
    except (KeyError, OSError, TypeError, ValueError):
        return None


def add_lane(projection, details, fleet, telemetry):
    if any(row["epoch"] == 166 for row in details):
        return projection, details
    sample = datetime.fromisoformat(fleet["sampled_at_utc"])
    result = admitted_progress(fleet, sample, telemetry.evidence, telemetry.append_log_tail,
                               telemetry.progress_markers)
    if result is None:
        return projection, details
    owner, progress = result
    forecast = next((row for row in projection["forecast_epochs"] if row["epoch"] == 166), {})
    lane = dict(epoch=166, state="Progressing", work="Interval replay",
                slot=progress["slot"], through=LAST,
                eta=None if forecast.get("overdue") else forecast.get("eta"))
    started = telemetry.lane_started(owner)
    if started is not None and started <= sample.timestamp():
        started_at = datetime.fromtimestamp(started, timezone.utc).isoformat()
        duration = int(sample.timestamp() - started)
    else:
        started_at = duration = None
    detail = dict(lane, invocation_id=owner["unit"]["InvocationID"],
                  started_at=started_at, elapsed_seconds=duration,
                  progress_first=FIRST, progress_last=LAST, slot_delta=progress["slot_delta"],
                  executing_replay=True)
    lanes = sorted([*projection["lanes"], lane], key=lambda row: row["epoch"])
    widgets = [dict(widget, value=len(lanes)) if widget["id"] == "active_lanes" else widget
               for widget in projection["board"]["widgets"]]
    board = dict(projection["board"], widgets=widgets)
    return dict(projection, lanes=lanes, board=board), sorted([*details, detail], key=lambda row: row["epoch"])
