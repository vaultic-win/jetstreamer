"""Read the generation-pinned epoch 162 Bank at slot 70,202,955."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-thirtyfirst-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-thirtyfirst-input-20261202-v1")
LAST = 70_202_955
GENERATION = "1634787227427890"
SIZE = 1_858_891_674
SOURCE_SHA = "5f3ac4395338c033f63de922acd0dd9b362b812e0bc4a5fb4b41d0bec4fdb463"
SCHEMA = "horizon-162-thirtyfirst-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="thirtyfirst")
    source = load(BUNDLE / "THIRTYFIRST_INPUT_SOURCE.json", SOURCE_SHA)
    pin = source["terminal"]
    require(source["epoch"] == 162 and source["last"] == LAST
            and pin["generation"] == GENERATION and pin["size"] == SIZE,
            "different terminal generation")
    route = load(ROUTE, ROUTE_SHA)
    require(digest(Path(route["gcloud_bin"])) == route["gcloud_bin_sha256"], "different GCS client")
    terminal(pin, route, slot=LAST, bundle=BUNDLE, schema=SCHEMA,
             receipt=PACKET / "bank" / "TERMINAL_BANK_WITNESS.json")


if __name__ == "__main__":
    main()
