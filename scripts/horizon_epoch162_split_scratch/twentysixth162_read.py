"""Stream the generation-pinned Bank for the next epoch 162 interval."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-twentysixth-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-twentysixth-input-20261201-v1")
LAST = 70_167_291
SOURCE_SHA = "a76578981f5951e1116913c09d6e6859a704761b0a8e3cd345f3b1d8b75ec597"
SCHEMA = "horizon-162-twentysixth-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="twentysixth")
    source = load(BUNDLE / "TWENTYSIXTH_INPUT_SOURCE.json", SOURCE_SHA)
    pin = source["terminal"]
    require(source["epoch"] == 162 and source["last"] == LAST
            and pin["generation"] == "1634787246099643"
            and pin["size"] == 1_847_761_089, "different terminal generation")
    route = load(ROUTE, ROUTE_SHA)
    require(digest(Path(route["gcloud_bin"])) == route["gcloud_bin_sha256"], "different GCS client")
    terminal(pin, route, slot=LAST, bundle=BUNDLE, schema=SCHEMA,
             receipt=PACKET / "bank" / "TERMINAL_BANK_WITNESS.json")


if __name__ == "__main__":
    main()
