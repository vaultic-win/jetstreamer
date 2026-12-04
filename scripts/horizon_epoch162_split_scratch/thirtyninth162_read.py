"""Read the generation-pinned epoch 162 Bank at slot 70,259,331."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import digest, input_service, load, require, terminal


BUNDLE = Path("/run/horizon-162-thirtyninth-input-v1")
ROUTE = BUNDLE / "project-route.json"
ROUTE_SHA = "bc37ddd0974e5d6de0033223a499b2e2e2f834e207b51f9acb1a6c2e16fb3b19"
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-thirtyninth-input-20261204-v1")
LAST = 70_259_331
GENERATION = "1634787231327080"
SIZE = 1_867_641_597
SOURCE_SHA = "36fc5b0760fd166883d6763439bbf871b6b3a4b5b5e745dfc82803d5023e21c1"
SCHEMA = "horizon-162-thirtyninth-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="thirtyninth")
    source = load(BUNDLE / "THIRTYNINTH_INPUT_SOURCE.json", SOURCE_SHA)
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
