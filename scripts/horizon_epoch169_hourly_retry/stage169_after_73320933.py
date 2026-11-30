"""Price and prepare the 73,320,934–73,327,837 operator and its held-index qualification."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_after_73320933 as scope
from stage169_after_73286733 import context, main


if __name__=="__main__":
    main(context(scope,Path(__file__).resolve(), physical_price=True))
