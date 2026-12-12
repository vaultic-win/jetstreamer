"""Offline source checks. No Replay or service process is started."""
from pathlib import Path
import json
import re
import runpy
import subprocess
import tomllib
import unittest

from cryptography.exceptions import InvalidSignature

HERE = Path(__file__).resolve().parent
P, D, A = [runpy.run_path(str(HERE/name)) for name in ("prepare.py", "diagnose.py", "forward_review.py")]
REPO, FIX = P["REPO"], D["FIXTURES"]


class Source(unittest.TestCase):
    def test_exact_journal_and_all_signatures(self):
        report = D["diagnosis"]()
        self.assertEqual(report, json.loads((HERE/"sixth-source-fixture.json").read_bytes()))
        self.assertEqual(report["prior_observed_bank"]["observed_hash"], "7NDLPp5zZ4He23UEmFYivFb5Ke5iYyzjJ9NNuxukjZGW")
        for v, slot, count, matches in zip(report["signed_votes"]["98989676"][-2:],
                                           [98989674,98989675],[170,42],[True,False],strict=True):
            self.assertEqual((v["slot"],v["distinct_accounts"],v["count"],v["matches_runtime"]),
                             (slot,count,count,matches))
        self.assertEqual(sum(row["signatures"] for row in report["blocks"].values()),3311)
        self.assertFalse(report["native_cause_proven"])

    def test_mutated_signed_wire_is_rejected(self):
        for name in ("98989675-tx469","98989676-tx0","98990184-tx330","98993067-tx138"):
            w = (FIX/f"epoch229-{name}.bin").read_bytes()
            D["decode"](w)
            for bad in (b"\x81\x00"+w[1:], w[:-1], w+b"\x00", w[:1]+bytes([w[1]^1])+w[2:],
                        w[:-1]+bytes([w[-1]^1])):
                with self.assertRaises((InvalidSignature,ValueError)):
                    D["decode"](bad)

    def test_targeted_coverage_and_no_promotion(self):
        doc = A["audit"]()
        self.assertEqual(doc,json.loads((HERE/"forward-review.json").read_bytes()))
        self.assertEqual(doc["remaining_positions"],4429)
        self.assertEqual(doc["remaining_blocks"],4149)
        self.assertEqual(doc["skipped"],280)
        self.assertEqual(len(doc["targets"]),34)
        self.assertEqual(doc["full_block_transactions"],19636)
        self.assertEqual([len(row["called_writable"]) for row in doc["targets"]],[1]+[0]*33)
        self.assertFalse(doc["all_scheduled_transactions_reviewed"])
        self.assertFalse(doc["generalized_policy_qualified"])

    def test_exact_registry_preservation(self):
        old = P["git"]("show", A["SOURCE"]+":"+A["REGISTRY"]).decode()
        new = (REPO/A["REGISTRY"]).read_text()
        delta = re.sub(r'(?m)^ *(?:#\[cfg.*98989675.*|pub const .*98989675.*|\(SLOT_98989675.*)\n','',new)
        self.assertEqual(delta.replace("\n\n\n","\n\n"),old)
        self.assertIn('(SLOT_98989675, WIRE_98989675, 3)',new)
        self.assertNotIn('98989676',new)

    def test_manifest_closure(self):
        w,p=P["recipe_inputs"]()
        features = tomllib.loads((REPO/"jetstreamer-node/Cargo.toml").read_text())["features"]
        seen=set()
        def expand(k):
            if k not in seen and k in features:
                seen.add(k)
                for dep in features[k]:
                    expand(dep)
        expand(p["feature"])
        self.assertEqual(seen,set(p["resolved_features"]))
        self.assertEqual(len(seen),8)
        depot=REPO/"historical-runtime/v1_6_20"
        self.assertEqual(tomllib.loads((depot/"worker/Cargo.toml").read_text())["features"][w["feature"]],
                         [P["PREVIOUS"],"solana-program/epoch229-bank-98989675",
                          "solana-runtime/epoch229-bank-98989675-trace"])
        for name in ("runtime", "program"):
            cargo = depot/f"vendor/solana-{name}-1.6.20/Cargo.toml"
            key = "epoch229-bank-98989675" + ("-trace" if name=="runtime" else "")
            self.assertEqual(tomllib.loads(cargo.read_text())["features"][key],[key.replace("98989675","98989414")])

    def test_all_donor_vectors_and_features(self):
        w,p=P["recipe_inputs"]()
        for name,recipe in (("worker",w),("parent",p)):
            actual = D["U"].parent/f"horizon229-98994104-bank98989414-{name}-build-dec12-v1/controls/recipe.json"
            old = json.loads(actual.read_bytes())
            self.assertEqual(old, json.loads((HERE.parent/f"epoch229_98989414_{name}/recipe.json").read_bytes()))
            mapped = [[old["feature"] if v==recipe["feature"] else v for v in a] for a in recipe["argv"]]
            order = [mapped.index(a) for a in old["argv"]]
            self.assertEqual(order,sorted(set(order)))
            self.assertEqual(old["toolchain"],recipe["toolchain"])
            self.assertEqual(old["environment"],recipe["environment"])
        self.assertEqual((len(w["argv"]),w["test_count"]), (26,25))
        self.assertEqual(w["command_scopes"][:4],["runtime-library-test"]*4)
        self.assertEqual(w["command_scopes"][4:8],["predecessor-nonselection"]*4)
        self.assertEqual(w["production_source_restored_before_command_index"],4)
        self.assertEqual(w["artifact_contract"]["candidate_command_index"],8)
        self.assertEqual(w["artifact_contract"]["stdio_command_index"],25)
        self.assertEqual(w["argv"][8][1],"build")
        self.assertEqual(w["argv"][7][w["argv"][7].index("--features")+1],P["PREVIOUS"])
        self.assertEqual(list(p["late_bound_environment"]),["JETSTREAMER_EPOCH229_98989675_WORKER_SHA256"])

    def test_source_ledger(self):
        w,p = P["ledgers"]()
        self.assertEqual(len(w),291)
        self.assertEqual(len(p["parent_sources"]),765)
        for n in ("98989675-tx469","98989676-tx0","98990184-tx330","98993067-tx138"):
            file = FIX/f"epoch229-{n}.bin"
            self.assertEqual(next(r["sha256"] for r in w if r["file"]==str(file.relative_to(REPO))),
                             D["digest"](file.read_bytes()))

    def test_sequential_proofs_and_original_worker_rejection(self):
        full=P["consumer_sources"]("/var/lib/jetstreamer/example/jetstreamer-node",
                                   "/var/lib/jetstreamer/example/sample-worker","1"*64)
        src=full["hourly229_sixth_causal.rs"]
        offsets=[src.index("let "+v+" =") for v in ("executable","later","third","fourth","fifth","sixth")]
        self.assertEqual(offsets, sorted(offsets))
        self.assertIn("for prior in [&differential, &later, &third, &fourth, &fifth]",src)
        self.assertIn("sixth_closure::check",src)
        self.assertIn("fifth_closure::check",src)
        self.assertNotIn(P["OLD_ROOT"],src)
        self.assertIn(P["ROOT"],src)
        p=json.loads((D["U"]/"profile.json").read_bytes())
        with self.assertRaises(AssertionError):
            P["bindings"](p["worker_compiler_drain"],p["compiler_drain"],Path(P["PREVIOUS_NODE"]))

    def test_parser(self):
        src=P["consumer_sources"]("/var/lib/jetstreamer/example/jetstreamer-node",
                                   "/var/lib/jetstreamer/example/sample-worker","1"*64)
        files=list(HERE.glob("*.rs"))
        files += [REPO/p for p in P["git"]("diff","--name-only",P["SOURCE"]+"^",P["SOURCE"]).decode().splitlines()
                  if p.endswith(".rs")]
        for body,edition in [(f.read_text(),"2018" if "historical-runtime" in str(f) else "2024") for f in files]+[
                (src["hourly229_sixth_causal.rs"],"2024")]:
            subprocess.run(["/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt",
                            "--edition",edition,"--emit","stdout","--config","skip_children=true"],
                           input=body.encode(),stdout=subprocess.DEVNULL,check=True)


if __name__ == "__main__":
    unittest.main()
