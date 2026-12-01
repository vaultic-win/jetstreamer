"""Stream the generation-pinned Bank for the next epoch 162 interval."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-twentyfourth-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-twentyfourth-input-20261201-v1")
LAST = 70_153_012
SOURCE_SHA = "0b356d159ce8c828b774b2022ada48243f1b6237de1d011e5cbe5236bc13086f"
SCHEMA = "horizon-162-twentyfourth-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="twentyfourth")
    source = load(BUNDLE / "TWENTYFOURTH_INPUT_SOURCE.json", SOURCE_SHA)
    pin = source["terminal"]
    require(source["epoch"] == 162 and source["last"] == LAST
            and pin["generation"] == "1634787318955706"
            and pin["size"] == 1_843_939_056, "different terminal generation")
    route = load(ROUTE, ROUTE_SHA)
    require(digest(Path(route["gcloud_bin"])) == route["gcloud_bin_sha256"], "different GCS client")
    terminal(pin, route, slot=LAST, bundle=BUNDLE, schema=SCHEMA,
             receipt=PACKET / "bank" / "TERMINAL_BANK_WITNESS.json")


if __name__ == "__main__":
    main()
