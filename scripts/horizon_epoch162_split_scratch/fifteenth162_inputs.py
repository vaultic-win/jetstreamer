"""Prepare the fifteenth checkpoint under the sealed fourteenth replay grant."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fifteenth162_read as reader
from eleventh162_source import RT
from second_interval import need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action

PREVIOUS = RT / "epoch162-fourteenth-replay-20261130-v1"
STREAM_SEAL = "9e3ed096a59fdfc3c323d96c7f89c80b0a3ad296a8252df90d83aa611238d679"
NATIVE_PLAN = "2a669379a01877fafdff41e23219948196a1bacd5d2404978a664e4695294f4d"
BOOT_READ = dict(path=str(RT / "epoch162-fourteenth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="6bcde640a4af707cdfe4c8cfc4784ebdd0636d0c115d7723b56c198bab970c60")


def following_interval(interface_sha256):
    previous_interface = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=interface_sha256)
    interval = successor_interval(previous_interface, (70_075_057, 70_082_390), BOOT_READ, reader,
                              name="fifteenth", previous="fourteenth", bootstrap_generation="1634787220197156",
                              terminal_generation="1634787283046684")
    need(previous_interface["sha256"] == "643372d80cad28a0d7a67c7e7663c934831d55c3963c326ad0dc110c8c5ca723"
         and interval.invocation == "d889b03483ad4b1a908bc9177209e285"
         and interval.grant["sha256"] == "4b121eb3b9cc52caccc750bb6362f286f360519dbb81b4d680bbe4a18c97dc70",
         "different fourteenth replay custody")
    return interval


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore",
                                          "bind", "native", "check-static"))
    parser.add_argument("--previous-interface-sha256", required=True,
                        help="digest returned when sealing the fourteenth operator")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    os.umask(0o077)
    interval = following_interval(args.previous_interface_sha256)
    if args.action == "native":
        from qualify_twelfth162_native import run
        print(json.dumps(run(interval, NATIVE_PLAN)), flush=True)
    elif args.action == "check-static":
        from qualify_twelfth162_static import qualify
        qualify(interval.name, interval.previous, NATIVE_PLAN)
    else:
        run_action(args.action, interval, reader, STREAM_SEAL)
