"""Exercise the native-census/dispatcher lock handoff used by both private verifiers."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch

ROUTES = ("epoch230_99641735_corrected", "epoch266_115121901_recorder")


def receiver(route):
    src = Path(__file__).with_name(route) / "verify_private.py"
    module = types.ModuleType(route)
    module.__file__ = str(src)
    exec(compile(src.read_bytes(), str(src), "exec"), module.__dict__)
    return module


class CensusLockTest(unittest.TestCase):
    def test_native_child_then_exclusive_revalidation(self):
        for route in ROUTES:
            with self.subTest(route=route), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                lock = root / "cycle.lock"
                lock.touch()
                fixture = {"owner": "retained-invocation"}
                actor = receiver(route)

                def reference(path):
                    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

                def run(program, folder, flag, timeout):
                    self.assertEqual((program, flag), ("fixture-native", "--active-census-ready-226"))
                    subprocess.run(["flock", "-nx", lock, "true"], check=True, timeout=timeout)
                    path = Path(folder) / "roster.json"
                    path.parent.mkdir()
                    path.write_text(json.dumps(fixture))
                    return json.dumps(reference(path))

                @contextmanager
                def cycle_lock():
                    with lock.open("rb") as handle:
                        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        yield

                hooks = {"run": run, "reference": reference, "cycle_lock": cycle_lock,
                         "bound": lambda ref: json.loads(Path(ref["path"]).read_bytes())}
                with patch.object(actor, "V", root):
                    with actor.admission_census(hooks, {"path": "fixture-native"}) as (_, census):
                        self.assertEqual(census, fixture)
                        self.assertEqual(subprocess.run(["flock", "-nx", lock, "true"]).returncode, 1)
                    subprocess.run(["flock", "-nx", lock, "true"], check=True)
                    wrong = hooks | {"reference": lambda _: {"sha256": "0" * 64}}
                    with self.assertRaises(AssertionError):
                        with actor.admission_census(wrong, {"path": "fixture-native"}):
                            self.fail("accepted an unbound native census")


if __name__ == "__main__":
    unittest.main()
