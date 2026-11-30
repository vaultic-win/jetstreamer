"""Stream the generation-pinned Bank for the fourteenth epoch 162 interval."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal

BUNDLE = Path("/run/horizon-162-fourteenth-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-fourteenth-input-20261130-v1")
LAST = 70_082_390
SOURCE_SHA = "a5d563942f8b87ee0e11896f5a4913461341b7c4a8c3003ea2e996b066f7ab6a"
ROUTE_SHA = "d4b8475ba06485a5123df5b88f37e00ad76fb106a0b23be484a127aa58f97b16"
SCHEMA = "horizon-162-fourteenth-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="fourteenth")
    source = load(BUNDLE / "FOURTEENTH_INPUT_SOURCE.json", SOURCE_SHA)
    pin = source["terminal"]
    require(source["epoch"] == 162 and source["last"] == LAST
            and pin["generation"] == "1634787220197156"
            and pin["size"] == 1_825_170_935, "different terminal generation")
    route = load(ROUTE, ROUTE_SHA)
    require(digest(Path(route["gcloud_bin"])) == route["gcloud_bin_sha256"], "different GCS client")
    terminal(pin, route, slot=LAST, bundle=BUNDLE, schema=SCHEMA,
             receipt=PACKET / "bank" / "TERMINAL_BANK_WITNESS.json")


if __name__ == "__main__":
    main()
