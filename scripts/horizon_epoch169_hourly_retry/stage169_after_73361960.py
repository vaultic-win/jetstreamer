"""Stage the 6,892-position epoch 169 replay and verify its held indexes."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_after_73361960 as scope
from stage169_after_73286733 import context, main


if __name__ == "__main__":
    rejected_package = {
        "intent": {
            "path": str(scope.BASE / "PACKAGE_JOB_1796067030973696376.json"),
            "sha256": "e8cdd995fa97d4d810f6b01a0adfb77b419ba6f6816331b602c3ba6545f76daa",
        },
        "invocation": "1b36c895b917442aa76079e677cb5fd9",
    }
    main(context(scope, Path(__file__).resolve(), physical_price=True, failed_package=rejected_package))
