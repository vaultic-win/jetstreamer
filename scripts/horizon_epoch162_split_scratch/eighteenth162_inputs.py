"""Prepare the eighteenth checkpoint under the sealed seventeenth replay grant."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eighteenth162_read as reader
from eleventh162_source import RT
from second_interval import need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action

PREVIOUS = RT / "epoch162-seventeenth-replay-20261130-v1"
STREAM_SEAL = "2f8280ca594b74cfd446d42bae47d36e3a54e08866494fcb83dc5476bff15e9c"
NATIVE_PLAN = "15b88057f43cfa22bd5cec1f2daa44dfc7fd9d2b7a1cefe5fbdb75de8117e7f4"
BOOT_READ = dict(path=str(RT / "epoch162-seventeenth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="d3c87a496908a01c4c74badccb917dcbb3dd5e6680dfb3eb0e12c562d04bf48b")

VERSION_LIST = dict(path=str(reader.PACKET / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


def following_interval(interface_sha256):
    previous_interface = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=interface_sha256)
    interval = successor_interval(previous_interface, (70_096_378, 70_103_510), BOOT_READ, reader,
                                  name="eighteenth", previous="seventeenth", bootstrap_generation="1634787220150770",
                                  terminal_generation="1634787228358339")
    need(interface_sha256 == "bfa47e79464f7b2e8166b086cd13039122d7829c00e3d2c3047d0efe5abac796"
         and interval.invocation == "f714df321ce84cf9aa3719a84e96cef7"
         and interval.grant["sha256"] == "8dccad86be79756616dff3eebbfffda405b26906bb75e714b13ee296f3ff93e7",
         "different guarded seventeenth replay")
    return replace(interval, version_list=VERSION_LIST)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore",
                                          "bind", "native", "check-static"))
    parser.add_argument("--previous-interface-sha256", required=True,
                        help="digest returned when sealing the seventeenth operator")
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
