"""Publish dashboard estimates for Foundation's guarded verification work."""

import datetime as dt
import fcntl
import json
import math
import os
from pathlib import Path
import re
import stat
import sys

sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
from ordinary249.delivery248 import D, V, aws, bound, funds, props, ref


CONTROL = V / "horizon-seven-publication-controller-v222"
INITIAL = V / "horizon-focused-foundation-status-activation-v1"
VERIFICATION_TAIL_271 = V / "horizon271-v1814-tail-runtime-v2/cadence-registration-v2.json"
REGISTRATIONS = {
    226: V / "horizon226-extract-v3/fleet-launch.json",
    230: V / "horizon230-middle-hourly-second-runtime-v1/cadence-registration.json",
    271: VERIFICATION_TAIL_271,
}
CHECKPOINT_STATUS = {
    271: V / "horizon271-priority-repair-v1/completion.json",
    230: V / "horizon230-middle-hourly-second-runtime-v1/repair-status-after-checkpoint-v1/completion.json",
    266: V / "horizon266-hourly-checkpoint-runtime-v1/repair-status-after-checkpoint-v1/completion.json",
}
EPOCH271_RUNTIME_COMPARISON_STATUS = V / "horizon271-v1814-repair-status-v1/completion.json"
FIELDS = ["Id", "InvocationID", "MainPID", "ExecMainStartTimestamp", "ActiveState",
          "SubState", "Job", "NRestarts"]
DELIVERY_SECONDS = 10 * 3600
COPY = re.compile(r"\[([^\]]+) INFO .+private 226 extraction: validating and copying")
READ_RETRY = re.compile(r"\[([^\]]+) WARN .+Original225 range at byte (\d+) interrupted")


FIRST_7871_REGISTRATION = V / "horizon230-first-7871-runtime-v1/cadence-registration.json"
FIRST_7871_UNIT = "horizon-qualify-230-first-7871-v1.service"
V1627_REGISTRATION = V / "horizon230-v1627-replay-runtime-v1/cadence-registration.json"
V1627_UNIT = "horizon-qualify-230-v1627-window-v1.service"
ADJACENT_REGISTRATION = V / "horizon230-adjacent-99445304-runtime-v1/cadence-registration.json"
ADJACENT_UNIT = "horizon-qualify-230-adjacent-99445304-v1.service"

NEXT_V1627_REGISTRATION = V / "horizon230-next-v1627-window-runtime-v1/cadence-registration.json"
NEXT_V1627_UNIT = "horizon-qualify-230-next-v1627-99468089-v1.service"

RETRY_NEXT_V1627_REGISTRATION = V / "horizon230-next-v1627-retry-runtime-v2/cadence-registration.json"
RETRY_NEXT_V1627_UNIT = "horizon-qualify-230-next-v1627-99468089-v2.service"
SUCCESSOR_230_REGISTRATION = V / "horizon230-successor-99516304-runtime-v1/cadence-registration.json"
SUCCESSOR_230_UNIT = "horizon-qualify-230-successor-99516304-v1.service"
SUCCESSOR_230_TERMINAL_SHA = "bfbe32883090db61ddefdd7965b3a5ec0b1f5f719510f3f9abb5da45c6f08b5f"
FOLLOWING_230_REGISTRATION = V / "horizon230-following-99524336-runtime-v1/cadence-registration.json"
FOLLOWING_230_UNIT = "horizon-qualify-230-following-99524336-v1.service"

NEXT_V1627_REGISTRATIONS = {
    NEXT_V1627_UNIT: NEXT_V1627_REGISTRATION,
    RETRY_NEXT_V1627_UNIT: RETRY_NEXT_V1627_REGISTRATION,
}

FIRST_7871_STATUS = FIRST_7871_REGISTRATION.parent / "repair-status-after-checkpoint-v1/completion.json"
if FIRST_7871_STATUS.is_file():
    CHECKPOINT_STATUS[230] = FIRST_7871_STATUS


def closed_retry_230_comparison(intent):
    terminal_ref = {
        "path": str(RETRY_NEXT_V1627_REGISTRATION.parent / "terminal.json"),
        "sha256": "5655121e77fdff95edf304705d035afc14cc12f598272af89e2e694f2f0c1cf0",
    }
    playback_ref = {
        "path": str(V / "horizon230-next-v1627-retry-poh-readback-v2/receipt.json"),
        "sha256": "7727bef43c33a7fa144e6b90100313fdc49ee7a8ecbdcf8a88d16842329ce56e",
    }
    closed = bound(terminal_ref)
    launch = bound(closed["launch"])
    native = bound(closed["native_terminal"])
    playback = bound(playback_ref)
    slots = (99468090, 99476782, 8693)
    assert closed["schema"] == "foundation-epoch230-next-v1627-retry-drain-v2"
    assert closed["guard_drained"] and closed["state"] == "local-segment-committed"
    assert closed["publication_authorized"] is False
    assert intent["owner"]["Id"] == launch["unit"] == closed["unit"] == RETRY_NEXT_V1627_UNIT
    assert intent["owner"]["InvocationID"] == launch["invocation_id"] == closed["invocation_id"]
    assert closed["launch"] in intent["evidence"] and native["launch"] == closed["launch"]
    assert native["producer_exit_status"] == 0 and native["producer_drained"]
    assert native["native_manifest_complete_verified"] and native["adjacent_checkpoints"]["consensus_fields_match"]
    assert (native["first_slot"], native["last_slot"], native["slot_count"]) == slots
    assert playback["schema"] == "foundation-epoch230-next-v1627-retry-poh-readback-v2"
    assert playback["native_terminal"] == closed["native_terminal"]
    assert playback["all_positions_read"] and playback["full_poh_verified"]
    assert playback["adjacent_consensus_fields_match"] and playback["publication_authorized"] is False
    assert (playback["first_slot"], playback["last_slot"], playback["slots"]) == slots
    assert playback["archive_sha256"] == native["archive"]["sha256"]
    assert playback["terminal_blockhash"] == native["terminal_checkpoint"]["last_blockhash"]
    manager = bound(closed["pid1_exit"])["properties"]
    assert (manager["ExecMainCode"], manager["ExecMainStatus"], manager["Result"]) == ("1", "0", "success")
    runtime = int(manager["ExecMainExitTimestampMonotonic"]) - int(manager["ExecMainStartTimestampMonotonic"])
    assert runtime > 0
    forecast = intent["forecast"]
    first, last = forecast["remaining_slot_range"]
    retained = forecast["completed_window_positions"]
    assert (first, last, retained, forecast["window_positions_credited"]) == (99437434, 99791404, 70178, 0)
    remaining = last - first + 1 - retained - slots[2]
    seconds = (math.ceil(remaining / forecast["replay_slots_per_sec"])
               + forecast["repair_and_turnover_seconds"] + forecast["delivery_seconds"])
    preparation = dict(phase="verification", jet_size_bytes=native["archive"]["identity"]["bytes"],
                       elapsed_execution_millis=runtime // 1000, estimated_remaining_millis=seconds * 1000)
    basis = ("The v1.6.27 retry verified 8,693 positions through independent PoH readback and matched "
             "the next retained checkpoint. The estimate credits those positions at the prior "
             "rate and retains the existing turnover and delivery allowances.")
    return [terminal_ref, playback_ref], preparation, basis


def closed_successor_230_comparison(intent):
    unit = intent["owner"]["Id"]
    if unit == SUCCESSOR_230_UNIT:
        terminal_ref = {
            "path": str(SUCCESSOR_230_REGISTRATION.parent / "terminal.json"),
            "sha256": SUCCESSOR_230_TERMINAL_SHA,
        }
        schema = "foundation-epoch230-successor-drain-v1"
        native_window = (99516305, 99524336, 8032)
        preceding_positions = 78871
    else:
        assert unit == FOLLOWING_230_UNIT
        path = FOLLOWING_230_REGISTRATION.parent / "terminal.json"
        assert path.resolve() == path and path.stat().st_uid == 0 and not path.stat().st_mode & 0o222
        terminal_ref = ref(path)
        schema = "foundation-epoch230-following-drain-v1"
        native_window = (99524337, 99532078, 7742)
        preceding_positions = 86903
    closed = bound(terminal_ref)
    launch = bound(closed["launch"])
    native = bound(closed["native_terminal"])
    assert closed["schema"] == schema
    assert closed["state"] == "local-segment-committed" and closed["guard_drained"]
    assert closed["publication_authorized"] is native["publication_authorized"] is False
    assert launch["unit"] == closed["unit"] == native["unit"] == unit
    assert intent["owner"]["InvocationID"] == launch["invocation_id"] == closed["invocation_id"] == native["invocation_id"]
    assert closed["launch"] in intent["evidence"] and native["launch"] == closed["launch"]
    assert native["pid1_exit"] == closed["pid1_exit"]
    assert native["producer_exit_status"] == 0 and native["producer_drained"]
    assert native["native_manifest_complete_verified"]
    edges = native["adjacent_checkpoints"]
    assert edges["bootstrap_consensus_fields_match"] and edges["terminal_blockhash_matches"]
    assert (native["first_slot"], native["last_slot"], native["slot_count"]) == native_window
    assert native["terminal_checkpoint"]["slot"] == native_window[1] and native["terminal_checkpoint"]["slot_complete"]
    manager = bound(closed["pid1_exit"])["properties"]
    assert (manager["ExecMainCode"], manager["ExecMainStatus"], manager["Result"]) == ("1", "0", "success")
    assert manager["Id"] == unit and manager["InvocationID"] == closed["invocation_id"]
    runtime = int(manager["ExecMainExitTimestampMonotonic"]) - int(manager["ExecMainStartTimestampMonotonic"])
    assert runtime > 0

    forecast = intent["forecast"]
    first, last = forecast["remaining_slot_range"]
    retained = forecast["completed_window_positions"]
    assert (first, last, retained, forecast["window_positions_credited"]) == (99437434, 99791404, preceding_positions, 0)
    assert first + retained == native["first_slot"]
    remaining = last - native["last_slot"]
    seconds = (math.ceil(remaining / forecast["replay_slots_per_sec"])
               + forecast["repair_and_turnover_seconds"] + forecast["delivery_seconds"])
    preparation = dict(phase="verification", jet_size_bytes=native["archive"]["identity"]["bytes"],
                       elapsed_execution_millis=runtime // 1000, estimated_remaining_millis=seconds * 1000)
    basis = (f"The replay verified {native_window[2]:,} positions through slot {native_window[1]:,} and exited cleanly. "
             "The estimate credits the checkpoint-bound window and retains the measured replay rate "
             "and the existing allowances for input acquisition, turnover, verification and delivery.")
    edge_ref = edges["finalized_edges"] if unit == SUCCESSOR_230_UNIT else edges["source_window"]
    bound(edge_ref)
    return [terminal_ref, closed["native_terminal"], closed["pid1_exit"], edge_ref], preparation, basis


def registration_for_sample(epoch, sample):
    if epoch != 230:
        return REGISTRATIONS[epoch]
    units = {row["producer_unit"] for row in sample["diagnostic_replays"]}
    if FOLLOWING_230_UNIT in units:
        assert FOLLOWING_230_REGISTRATION.is_file()
        assert units.isdisjoint((SUCCESSOR_230_UNIT, *NEXT_V1627_REGISTRATIONS, ADJACENT_UNIT, V1627_UNIT,
                                FIRST_7871_UNIT, "horizon-qualify-230-middle-hourly-second-v1.service"))
        return FOLLOWING_230_REGISTRATION
    if SUCCESSOR_230_UNIT in units:
        assert SUCCESSOR_230_REGISTRATION.is_file()
        assert units.isdisjoint((*NEXT_V1627_REGISTRATIONS, ADJACENT_UNIT, V1627_UNIT, FIRST_7871_UNIT,
                                "horizon-qualify-230-middle-hourly-second-v1.service"))
        return SUCCESSOR_230_REGISTRATION
    next_units = units.intersection(NEXT_V1627_REGISTRATIONS)
    if next_units:
        next_unit, = next_units
        registration = NEXT_V1627_REGISTRATIONS[next_unit]
        assert registration.is_file()
        assert units.isdisjoint((ADJACENT_UNIT, V1627_UNIT, FIRST_7871_UNIT,
                                "horizon-qualify-230-middle-hourly-second-v1.service"))
        return registration
    if ADJACENT_UNIT in units:
        assert ADJACENT_REGISTRATION.is_file() and units.isdisjoint((V1627_UNIT, FIRST_7871_UNIT))
        return ADJACENT_REGISTRATION
    if V1627_UNIT in units:
        assert V1627_REGISTRATION.is_file() and FIRST_7871_UNIT not in units
        return V1627_REGISTRATION
    if FIRST_7871_REGISTRATION.is_file():
        if "horizon-qualify-230-middle-hourly-second-v1.service" in units:
            assert FIRST_7871_UNIT not in units
        else:
            return FIRST_7871_REGISTRATION
    return REGISTRATIONS[epoch]


def placement(epoch, sample):
    registration = registration_for_sample(epoch, sample)
    if epoch == 271 and not registration.is_file():
        return None
    launch_ref = ref(registration)
    launch = bound(launch_ref)
    owner = props(launch["unit"], FIELDS)
    if (owner["ActiveState"], owner["SubState"]) != ("active", "running"):
        return None
    assert launch["epoch"] == epoch and launch["launched"]
    assert owner["Id"] == launch["unit"] and owner["InvocationID"] == launch["invocation_id"]
    assert int(owner["MainPID"]) > 1 and owner["NRestarts"] == "0" and not owner["Job"]
    root = Path(launch["run_root"])
    evidence = [launch_ref]
    ts = dt.datetime.fromisoformat(sample["recorded_at_utc"])
    phase = "verification"
    if epoch == 226:
        broker = props(launch["broker_unit"], FIELDS)
        assert broker["InvocationID"] == launch["broker_invocation_id"]
        assert int(broker["MainPID"]) == launch["broker_pid"] and broker["NRestarts"] == "0"
        assert broker["ActiveState"] == "active" and broker["SubState"] == "running" and not broker["Job"]
        log = REGISTRATIONS[226].parent / "control/producer.log"
        raw = log.read_text()
        copies = [dt.datetime.fromisoformat(value) for value in COPY.findall(raw)]
        assert len(copies) == 1 and copies[0] <= ts
        retries = [(dt.datetime.fromisoformat(stamp), int(offset))
                   for stamp, offset in READ_RETRY.findall(raw)]
        retries = [(stamp, offset) for stamp, offset in retries if copies[0] < stamp <= ts]
        pin = bound(launch["broker_pin"])
        stamp, offset = retries[-1] if retries else (copies[0], 0)
        remaining_copy = max(7200, math.ceil((pin["length"] - offset) / (4 * (1 << 20))
                                             - (ts - stamp).total_seconds()))
        seconds = remaining_copy + 10 * 3600 + DELIVERY_SECONDS
        path = root / "output/epoch-226-prefix.jet"
        model = dict(copy_started=str(copies[0]), prior_source_offset=offset, source_length=pin["length"],
                     copy_rate_bytes_per_sec=4 * (1 << 20), copy_planning_seconds=remaining_copy,
                     suffix_and_assembly_seconds=10 * 3600, delivery_seconds=DELIVERY_SECONDS)
        return owner, broker, phase, path, seconds, [*evidence, launch["broker_pin"]], model
    row, = (row for row in sample["diagnostic_replays"] if row["producer_unit"] == launch["unit"])
    assert row["status"] == "observed" and row["expected_producer_invocation_id"] == launch["invocation_id"]
    observation = row["observation"]
    assert observation["invocation_binding_stable"] and observation["scratch_path"] == str(root)
    work = observation["useful_work"]
    if epoch == 271:
        assert launch["kind"] == "epoch271-private-verification-tail"
        assert launch["canonical_epoch_publication_authorized"] is False
        assert row["ordinary_replay_claim"] is False and row["current_sidecar_eta_valid"] is False
        if not work["sufficient_for_rates"]:
            return None
        assert work["journal_invocation_id"] == launch["invocation_id"]
        assert observation["producer_after"]["invocation_id"] == launch["invocation_id"]
        profile_ref = bound(launch["admission"])["profile"]
        profile = bound(profile_ref)
        assert profile["unit"] == launch["unit"] and profile["publication_authorized"] is False
        argv = profile["argv"]
        endpoint = 117515824
        assert argv[:2] == [launch["node_path"], "271"]
        assert f"--qualification-end-slot={endpoint}" in argv
        assert work["last"]["terminal_slot"] == endpoint
        slot, rate = work["last"]["slot"], work["slots_per_second"]
        assert 117072000 <= slot <= endpoint and math.isfinite(rate) and rate > 0
        archive = root / "output/epoch-271-with-verification-tail.jet"
        assert f"--horizon-output={archive}" in argv
        replay_seconds = math.ceil((endpoint - slot) / rate)
        model = dict(verification_end_slot=endpoint, observed_slot=slot, replay_slots_per_sec=rate,
                     replay_seconds=replay_seconds, delivery_seconds=DELIVERY_SECONDS,
                     private_verification=True)
        return owner, None, "verification", archive, replay_seconds + DELIVERY_SECONDS, [*evidence, profile_ref], model
    remaining = {"path": str(V / "horizon230-retained-segment-bindings.tkl5l1q7/bindings.json"),
                 "sha256": "52d1e4fb7ab373cebba7994a7a0b4cdb2f0b27570b00a32d081833131bc3d9ff"}
    first, last = bound(remaining)["remaining_replay"]
    profile = bound(launch["profile"])
    if registration in (SUCCESSOR_230_REGISTRATION, FOLLOWING_230_REGISTRATION):
        window_start, window_end = profile["range"]
    else:
        window = profile if registration == ADJACENT_REGISTRATION else profile["replay_bounds"]
        window_start, window_end = window["first_slot"], window["last_slot"]
    retained = 0
    if registration == FIRST_7871_REGISTRATION:
        assert launch["unit"] == FIRST_7871_UNIT and (window_start, window_end) == (99437434, 99445304)
        closed_ref = profile["prior_drained_window"]
        assert closed_ref["sha256"] == "2ed2322cffebec1575bc9ba4dea1894e9e710c3b970c9db504153869f70a9b56"
        closed = bound(closed_ref)
        assert closed["state"] == "local-segment-committed" and closed["guard_drained"]
        assert window_end < closed["first_slot"] <= closed["last_slot"] <= last
        retained = closed["last_slot"] - closed["first_slot"] + 1
        assert retained == closed["slot_count"] == 39522
        evidence.append(closed_ref)
    elif registration in (*NEXT_V1627_REGISTRATIONS.values(), SUCCESSOR_230_REGISTRATION, FOLLOWING_230_REGISTRATION):
        if registration == FOLLOWING_230_REGISTRATION:
            assert launch["unit"] == FOLLOWING_230_UNIT and (window_start, window_end) == (99524337, 99532078)
        elif registration == SUCCESSOR_230_REGISTRATION:
            assert launch["unit"] == SUCCESSOR_230_UNIT and (window_start, window_end) == (99516305, 99524336)
        else:
            assert registration == NEXT_V1627_REGISTRATIONS[launch["unit"]]
            assert (window_start, window_end) == (99468090, 99476782)
        for registration_path, digest, bounds in (
            (FIRST_7871_REGISTRATION, "16d546332a37fccd20a7b2609908288b426276a01908c6e255db886aba6ea8d2",
             (99437434, 99445304)),
            (ADJACENT_REGISTRATION, "db282c37da8fe4dae091a3047dc4e7020bdf60e93905bc2bfc738b0dd4dd3ba7",
             (99445305, 99461591)),
            (V1627_REGISTRATION, "db618cf906b39ffe64f80b7a0c90febaa4d54054cac4a74e2fed12cea772846e",
             (99461592, 99468089)),
            (REGISTRATIONS[230], "2ed2322cffebec1575bc9ba4dea1894e9e710c3b970c9db504153869f70a9b56",
             (99476783, 99516304)),
        ):
            closed_ref = ref(registration_path.parent / "terminal.json")
            assert closed_ref["sha256"] == digest
            closed = bound(closed_ref)
            assert closed["state"] == "local-segment-committed" and closed["guard_drained"]
            if registration_path == V1627_REGISTRATION:
                evidence.append(closed["native_terminal"])
                closed = bound(closed["native_terminal"])
            assert (closed["first_slot"], closed["last_slot"]) == bounds
            assert closed["slot_count"] == bounds[1] - bounds[0] + 1
            retained += closed["slot_count"]
            evidence.append(closed_ref)
        if registration in (SUCCESSOR_230_REGISTRATION, FOLLOWING_230_REGISTRATION):
            retry_ref = {"path": str(RETRY_NEXT_V1627_REGISTRATION.parent / "terminal.json"),
                         "sha256": "5655121e77fdff95edf304705d035afc14cc12f598272af89e2e694f2f0c1cf0"}
            retry = bound(retry_ref)
            native = bound(retry["native_terminal"])
            assert retry["guard_drained"] and retry["state"] == "local-segment-committed"
            assert native["native_manifest_complete_verified"] and native["producer_drained"]
            assert native["adjacent_checkpoints"]["consensus_fields_match"]
            assert (native["first_slot"], native["last_slot"], native["slot_count"]) == (99468090, 99476782, 8693)
            evidence.extend((retry_ref, retry["native_terminal"]))
            retained += native["slot_count"]
        if registration == FOLLOWING_230_REGISTRATION:
            previous = profile["prior_terminal"]
            assert previous == {
                "path": str(SUCCESSOR_230_REGISTRATION.parent / "terminal.json"),
                "sha256": SUCCESSOR_230_TERMINAL_SHA,
            }
            closed = bound(previous)
            native = bound(closed["native_terminal"])
            assert closed["guard_drained"] and closed["state"] == "local-segment-committed"
            assert native["native_manifest_complete_verified"] and native["producer_drained"]
            assert (native["first_slot"], native["last_slot"], native["slot_count"]) == (99516305, 99524336, 8032)
            retained += native["slot_count"]
            evidence.extend((previous, closed["native_terminal"]))
    elif registration in (V1627_REGISTRATION, ADJACENT_REGISTRATION):
        if registration == ADJACENT_REGISTRATION:
            assert launch["unit"] == ADJACENT_UNIT and (window_start, window_end) == (99445305, 99461591)
            prior_ref = profile["prior_terminal"]
            earlier = bound(profile["prior_profile"])["prior_drained_window"]
        else:
            assert launch["unit"] == V1627_UNIT and (window_start, window_end) == (99461592, 99468089)
            prior_ref = profile["prior_drained_window"]
            earlier = bound(profile["sizing_predecessor"])["prior_drained_window"]
        assert prior_ref["sha256"] == "16d546332a37fccd20a7b2609908288b426276a01908c6e255db886aba6ea8d2"
        prior = bound(prior_ref)
        assert prior["guard_drained"] and prior["state"] == "local-segment-committed"
        assert earlier["sha256"] == "2ed2322cffebec1575bc9ba4dea1894e9e710c3b970c9db504153869f70a9b56"
        later = bound(earlier)
        assert later["guard_drained"] and later["state"] == "local-segment-committed"
        retained = prior["slot_count"] + later["slot_count"]
        assert retained == 47393
        evidence.extend((prior_ref, earlier))
    else:
        assert (window_start, window_end) == (99476783, 99516304)
    accepted = 0
    if work["last"] is not None:
        slot = work["last"]["slot"]
        assert window_start - 1 <= slot <= window_end
        accepted = slot - (window_start - 1)
        if accepted:
            phase = "replay"
    rate = 1.6
    allowance = 12 * 3600
    private_uncredited = (V1627_REGISTRATION, ADJACENT_REGISTRATION, *NEXT_V1627_REGISTRATIONS.values(),
                          SUCCESSOR_230_REGISTRATION, FOLLOWING_230_REGISTRATION)
    canonical_credit = 0 if registration in private_uncredited else accepted
    seconds = math.ceil((last - first + 1 - retained - canonical_credit) / rate) + allowance + DELIVERY_SECONDS
    path = Path(next(arg.split("=", 1)[1] for arg in profile["argv"] if arg.startswith("--horizon-output=")))
    assert path.is_relative_to(root / "work/output")
    model = dict(remaining_slot_range=[first, last], window_slots_executed=accepted,
                 completed_window_positions=retained, window_positions_credited=canonical_credit,
                 replay_slots_per_sec=rate, repair_and_turnover_seconds=allowance,
                 delivery_seconds=DELIVERY_SECONDS)
    return owner, None, phase, path, seconds, [*evidence, remaining], model


def adopt(statuses):
    for epoch in REGISTRATIONS:
        path = INITIAL / str(epoch) / "completion.json"
        if epoch not in statuses and path.is_file():
            completed = bound(ref(path))
            assert completed["authenticated_exact_byte_readback"]
            assert completed["key"] == f"epoch-{epoch}.epoch-status.json"
            statuses[epoch] = ref(path)
    for epoch, path in (*CHECKPOINT_STATUS.items(), (271, EPOCH271_RUNTIME_COMPARISON_STATUS)):
        if epoch not in statuses or not path.is_file():
            continue
        correction = ref(path)
        completed = bound(correction)
        intent = bound(completed["intent"])
        assert completed["authenticated_exact_byte_readback"] and completed["key"] == f"epoch-{epoch}.epoch-status.json"
        assert intent["owner"]["controller"] == os.environ["CODEX_THREAD_ID"]
        assert bound(completed["readback"]) == intent["payload"] and intent["payload"]["phase"] == "verification"
        previous = bound(statuses[epoch])
        if previous == bound(intent["previous"]):
            statuses[epoch] = correction
        else:
            assert previous["key"] == completed["key"]
            assert bound(previous["readback"])["sampled_at_utc"] >= intent["payload"]["sampled_at_utc"]
    adopt_delivery226(statuses)


def adopt_delivery226(statuses):
    from delivery261 import STATE226, registered

    path = STATE226 / "phase-status-v1/226/completion.json"
    if 226 not in statuses or not path.is_file():
        return
    reference = ref(path)
    complete = bound(reference)
    intent = bound(complete["intent"])
    assert complete["authenticated_exact_byte_readback"] and complete["key"] == "epoch-226.epoch-status.json"
    claim, publisher, _ = registered(226)
    assert intent["owner"] == dict(claim=claim, unit=publisher["unit"], invocation_id=publisher["invocation_id"])
    payload = bound(complete["readback"])
    assert payload == intent["payload"] and payload["epoch"] == 226
    current = bound(statuses[226])
    if current == bound(intent["previous"]):
        statuses[226] = reference
    else:
        assert current["key"] == complete["key"]
        assert bound(current["readback"])["sampled_at_utc"] >= payload["sampled_at_utc"]


def refresh_delivery226(previous, sample, observer_ref, state, status_clock=None):
    from delivery261 import configuration, registered, source_archive
    import seven_status

    matching = [row for row in sample.get("delivery_resources", [])
                if row["range"] == "226-226" and row["status"] == "observed"]
    if not matching:
        return None
    row, = matching
    reference, publisher, launch = registered(226)
    observed = row["observation"]
    assert observed["delivery_claim"] == reference and observed["invocation_binding_stable"]
    assert row["expected_producer_invocation_id"] == publisher["invocation_id"]
    if configuration((reference, publisher, launch), 226) is None:
        return None
    source = source_archive(bound(publisher["evidence"][0]), 226)
    length = source["identity"]["length"]
    assert length > 0 and state.name == "226" and observer_ref == ref(Path(observer_ref["path"]))
    context = dict(
        roster={226: reference}, out=state.parent, record=funds.put,
        obs=Path(observer_ref["path"]), ref=ref,
        dtval=lambda value: dt.datetime.fromisoformat(value).timestamp(),
    )
    seven_status.refresh(226, previous, sample, context, archive_length=length, status_clock=status_clock)
    return ref(state / "completion.json")


def refresh(epoch, previous, sample, observer_ref, state):
    if epoch == 226 and previous is not None:
        delivery = refresh_delivery226(previous, sample, observer_ref, state)
        if delivery is not None:
            return delivery
    work = placement(epoch, sample)
    if work is None:
        return None
    owner, broker, phase, archive, eta, links, model = work
    key = f"epoch-{epoch}.epoch-status.json"
    state.mkdir(mode=0o700, exist_ok=True)
    completed = state / "completion.json"
    if completed.exists():
        done = bound(ref(completed))
        assert done["authenticated_exact_byte_readback"] and bound(done["intent"])["previous"] == previous
        return ref(completed)
    intent = state / "intent.json"
    if not intent.exists():
        sampled = sample["recorded_at_utc"]
        start = dt.datetime.strptime(owner["ExecMainStartTimestamp"], "%a %Y-%m-%d %H:%M:%S UTC")
        elapsed = (dt.datetime.fromisoformat(sampled) - start.replace(tzinfo=dt.timezone.utc)).total_seconds()
        assert elapsed > 0
        size = 0
        if archive.exists():
            info = archive.lstat()
            assert archive.resolve() == archive and stat.S_ISREG(info.st_mode)
            size = info.st_size
        payload = funds.put(state / "payload.json", dict(
            epoch=epoch, jet_size_bytes=size, elapsed_execution_millis=round(elapsed * 1000),
            estimated_remaining_millis=eta * 1000, sampled_at_utc=sampled, phase=phase))
        funds.put(intent, dict(previous=previous, key=key, owner=owner, broker=broker,
                               evidence=[observer_ref, *links], payload=payload,
                               forecast=model, publication_authorized=False))
    plan = bound(ref(intent))
    assert (plan["previous"], plan["key"], plan["owner"], plan["broker"]) == (previous, key, owner, broker)
    assert props(owner["Id"], FIELDS) == owner
    if broker is not None:
        assert props(broker["Id"], FIELDS) == broker
    listing = aws("list-objects-v2", "--no-paginate", "--prefix", f"epoch-{epoch}.")
    assert not listing["IsTruncated"]
    objects = {row["Key"]: row["ETag"] for row in listing.get("Contents", [])}
    assert set(objects) <= {key}
    current = objects.get(key)
    prior = bound(previous)["etag"] if previous is not None else None
    body = Path(plan["payload"]["path"])
    readback = state / "readback.json"
    if current == prior:
        condition = ["--if-match", prior] if prior is not None else ["--if-none-match", "*"]
        if prior is not None:
            before = state / "before.json"
            if not before.exists():
                response = aws("get-object", "--key", key, "--if-match", prior, str(before))
                assert response["ETag"] == prior
            assert ref(before)["sha256"] == bound(previous)["readback"]["sha256"]
        assert props(owner["Id"], FIELDS) == owner
        current = aws("put-object", "--key", key, *condition, "--content-type",
                      "application/json", "--body", str(body))["ETag"]
    assert current is not None
    if not readback.exists():
        response = aws("get-object", "--key", key, "--if-match", current, str(readback))
        assert response["ETag"] == current
    assert ref(readback)["sha256"] == plan["payload"]["sha256"]
    with readback.open("rb") as stream:
        os.fsync(stream.fileno())
    assert props(owner["Id"], FIELDS) == owner
    return funds.put(completed, dict(authenticated_exact_byte_readback=True, key=key, etag=current,
                                    intent=ref(intent), readback=ref(readback)))


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    correction = sys.argv[1] == "--correct-delivery-226"
    root = Path(sys.argv[2] if correction else sys.argv[1])
    assert root.parent == D and root.name.startswith("horizon-foundation-seven-lane-v")
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if correction:
            from delivery261 import STATE226

            completed = bound(ref(root / "completion.json"))
            fleet = bound(completed["fleet"])
            observer_ref = completed["observer"]
            sample = bound(observer_ref)
            assert fleet["observer_sha256"] == observer_ref["sha256"]
            assert fleet["sampled_at_utc"] == sample["recorded_at_utc"]
            row, = (row for row in fleet["active"] if row["epoch"] == 226)
            assert row["phase"] == "upload-readback" and not row["current_sidecar_eta_valid"]
            state = STATE226 / "phase-status-v1/226"
            clock = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            corrected = refresh_delivery226(completed["statuses"]["226"], sample, observer_ref, state, clock)
            assert corrected is not None
            print(json.dumps(corrected))
            sys.exit(0)
        audit = bound(ref(root / "status-audit.json"))
        fleet = bound(audit["fleet"])
        observer_ref = audit["observer"]
        sample = bound(observer_ref)
        assert fleet["observer_sha256"] == observer_ref["sha256"]
        assert fleet["sampled_at_utc"] == sample["recorded_at_utc"]
        INITIAL.mkdir(mode=0o700, exist_ok=True)
        for epoch in (226, 230):
            row, = (row for row in fleet["active"] if row["epoch"] == epoch)
            registration = registration_for_sample(epoch, sample)
            assert row["launch_receipt"] == str(registration)
            assert row["launch_receipt_sha256"] == ref(registration)["sha256"]
            assert str(epoch) not in audit["statuses"]
            print(json.dumps(refresh(epoch, None, sample, observer_ref, INITIAL / str(epoch))))
