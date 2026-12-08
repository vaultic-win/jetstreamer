"""Resolve the module name embedded in the sealed epoch 264 cadence cycle."""

from pathlib import Path
import runpy

if __name__ == "__main__":
    retained = Path(__file__).with_name("epoch264_114072666_retained_cadence.py")
    runpy.run_path(str(retained), run_name="__main__")
else:
    from epoch264_114072666_retained_cadence import VERSION, checked_release, install_meter
