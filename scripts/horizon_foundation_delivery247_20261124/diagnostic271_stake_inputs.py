"""Bind the bounded epoch 271 stake input trace to the existing diagnostic census."""

import importlib.util
from pathlib import Path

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


def configuration():
    return (
        observer.configuration() + priority.configuration() + budget.configuration()
        + runtime_comparison.configuration()
    )


def owns(row):
    return (
        observer.owns(row) or priority.owns(row) or budget.owns(row)
        or runtime_comparison.owns(row)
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

    runtime_comparison.gate(plan)
    if runtime_comparison.REGISTRATION.is_file() and not (runtime_comparison.PACKAGE / "terminal.json").is_file():
        plan["gates"]["271"]["next_action"] = (
            "Check the three native v1.8.14 feature activations against the signed child Bank "
            "and the authenticated hourly accounts checkpoint."
        )
