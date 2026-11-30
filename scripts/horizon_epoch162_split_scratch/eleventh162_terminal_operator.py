"""Book the exact eleventh epoch 162 terminal input with the existing Bank decoder."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_read import BUNDLE, LAST, PACKET, ROUTE_SHA, SOURCE_SHA
from tenth162_terminal_operator import PRICER, PRICER_SHA, ROUTE, RT, funding, stream
from tenth162_source import reference

STATE = RT / "epoch162-eleventh-input-20261130-v1"
STREAM = STATE / "stream-v1"
STREAM_SEAL = "7a7158ab840ab4e6ca6729a6607bf791a21ac802a190e1819569db2dc1773a65"
PREVIOUS = RT / "epoch162-tenth-replay-20261130-v1/split-v1/HELD_OWNER.json"
INVOCATION = "00fcdfd1810542dc8bc17301728b5512"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("quote", "stream"))
    args = cli.parse_args()
    if os.geteuid() != 0 or reference(PRICER)["sha256"] != PRICER_SHA:
        raise ValueError("different roster adapter or operator")
    os.umask(0o077)
    api = runpy.run_path(str(PRICER))
    need = api["need"]
    source = api["fixed"](PACKET / "TERMINAL_SOURCE.json", SOURCE_SHA)
    route = api["fixed"](ROUTE, ROUTE_SHA)
    need(api["ref"](Path(route["gcloud_bin"]))["sha256"] == route["gcloud_bin_sha256"],
         "different GCS client")
    previous = api["ref"](PREVIOUS)
    need(api["read"](previous)["producer_invocation_id"] == INVOCATION,
         "different prior epoch 162 invocation")
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        complete = STATE / "TERMINAL_READ_COMPLETE.json"
        if complete.exists():
            pin = api["ref"](complete)
            past = api["read"](pin)
            need(past["source"] == source["terminal"] and not past["exit"]
                 and api["successful"](past["unit"]) == past["pid1"] and api["read"](past["receipt"]),
                 "different retired terminal read")
            print(json.dumps(pin, sort_keys=True), flush=True)
            return
        quote, roster = funding(api, dict(source, prior_held=previous), previous="tenth",
                                invocation=INVOCATION)
        result = quote
        if args.mode == "stream":
            bundle = api["package"](STREAM)
            need(bundle["sha256"] == STREAM_SEAL
                 and api["read"](api["ref"](STREAM / "ELEVENTH_INPUT_SOURCE.json")) == source,
                 "different sealed terminal source")
            result = stream(api, quote, roster, source, bundle, route, interval="eleventh",
                            state=STATE, packet_root=PACKET, bundle=STREAM, alias=str(BUNDLE), last=LAST)
        print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
