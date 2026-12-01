"""Prepare the pinned Bank input for epoch 162 after slot 70,160,025."""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_source import RT, verified_inputs
from second_interval import bind, need, reference
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action
import twentysixth162_read as reader

PREVIOUS = RT / "epoch162-twentyfifth-replay-20261130-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="9fbebafe5bab07aa87f5af8055498ab0b9cbefc0fcf78707411572bc8c459ffa")
BOOT_READ = dict(path=str(RT / "epoch162-twentyfifth-input-20261201-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="20ed6742e6063b7a5674fcfdb22e5256d29c56b54024f88848e9680fcc7494ac")
VERSION_LIST = dict(path=str(reader.PACKET.with_name("epoch162-twentyfirst-input-20261130-v1")
                             / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


SIGNED_BANK = dict(
    path="/home/sol/.jetstreamer-private/horizon-162-successor-vote.jxGc8MbN/votes/reference-70167291.json",
    sha256="c62f0d010f9ca8e9271caa5dd8c8ba26dd53a63fb9a23a52453d788b23977cca",
)


def signed_terminal(interval):
    expected = bind(SIGNED_BANK)
    found = bind(verified_inputs(interval)["terminal_witness"])["bank"]
    need((found["slot"], found["bank_hash"], found["last_blockhash"])
         == (expected["slot"], expected["bank_hash"], expected["last_blockhash"]),
         "independent terminal Bank disagrees with the finalized vote")


def following_interval():
    interval = successor_interval(INTERFACE, (70_153_013, 70_160_025), BOOT_READ, reader,
                                  name="twentysixth", previous="twentyfifth",
                                  bootstrap_generation="1634787224783253",
                                  terminal_generation="1634787246099643")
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
    interval = following_interval()
    if args.action in ("verify", "restore", "bind"):
        signed_terminal(interval)
    run_action(args.action, interval, reader, args.stream_seal)
