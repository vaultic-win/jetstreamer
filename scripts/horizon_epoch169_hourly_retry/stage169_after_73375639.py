"""Stage epoch 169's 6,761-position successor and verify its original indexes."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_after_73375639 as scope
from stage169_after_73286733 import context, main


if __name__ == "__main__":
    main(context(scope, Path(__file__).resolve(), physical_price=True))
