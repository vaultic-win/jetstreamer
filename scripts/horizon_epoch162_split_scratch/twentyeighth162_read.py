"""Read the generation-pinned epoch 162 Bank at slot 70,181,610."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-twentyeighth-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-twentyeighth-input-20261202-v1")
LAST = 70_181_610
GENERATION = "1634787275066531"
SIZE = 1_849_995_553
SOURCE_SHA = "0bf6dffc643b7bae1934eed41123c9e93258434a4064615e7f4225891a4766cf"
SCHEMA = "horizon-162-twentyeighth-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="twentyeighth")
    source = load(BUNDLE / "TWENTYEIGHTH_INPUT_SOURCE.json", SOURCE_SHA)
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
