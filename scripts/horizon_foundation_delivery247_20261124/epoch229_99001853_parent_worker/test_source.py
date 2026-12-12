"""Pure source checks plus opt-in read-only tests over the named closed JSON set."""
from copy import deepcopy
from pathlib import Path
import runpy
import sys
import unittest
from cryptography.exceptions import InvalidSignature

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE / "check_closed.py"))
M = C["code"]
ROOT = M["ROOT"]
local = M["local"]
APPROVED = "--closed" in sys.argv
if APPROVED:
    sys.argv.remove("--closed")


def source_blobs():
    bridge = local("bridge.json")["paths"]
    files = local("worker-sources.json") + local("parent-sources.json")["parent_sources"]
    return {name: (ROOT / bridge.get(name, {}).get("published", name)).read_bytes()
            for name in {x["file"] for x in files}}


class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blobs = source_blobs()

    def test_candidate_files(self):
        self.assertEqual(len(self.blobs), 1014)
        for r in local("worker-sources.json") + local("parent-sources.json")["parent_sources"]:
            raw = self.blobs[r["file"]]
            self.assertEqual(len(raw), r["bytes"])
            self.assertEqual(M["sha"](raw), r["sha256"], r["file"])
        M["check_features"](self.blobs)

    def test_feature_must_extend_the_sixth_worker(self):
        path = M["H"] + "/worker/Cargo.toml"
        changed = self.blobs[path].replace(M["OLD"].encode(), b"wrong-feature")
        with self.assertRaises(AssertionError):
            M["check_features"]({**self.blobs, path: changed})

    def test_registry(self):
        rows = M["signed_registry"](self.blobs)
        self.assertEqual(len(rows), 21)
        self.assertEqual([rows[n][2] for n in M["ACTIVE"]], [1060, 116, 267, 481, 97, 469])

    def test_all_21_signature_mutations_fail(self):
        for name in self.blobs[M["REGISTRY"]].decode().split("pub const SIGNED_MESSAGES", 1)[0].split("fixtures/")[1:]:
            file = "historical-runtime/fixtures/" + name.split('"', 1)[0]
            wire = bytearray(self.blobs[file])
            wire[1] ^= 1
            with self.subTest(file=file), self.assertRaises(InvalidSignature):
                M["signed_registry"]({**self.blobs, file: bytes(wire)})

    def test_exact_lock_key(self):
        path = M["REGISTRY"]
        changed = self.blobs[path].replace(b"98989675, 3),", b"98989675, 2),")
        with self.assertRaises(AssertionError):
            M["signed_registry"]({**self.blobs, path: changed})

    def test_qualification_vectors(self):
        M["check_recipes"](local("worker-recipe.json"), local("parent-recipe.json"))

    def test_selector_build_and_artifact_drift(self):
        for role, category in (("worker", "stdio"), ("worker", "feature"), ("worker", "dropped"),
                               ("parent", "dropped"), ("parent", "key"), ("parent", "profile")):
            w, p = local("worker-recipe.json"), local("parent-recipe.json")
            recipe = w if role == "worker" else p
            if category == "stdio":
                w["artifact_contract"]["stdio_command_index"] -= 1
            elif category == "feature":
                w["argv"][8][10] = M["OLD"]
            elif category == "dropped":
                del recipe["argv"][-2]
            elif category == "key":
                p["late_bound_environment"] = M["donor"]("parent")["late_bound_environment"]
            else:
                p["post_build"]["expected_slots"][-1] = 98994104
            with self.subTest(role=role, category=category), self.assertRaises(AssertionError):
                M["check_recipes"](w, p)

    def test_aliases_are_additive_and_exact(self):
        rows = local("bridge.json")["paths"]
        old = {k: ("100644", v["original"]) for k, v in rows.items()}
        private = {k: ("100644", v["compiled"]) for k, v in rows.items()}
        tip = {**old, **{r["published"]: private[k] for k, r in rows.items()}}
        self.assertEqual(len(M["verify_relocation"](old, private, tip, rows)), 13)
        for key, r in rows.items():
            for path in (key, r["published"]):
                with self.subTest(path=path), self.assertRaises(AssertionError):
                    M["verify_relocation"](old, private, {**tip, path: ("100644", "0"*64)}, rows)


@unittest.skipUnless(APPROVED, "named closed E229 metadata only")
class Closed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = C["closed"]()

    def mutations(self, gate, rows):
        C[gate](self.data)
        for keys, value in rows:
            data = deepcopy(self.data)
            dst = data
            for k in keys[:-1]:
                dst = dst[k]
            dst[keys[-1]] = value
            with self.subTest(keys=keys), self.assertRaises(AssertionError):
                C[gate](data)

    def test_actual_proposal_and_limits(self):
        self.mutations("source_gate", [
            (("proposal", "overlap", "history_exception_allowed"), True),
            (("proposal", "overlap", "positions"), 7741),
            (("proposal", "overlap", "raw_write_start"), 114850359924),
            (("proposal", "recorded_first_slot"), 98986210),
            (("proposal", "new_snapshot_payload_bytes"), 10214443118),
            (("proposal", "required_signed_repair_count"), 20),
            (("proposal", "publication_authorized"), True),
            (("qualified", "cgroup_drained"), False),
            (("qualified_launch", "owner", "InvocationID"), "0"*32),
        ])

    def test_genuine_compiler_closure(self):
        self.mutations("compiler_gate", [
            (("worker", "producer_cgroup_drained"), False),
            (("worker", "final_stdio_fixture_checked_retained_executable"), False),
            (("worker_receipt", "command_results", 0, "exit_code"), 1),
            (("parent", "mount_drained"), False),
            (("parent", "passed_native_tests"), []),
            (("parent_build", "worker_pin_value"), "0"*64),
        ])

    def test_guard_proof_and_six_witnesses(self):
        self.mutations("evidence_gate", [
            (("docs", "terminal", "guard", "ExecMainStatus"), "0"),
            (("docs", "completion", "full_poh_verified"), False),
            (("docs", "accepted", "strict_overlap_verified"), False),
            (("docs", "terminal", "private_output", "causal_229_evidence", "worker_sha256"), "0"*64),
            (("docs", "terminal", "private_output", "causal_229_evidence", "later_causal_discriminator",
              "signed_archive_witnesses", "vote", "wire_sha256"), "0"*64),
            (("docs", "terminal", "private_output", "causal_229_evidence", "sixth_causal_discriminator",
              "signed_archive_witnesses", "token", "signature"), "altered"),
        ])

    def test_both_ten_field_checkpoints(self):
        profile = source_blobs()[M["PROFILE"]].decode()
        for prefix, checkpoint in (("RETAINED_COLD_", self.data["docs"]["output"]["checkpoint"]),
                                   ("SECOND_COLD_", self.data["proposal"]["overlap"]["checkpoint"])):
            C["check_checkpoint"](profile, prefix, checkpoint)
            self.assertEqual(len(checkpoint), 10)
            for key, value in checkpoint.items():
                different = False if isinstance(value, bool) else value + (1 if isinstance(value, int) else "x")
                with self.subTest(prefix=prefix, field=key), self.assertRaises(AssertionError):
                    C["check_checkpoint"](profile, prefix, {**checkpoint, key: different})


if __name__ == "__main__":
    unittest.main()
