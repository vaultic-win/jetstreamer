"""Bind the closed twelfth epoch 169 gate to the terminal peer that changed its roster."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
from types import SimpleNamespace


RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
ROOT = RUNTIME / "epoch169-from-73361960-20261130-v1"
OPERATOR = ROOT / "operator-48-v1"
OPERATOR_SHA256 = "951749b9577458b6d4f8e242a3c5d991ef845c52073264c713b2a124184076bf"
CLOSURE_SHA256 = "8ac9bd735c39fa9bcdfc39f55c2cbe27a7362c8f9ec5e3d4dc5863d66c89e3b2"
PEER170 = RUNTIME / "epoch170-from-73820715-ram-20261130-v1"
PEER_UNIT = "horizon-qualify-170-from-73820715-ram-20261130-v1.service"
PEER_INVOCATION = "8386ffa92d41408b9d2ffd2f3f97e073"
CUSTODY_SHA256 = "4a870c5cf110eb4a59c86ba4521ae93a5a0574dc532ff558b355046e0e899425"
DRAIN_SHA256 = "acb7c4e2f5791f163fd13fb226375011cf7e11c5ac488e6cab6347075dc812bd"


def verified_predecessors():
    receipt = OPERATOR / "deployment-seal-receipt.json"
    raw = receipt.read_bytes()
    if receipt.resolve(strict=True) != receipt or sha256(raw).hexdigest() != OPERATOR_SHA256:
        raise ValueError("Different twelfth 169 operator deployment")
    for member in json.loads(raw)["members"]:
        path = OPERATOR / member["name"]
        if path.resolve(strict=True) != path or sha256(path.read_bytes()).hexdigest() != member["sha256"]:
            raise ValueError(f"Changed twelfth 169 operator member {path.name}")

    status = SimpleNamespace(**runpy.run_path(str(OPERATOR / "status169.py")))
    layout = status.api()
    closure, closure_ref = layout.pinned(ROOT / "split-v1/UNRELEASED_GUARD_CLOSURE.json")
    layout.need(closure_ref["sha256"] == CLOSURE_SHA256, "Different twelfth 169 no-grant closure")
    recheck = runpy.run_path(str(OPERATOR / "held169_outcome.py"))["close"]
    layout.need(recheck(layout, status, closure["held"], closure["lease"],
                        closure["enrollment"], closure["pid1"]) == closure_ref,
                "The original 169 gate, guard or retained image changed")
    refusal = layout.bound(closure["reason"])
    layout.need(refusal["error_type"] == "ValueError" and refusal["error"] == "unregistered epoch 170 gap"
                and refusal["observed_postguard"] is None and closure["observed_postguard"] is None,
                "The original 169 refusal was not the terminal 170 roster change")

    custody, custody_ref = layout.pinned(PEER170 / "HOURLY_TERMINAL_AND_CUSTODY.json")
    drain, drain_ref = layout.pinned(PEER170 / "HOURLY_GUARD_DRAIN.json")
    layout.need(custody_ref["sha256"] == CUSTODY_SHA256 and drain_ref["sha256"] == DRAIN_SHA256
                and drain["custody"] == custody_ref and drain["bindings"] == custody["bindings"]
                and custody["bindings"]["invocation"] == PEER_INVOCATION
                and custody["actual_terminal"]["slot"] == 73_827_564
                and custody["actual_terminal"]["slot_complete"]
                and drain["producer_drained"] and drain["guard_drained"]
                and not drain["resource_credit_bytes"], "Different ninth 170 custody or drain")
    event = custody["native_producer"]["producer"]
    prestart = layout.bound(closure["prestart"])
    fleet = layout.bound(prestart["fleet"])
    peers = [row["unit"] for row in fleet["actual_active_private_diagnostics"] if row["epoch"] == 170]
    layout.need(len(peers) == 1 and peers[0]["Id"] == event["UNIT"] == PEER_UNIT
                and peers[0]["InvocationID"] == event["INVOCATION_ID"] == PEER_INVOCATION
                and peers[0]["ActiveState"] == "active"
                and prestart["recorded_unix"] * 1_000_000 < int(event["__REALTIME_TIMESTAMP"])
                < int(closure["pid1"]["__REALTIME_TIMESTAMP"]), "Expected 170 to exit during the held 169 admission")
    return {
        "failed_attempt": closure_ref,
        "prior_fleet": prestart["fleet"],
        "peer_terminal_custody": custody_ref,
        "peer_guard_drain": drain_ref,
        "resource_credit_bytes": 0,
        "replay_launch_authorized": False,
    }


if __name__ == "__main__":
    print(json.dumps(verified_predecessors(), sort_keys=True))
