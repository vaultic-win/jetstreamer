"""Read the generation-pinned epoch 162 Bank at slot 70,216,997."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import digest, input_service, load, require, terminal


BUNDLE = Path("/run/horizon-162-thirtythird-input-v1")
ROUTE = BUNDLE / "project-route.json"
ROUTE_SHA = "bc37ddd0974e5d6de0033223a499b2e2e2f834e207b51f9acb1a6c2e16fb3b19"
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-thirtythird-input-20261202-v1")
LAST = 70_216_997
GENERATION = "1634787230263385"
SIZE = 1_860_696_799
SOURCE_SHA = "fb0f98bab6470c339674c037d684e7b53af39962986f5a676ed2a89a14874422"
SCHEMA = "horizon-162-thirtythird-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="thirtythird")
    source = load(BUNDLE / "THIRTYTHIRD_INPUT_SOURCE.json", SOURCE_SHA)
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
