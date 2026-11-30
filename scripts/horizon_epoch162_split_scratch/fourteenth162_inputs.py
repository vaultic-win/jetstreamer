"""Prepare the fourteenth checkpoint under the sealed thirteenth replay grant."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fourteenth162_read as reader
from eleventh162_source import RT
from second_interval import need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action

PREVIOUS = RT / "epoch162-thirteenth-replay-20261130-v1"
STREAM_SEAL = "792eae4264a4f6986c94e54c27c0daeb7167025786451d965f37d1645c7de412"
NATIVE_PLAN = "3ab4fe81751a97585f5e198c701748d85b5fea2055193346e70082078c9a156b"
BOOT_READ = dict(path=str(RT / "epoch162-thirteenth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="009f1b5035b8031facd4e03fe036c9880a699e51988d10e4614736933b3ad02c")


def following_interval(interface_sha256):
    previous_interface = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=interface_sha256)
    return successor_interval(previous_interface, (70_068_167, 70_075_056), BOOT_READ, reader,
                              name="fourteenth", previous="thirteenth", bootstrap_generation="1634787219051764",
                              terminal_generation="1634787220197156")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore",
                                          "bind", "native", "check-static"))
    parser.add_argument("--previous-interface-sha256", required=True,
                        help="digest returned when sealing the thirteenth operator")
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
