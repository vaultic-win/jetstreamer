"""Observe the guarded epoch 263 cohort using Foundation's replay cadence."""

from pathlib import Path

from ordinary249.delivery248 import V, bound
from replay252 import sealed
from full_replay_observer import configured_replay, registration_evidence, replay_gate, verify_replay_sample

EPOCH = 263
UNIT = "horizon-qualify-263-singleton-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-263-singleton-v1")
STATE = V / "horizon263-full-static-replay-v1"
REGISTRATION = STATE / "cadence-registration.json"
PROFILE = STATE / "profile.json"
PROFILE_SHA = "82ce07ec31ac405d9b0f04ea28f21f1058a5dbe13fc8bc461bd04e6166c677e2"
NAMESPACE_SHA = "c7daaeef6a69853911dbad915a635f573b57f674e4bdeb9d8832accb79fbc871"


def evidence():
    receipt, profile, admission, fit, guard, sources = registration_evidence(
        EPOCH, UNIT, ROOT, REGISTRATION, PROFILE, PROFILE_SHA)
    namespace = sealed(STATE / "namespace.json", NAMESPACE_SHA)
    assert admission["namespace"] == namespace
    assert bound(namespace)["profile"] == sources[1]
    assert fit["full_replay_quote"]["bootstrap_restore"] == profile["bootstrap_restore"]
    assert fit["full_replay_quote"]["whole_tree_bytes"] == profile["maximum_root_physical_bytes"]
    assert receipt["worker"] == profile["worker"]
    assert guard["minimum_free_bytes"] == admission["guard_minimum_free_bytes"]
    inputs = dict(replay_node=profile["replay_node"], worker=profile["worker"])
    return receipt, profile, inputs, sources


def config():
    return configured_replay(EPOCH, UNIT, ROOT, REGISTRATION, evidence)


def verify_replays(observed, configured):
    verify_replay_sample(UNIT, observed, configured)


def gate(plan, configured):
    replay_gate(EPOCH, UNIT, REGISTRATION, evidence, plan, configured)
