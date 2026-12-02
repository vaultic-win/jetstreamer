"""Read the generation-pinned epoch 162 Bank at slot 70,210,048."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-thirtysecond-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-thirtysecond-input-20261202-v1")
LAST = 70_210_048
GENERATION = "1634787231750094"
SIZE = 1_858_574_641
SOURCE_SHA = "111fb6d6d02e57008c78164633327df608eeea0796108808f1e79f69fb34827c"
SCHEMA = "horizon-162-thirtysecond-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="thirtysecond")
    source = load(BUNDLE / "THIRTYSECOND_INPUT_SOURCE.json", SOURCE_SHA)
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
