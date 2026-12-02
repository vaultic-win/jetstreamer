"""Exercise V178 same-unit accounting without a native replay, writer, or shared lock."""
import ast
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "retry73868047_transition.py"


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


class SameUnitCensus(unittest.TestCase):
    def setUp(self):
        self.unit = "shared.service"
        self.failed_iid = "drained"
        self.actor = {"producer_invocation_id": "retry"}
        self.ref = {"path": "new actor"}
        self.old = {"interface": "original", "phase": "terminal"}
        self.row = {"interface": "retry", "actor_ref": self.ref, "actor": self.actor, "phase": "worker"}
        self.peer = {"unit": "peer.service"}
        self.original = {self.unit: self.failed_iid, "closed.service": "closed"}
        self.fleet = {"current": self.old}
        contract = NS(FAILURE_IID=self.failed_iid, require_failed=Mock(side_effect=self.require_original),
                      checkpoint=Mock(return_value="retained point"))
        self.props = {"ActiveState": "active", "MainPID": "123"}
        self.node = NS(ACTOR=Mock(), read_actor=Mock(return_value=(self.ref, self.actor)),
                       PROPS=("ActiveState", "MainPID"), native=NS(props=Mock(return_value=self.props)),
                       release=Mock(return_value=("release ref", {"actor": self.ref})),
                       live=Mock(return_value=([], None, "bootstrap")), guard=Mock(),
                       terminal=Mock(return_value={"INVOCATION_ID": "retry"}))
        self.node.ACTOR.exists.return_value = False
        self.route = NS(UNIT=self.unit, FIELD="current", FAILED_FIELD="original", INTERFACE="retry",
                        contract=contract, gap=self.node, interface=Mock(return_value={}))
        self.upstream = Mock(side_effect=lambda fleet: ({"peer.service": self.peer}, self.original.copy()))
        definitions = ast.parse(SOURCE.read_bytes())
        definitions.body = [n for n in definitions.body if isinstance(n, ast.FunctionDef) and n.name == "native_assignments"]
        env = {"prior": NS(native_assignments=self.upstream), "route": self.route, "need": need}
        exec(compile(definitions, str(SOURCE), "exec"), env)
        self.assign = env["native_assignments"]

    def require_original(self, row):
        need(row == self.old, "wrong retained owner")
        return row

    def test_before_start(self):
        self.assertEqual(self.assign(self.fleet), ({"peer.service": self.peer}, self.original))
        self.node.read_actor.assert_not_called()

    def test_intertick_bootstrap_and_observed_retry(self):
        self.node.ACTOR.exists.return_value = True
        for fleet in [self.fleet, {"current": self.row, "original": self.old}]:
            active, closed = self.assign(fleet)
            self.assertEqual(closed, {"closed.service": "closed"})
            self.assertEqual(active, {"peer.service": self.peer, self.unit: dict(unit=self.unit, iid="retry",
                                                                                pid="123", intent=self.ref)})
            self.assertIs(fleet, self.upstream.call_args.args[0])
        self.assertEqual(self.node.guard.call_count, 2)

    def test_reject_missing_release_stale_actor_or_missing_original(self):
        self.node.ACTOR.exists.return_value = True
        self.node.release.return_value = (None, None)
        with self.assertRaisesRegex(ValueError, "crossing its release"):
            self.assign(self.fleet)
        self.node.guard.assert_not_called()
        with self.assertRaisesRegex(ValueError, "different same-unit"):
            self.assign({"current": dict(self.row, actor_ref={}), "original": self.old})
        with self.assertRaisesRegex(ValueError, "wrong retained"):
            self.assign({"current": self.row, "original": {}})

    def test_retry_exit_replaces_only_shared_unit_terminal(self):
        self.node.ACTOR.exists.return_value = True
        self.props["ActiveState"] = "inactive"
        fleet = {"current": dict(self.row, phase="terminal", native_terminal={"INVOCATION_ID": "retry"}),
                 "original": self.old}
        self.assertEqual(self.assign(fleet), ({"peer.service": self.peer}, {self.unit:"retry", "closed.service":"closed"}))
        fleet["current"]["native_terminal"] = {"INVOCATION_ID": self.failed_iid}
        with self.assertRaisesRegex(ValueError, "different native retry terminal"):
            self.assign(fleet)
        self.node.ACTOR.exists.return_value = False
        with self.assertRaisesRegex(ValueError, "lost its native actor"):
            self.assign(fleet)


if __name__ == "__main__":
    unittest.main()
