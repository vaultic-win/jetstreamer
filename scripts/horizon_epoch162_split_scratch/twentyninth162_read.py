"""Read the generation-pinned epoch 162 Bank at slot 70,188,850."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-twentyninth-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-twentyninth-input-20261202-v1")
LAST = 70_188_850
GENERATION = "1634787225413124"
SIZE = 1_850_381_889
SOURCE_SHA = "c34fc6b07d9c279240d2e09cea8a3debe4d3df975e798f3e22d14298ef78c990"
SCHEMA = "horizon-162-twentyninth-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="twentyninth")
    source = load(BUNDLE / "TWENTYNINTH_INPUT_SOURCE.json", SOURCE_SHA)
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
