"""Bind the guarded epoch 260 producer to Foundation's existing cadence."""

from pathlib import Path

from ordinary249.delivery248 import V, bound
from full_replay_observer import configured_replay, registration_evidence, replay_gate, verify_replay_sample


UNIT = "horizon-qualify-260-singleton-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-260-singleton-v1")
STATE = V / "horizon260-full-replay-runtime-v1"
REGISTRATION = STATE / "cadence-registration.json"
PROFILE = STATE / "profile.json"
PROFILE_SHA = "00834c84f1b7bd2c20a2dc5ebd74a20626921a45e63438170adcbef8153c9193"


def evidence():
    receipt, profile, _, _, _, sources = registration_evidence(260, UNIT, ROOT, REGISTRATION, PROFILE, PROFILE_SHA)
    return receipt, profile, bound(profile["inputs"]), sources


def config():
    return configured_replay(260, UNIT, ROOT, REGISTRATION, evidence)


def verify_replays(observed, configured):
    verify_replay_sample(UNIT, observed, configured)


def gate(plan, configured):
    replay_gate(260, UNIT, REGISTRATION, evidence, plan, configured)
