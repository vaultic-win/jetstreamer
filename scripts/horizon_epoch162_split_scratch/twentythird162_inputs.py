"""Prepare the pinned Bank input for epoch 162 after slot 70,138,705."""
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
import twentythird162_read as reader

PREVIOUS = RT / "epoch162-twentysecond-replay-20261130-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="362006d38df942822390e83b5552a1fd042f877a8c912680a70fed12f1dbb586")
BOOT_READ = dict(path=str(RT / "epoch162-twentysecond-input-20261201-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="a2bf684b54af87f05a9735c12ac94a559ae64c34ac342bcb2273a4e9a7913c3a")
VERSION_LIST = dict(path=str(reader.PACKET.with_name("epoch162-twentyfirst-input-20261130-v1")
                             / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


def following_interval():
    interval = successor_interval(INTERFACE, (70_131_573, 70_138_705), BOOT_READ, reader,
                                  name="twentythird", previous="twentysecond",
                                  bootstrap_generation="1634787226137517",
                                  terminal_generation="1634787224133667")
    need(interval.invocation == "9add8343be5843a5b84aec887d09f37d"
         and interval.grant["sha256"] == "557ccd8d1e03ae32d2f37ec52c43e2a5840053ed47e19c10f4589dcae2e2d863"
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
