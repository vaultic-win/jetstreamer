"""Only named, read-only metadata and Git blob checks. No service or network calls."""
from pathlib import Path
import runpy
import unittest

G = runpy.run_path(str(Path(__file__).with_name("prepare_reader.py")))
B = G["B"]
DIRECTORY = B.BASE / "horizon253-independent-boundary-evidence.ii5i4h98"
SHA = "4d9b7cf13102051373e4460847c61388b14c5a77f66cca4da35dac8014880ed4"


class TestReader(unittest.TestCase):
    def setUp(self):
        self.old = G["materialize"].__globals__
        real = self.old["git"]
        self.addCleanup(self.old.__setitem__, "git", real)

        def simulated_containment(*args):
            if args[0] == "show" and args[-1].endswith("/epoch253_local_reader/prepare_reader.py"):
                return Path(G["__file__"]).read_bytes()
            return real(*args)
        self.old["git"] = simulated_containment

    def test_edges(self):
        obj = B.verify(DIRECTORY, SHA)
        self.assertEqual((obj["expected_blocks"], obj["expected_skips"]), (396343, 35657))
        self.assertEqual((obj["first_block"], obj["terminal_block"]), (109296008, 109727999))
        self.assertEqual((obj["leading_skips"], obj["trailing_skips"]), (8, 0))
        self.assertEqual(obj["successor_block"], 109728000)

    def test_relocated(self):
        files = G["materialize"](DIRECTORY, SHA)
        plan = B.decode(files[G["PLAN"]])
        edge = B.decode(files[B.EXPECTATION])
        prep = B.decode(files[G["PREP"]])
        self.assertEqual(set(files) - {B.SUMMARY, B.EXPECTATION, G["PREP"], G["PLAN"], G["PROOF"]},
                         {Path(x["path"]).name for x in edge["independent_evidence"]})
        self.assertEqual(edge["parent_slot"], 109295999)
        self.assertEqual(edge["terminal_slot"], 109727999)
        self.assertEqual(len(files), 17)
        self.assertEqual(len(B.decode(files[G["PROOF"]])["compiled_sources"]), 77)
        self.assertEqual(len(B.decode(files[G["PROOF"]])["compared_paths"]), 28)
        for ref in edge["independent_evidence"]:
            name = Path(ref["path"]).name
            self.assertEqual(ref, B.ref(G["DEST"] / name, B.immutable(DIRECTORY / name)))
        self.assertEqual(plan, dict(G["metadata"]()["donor_plan"], scratch_directory=str(G["SCRATCH"]),
                                    epoch_expectations={"253":prep["independent_boundary"]}))
        self.assertEqual(prep["reader_plan"], B.ref(G["DEST"] / G["PLAN"], files[G["PLAN"]]))
        self.assertFalse(prep["publication_authorized"])
        self.assertFalse(prep["archive_bound"])
        self.assertEqual(len(B.decode(G["descriptor"](files))["members"]), 17)
        print({n:B.sha(files[n]) for n in [B.SUMMARY, B.EXPECTATION, G["PREP"], G["PLAN"], G["PROOF"]]})
        print("plan", B.sha(G["descriptor"](files)))

    def test_refusals(self):
        for folder,digest in [(DIRECTORY.with_name("horizon253-independent-boundary-evidence.abcdabcd"),SHA),
                              (DIRECTORY,"a"*64)]:
            with self.assertRaises(AssertionError):
                G["materialize"](folder,digest)
        rows = G["metadata"]()
        hashes = rows["reader_build"]["compiled_sources"]
        hashes[next(iter(hashes))] = "a"*64
        with self.assertRaises(AssertionError):
            G["review"](rows, G["BASE"])


if __name__ == "__main__":
    unittest.main()
