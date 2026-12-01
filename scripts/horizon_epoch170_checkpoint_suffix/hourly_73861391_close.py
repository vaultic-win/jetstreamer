"""Collect epoch 170’s verified checkpoint at slot 73,868,047 and drain its guard."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hourly_73861391_reader_build as reader
from hourly_73841166_close import main

BUILD = dict(
    path=str(reader.ROOT / "hourly-reader-build/3c5f4db92df04548931f98f23a2f688b/BUILD.json"),
    sha256="96a7fa8b258022dbc56f72c1fddbe8793abdac86fddb41e171f69bcfe432fced",
)

if __name__ == "__main__":
    main(__file__, __doc__, reader=reader, build=BUILD,
         verify_unit="horizon-170-73868047-independent-close-v1.service", slots=(73_861_391, 73_868_047))
