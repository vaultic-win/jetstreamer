"""Stream the generation-pinned Bank for the seventeenth epoch 162 interval."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal

BUNDLE = Path("/run/horizon-162-seventeenth-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-seventeenth-input-20261130-v1")
LAST = 70_103_510
SOURCE_SHA = "3331d28176668b12bb735a3202d087d79fb8f2d80dd1a3d2e42e6324e031757e"
ROUTE_SHA = "d4b8475ba06485a5123df5b88f37e00ad76fb106a0b23be484a127aa58f97b16"
SCHEMA = "horizon-162-seventeenth-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="seventeenth")
    source = load(BUNDLE / "SEVENTEENTH_INPUT_SOURCE.json", SOURCE_SHA)
    pin = source["terminal"]
    require(source["epoch"] == 162 and source["last"] == LAST
            and pin["generation"] == "1634787220150770"
            and pin["size"] == 1_835_857_663, "different terminal generation")
    route = load(ROUTE, ROUTE_SHA)
    require(digest(Path(route["gcloud_bin"])) == route["gcloud_bin_sha256"], "different GCS client")
    terminal(pin, route, slot=LAST, bundle=BUNDLE, schema=SCHEMA,
             receipt=PACKET / "bank" / "TERMINAL_BANK_WITNESS.json")


if __name__ == "__main__":
    main()
