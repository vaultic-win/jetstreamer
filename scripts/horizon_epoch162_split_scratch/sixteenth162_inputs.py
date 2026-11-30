"""Prepare the sixteenth checkpoint under the sealed fifteenth replay grant."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixteenth162_read as reader
from eleventh162_source import RT
from second_interval import need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action

PREVIOUS = RT / "epoch162-fifteenth-replay-20261130-v1"
STREAM_SEAL = "7111d9e1a5c1e0a4882e3491873dcaa16c49257a30bdb72d7663455a4d336afb"
NATIVE_PLAN = "925516008c5dd24211fcbfc1f4ae302b206f2712d9070eca411f479a7ce30c59"
BOOT_READ = dict(path=str(RT / "epoch162-fifteenth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="8b163b48395df81a80c1fd9f3b3ea1793556495da044d9befad0154a5c231a45")


def following_interval(interface_sha256):
    previous_interface = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=interface_sha256)
    interval = successor_interval(previous_interface, (70_082_391, 70_089_329), BOOT_READ, reader,
                              name="sixteenth", previous="fifteenth", bootstrap_generation="1634787283046684",
                              terminal_generation="1634787226079483")
    need(interface_sha256 == "d7c1bacfb86a93acd4755e1a2907a63c83f55604753a3f95cbeb08cc385bac9d"
         and interval.invocation == "7cb80ee21cd64b5eb45f6ff7a981d28a"
         and interval.grant["sha256"] == "edb28d6015266e50609a5d13cd7f5cfe5174dd29684bdbeee3ad2e7a048dd375",
         "different guarded fifteenth replay")
    return interval


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore",
                                          "bind", "native", "check-static"))
    parser.add_argument("--previous-interface-sha256", required=True,
                        help="digest returned when sealing the fifteenth operator")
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
