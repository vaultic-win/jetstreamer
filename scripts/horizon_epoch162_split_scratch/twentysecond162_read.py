"""Stream the generation-pinned Bank for the next epoch 162 interval."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-twentysecond-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-twentysecond-input-20261201-v1")
LAST = 70_138_705
SOURCE_SHA = "5678dd34b30569686f8a4828e5401c5d414e921d33e91f006df21d837b24a774"
SCHEMA = "horizon-162-twentysecond-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="twentysecond")
    source = load(BUNDLE / "TWENTYSECOND_INPUT_SOURCE.json", SOURCE_SHA)
    pin = source["terminal"]
    require(source["epoch"] == 162 and source["last"] == LAST
            and pin["generation"] == "1634787226137517"
            and pin["size"] == 1_843_882_361, "different terminal generation")
    route = load(ROUTE, ROUTE_SHA)
    require(digest(Path(route["gcloud_bin"])) == route["gcloud_bin_sha256"], "different GCS client")
    terminal(pin, route, slot=LAST, bundle=BUNDLE, schema=SCHEMA,
             receipt=PACKET / "bank" / "TERMINAL_BANK_WITNESS.json")


if __name__ == "__main__":
    main()
