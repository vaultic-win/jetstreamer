"""Check the action names used by the epoch 296 verification services."""

from contextlib import redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

import launch_verify_v4 as verifier


class VerificationActions(unittest.TestCase):
    def test_dispatcher_service_invokes_dispatch(self):
        self.check_action("dispatch")

    def test_direct_launch_remains_available(self):
        self.check_action("launch")

    def test_collector_service_invokes_collect(self):
        self.check_action("collect")

    def check_action(self, action):
        result = {"action": action}
        output = StringIO()
        with (
            patch.object(verifier.sys, "argv", ["launch_verify_v4.py", action]),
            patch.object(verifier.os, "geteuid", return_value=0),
            patch.object(verifier.os, "umask"),
            patch.object(verifier, action, return_value=result) as run_action,
            redirect_stdout(output),
        ):
            verifier.main()
        run_action.assert_called_once_with()
        self.assertEqual(json.loads(output.getvalue()), result)


if __name__ == "__main__":
    unittest.main()
