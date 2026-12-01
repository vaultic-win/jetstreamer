"""Prepare the twentieth checkpoint under the sealed nineteenth replay grant."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twentieth162_read as reader
from eleventh162_source import RT
from second_interval import need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action

PREVIOUS = RT / "epoch162-nineteenth-replay-20261130-v1"
STREAM_SEAL = "2c51695daaef21dfd50ca1791167bce3660b3e7a17274a734e0ab514b57de4ac"
NATIVE_PLAN = "5ace229854d936acc22b699761cc0b35355b8747bc7a40569de22e042359bf8e"
BOOT_READ = dict(path=str(RT / "epoch162-nineteenth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="9c85696e267d6bbefa674dcebe49e23a4b8236039261961f5d31e91db75c30cd")

VERSION_LIST = dict(path=str(reader.PACKET / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


def following_interval(interface_sha256):
    previous_interface = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=interface_sha256)
    interval = successor_interval(previous_interface, (70_110_407, 70_117_620), BOOT_READ, reader,
                                  name="twentieth", previous="nineteenth", bootstrap_generation="1634787222178692",
                                  terminal_generation="1634787220657506")
    need(interface_sha256 == "422b79c445a79601dbb19c64a85987ebe38760a31548962e8a6431091c944aa9"
         and interval.invocation == "78afa0223f644b61ae6a43a1ac409165"
         and interval.grant["sha256"] == "cb588a020e586e175a514b667e843f9317a496f6c1cf0f0a45056f726796f251",
         "different guarded nineteenth replay")
    return replace(interval, version_list=VERSION_LIST)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore",
                                          "bind", "native", "check-static"))
    parser.add_argument("--previous-interface-sha256", required=True,
                        help="digest returned when sealing the nineteenth operator")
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
