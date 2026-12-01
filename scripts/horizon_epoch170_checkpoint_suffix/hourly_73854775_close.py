"""Collect epoch 170’s verified checkpoint at slot 73,861,391 and drain its guard."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hourly_73854775_reader_build as reader
from hourly_73841166_close import main

BUILD = dict(
    path=str(reader.ROOT / "hourly-reader-build/f647ab5abba44a289c2207bb015c288f/BUILD.json"),
    sha256="2de3f293276985c9469c06daeaf75457f604627f6c1edd60fe07d0a52e8d54e7",
)

if __name__ == "__main__":
    main(__file__, __doc__, reader=reader, build=BUILD,
         verify_unit="horizon-170-73861391-independent-close-v1.service", slots=(73_854_775, 73_861_391))
