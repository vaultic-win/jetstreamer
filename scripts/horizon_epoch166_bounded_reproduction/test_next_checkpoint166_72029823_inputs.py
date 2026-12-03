import copy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import next_checkpoint166_72029823_inputs as successor
import next_checkpoint166_inputs as predecessor


def pin(name):
    return dict(path=str(Path("/fixture") / name), sha256="a" * 64)


class SuccessorInputTests(unittest.TestCase):
    def test_binding_requires_exact_prior_source_endpoint_and_bootstrap(self):
        source = pin("prior-source")
        terminal = pin("prior-terminal")
        full = pin("FULL_POH_ACCEPTED.json")
        bootstrap = dict(generation=successor.GENERATIONS[0])
        left = dict(object="left", bank_hash="bank", last_blockhash="block", prefix=pin("prefix"))
        preview = dict(prior_source=source, bootstrap=left, terminal=dict(object="right"))
        prior = dict(terminal_object=bootstrap, checkpoints=[left])
        prefix = SimpleNamespace(state=Path("/fixture"), boot=successor.AFTER_VERIFIED.boot, last=successor.BOOT)
        proof = dict(source_pair=source, terminal=terminal, endpoint="block")
        with (
            patch.object(successor, "proposal", return_value=(preview, (bootstrap, {"generation": "right"}))),
            patch.object(successor, "after_verified_prefix", return_value=prefix),
            patch.object(successor.runtime, "document", return_value=(full, {})),
            patch.object(successor.runtime, "read", return_value=prior),
            patch.object(successor.runtime, "stable", return_value=(pin("prefix"), b"")),
            patch.object(successor, "checked_independent_predecessor", return_value=proof) as verified,
        ):
            bound = successor.binding()
            verified.assert_called_once_with(prefix, full)
            self.assertEqual((bound["first_slot"], bound["last_slot"], bound["positions"]), (72029824, 72036831, 7008))
            self.assertEqual(bound["producer_terminal"], terminal)
            self.assertEqual(bound["accepted_predecessor"], full)
            self.assertFalse(bound["replay_admitted"])
            for key, value in (("source_pair", pin("foreign-source")), ("endpoint", "other-block")):
                original = proof[key]
                proof[key] = value
                with self.assertRaisesRegex(ValueError, "exact verified predecessor"):
                    successor.binding()
                proof[key] = original
            prior["terminal_object"] = dict(generation="foreign-generation")
            with self.assertRaisesRegex(ValueError, "exact verified predecessor"):
                successor.binding()

    def test_shared_predecessor_check_rejects_crossed_or_unverified_attempts(self):
        archive_path = Path(__file__)
        archive = dict(path=str(archive_path), sha256="a"*64, **predecessor.identity(archive_path.lstat()))
        receipt = pin("accepted")
        plan_pin = pin("admission")
        proof = dict(terminal=pin("terminal"), source_pair=pin("source"), segment=pin("segment"),
                     anchor="anchor", endpoint="endpoint", path=archive_path, archive_sha256=archive["sha256"])
        prefix = SimpleNamespace(independent=True, boot=72022913, last=72029823, unit="fixture.service")
        accepted = dict(
            schema="anza-166-independent-prefix-acceptance-v1", epoch=166, first_slot=72022914, last_slot=72029823,
            producer_terminal=proof["terminal"], archive=archive, admission=plan_pin, invocation="b"*32,
            pid1={"UNIT": prefix.unit, "INVOCATION_ID": "b"*32, "MESSAGE_ID": predecessor.runtime.SUCCESS},
            stdout=pin("stdout"), stderr=pin("stderr"), complete_epoch=False, publication_authorized=False,
            slots=6910, mismatches=0,
        )
        plan = dict(terminal=proof["terminal"], source_pair=proof["source_pair"], segment=proof["segment"],
                    anchor=proof["anchor"], endpoint=proof["endpoint"], archive=archive,
                    invocation=accepted["invocation"], publication_authorized=False)
        with (
            patch.object(predecessor.runtime, "read", side_effect=lambda b: accepted if b == receipt else plan),
            patch.object(predecessor, "scope", return_value=proof),
            patch.object(predecessor.runtime, "manager"),
            patch.object(predecessor.runtime, "drained", return_value=True),
            patch.object(predecessor.runtime, "stable", return_value=(pin("stdout"), b"accepted output")),
            patch.object(predecessor, "verify_output", return_value=dict(slots=6910, mismatches=0)),
        ):
            self.assertEqual(predecessor.checked_independent_predecessor(prefix, receipt), proof)
            original = copy.deepcopy(accepted)
            for key, value in (("slots", 6909), ("mismatches", 1), ("publication_authorized", True),
                               ("producer_terminal", pin("wrong-terminal")), ("invocation", "c"*32)):
                accepted[key] = value
                with self.assertRaises(ValueError):
                    predecessor.checked_independent_predecessor(prefix, receipt)
                accepted.update(original)


if __name__ == "__main__":
    unittest.main()
