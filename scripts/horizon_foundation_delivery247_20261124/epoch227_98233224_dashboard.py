"""Enroll the guarded retained epoch 227 replay in the installed dashboard."""

import hashlib
from pathlib import Path
import sys

PUBLISHER = Path("/var/lib/jetstreamer/horizon-foundation-gent-dashboard-v1")
SCRIPTS = PUBLISHER / "scripts/horizon_foundation_delivery247_20261124"
BASELINE = SCRIPTS / "gent_dashboard_live_delivery_retained_264.py"
OUTPUT = SCRIPTS / "gent_dashboard_live_delivery_retained_227.py"
BASELINE_SHA = "c11c9f8392b4568daaf086f5023ba133ca9bb6b7ffc7adb319cf7502805c17f1"


def render(raw):
    assert hashlib.sha256(raw).hexdigest() == BASELINE_SHA
    source = raw.decode()
    old_lanes = """        (98_217_356, 98_225_281, 7_300, "01dac5239a8022a8304d0f72613b86efbfbb0029eb0ad05b2329abab787a1a84"),
"""
    new_lane = """        (98_217_356, 98_233_224, 14_800, "509e4a7af01b0b207b71a5a4057e99da49ce2e4c0c3165520e3c07a31acacd79"),
"""
    old_state = '        state = root / f"horizon227-checkpoint-{last_slot}-production-v1"\n'
    new_state = '''        retained = "-retained" if last_slot == 98_233_224 else ""
        state = root / f"horizon227-checkpoint-{last_slot}{retained}-production-v1"
'''
    assert source.count(old_lanes) == source.count(old_state) == 1
    source = source.replace(old_lanes, new_lane + old_lanes).replace(old_state, new_state)
    compile(source, str(OUTPUT), "exec")
    return source.encode()


def main():
    assert len(sys.argv) == 2 and sys.argv[1] == "--render"
    sys.stdout.buffer.write(render(BASELINE.read_bytes()))


if __name__ == "__main__":
    main()
