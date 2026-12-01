"""Stream the generation-pinned Bank for the next epoch 162 interval."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-twentyfirst-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-twentyfirst-input-20261130-v1")
LAST = 70_131_572
SOURCE_SHA = "6d4bba762f848af9e1a7bb78aca6c0adc12507e6bb52c819991a3659683eeb66"
SCHEMA = "horizon-162-twentyfirst-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="twentyfirst")
    source = load(BUNDLE / "TWENTYFIRST_INPUT_SOURCE.json", SOURCE_SHA)
    pin = source["terminal"]
    require(source["epoch"] == 162 and source["last"] == LAST
            and pin["generation"] == "1634787223831986"
            and pin["size"] == 1_835_369_309, "different terminal generation")
    route = load(ROUTE, ROUTE_SHA)
    require(digest(Path(route["gcloud_bin"])) == route["gcloud_bin_sha256"], "different GCS client")
    terminal(pin, route, slot=LAST, bundle=BUNDLE, schema=SCHEMA,
             receipt=PACKET / "bank" / "TERMINAL_BANK_WITNESS.json")


if __name__ == "__main__":
    main()
