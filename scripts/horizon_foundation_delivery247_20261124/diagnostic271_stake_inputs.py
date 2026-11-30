"""Bind the bounded epoch 271 stake input trace to the existing diagnostic census."""

import importlib.util
from pathlib import Path
import re

import diagnostic271_europe

spec = importlib.util.spec_from_file_location(
    "epoch271_stake_inputs_observer", diagnostic271_europe.__file__
)
def independent_observer():
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


observer = independent_observer()
observer.UNIT = "horizon-perf-epoch271-stake-inputs@v307.service"
observer.PACKAGE = Path("/var/lib/jetstreamer/horizon271-stake-input-replay-v307")
observer.RUN_ROOT = Path(
    "/home/ubuntu/.jetstreamer-private/qualification-271-stake-inputs-v307"
)
observer.REGISTRATION = observer.PACKAGE / "cadence-registration.json"

UNIT = observer.UNIT
PACKAGE = observer.PACKAGE
RUN_ROOT = observer.RUN_ROOT
priority = independent_observer()
priority.UNIT = "horizon-qualify-271-priority-capitalization-v1.service"
priority.PACKAGE = Path("/var/lib/jetstreamer/horizon271-priority-capitalization-replay-v1")
priority.RUN_ROOT = Path(
    "/home/ubuntu/.jetstreamer-private/qualification-271-priority-capitalization-v1"
)
priority.REGISTRATION = priority.PACKAGE / "cadence-registration-v2.json"

budget = independent_observer()
budget.UNIT = "horizon-perf-epoch271-priority-reward-budget@v1.service"
budget.PACKAGE = Path("/var/lib/jetstreamer/horizon271-priority-reward-budget-replay-v1")
budget.RUN_ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-271-priority-reward-budget-v1")
budget.REGISTRATION = budget.PACKAGE / "cadence-registration-v2.json"

runtime_comparison = independent_observer()
runtime_comparison.UNIT = "horizon-perf-epoch271-v1814@v1.service"
runtime_comparison.PACKAGE = Path("/var/lib/jetstreamer/horizon271-v1814-runtime-v1")
runtime_comparison.RUN_ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-271-v1814-v1")
runtime_comparison.REGISTRATION = runtime_comparison.PACKAGE / "cadence-registration-v2.json"

runtime_streaming = independent_observer()
runtime_streaming.UNIT = "horizon-perf-epoch271-v1814@v2.service"
runtime_streaming.PACKAGE = Path("/var/lib/jetstreamer/horizon271-v1814-runtime-v2")
runtime_streaming.RUN_ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-271-v1814-v2")
runtime_streaming.REGISTRATION = runtime_streaming.PACKAGE / "cadence-registration-v2.json"

runtime_tail = independent_observer()
runtime_tail.UNIT = "horizon-perf-epoch271-v1814@tail-v1.service"
runtime_tail.PACKAGE = Path("/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v1")
runtime_tail.RUN_ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v1")
runtime_tail.REGISTRATION = runtime_tail.PACKAGE / "cadence-registration-v2.json"

runtime_tail_retry = independent_observer()
runtime_tail_retry.UNIT = "horizon-perf-epoch271-v1814@tail-v2.service"
runtime_tail_retry.PACKAGE = Path("/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v2")
runtime_tail_retry.RUN_ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v2")
runtime_tail_retry.REGISTRATION = runtime_tail_retry.PACKAGE / "cadence-registration-v2.json"

runtime_tail_codec = independent_observer()
runtime_tail_codec.UNIT = "horizon-perf-epoch271-v1814@tail-v3.service"
runtime_tail_codec.PACKAGE = Path("/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v3")
runtime_tail_codec.RUN_ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v3")
runtime_tail_codec.REGISTRATION = runtime_tail_codec.PACKAGE / "cadence-registration-v2.json"


def tail_receipt(scope):
    if not scope.REGISTRATION.is_file():
        return None
    binding = scope.ref(scope.REGISTRATION)
    row = scope.bound(binding)
    assert row["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
    assert row["epoch"] == 271 and row["unit"] == scope.UNIT
    assert row["kind"] == "epoch271-private-verification-tail" and row["launched"] and row["entry_replay_requested"]
    assert row["canonical_epoch_publication_authorized"] is False
    assert row["run_root"] == str(scope.RUN_ROOT)
    assert (row["bootstrap_slot"], row["last_epoch_slot"], row["terminal_slot"]) == (117070995, 117503999, 117515824)
    assert re.fullmatch("[0-9a-f]{32}", row["invocation_id"]) and row["main_pid"] > 0
    return binding, row


def original_tail_receipt():
    return tail_receipt(runtime_tail)


def retry_tail_receipt():
    return tail_receipt(runtime_tail_retry)


def codec_tail_receipt():
    return tail_receipt(runtime_tail_codec)


runtime_tail.receipt = original_tail_receipt
runtime_tail_retry.receipt = retry_tail_receipt
runtime_tail_codec.receipt = codec_tail_receipt

def configuration():
    return (
        observer.configuration() + priority.configuration() + budget.configuration()
        + runtime_comparison.configuration() + runtime_streaming.configuration()
        + runtime_tail.configuration() + runtime_tail_retry.configuration() + runtime_tail_codec.configuration()
    )


def owns(row):
    return (
        observer.owns(row) or priority.owns(row) or budget.owns(row)
        or runtime_comparison.owns(row) or runtime_streaming.owns(row)
        or runtime_tail.owns(row) or runtime_tail_retry.owns(row) or runtime_tail_codec.owns(row)
    )


def gate(plan):
    observer.gate(plan)
    if observer.REGISTRATION.is_file() and not (PACKAGE / "terminal.json").is_file():
        plan["gates"]["271"]["next_action"] = (
            "Capture the stake reward inputs at slot 117072004 and reproduce the "
            "native reward maps before testing the canonical payout scale."
        )

    priority.gate(plan)
    if priority.REGISTRATION.is_file() and not (priority.PACKAGE / "terminal.json").is_file():
        plan["gates"]["271"]["next_action"] = (
            "Compare tracked and scanned capitalization at the independently voted parent Bank."
        )

    budget.gate(plan)
    if budget.REGISTRATION.is_file() and not (budget.PACKAGE / "terminal.json").is_file():
        plan["gates"]["271"]["next_action"] = (
            "Check the recovered payout budget against the signed child Bank hash and the next hourly checkpoint."
        )

    for comparison in (runtime_comparison, runtime_streaming):
        comparison.gate(plan)
        if comparison.REGISTRATION.is_file() and not (comparison.PACKAGE / "terminal.json").is_file():
            plan["gates"]["271"]["next_action"] = (
                "Check the three native v1.8.14 feature activations against the signed child Bank "
                "and the authenticated hourly accounts checkpoint."
            )
    for tail in (runtime_tail, runtime_tail_retry, runtime_tail_codec):
        tail.gate(plan)
        if tail.receipt() is not None and not (tail.PACKAGE / "terminal.json").is_file():
            plan["gates"]["271"]["next_action"] = (
                "Verify the full private replay through slot 117515824 before extracting epoch 271."
            )
