"""Build a standalone, scriptless HTML view of an accepted Horizon projection."""
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from html import escape
import json
import math
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo
import sys

NEW_YORK = ZoneInfo("America/New_York")
PLANNING_SECONDS_PER_EPOCH = 72 * 3600
PLANNING_WAIT_SECONDS = 30 * 60
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "dashboard-template.html"
LANE_STATES = {
    "Progressing": "Progressing",
    "Stalled": "Stalled",
    "Repairing": "Repairing",
    # Older accepted projections may still carry these labels.
    "Replaying": "Progressing",
    "Waiting": "Stalled",
    "Blocked": "Stalled",
    "No slot advance": "Stalled",
    "Awaiting slot evidence": "Stalled",
}


def stamp(value):
    moment = datetime.fromisoformat(value)
    if moment.utcoffset() is None:
        raise ValueError("Dashboard timestamps need a UTC offset")
    return moment.astimezone(timezone.utc)


def day(local):
    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    return f"{months[local.month - 1]} {local.day}"


def clock(local):
    period = "AM" if local.hour < 12 else "PM"
    return f"{local.hour % 12 or 12}:{local:%M} {period} {local:%Z}"


def when(t, label=None):
    local = t.astimezone(NEW_YORK)
    text = f"{day(local)} · {clock(local)}"
    title = f"{day(local)}, {local.year} · {clock(local)}"
    return f'<time datetime="{t.isoformat()}" title="{title}">{escape(label or text)}</time>'


def elapsed_label(seconds):
    hours, minutes = divmod(seconds // 60, 60)
    return f"{hours}h {minutes:02d}m" if hours else f"{minutes}m"


def progress_percent(done, total):
    return f"{1000 * done // total / 10:g}%"


def phase_record(lane, name):
    model = lane.get("epoch_progress")
    part = model.get(name) if isinstance(model, dict) else None
    if isinstance(part, dict):
        done, total = part.get("completed"), part.get("total")
        if type(done) is int and type(total) is int and total > 0 and 0 <= done <= total:
            return done, total, part.get("weight_seconds")
    return None


def measured_phases(lane):
    phases = [phase_record(lane, name) for name in ("replay", "verification")]
    return phases if all(p and type(p[2]) is int and p[2] > 0 for p in phases) else []


def weighted_fraction(phases):
    return (sum(Fraction(done * weight, total) for done, total, weight in phases)
            / sum(weight for _, _, weight in phases))


def rounded_tenths(fraction):
    return 1000 if fraction == 1 else min(999, round(1000 * fraction))


def pace_warning(lane):
    """Compare the age across retries with measured work at the same sample."""
    age = lane.get("epoch_age_seconds")
    if type(age) is not int or age < 0:
        return None
    phases = measured_phases(lane)
    if not phases:
        if age >= 7 * 86400:
            return "Review coverage · Estimate still lacks full measured coverage after a week"
        return None
    progress = weighted_fraction(phases)
    if age >= 7 * 86400 and progress <= Fraction(2, 100):
        return "Review pace · At most 2% after a week"
    baseline = lane["epoch_progress"].get("typical_total_seconds")
    if type(baseline) is int and baseline > 0 and age >= 2 * baseline and progress < Fraction(1, 2):
        return f"Review pace · Comparable runs took {relative_duration(baseline)} of active work"
    return None


def slot_progress(lane, *, estimated_slot=None):
    first, last, slot = lane.get("progress_first"), lane.get("progress_last"), lane.get("slot")
    through = lane.get("through")
    if estimated_slot is not None:
        slot = estimated_slot
        if through is None:
            through = last
    if (type(first) is int and type(last) is int and type(slot) is int
            and through == last and first <= last and first - 1 <= slot <= last):
        done, total = slot - first + 1, last - first + 1
        return done, total, f"{done:,} of {total:,} slots · {first:,}–{last:,}"
    return None


def phase_bar(lane, name, sample):
    label = name.capitalize()
    aria = f'Epoch {lane["epoch"]} {name} progress'
    part = phase_record(lane, name)
    interval = slot_progress(lane) if name == "replay" and part is None and lane.get("work") == "Interval replay" else None
    if interval is not None:
        label = "Replay interval"
        done, total, description = interval
        percent = progress_percent(done, total)
        attrs = (f'value="{done}" max="{total}" title="{description}" '
                 f'aria-label="Epoch {lane["epoch"]} replay interval progress" '
                 f'aria-valuetext="{percent} · {description}"')
    elif part is None:
        fraction, basis = estimate_phase(lane, name, sample)
        value = rounded_tenths(fraction)
        percent = "≈" + progress_percent(value, 1000)
        attrs = (f'value="{value}" max="1000" title="{basis}" '
                 f'aria-label="{aria} estimate" aria-valuetext="{percent} · {basis}"')
    else:
        done, total, _ = part
        percent = progress_percent(rounded_tenths(Fraction(done, total)), 1000)
        attrs = f'value="{done}" max="{total}" aria-label="{aria}" aria-valuetext="{percent}"'
    return (f'<div class="phase-meter {name}"><span>{label}</span><span>{percent}</span>'
            f'<progress {attrs}></progress></div>')


def overall_progress(lane, sample):
    phases = measured_phases(lane)
    if phases:
        total_weight = sum(weight for _, _, weight in phases)
        replay_share, verification_share = (f"{weight / total_weight:.2%}" for _, _, weight in phases)
        description = f"Calibrated weights {replay_share} replay and {verification_share} verification"
        fraction = weighted_fraction(phases)
    else:
        replay, replay_basis = estimate_phase(lane, "replay", sample)
        verification, verification_basis = estimate_phase(lane, "verification", sample)
        fraction = (9 * replay + verification) / 10
        description = f"Rough estimate using 90% replay and 10% verification. {replay_basis}. {verification_basis}."
    if (lane.get("epoch_progress") or {}).get("checkpoint_based") is True:
        description += " · Includes private checkpoint slots. Full archive replay may repeat this work."
    return fraction, description


def overall_percent(fraction):
    # The verified landing count comes from the ready-pair inventory.
    return "≈" + progress_percent(min(rounded_tenths(fraction), 999), 1000)


def epoch_progress_track(lane, sample):
    fraction, basis = overall_progress(lane, sample)
    return (f'<div class="lane-track" title="{escape(basis)}">'
            f'<span>Epoch progress</span><span>{overall_percent(fraction)}</span></div>'
            f'<div class="phase-meters">{phase_bar(lane, "replay", sample)}{phase_bar(lane, "verification", sample)}</div>')


def phase_plan(lane):
    started, duration = lane.get("phase_started_at"), lane.get("phase_expected_seconds")
    if started and type(duration) is int and duration > 0:
        return stamp(started), duration
    return None


def phase_cutoff(lane, sample):
    observed = lane.get("phase_observed_at")
    return max(sample, stamp(observed)) if observed else sample


def phase_elapsed(lane, sample, *, use_run_timing=False):
    started = lane.get("phase_started_at")
    if use_run_timing and not started:
        started = lane.get("started_at")
        if not started:
            elapsed = lane.get("elapsed_seconds")
            return elapsed if type(elapsed) is int and elapsed >= 0 else None
    if started:
        return max(0, int((phase_cutoff(lane, sample) - stamp(started)).total_seconds()))
    return None


def timed_phase_fraction(lane, sample, fallback_duration=None, *, use_run_timing=False):
    duration = lane.get("phase_expected_seconds")
    if type(duration) is not int or duration <= 0:
        duration = fallback_duration
    elapsed = phase_elapsed(lane, sample, use_run_timing=use_run_timing)
    if duration and elapsed is not None:
        return min(Fraction(elapsed, duration), Fraction(99, 100))
    return None


def estimated_replay_position(lane, sample):
    first = lane.get("progress_first")
    work = lane.get("work")
    replay = work in ("Replay", "Full epoch replay", "Interval replay")
    seconds = phase_elapsed(lane, sample, use_run_timing=True) if replay else None
    known_start = type(first) is int
    if not known_start and seconds is None:
        return None
    terminal = lane.get("progress_last")
    if seconds is not None:
        epoch_first = lane["epoch"] * 432_000
        if not known_start:
            first = epoch_first
        known_bounds = known_start and type(terminal) is int and terminal >= first
        if not known_bounds:
            reported_end = lane.get("through")
            epoch_last = epoch_first + 432_000 - 1
            terminal = reported_end if type(reported_end) is int and first <= reported_end <= epoch_last else epoch_last
        positions = max(0, terminal - first + 1)
        if known_bounds and (elapsed := timed_phase_fraction(lane, sample, use_run_timing=True)) is not None:
            slot = first - 1 + int(elapsed * positions)
            return slot, "Estimated within the admitted bounds from replay runtime and planned duration"
        baseline = (lane.get("epoch_progress") or {}).get("typical_total_seconds")
        comparable = type(baseline) is int and baseline > 0
        if not comparable:
            baseline = PLANNING_SECONDS_PER_EPOCH
        done = min(99 * positions // 100, seconds * 432_000 * 10 // (9 * baseline))
        timing = "comparable epoch duration" if comparable else "72-hour epoch planning baseline"
        scope = "" if known_bounds else " · uses the epoch start or end where replay bounds are missing"
        return first - 1 + done, f"Estimated from run time and the {timing}{scope}"
    return first - 1, "Estimated from the admitted replay start"


def estimate_phase(lane, name, sample):
    part = phase_record(lane, name)
    if part:
        done, total, _ = part
        return Fraction(done, total), f"{name.capitalize()} from recorded coverage"
    if name == "replay":
        slot = lane.get("slot")
        basis = "Replay estimated from the last recorded slot position in the epoch"
        if type(slot) is not int:
            estimate = estimated_replay_position(lane, sample)
            if estimate is not None:
                slot, source = estimate
                basis = ("Replay estimated from the bootstrap position without measured slot advance"
                         if source == "Estimated from the admitted replay start" else f"Replay {source.lower()}")
        retained = lane.get("retained_replay_slot")
        if type(retained) is int and (type(slot) is not int or retained > slot):
            slot = retained
            basis = "Replay estimated from the previously recorded slot position"
        if type(slot) is int:
            # Solana warmup was over before the ranges on these dashboards.
            first = lane["epoch"] * 432_000
            done = min(max(slot - first + 1, 0), 432_000)
            return Fraction(done, 432_000), basis
    if name == "verification":
        if lane.get("work") == "R2 upload":
            return Fraction(1, 2), "Local checks complete. Authenticated readback and public playback follow upload"
        if lane.get("work") == "Archive overlap verification":
            done, total = lane.get("completed_bytes"), lane.get("total_bytes")
            positions = lane.get("overlap_positions")
            if (type(done) is int and type(total) is int and 0 <= done <= total and total > 0
                    and type(positions) is int and 0 < positions <= 432_000):
                return (Fraction(done * positions, total * 432_000),
                        "Verification estimated from the archive read cursor and admitted overlap scope")
        if lane.get("work") in ("Checkpoint PoH verification", "Checkpoint overlap verification"):
            done = lane.get("checkpoint_poh_slots", lane.get("completed_slots"))
            if type(done) is int and 0 <= done <= 432_000:
                return Fraction(done, 432_000), "Verification estimated from checkpoint PoH slots as a share of the epoch"
        baseline = (lane.get("epoch_progress") or {}).get("typical_total_seconds")
        comparable = type(baseline) is int and baseline > 0
        if not comparable:
            baseline = PLANNING_SECONDS_PER_EPOCH
        timing_basis = "comparable epoch duration" if comparable else "72-hour epoch planning baseline"
        # Approximate the delivery checks as four equal parts until calibrated
        # coverage is supplied. A completed readback does not measure playback.
        stages = {
            "Local archive verification": (0, "bytes"),
            "Local PoH verification": (1, "slots"),
            "Local archive playback": (2, "slots"),
            "R2 readback": (2, "bytes"),
            "Public playback": (3, "slots"),
            "Retained archive revalidation": (3, "bytes"),
        }
        if stage := stages.get(lane.get("work")):
            prior, units = stage
            done, total = lane.get(f"completed_{units}"), lane.get(f"total_{units}")
            basis = "Verification estimated from four equally weighted delivery checks"
            if type(done) is int and type(total) is int and 0 <= done <= total and total > 0:
                current = Fraction(done, total)
            elif (current := timed_phase_fraction(lane, sample, max(1, baseline // 40))) is not None:
                duration_basis = "planned duration" if phase_plan(lane) else timing_basis
                basis += f" · Current check estimated from its observed start and {duration_basis}"
            else:
                current = Fraction(0)
            return (prior + current) / 4, basis
        if lane.get("work") in ("Verification", "Checkpoint PoH verification",
                                "Checkpoint overlap verification", "Archive overlap verification"):
            if estimate := timed_verification_progress(lane, sample):
                elapsed, scope, basis = estimate
                return elapsed * scope, basis
    return Fraction(0), f"Zero credit assumed for {name} without coverage evidence"


def timed_verification_progress(lane, sample):
    positions = lane.get("overlap_positions") or lane.get("total_slots")
    known_scope = type(positions) is int and 0 < positions <= 432_000
    scope = Fraction(positions, 432_000) if known_scope else Fraction(1)
    baseline = (lane.get("epoch_progress") or {}).get("typical_total_seconds")
    comparable = type(baseline) is int and baseline > 0
    if not comparable:
        baseline = PLANNING_SECONDS_PER_EPOCH
    timing = lane if known_scope or lane["work"] == "Verification" else lane | {"phase_expected_seconds": None}
    elapsed = timed_phase_fraction(timing, sample, max(1, math.ceil(baseline * scope / 10)),
                                   use_run_timing=True)
    if elapsed is None:
        return None
    planned = timing.get("phase_expected_seconds")
    duration_basis = ("planned duration" if type(planned) is int and planned > 0 else
                      "comparable epoch duration" if comparable else "72-hour epoch planning baseline")
    scope_basis = "within the admitted scope" if known_scope else "assuming an epoch-wide check"
    return elapsed, scope, f"Verification estimated {scope_basis} from verification runtime and {duration_basis}"


def phase_progress_row(lane, sample):
    if lane["work"] == "Full epoch replay" and phase_record(lane, "replay"):
        return ""
    label = {"Interval replay": "Interval progress", "Full epoch replay": "Replay progress"}.get(lane["work"], "Phase progress")
    checkpoint = lane["work"] in ("Checkpoint PoH verification", "Checkpoint overlap verification",
                                  "Archive overlap verification")
    if lane["work"] in ("Checkpoint PoH verification", "Local PoH verification", "Public playback") and type(lane.get("completed_slots")) is int:
        label = "Verified slots"
        done, span = lane.get("completed_slots"), lane.get("total_slots")
        if type(done) is not int or type(span) is not int or not 0 <= done <= span or span <= 0:
            return ""
        description, percent = f"{done:,} of {span:,} slots", progress_percent(done, span)
    elif type(lane.get("completed_bytes")) is int or not checkpoint and ("completed_bytes" in lane or "total_bytes" in lane):
        if lane["work"] in ("Checkpoint overlap verification", "Archive overlap verification"):
            label = "Archive read cursor"
        else:
            label = "Readback verified" if lane["work"] == "Public playback" else "Byte progress"
        done, span = lane.get("completed_bytes"), lane.get("total_bytes")
        if type(done) is int and type(span) is int and 0 <= done <= span and span > 0:
            description, percent = f"{done:,} of {span:,} bytes", progress_percent(done, span)
        else:
            return ""
    elif checkpoint and (estimate := timed_verification_progress(lane, sample)):
        fraction, _, description = estimate
        percent = "≈" + progress_percent(rounded_tenths(fraction), 1000)
    elif (progress := slot_progress(lane)) is not None:
        if lane["work"] == "Interval replay" and phase_record(lane, "replay") is None:
            return ""
        done, span, description = progress
        percent = progress_percent(done, span)
    elif lane["work"] == "Interval replay":
        slot = lane.get("slot")
        if type(slot) is int:
            position = slot, "Estimated from the reported slot and admitted interval"
        else:
            position = estimated_replay_position(lane, sample)
        if position is None or (progress := slot_progress(lane, estimated_slot=position[0])) is None:
            return ""
        done, span, description = progress
        percent = "≈" + progress_percent(min(999, 1000 * done // span), 1000)
        description = f"{position[1]} · {description}"
    else:
        return ""
    return (f'<p class="lane-phase-progress" title="{escape(description)}"><span>{label}</span>'
            f'<span>{percent}<span class="progress-details"> · {description}</span></span></p>')


def run_timing(lane, sample):
    if lane.get("started_at") is not None:
        started = stamp(lane["started_at"])
        if started > sample:
            raise ValueError("Lane starts after the observation")
        elapsed = int((sample - started).total_seconds())
    else:
        elapsed = lane.get("elapsed_seconds")
        if elapsed is None:
            return ""
        if type(elapsed) is not int or elapsed < 0:
            raise ValueError("Invalid sampled lane runtime")
        started = sample - timedelta(seconds=elapsed)
    local = started.astimezone(NEW_YORK)
    label = clock(local) if local.date() == sample.astimezone(NEW_YORK).date() else None
    return (f'<span class="running">This run {elapsed_label(elapsed)}</span>'
            f'<span class="run-start">Started {when(started, label)}</span>')


def lane_time(lane):
    seconds = lane.get("lane_occupied_seconds")
    partial = lane.get("lane_occupied_partial", True)
    if type(partial) is not bool or (seconds is not None and (type(seconds) is not int or seconds < 0)):
        raise ValueError("Invalid cumulative lane occupancy")
    if seconds is None:
        return ""
    days, rest = divmod(seconds, 86400)
    duration = (f"{days}d {elapsed_label(rest)}" if days else elapsed_label(rest))
    label = f"≥ {duration}" if partial else duration
    detail = ("Total recorded time occupying a replay lane across all runs" if not partial else
              "At least this much time is confirmed by the available lane history")
    return (f'<div class="occupancy" title="{detail}"><span>Total lane time</span>'
            f'<strong>{label}</strong></div>')


def lane_status(lane):
    reported_state = lane["state"]
    state = LANE_STATES.get(reported_state)
    if state is None:
        raise ValueError(f"Unsupported lane state for epoch {lane['epoch']}: {reported_state!r}")
    advance, slot = lane.get("slot_delta"), lane.get("slot")
    if type(advance) is not int or type(slot) is not int or not 0 <= advance <= slot:
        advance = None
    finding = None
    if reported_state in ("No slot advance", "Awaiting slot evidence"):
        finding = reported_state
    if state == "Progressing":
        uploading = lane.get("work") == "R2 upload"
        verifying = "verification_delta" in lane and not uploading
        delta = lane.get("delivery_delta", lane.get("verification_delta")) if uploading else (
            lane.get("verification_delta") if verifying else advance)
        if type(delta) is not int or delta <= 0:
            state = "Stalled"
            if uploading:
                finding = "No upload advance" if delta == 0 else "Awaiting upload evidence"
            elif verifying:
                finding = "No verification advance" if delta == 0 else "Awaiting verification evidence"
            else:
                finding = "No slot advance" if delta == 0 else "Awaiting slot evidence"
    return state, advance, finding


def lane_eta(lane, sample, forecast=None):
    cutoff = phase_cutoff(lane, sample)
    if lane.get("eta"):
        landing = stamp(lane["eta"])
        if landing > cutoff:
            return landing, lane.get("eta_basis") or "Accepted estimate to verified archive landing"
    phase_remaining = lane.get("estimated_remaining_seconds")
    if type(phase_remaining) is int and phase_remaining > 0:
        start = stamp(lane["phase_observed_at"]) if lane.get("phase_observed_at") else sample
        landing = start + timedelta(seconds=phase_remaining)
        if landing > cutoff:
            basis = {
                "R2 readback": "Estimated at the latest readback rate, plus one hour for playback and publication",
                "R2 upload": "Estimated from acknowledged upload bytes and comparable readback and playback times",
            }.get(lane.get("work"), "Estimated at the latest slot rate, with time added for verification")
            return landing, basis
    if lane.get("work") == "Public playback" and (plan := phase_plan(lane)):
        started, duration = plan
        landing = started + timedelta(seconds=duration)
        work = lane["work"].lower()
        if landing > cutoff:
            return landing, f"Planning estimate from {work} start, with {relative_duration(duration)} for completion and publication"
        return (cutoff + timedelta(seconds=PLANNING_WAIT_SECONDS),
                f"Planning estimate after the {work} allowance elapsed · next check-in in 30 minutes")
    if forecast and forecast.get("eta"):
        landing = stamp(forecast["eta"])
        if landing > cutoff:
            return landing, forecast.get("eta_basis") or "Accepted estimate to verified archive landing"
    fraction, _ = overall_progress(lane, sample)
    age = lane.get("lane_occupied_seconds")
    baseline = (lane.get("epoch_progress") or {}).get("typical_total_seconds")
    if (lane.get("lane_occupied_partial") is False and measured_phases(lane)
            and type(age) is int and age > 0 and fraction >= Fraction(1, 20)):
        remaining = age * (1 - fraction) / fraction
        basis = "Extrapolated from complete lane time and calibrated epoch progress"
    elif type(baseline) is int and baseline > 0:
        remaining = baseline * (1 - fraction)
        basis = "Estimated from comparable runs and estimated epoch progress"
    else:
        remaining = PLANNING_SECONDS_PER_EPOCH * (1 - fraction)
        basis = "Planning estimate from a 72-hour baseline and estimated epoch progress"
    remaining = max(3600, int(remaining))
    if lane_status(lane)[0] != "Progressing":
        wait = lane.get("estimated_wait_seconds")
        if type(wait) is int and wait >= 0:
            basis += f" · includes {relative_duration(wait)} estimated wait" if wait else " · assumes immediate resumption"
        else:
            wait = PLANNING_WAIT_SECONDS
            basis += " · assumes resumption after one 30-minute check-in"
        remaining += wait
    return cutoff + timedelta(seconds=remaining), basis


def lane_card(lane, sample, status=None, estimate=None):
    epoch = int(lane["epoch"])
    state, advance, finding = status or lane_status(lane)
    slot_number = lane.get("slot")
    slot = f"{slot_number:,}" if type(slot_number) is int else ""
    if advance is not None:
        slot += f' <span title="Slots advanced this sample">· +{advance:,}</span>'
    if not slot and (position := estimated_replay_position(lane, sample)) is not None:
        approximate_slot, source = position
        slot = f'<span title="{source}">≈ {approximate_slot:,}</span>'
    slot_row = f"<dt>Slot</dt><dd>{slot}</dd>" if slot else ""
    landing, basis = estimate or lane_eta(lane, sample)
    eta = when(landing)
    eta = f'<span title="{escape(basis)}">≈ {eta}</span>'
    epoch_age = lane.get("epoch_age_seconds")
    age_detail = ""
    if epoch_age is not None:
        if type(epoch_age) is not int or epoch_age < 0:
            raise ValueError("Invalid sampled epoch age")
        days, rest = divmod(epoch_age, 86400)
        age = f"{days}d {rest // 3600}h" if days else elapsed_label(rest)
        age_detail = f'<span class="epoch-age">Epoch age {age}</span>'
    notices = dict.fromkeys([finding, lane.get("attention"), pace_warning(lane)])
    attention = "".join(f'<p class="lane-attention">{escape(note)}</p>' for note in notices if note)
    phase_observed = lane.get("phase_observed_at")
    timing = run_timing(lane, stamp(phase_observed) if phase_observed else sample) if (
        state == "Progressing" or lane.get("started_at") is not None or lane.get("elapsed_seconds") is not None
    ) else ""
    if phase_observed:
        timing += f'<span class="run-start">Checked {when(stamp(phase_observed))}</span>'
    return f'''<article class="lane" aria-label="Epoch {epoch}">
<div><div class="lane-top"><h3>Epoch {epoch}</h3><span class="state {state.lower()}">{state}</span></div>
<div class="lane-phase"><span class="phase">{escape(lane["work"])}</span>{timing}{age_detail}</div>
{lane_time(lane)}
{epoch_progress_track(lane, sample)}
{phase_progress_row(lane, sample)}{attention}</div>
<dl>{slot_row}<dt>Archive ETA</dt><dd>{eta}</dd></dl></article>'''


def relative_duration(seconds):
    if seconds < 3600:
        return f"{max(1, math.ceil(seconds / 60))} min"
    if seconds < 86400:
        return f"{seconds / 3600:.0f} hr"
    days = f"{seconds / 86400:.1f}".removesuffix(".0")
    return f"{days} day" if days == "1" else f"{days} days"


def plot_window(seconds):
    days = max(1, math.ceil(seconds / 86400))
    step = 7 if days > 7 else 1
    return step * math.ceil(days / step)


def axis_marks(days):
    step = 7 * math.ceil(days / 28) if days > 7 else max(1, math.ceil(days / 4))
    return [*range(0, days, step), days]


def estimate_detail(seconds):
    if seconds < 0:
        return "Overdue"
    if seconds == 0:
        return "Due now"
    return f"In {relative_duration(seconds)}"


def chart_marker(kind, hint, labels, hit_style, anchor, rows):
    preview = "".join(rows[:3])
    disclosure = ""
    if len(rows) > 3:
        preview += f'<span class="point-total">{len(rows)} events. Full list below chart.</span>'
        group = escape(f"{labels[0]} to {labels[-1]}")
        disclosure = (f'<details class="chart-event-list"><summary>{group} · {len(rows)} events</summary>'
                      f'{"".join(rows)}</details>')
    label = escape(", ".join(labels), quote=True)
    target = (f'<button type="button" class="{kind}" aria-label="{label}" aria-describedby="{hint}" '
              f'style="{hit_style}"></button><div class="tick-detail" role="tooltip" id="{hint}" '
              f'style="--anchor:{anchor:.3f}%">{preview}</div>')
    return target, disclosure


def forecast_rail(records, sample):
    label = "Expected arrivals"
    if not records:
        return f'<section class="plot"><h3>{label}</h3><p class="empty">No current estimates.</p></section>'

    entries = [(rec["epoch"], stamp(rec["eta"])) for rec in records]
    bases = {rec["epoch"]: rec["eta_basis"] for rec in records if rec.get("eta_basis")}
    progress = {}
    attention = []
    for rec in records:
        epoch = rec["epoch"]
        fraction, basis = overall_progress(rec, sample)
        note = f"{overall_percent(fraction)} overall"
        if (rec.get("epoch_progress") or {}).get("checkpoint_based") is True:
            note += " (checkpoint estimate)"
        progress[epoch] = f'<span class="point-total" title="{escape(basis)}">{note}</span>'
        if warning := pace_warning(rec):
            attention.append(f'<p class="lane-attention">Epoch {epoch} · {note} · {escape(warning)}</p>')
    days = plot_window((entries[-1][1] - sample).total_seconds())
    span = days * 86400
    ticks = []
    groups = []
    for epoch, timestamp in entries:
        delta = (timestamp - sample).total_seconds()
        pos = min(100, max(0, 100 * delta / span))
        detail = when(timestamp, estimate_detail(delta))
        tone = " overdue" if delta < 0 else ""
        ticks.append(f'<i class="tick{tone}" style="--pos:{pos:.3f}%"></i>')
        if not groups or pos - groups[-1][0][0] >= 5.5:
            groups.append([])
        groups[-1].append((pos, epoch, detail, tone))

    targets = []
    disclosures = []
    positions = [(g[0][0] + g[-1][0]) / 2 for g in groups]
    for index, group in enumerate(groups):
        pos = positions[index]
        low = max(0, group[0][0] - 3, (positions[index - 1] + pos) / 2 if index else 0)
        high = min(100, group[-1][0] + 3, (positions[index + 1] + pos) / 2
                   if index + 1 < len(groups) else 100)
        labels = [f"Epoch {epoch}" for _, epoch, _, _ in group]
        rows = [f'<span class="point{tone}"><b>Epoch {epoch}</b><span>{detail}</span></span>'
                + progress[epoch]
                + (f'<span class="point-total">{escape(bases[epoch])}</span>' if epoch in bases else "")
                for _, epoch, detail, tone in group]
        target, disclosure = chart_marker("tick-target", f"forecast-{index}", labels,
                                          f"--left:{low:.3f}%;--hit:{high-low:.3f}%", pos, rows)
        targets.append(target)
        disclosures.append(disclosure)

    axis = []
    for offset in axis_marks(days):
        axis_label = "Now" if offset == 0 else f"+{offset}d"
        axis.append(f'<span style="--pos:{100 * offset / days:.3f}%">{axis_label}</span>')
    count = len(entries)
    overdue = sum(timestamp < sample for _, timestamp in entries)
    legend = f"{count} estimates"
    if overdue:
        legend += f' <span class="overdue">· {overdue} overdue</span>'
    return f"""<section class="plot">
<h3>{label} <small>{legend}</small></h3>
<div class="strip"><div class="strip-drawing"><div class="rail" aria-hidden="true">{"".join(ticks)}</div></div>
<div class="axis" aria-hidden="true">{"".join(axis)}</div>{"".join(targets)}</div>
{"".join(disclosures)}{"".join(attention)}</section>"""


def disk_chart(disk):
    total = sum(disk.values())
    if total <= 0 or any(value < 0 for value in disk.values()):
        raise ValueError("Invalid Horizon filesystem accounting")
    used = 100 * disk["used"] / total
    accessible = 100 * (disk["used"] + disk["available"]) / total
    entries = "".join(f'<div><dt class="{key}">{key.title()}</dt><dd>{disk[key]/2**40:.1f} TiB</dd></div>'
                      for key in ("used", "available", "reserved") if disk[key] or key != "reserved")
    return f"""<section class="disk" aria-labelledby="disk-heading">
<h2 id="disk-heading">Disk space <small>{total/2**40:.1f} TiB total</small></h2>
<div class="disk-content"><div class="pie" aria-hidden="true"
style="--used:{used:.5f}%;--accessible:{accessible:.5f}%"></div>
<dl>{entries}</dl></div></section>"""


def lane_usage(active, host, expected, target_sample=None, target_gate=None):
    segments = "".join('<i class="filled"></i>' if index < active else '<i></i>'
                       for index in range(max(active, expected)))
    tip = f"{active} advancing, {host} target {expected} epochs in replay or verification"
    previous = ""
    if target_sample is not None:
        tip += f" (last valid, {stamp(target_sample):%Y-%m-%d %H:%M UTC}). {target_gate}"
        previous = '<span class="section-note">Last valid target</span>'
    tip = escape(tip, quote=True)
    return f'<span class="lane-usage" title="{tip}"><b aria-label="{tip}">{active} / {expected}</b><span class="lane-meter" aria-hidden="true">{segments}</span>{previous}</span>'


def arrival_chart(pairs, estimates, sample, capacity):
    window_start = sample - timedelta(days=30)
    window_end = sample + timedelta(days=30)
    duration = (window_end - window_start).total_seconds()
    starting_count = sum(stamp(item["landed_at"]) < window_start for item in pairs)
    cumulative = starting_count
    paths = []
    dots = []
    hover_days = {}
    totals = {}

    for records, time_key, tone, start, end in (
        (pairs, "landed_at", "verified", window_start, sample),
        (estimates, "eta", "forecast", sample, window_end),
    ):
        left = 0 if tone == "verified" else 300
        right = left + 300
        path = [f"M{left} {100 - cumulative * 100 / capacity:g}"]
        for record in records:
            timestamp = stamp(record[time_key])
            if not start <= timestamp <= end or (tone == "forecast" and timestamp == sample):
                continue
            cumulative += 1
            elapsed = (timestamp - window_start).total_seconds()
            pos = elapsed * 100 / duration
            rise = cumulative * 100 / capacity
            path.append(f"H{6 * pos:.5f} V{100 - rise:g}")
            dots.append(f'<i class="arrival-dot {tone}" aria-hidden="true" '
                        f'style="--pos:{pos:.5f}%;--rise:{rise:g}%"></i>')
            last_bin = 29 if tone == "verified" else 59
            index = min(last_bin, int(elapsed // 86400))
            hover_days.setdefault(index, []).append((record["epoch"], timestamp, cumulative))
        path.append(f"H{right}")
        profile = " ".join(path)
        paths.append(f'<path class="area {tone}" d="{profile} V100 H{left} Z"/>'
                     f'<path class="profile {tone}" d="{profile}"/>')
        totals[tone] = cumulative

    targets = []
    disclosures = []
    for index, events in hover_days.items():
        rows = []
        labels = [f"Epoch {epoch}" for epoch, _, _ in events]
        for epoch, timestamp, count in events:
            projected = index >= 30
            timing = when(timestamp, estimate_detail((timestamp - sample).total_seconds())) if projected else when(timestamp)
            status = "projected" if projected else "verified"
            rows.append(f'<span class="point"><b>Epoch {epoch}</b><span>{timing}</span></span>'
                        f'<span class="point-total">{count} {status} in total</span>')
        pos = (index + .5) * 100 / 60
        target, disclosure = chart_marker("graph-hit", f"arrivals-{index}", labels,
                                          f"--pos:{pos:.3f}%", pos, rows)
        targets.append(target)
        disclosures.append(disclosure)

    levels = sorted({round(capacity * n / 4) for n in range(5)}, reverse=True)
    marks = [(100 * (capacity - value) / capacity, value) for value in levels]
    y_axis = "".join(f'<span style="top:{mark:g}%">{value}</span>' for mark, value in marks)
    grid = " ".join(f"M0 {mark:g} H600" for mark, _ in marks)
    x_axis = "".join(f'<span style="--pos:{i*25}%">{label}</span>' for i, label in
                     enumerate(("−30d", "−15d", "Now", "+15d", "+30d")))
    actual = totals["verified"]
    forecast = totals["forecast"]
    return f"""<div class="chart-key"><span class="verified"><i></i>{actual} verified</span>
<span class="forecast"><i></i>{forecast} projected</span></div>
<div class="graph">
<div class="scale" aria-hidden="true">{y_axis}</div>
<div class="plot-field"><div class="plot-drawing">
<svg viewBox="0 0 600 100" preserveAspectRatio="none" role="img"
aria-label="Cumulative epochs: {starting_count} before the 30-day window, {actual} verified now, {forecast} projected by day 30.">
{"".join(paths)}
<path class="grid" d="{grid}"/><path class="now" d="M300 0 V100"/></svg>
{"".join(dots)}</div>
<div class="axis graph-axis" aria-hidden="true">{x_axis}</div>{"".join(targets)}</div></div>
{"".join(disclosures)}"""


def render(data):
    host = data["host"]
    first, last = data["first_epoch"], data["last_epoch"]
    expected = data["expected_lanes"]
    if not isinstance(host, str) or not host.strip():
        raise ValueError("Supply the host display name")
    if type(first) is not int or type(last) is not int or not 0 <= first <= last:
        raise ValueError("Invalid inclusive epoch range")
    if type(expected) is not int or expected < 1:
        raise ValueError("The expected replay lane count must be positive")
    total = last - first + 1
    sample = stamp(data["sampled_at"])
    inventory_at = stamp(data.get("inventory_accepted_at", data["sampled_at"]))
    if inventory_at < sample:
        raise ValueError("Accepted inventory precedes the fleet observation")

    def range_rows(key):
        rows = data[key]
        seen = set()
        for row in rows:
            epoch = row["epoch"]
            if type(epoch) is not int or not first <= epoch <= last:
                raise ValueError(f"Epoch outside the assigned range in {key}")
            if epoch in seen:
                raise ValueError(f"Duplicate epoch {epoch} in {key}")
            seen.add(epoch)
        return rows

    pairs = sorted(range_rows("r2_pairs"), key=lambda row: (stamp(row["landed_at"]), row["epoch"]))
    if any(stamp(row["landed_at"]) > inventory_at for row in pairs):
        raise ValueError("Verified landings must precede or coincide with the accepted inventory")
    ready = len(pairs)
    landed = {row["epoch"] for row in pairs}
    forecasts = {row["epoch"]: row for row in range_rows("forecast_epochs") if row["epoch"] not in landed}
    cards = []
    active_replays = 0
    active_verifications = 0
    for lane in sorted(range_rows("lanes"), key=lambda row: row["epoch"]):
        epoch = lane["epoch"]
        if epoch in landed:
            continue
        forecast = forecasts.get(epoch, {})
        if lane.get("slot") is None and forecast.get("epoch_progress"):
            # Retained coverage can inform a new invocation's estimate while
            # its current counters are missing. Its runtime and badge are live.
            progress = forecast["epoch_progress"] | (lane.get("epoch_progress") or {})
            lane = lane | {"epoch_progress": progress}
        if lane.get("retained_replay_slot") is None and type(forecast.get("slot")) is int:
            lane = lane | {"retained_replay_slot": forecast["slot"]}
        landing, basis = lane_eta(lane, sample, forecast)
        forecasts[epoch] = lane | {"eta": landing.isoformat(), "eta_basis": basis}
        status = lane_status(lane)
        uploading = lane.get("work") == "R2 upload"
        verifying = "verification_delta" in lane and not uploading
        executing = lane.get("executing_replay", status[0] == "Progressing" and not (uploading or verifying))
        if type(executing) is not bool or (executing and (uploading or verifying)):
            raise ValueError(f"Invalid executing replay status for epoch {epoch}")
        if status[0] == "Progressing":
            active_replays += int(executing)
            active_verifications += int(verifying)
        cards.append(lane_card(lane, sample, status, estimate=(landing, basis)))
    for epoch, forecast in forecasts.items():
        if (forecast.get("eta_basis") and forecast.get("eta")
                and stamp(forecast["eta"]) > phase_cutoff(forecast, sample)):
            continue
        pending = {"state": "Stalled", "slot": None} | forecast
        landing, basis = lane_eta(pending, sample)
        forecasts[epoch] = forecast | {"eta": landing.isoformat(), "eta_basis": basis}
    estimates = sorted((row for row in forecasts.values() if row["epoch"] not in landed),
                       key=lambda row: (stamp(row["eta"]), row["epoch"]))
    pace = data.get("epochs_per_day")
    if pace is not None and (type(pace) not in (int, float) or not math.isfinite(pace) or pace < 0):
        raise ValueError("Invalid range landing rate")
    if ready == total:
        eta, rate = "Complete", "All epochs published"
    else:
        measured = bool(pace and pairs)
        if measured:
            # Price the remaining work from the current verified inventory.
            finish = inventory_at + timedelta(days=(total-ready)/pace)
        else:
            pace = 86400 * expected / PLANNING_SECONDS_PER_EPOCH
            finish = inventory_at + timedelta(days=(total-ready)/pace)
        local = finish.astimezone(NEW_YORK)
        eta = when(finish, day(local)) + f' <span>{clock(local)}</span>'
        if not measured:
            eta = f'<span title="Planning estimate using 72 hours per epoch and the active-work target">≈ {eta}</span>'
        rate = f"{'' if measured else '≈ '}{pace:.2f} epochs/day · {total-ready} remaining"
    primary, separator, secondary = rate.partition(" · ")
    rate_html = escape(primary)
    if separator:
        rate_html += f' <span class="rate-divider">·</span> <span class="rate-part">{escape(secondary)}</span>'

    disk = data["disk"]
    if set(disk) != {"used", "available", "reserved"} or any(type(size) is not int for size in disk.values()):
        raise ValueError("Supply used, available and reserved filesystem bytes")
    safe_host = escape(host)
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        host=safe_host, epoch_range=f"{first}–{last}",
        observation=when(sample),
        percent=f"{ready*100/total:.0f}", ready=ready, total=total,
        range_eta=eta, pace=rate_html, disk=disk_chart(disk),
        curve=arrival_chart(pairs, estimates, inventory_at, total), arrivals=forecast_rail(estimates, sample),
        lane_usage=lane_usage(active_replays + active_verifications, host, expected,
                             data.get("lane_target_sampled_at"), data.get("lane_target_gate")),
        lane_breakdown=f"{active_replays} replay · {active_verifications} verification",
        lane_count=len(cards),
        cards="".join(cards) or '<p class="empty">No tracked epochs.</p>',
    )


if __name__ == "__main__":
    document = render(json.load(sys.stdin.buffer))
    sys.stdout.buffer.write(document.encode("utf-8"))
