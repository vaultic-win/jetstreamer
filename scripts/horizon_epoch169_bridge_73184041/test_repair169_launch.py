"""Synthetic release, mount-argv and cadence tests for the short repair."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import repair169_cadence as cadence
import repair169_launch as launch


class ShortRepair(unittest.TestCase):
    def native_argv(self):
        return [
            "/usr/bin/systemd-run", f"--unit={launch.UNIT}", f"--property=OnSuccess={launch.CLOSE}",
            f"--property=ReadWritePaths={launch.PRIVATE_ROOT}",
            f"--property=MountImages={launch.SCRATCH}:{launch.GOAL / 'scratch'}:rw,nosuid,nodev,exec",
            "--", str(launch.ALIAS / "admission"), "hold", "a" * 64,
        ]

    def test_mount_transport_preserves_held_argv_and_rejects_foreign_targets(self):
        template = self.native_argv()
        rebuilt = launch.project_argv(template, "run-short.mount")
        self.assertIn(f"--property=BindPaths={launch.MOUNT}:{launch.GOAL / 'scratch'}:norbind", rebuilt)
        self.assertIn("--property=BindsTo=run-short.mount", rebuilt)
        self.assertNotIn(template[4], rebuilt)
        self.assertEqual(rebuilt[-6:], ["--", "/usr/bin/env", "--", *template[-3:]])
        for index, substitute in ((1, "--unit=old.service"),
                                  (2, "--property=OnSuccess=unrelated.service"),
                                  (3, "--property=ReadWritePaths=/home/sol"),
                                  (4, "--property=MountImages=foreign"),
                                  (6, "/run/old-admission")):
            with self.subTest(index=index):
                wrong = template.copy()
                wrong[index] = substitute
                with self.assertRaises(ValueError):
                    launch.project_argv(wrong, "run-short.mount")

    def test_accepted_writer_and_provider_name_the_same_native_operator(self):
        operator = {"path": "/private/short-admission", "sha256": "a" * 64}
        with TemporaryDirectory() as root:
            files = [Path(root) / name for name in ("provider.py", "writer.py")]
            for path in files:
                path.write_text("OPERATOR = " + repr(operator) + "\n")
            ready = {
                "package": {"path": str(Path(root) / "deployment-seal-receipt.json")},
                launch.KEY: launch.reference(files[1]),
            }
            active = {
                "ready": "ready-pin", "producer_mutations": False,
                "new": {"program": str(Path(root) / "status_cycle.py")},
            }
            with patch.object(launch, "read", side_effect=[active, ready]), \
                 patch.object(launch.deployed, "sealed_member", side_effect=files):
                launch.enrolled({"path": str(files[0])}, {"path": "active-pin"}, operator)

            files[1].write_text("OPERATOR = {}\n")
            ready[launch.KEY] = launch.reference(files[1])
            with patch.object(launch, "read", side_effect=[active, ready]), \
                 patch.object(launch.deployed, "sealed_member", side_effect=files):
                with self.assertRaises(ValueError):
                    launch.enrolled({"path": str(files[0])}, {"path": "active-pin"}, operator)

    def test_cadence_adds_only_the_exact_repair_and_retains_old_booking(self):
        old = {"phase": "awaiting-terminal", "booking": {"sha256": "b" * 64}}
        fleet = {
            "current_private169_bridge": old, "epochs": [{"epoch": 169, "inventory_state": "missing"}],
            "actual_active_private_diagnostics": [], "actual_active_bootstraps": [],
            "actual_executing_replays": [], "active_private_diagnostic_count": 0, "active_producer_count": 0,
        }
        row = {
            "unit": cadence.UNIT, "phase": "replaying", "native_unit": {"Id": cadence.UNIT},
            "actor": {"producer_pid": 417}, "invocation": "a" * 32, "observer_config": {},
            "worker_count": 1, "transaction_replay_claimed": True, "progress": {"slot": 73_231_699},
        }
        cadence.install(fleet, row)
        self.assertEqual(fleet["current_private169_bridge"], old)
        self.assertEqual(fleet["active_producer_count"], 1)
        self.assertEqual(cadence.census_owner(row)["actor"], row["actor"])
        prior = cadence.prior_fleet(fleet)
        self.assertEqual(prior["current_private169_bridge"], old)
        self.assertEqual(prior["actual_active_private_diagnostics"], [])
        self.assertEqual(prior["active_producer_count"], 0)
        with self.assertRaises(ValueError):
            cadence.install(fleet, row)

    def drive_release(self, fits):
        journal = []
        fleet = {"path": "/private/current-fleet", "sha256": "a" * 64}
        iid = "b" * 32

        def run(*argv, **kw):
            journal.append(("native", argv))
            return json.dumps({"proof": "one grant"})

        def save(path, value):
            journal.append(("save", path.name))
            return {"path": str(path), "sha256": "c" * 64}

        def install(path, raw, mode):
            journal.append(("install", path.name, raw, mode))
            return {"path": str(path), "sha256": "d" * 64}

        def quote_held():
            journal.append(("quote",))
            return dict(fits=fits, fleet=fleet, held_invocation=iid)

        with TemporaryDirectory() as work:
            root = Path(work)
            guard = {"path": "/private/guard", "sha256": "e" * 64}
            with patch.multiple(
                launch.bridge, cmd=run, save=save, install=install,
                systemd=lambda unit, *_: dict(InvocationID=iid, ActiveState="active"),
                wait_held=lambda *, unit: (iid, 901) if unit == launch.UNIT else self.fail(unit),
                guard_start=lambda *_, **kw: journal.append(("guard", kw["unit"], kw["state"])),
                capture_guard=lambda *_, **kw: (
                    {"path": "/private/sample", "sha256": "f" * 64}, {"minimum_free_bytes": 1}
                ),
            ):
                def invoke():
                    launch.bridge.start_and_release(
                        ["fixture-held"], {}, {"sha256": "0"}, {"sha256": "1"},
                        fleet, {}, ("/private/short-admission", guard),
                        state=root, unit=launch.UNIT, quote_held=quote_held,
                    )
                if fits:
                    invoke()
                else:
                    with self.assertRaises(ValueError):
                        invoke()
        return journal, iid

    def test_release_order_and_nonfitting_guarded_turnover(self):
        ok, iid = self.drive_release(True)
        self.assertLess(ok.index(("quote",)), next(i for i, entry in enumerate(ok)
                                                  if entry[0] == "install" and entry[1] == "allow"))
        self.assertEqual(ok[-1], ("install", "allow", iid.encode(), 0o444))
        refused, _ = self.drive_release(False)
        self.assertTrue(any(event == ("native", ("/usr/bin/systemctl", "stop", launch.UNIT))
                            for event in refused))
        self.assertFalse(any(event[0] == "install" for event in refused))
        self.assertIn(("save", "LAUNCH_FAILURE.json"), refused)


if __name__ == "__main__":
    unittest.main()
