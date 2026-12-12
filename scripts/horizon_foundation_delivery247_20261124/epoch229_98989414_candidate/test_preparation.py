"""Metadata checks only. A rendered test module never stands in for an actual replay."""
import json
import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / "prepare.py"))


class Preparation(unittest.TestCase):
    def test_worker_commands_preserve_donors_and_executable_identity(self):
        worker, parent = P["recipe_inputs"]()
        donors = json.loads((HERE.parent / "epoch229_98994104_worker/recipe.json").read_bytes())
        previous = P["PREVIOUS"]
        successor = P["FEATURE"]
        mapped = [[previous if v == successor else v for v in a] for a in worker["argv"]]
        indices = [mapped.index(a) for a in donors["argv"]]
        self.assertEqual(indices, sorted(indices))
        self.assertEqual((len(mapped), worker["test_count"]), (21, 20))
        self.assertEqual(worker["command_scopes"][:3], ["runtime-library-test"] * 3)
        self.assertEqual(worker["production_source_restored_before_command_index"], 3)
        self.assertEqual(worker["artifact_contract"]["candidate_command_index"], 6)
        self.assertEqual(worker["artifact_contract"]["stdio_command_index"], 20)
        self.assertEqual(worker["argv"][6][1], "build")
        self.assertIn("prior_retained_feature_does_not_select_later_signed_transaction",
                      " ".join(worker["argv"][5]))
        self.assertIn(previous, worker["argv"][5])
        self.assertEqual(parent["post_build"]["capability_schema"], P["CAPABILITY"])
        self.assertEqual(list(parent["late_bound_environment"]), ["JETSTREAMER_EPOCH229_98989414_WORKER_SHA256"])
        self.assertEqual(parent["resolved_features"][-1], successor + "-qualification")
        self.assertTrue(all(successor + "-qualification" in a for a in parent["argv"]))

    def test_source_ledger_includes_both_original_signed_wires(self):
        worker, parent = P["ledgers"]()
        ledger = {r["file"]: r for r in worker}
        self.assertEqual(len(ledger), 287)
        for name, sha in [("98989414-tx97", "70096c28ed5b6a891619aa3e786f86af0c90309da6a057d8a2f47c694029c99d"),
                          ("98989415-tx342", "7e986047b403b15cb6f9afbe8e31f19654eb2e87b1fb324cdcf5f9b84aea8a49")]:
            self.assertEqual(ledger[f"historical-runtime/fixtures/epoch229-{name}.bin"]["sha256"], sha)
        self.assertIn("jetstreamer-node/src/called_program_demotion/epoch229_cold_98979572.rs",
                      {r["file"] for r in parent["parent_sources"]})

    def test_rendered_collector_calls_every_discriminator_before_success(self):
        # Synthetic paths/digest solely exercise source generation. Production calls bindings() first.
        sources = P["consumer_sources"]("/var/lib/jetstreamer/example/jetstreamer-node",
                                         "/var/lib/jetstreamer/example/sample-worker", "1" * 64)
        root = sources["hourly229_fifth_causal.rs"]
        self.assertNotIn(P["OLD_ROOT"], root)
        self.assertNotIn(P["OLD_WORKER"], root)
        self.assertIn(P["ROOT"], root)
        calls = [root.index("let " + v + " =") for v in ("executable", "later", "third", "fourth", "fifth")]
        self.assertEqual(calls, sorted(calls))
        self.assertIn("for prior in [&differential, &later, &third, &fourth]", root)
        self.assertIn('differential["fifth_causal_discriminator"] = fifth;', root)
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp)
            for name, value in sources.items():
                (stage / name).write_text(value)
            for file in stage.glob("*.rs"):
                subprocess.run(["/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt", "--edition", "2024", "--emit", "stdout",
                                "--config", "skip_children=true", file],
                               stdout=subprocess.DEVNULL, check=True)

    def test_prior_actual_receipts_cannot_supply_new_worker(self):
        base = Path("/var/lib/jetstreamer")
        paths = [base / "horizon229-98994104-worker-build-dec12-v1/worker-drain.json",
                 base / "horizon229-98994104-parent-build-dec12-v1/verified-drain.json"]
        refs = [dict(path=str(p), sha256=P["checksum"](p)) for p in paths]
        with self.assertRaises(AssertionError):
            P["bindings"](*refs, Path(P["PREVIOUS_NODE"]))


if __name__ == "__main__":
    unittest.main()
