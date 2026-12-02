"""Read the generation-pinned epoch 162 Bank at slot 70,195,790."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-thirtieth-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-thirtieth-input-20261202-v1")
LAST = 70_195_790
GENERATION = "1634787226491519"
SIZE = 1_857_421_219
SOURCE_SHA = "4f612f386e7157882ac0f81fa90473efc6cfe149ff96f7bbd6b000effce0c443"
SCHEMA = "horizon-162-thirtieth-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="thirtieth")
    source = load(BUNDLE / "THIRTIETH_INPUT_SOURCE.json", SOURCE_SHA)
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
