"""Qualify and issue epoch 143's twentyfirst replay on the current cadence."""

import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twentyfirst143_prefix as intake
import twentyfirst143_price as price
import twentyfirst143_stage as staging
import twentyfirst143_writer as writer
import sixteenth143_registration as shared

window = staging.SCOPE
SCOPE = SimpleNamespace(
    name=window.name, preceding=window.previous, base=window.base, unit=window.unit,
    first=window.first, last=window.last, iid=intake.READER.invocation,
    static=window.base / "TWENTYFIRST_STATIC.json", intake=intake, price=price, writer=writer,
    fixture_cutover_timeout=300,
    qualification_holds_operation_lock=False,
    sources=(__file__, intake.__file__, price.__file__, staging.__file__, writer.__file__,
             shared.__file__, writer.previous.__file__, writer.shared_writer.__file__),
)


if __name__ == "__main__":
    print(json.dumps(shared.main(SCOPE), sort_keys=True), flush=True)
