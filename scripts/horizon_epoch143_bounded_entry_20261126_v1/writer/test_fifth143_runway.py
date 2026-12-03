from pathlib import Path
import runpy
import sys
from types import FunctionType, SimpleNamespace
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
GIB = 1 << 30


class PhysicalRamAvailabilityTest(unittest.TestCase):
    def setUp(self):
        with patch.object(sys, "path", [str(SCRIPTS / "horizon_epoch170_checkpoint_suffix"), *sys.path]):
            physical = runpy.run_path(str(SCRIPTS / "horizon_epoch169_hourly_retry/physical169_checkpoint.py"))
        reserve = {"minimum": 10 * GIB}
        physical.update(
            read=lambda ref: {},
            named_writes=lambda whole: {},
            common={
                "century_reserve": lambda fleet: reserve,
                "physical_floor": lambda inventory, candidate, auxiliaries, lanes: (10 * GIB, 12 * GIB, 15 * GIB),
            },
        )
        load = runpy.run_path
        with patch.object(runpy, "run_path", return_value=physical):
            admission = load(str(HERE / "fifth143_runway.py"))["physical_admission"]
        self.admission = FunctionType(admission.__code__, dict(
            admission.__globals__, time=SimpleNamespace(time=lambda: 180),
            os=SimpleNamespace(statvfs=lambda path: SimpleNamespace(f_bavail=self.live_home, f_frsize=1)),
            Path=lambda path: SimpleNamespace(read_text=lambda: f"MemAvailable: {self.live_ram // 1024} kB\n"),
        ))
        self.owner = dict(unit="143.service", iid="a" * 32, floor=10 * GIB)
        self.whole = dict(
            available_home=24 * GIB, required_home=14 * GIB, home_margin=10 * GIB,
            available_ram=48 * GIB, required_ram=40 * GIB, ram_margin=8 * GIB,
            fits=True, recorded_unix_seconds=170, fleet={},
            base_169={"native": {"observed_actors": [
                dict(epoch=143, unit=self.owner["unit"], invocation_id=self.owner["iid"]),
            ]}},
        )
        self.live_home = 20 * GIB
        self.live_ram = 45 * GIB

    def quote(self):
        return self.admission(self.whole, "postguard", self.owner, 2 * GIB, 28_800)[1]

    def test_lower_live_memory_keeps_effective_availability_and_margin_consistent(self):
        quote = self.quote()
        self.assertEqual(quote["available_ram"], 45 * GIB)
        self.assertEqual(quote["available_ram"] - quote["required_ram"], quote["ram_margin"])
        self.assertEqual(quote["home_margin"], 5 * GIB)
        self.assertTrue(quote["fits"])
        self.assertEqual(self.whole["available_ram"], 48 * GIB)

    def test_higher_live_memory_keeps_the_sampled_cap(self):
        self.live_ram = 50 * GIB
        quote = self.quote()
        self.assertEqual(quote["available_ram"], 48 * GIB)
        self.assertEqual(quote["ram_margin"], 8 * GIB)

    def test_ram_shortfall_stays_a_refused_fit(self):
        self.live_ram = 39 * GIB
        quote = self.quote()
        self.assertEqual(quote["available_ram"], 39 * GIB)
        self.assertEqual(quote["ram_margin"], -GIB)
        self.assertFalse(quote["fits"])

    def test_home_shortfall_stays_a_refused_fit(self):
        self.live_home = 14 * GIB
        quote = self.quote()
        self.assertEqual(quote["home_margin"], -GIB)
        self.assertFalse(quote["fits"])

    def test_foreign_installed_guard_still_refuses(self):
        self.owner["floor"] += 1
        with self.assertRaisesRegex(ValueError, "native guard differs from inventory"):
            self.quote()

    def test_foreign_actor_still_refuses(self):
        self.owner["iid"] = "b" * 32
        with self.assertRaisesRegex(ValueError, "incomplete live census"):
            self.quote()


if __name__ == "__main__":
    unittest.main()
