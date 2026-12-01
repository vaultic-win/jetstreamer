"""Prepare the pinned Bank input for epoch 162 after slot 70,145,977."""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_source import RT
from second_interval import bind, need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action
import twentyfourth162_read as reader

PREVIOUS = RT / "epoch162-twentythird-replay-20261130-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="d5781c0b963a2bdab0cd6aaa8da48187a551aee370471648d2af755100979cdd")
BOOT_READ = dict(path=str(RT / "epoch162-twentythird-input-20261201-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="fc4a91e782f372b9b29b743d767a7c5277832e0ef31e791571a7a61d309db73f")
VERSION_LIST = dict(path=str(reader.PACKET.with_name("epoch162-twentyfirst-input-20261130-v1")
                             / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


def following_interval():
    interval = successor_interval(INTERFACE, (70_138_706, 70_145_977), BOOT_READ, reader,
                                  name="twentyfourth", previous="twentythird",
                                  bootstrap_generation="1634787224133667",
                                  terminal_generation="1634787318955706")
    need(interval.invocation == "591b475abc6647e2a513850d985c37a6"
         and interval.grant["sha256"] == "58e839588a095c174e0247326973e0497a37c9479f925d0c28690bb1aa4970b9"
         and bind(interval.source)["preceding_terminal"] == bind(BOOT_READ)["receipt"],
         "different guarded predecessor or independent bootstrap Bank")
    return replace(interval, version_list=VERSION_LIST)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap",
                                           "restore", "bind"))
    parser.add_argument("--stream-seal", default="")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    need(args.action != "stream" or re.fullmatch("[0-9a-f]{64}", args.stream_seal),
         "the terminal stream needs its deployment seal")
    run_action(args.action, following_interval(), reader, args.stream_seal)
