"""Prepare the nineteenth checkpoint under the sealed eighteenth replay grant."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nineteenth162_read as reader
from eleventh162_source import RT
from second_interval import need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action

PREVIOUS = RT / "epoch162-eighteenth-replay-20261130-v1"
STREAM_SEAL = "50e58aa790bcc0bc6eaa59d4256ad156d2e91f8c84c827fefb90fdfc66771747"
NATIVE_PLAN = "2eddab0b4db11b6e80e3944e23aba8e3bcb3c80edc3ca23fa7c08adb97792de1"
BOOT_READ = dict(path=str(RT / "epoch162-eighteenth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="2e51d5b96d4b8dbcca95c596e540cccbd91bc97ffcd3ccdb0def95286d4c5d99")

VERSION_LIST = dict(path=str(reader.PACKET / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


def following_interval(interface_sha256):
    previous_interface = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=interface_sha256)
    interval = successor_interval(previous_interface, (70_103_511, 70_110_406), BOOT_READ, reader,
                                  name="nineteenth", previous="eighteenth", bootstrap_generation="1634787228358339",
                                  terminal_generation="1634787222178692")
    need(interface_sha256 == "60283a58514a6650ebfc54c29befed313544db2137bac93d410a149f13a597a9"
         and interval.invocation == "63a7304e4e124ac9b12239596005cd99"
         and interval.grant["sha256"] == "5fd56c9e0db19206e25e94e5a55506ef7fdf3d4631f438d8354abd0ee0d7f8a0",
         "different guarded eighteenth replay")
    return replace(interval, version_list=VERSION_LIST)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore",
                                          "bind", "native", "check-static"))
    parser.add_argument("--previous-interface-sha256", required=True,
                        help="digest returned when sealing the eighteenth operator")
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
