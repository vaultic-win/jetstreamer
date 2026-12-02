"""Read the generation-pinned epoch 162 Bank at slot 70,174,378."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tenth162_read import ROUTE, digest, input_service, load, require, terminal
from twentieth162_read import ROUTE_SHA


BUNDLE = Path("/run/horizon-162-twentyseventh-input-v1")
PACKET = Path("/home/sol/.jetstreamer-private/epoch162-twentyseventh-input-20261202-v1")
LAST = 70_174_378
SOURCE_SHA = "b485d92b873e42eb3c57e0256f41d74c703de102eee4e1fd986c120d1ac9f789"
SCHEMA = "horizon-162-twentyseventh-independent-v156-bank-v1"


def main():
    require(sys.argv[1:] == ["terminal"], "this unit only reads the sealed terminal generation")
    input_service("terminal", interval="twentyseventh")
    source = load(BUNDLE / "TWENTYSEVENTH_INPUT_SOURCE.json", SOURCE_SHA)
    pin = source["terminal"]
    require(source["epoch"] == 162 and source["last"] == LAST
            and pin["generation"] == "1634787227547645"
            and pin["size"] == 1_850_475_776, "different terminal generation")
    route = load(ROUTE, ROUTE_SHA)
    require(digest(Path(route["gcloud_bin"])) == route["gcloud_bin_sha256"], "different GCS client")
    terminal(pin, route, slot=LAST, bundle=BUNDLE, schema=SCHEMA,
             receipt=PACKET / "bank" / "TERMINAL_BANK_WITNESS.json")


if __name__ == "__main__":
    main()
