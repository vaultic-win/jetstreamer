"""Prepare the pinned Bank input for epoch 162 after slot 70,153,012."""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_source import RT
from second_interval import bind, need, reference
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action
import twentyfifth162_read as reader

PREVIOUS = RT / "epoch162-twentyfourth-replay-20261130-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="4c2d9f79f1aa35fee1451805a4d4f6f473cb1ec2aab16ff3aa4a349708247f5f")
BOOT_READ = dict(path=str(RT / "epoch162-twentyfourth-input-20261201-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="b2dd07f5551c88a2c3343b1ac9059c8b2a0da9dec780447c572bf16bd6331efd")
VERSION_LIST = dict(path=str(reader.PACKET.with_name("epoch162-twentyfirst-input-20261130-v1")
                             / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


def following_interval():
    interval = successor_interval(INTERFACE, (70_145_978, 70_153_012), BOOT_READ, reader,
                                  name="twentyfifth", previous="twentyfourth",
                                  bootstrap_generation="1634787318955706",
                                  terminal_generation="1634787224783253")
    grant = bind(interval.grant)
    enrollment = reference(PREVIOUS / "SPLIT162_ENROLLMENT.json")
    need(re.fullmatch("[0-9a-f]{32}", interval.invocation)
         and bind(grant["postguard"])["enrollment"] == enrollment
         and bind(enrollment)["interface"] == INTERFACE
         and bind(interval.source)["preceding_terminal"] == bind(BOOT_READ)["receipt"],
         "different guarded predecessor enrollment or bootstrap Bank")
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
