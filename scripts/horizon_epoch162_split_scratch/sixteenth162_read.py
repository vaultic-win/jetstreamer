"""Stream the generation-pinned Bank for the sixteenth epoch 162 interval."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal

BUNDLE = Path("/run/horizon-162-sixteenth-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-sixteenth-input-20261130-v1")
LAST = 70_096_377
SOURCE_SHA = "0ad30683777a948882e556826085baf3a5e27f4ae983af4e2fbe80e702822e1b"
ROUTE_SHA = "d4b8475ba06485a5123df5b88f37e00ad76fb106a0b23be484a127aa58f97b16"
SCHEMA = "horizon-162-sixteenth-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="sixteenth")
    source = load(BUNDLE / "SIXTEENTH_INPUT_SOURCE.json", SOURCE_SHA)
    pin = source["terminal"]
    require(source["epoch"] == 162 and source["last"] == LAST
            and pin["generation"] == "1634787226079483"
            and pin["size"] == 1_825_504_412, "different terminal generation")
    route = load(ROUTE, ROUTE_SHA)
    require(digest(Path(route["gcloud_bin"])) == route["gcloud_bin_sha256"], "different GCS client")
    terminal(pin, route, slot=LAST, bundle=BUNDLE, schema=SCHEMA,
             receipt=PACKET / "bank" / "TERMINAL_BANK_WITNESS.json")


if __name__ == "__main__":
    main()
