"""Collect epoch 170’s verified checkpoint at slot 73,854,775 and drain its guard."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hourly_73847915_reader_build as reader
from hourly_73841166_close import main

BUILD = dict(
    path=str(reader.ROOT / "hourly-reader-build/7890f8788284493295e4cea9e85f4386/BUILD.json"),
    sha256="d7a74cc9d58a780e39b3aa44e9484b6765b92dc9dad12e486238e2ae17640640",
)

if __name__ == "__main__":
    main(__file__, __doc__, reader=reader, build=BUILD,
         verify_unit="horizon-170-73854775-independent-close-v1.service", slots=(73_847_915, 73_854_775))
