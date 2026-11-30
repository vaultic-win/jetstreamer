"""Prepare the seventeenth checkpoint under the sealed sixteenth replay grant."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seventeenth162_read as reader
from eleventh162_source import RT
from second_interval import need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action

PREVIOUS = RT / "epoch162-sixteenth-replay-20261130-v1"
STREAM_SEAL = "e1118df0f0fc52c4e9d9e0f0e2b5ea3989ca7fbe4ffb249166bffaeb01abef46"
NATIVE_PLAN = "a972eb722364d5de7b0579b7d4087f06a0883604f55cfb9159fd84fb81af8a98"
BOOT_READ = dict(path=str(RT / "epoch162-sixteenth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="a11e0509080332620a014cd679da1e38ae514213ef8b5a4ab55eb432d2ec2455")

VERSION_LIST = dict(path=str(reader.PACKET / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


def following_interval(interface_sha256):
    previous_interface = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=interface_sha256)
    interval = successor_interval(previous_interface, (70_089_330, 70_096_377), BOOT_READ, reader,
                                  name="seventeenth", previous="sixteenth", bootstrap_generation="1634787226079483",
                                  terminal_generation="1634787220150770")
    need(interface_sha256 == "a44372cb1aed125c7d2ee025d51a635a8e8ba7b3b8e64105711f3553657ffe83"
         and interval.invocation == "7a56795d11cf4075b25c2a981fb8d8e7"
         and interval.grant["sha256"] == "c76af18abd68d0771d2de8cc68d8d30de8dc5cf85b484e48f0b72b66ee794deb",
         "different guarded sixteenth replay")
    return replace(interval, version_list=VERSION_LIST)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore",
                                          "bind", "native", "check-static"))
    parser.add_argument("--previous-interface-sha256", required=True,
                        help="digest returned when sealing the sixteenth operator")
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
