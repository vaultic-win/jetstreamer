import unittest
from pathlib import Path
from unittest.mock import patch

import launch_publish_v4 as publish
import launch_v4_assembly as shared


def owner(unit, invocation, *, cpus="40-43", memory=8 << 30):
    return {
        "Id": unit,
        "ActiveState": "active",
        "InvocationID": invocation,
        "MainPID": "112",
        "ControlGroup": f"/system.slice/{unit}",
        "AllowedCPUs": cpus,
        "MemoryMax": str(memory),
        "MemorySwapMax": "0",
    }


class PublicationPeers(unittest.TestCase):
    def test_exact_active_support_is_charged(self):
        dispatch_212, verify_212, state_212 = publish.CLOSED_CHECKPOINT_PEERS[0]
        _, verify_266, state_266 = publish.CLOSED_CHECKPOINT_PEERS[-1]
        token = publish.TOKEN_CONTROLLER
        rows = {
            dispatch_212: owner(dispatch_212, "1" * 32, cpus="45", memory=1 << 30),
            verify_212: owner(verify_212, "2" * 32),
            verify_266: owner(verify_266, "3" * 32, cpus="32-35", memory=4 << 30),
            token: owner(token, "4" * 32, cpus="9", memory=2560 << 20),
        }
        roster = {
            "recorded_unix_seconds": shared.time.time(),
            "schema": "foundation-active-capacity-census-v1",
            "publication_authorized": False,
            "admission_issued": False,
            "owners": {},
            "periodic_guards": {},
        }
        proofs = {
            str(state_212 / f"dispatch-{'1' * 32}.json"): rows[dispatch_212],
            str(state_212 / "launch.json"): rows[verify_212],
            str(state_266 / "launch.json"): rows[verify_266],
            str(publish.TOKEN_CONTROLLER_LAUNCH): rows[token],
        }
        with patch.object(publish, "running", return_value=rows.copy()):
            active, bindings, delayed = publish.checkpoint_peers(None)
        self.assertEqual(active, rows)
        self.assertEqual(delayed, {})
        with (
            patch.object(shared, "reference", side_effect=lambda path: {"path": str(path)}),
            patch.object(shared, "bound", side_effect=lambda ref: {
                "owner": proofs[ref["path"]], "publication_authorized": False,
            }),
        ):
            _, _, supplements, disk, ram = shared.live_scope(roster, bindings, owners=active)
            self.assertEqual(disk, 256 << 20)
            self.assertEqual(ram, 15872 << 20)
            self.assertEqual(set(supplements), set(rows))
            active[verify_212] = active[verify_212] | {"InvocationID": "a" * 32}
            with self.assertRaises(AssertionError):
                shared.live_scope(roster, bindings, owners=active)

    def test_only_pid_zero_auto_restart_without_scope_is_delayed(self):
        dispatcher, _, _ = publish.CLOSED_CHECKPOINT_PEERS[0]
        raw = owner(dispatcher, "1" * 32) | {"ActiveState": "activating", "MainPID": "0", "ControlGroup": ""}
        stopped = {key: raw[key] for key in ("ActiveState", "MainPID", "ControlGroup", "InvocationID")}
        delayed = stopped | {"SubState": "auto-restart", "ControlPID": "0", "Job": ""}
        with (
            patch.object(publish, "running", side_effect=lambda: {dispatcher: raw.copy()}),
            patch.object(publish, "props", return_value=delayed.copy()) as props,
            patch.object(Path, "exists", return_value=False),
        ):
            peers, bindings, observed = publish.checkpoint_peers(None)
            self.assertNotIn(dispatcher, peers)
            self.assertNotIn(dispatcher, bindings)
            self.assertEqual(observed, {dispatcher: delayed})
            props.return_value["Job"] = "24"
            peers, bindings, observed = publish.checkpoint_peers(None)
            self.assertIn(dispatcher, peers)
            self.assertIn(dispatcher, bindings)
            self.assertFalse(observed)

    def test_ready_census_flag_requires_the_exact_compiled_native_source(self):
        release = {"build_drain": {"path": "/example/verified-build-drain.json"}}
        build = {"build": {"path": "/example/build.json"}}
        with patch.object(publish, "bound", side_effect=[build, {"compiled_sources": {}}]):
            self.assertEqual(publish.native_census_flag(release), "--active-census")
        with patch.object(publish, "bound", side_effect=[build, {
            "compiled_sources": {publish.READY_226_SOURCE: publish.READY_226_SHA},
        }]):
            self.assertEqual(publish.native_census_flag(release), "--active-census-ready-226")


if __name__ == "__main__":
    unittest.main()
