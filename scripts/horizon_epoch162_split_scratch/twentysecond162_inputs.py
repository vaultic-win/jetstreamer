"""Prepare epoch 162's next checkpoint from the drained twenty-first replay."""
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
import twentysecond162_read as reader


PREVIOUS = RT / "epoch162-twentyfirst-replay-20261130-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="afdae0b4f200621d44655ea1f28cba7f89c99054c9dc86671df1433f4f9a22e8")
BOOT_READ = dict(path=str(RT / "epoch162-twentyfirst-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="5fde965548af3b3d8df6452f76293437b5a623cc70743b109064e876417d99f1")
TERMINAL = dict(path=str(PREVIOUS / "split-v1/TERMINAL.json"),
                sha256="120578a209bc0555656e208a446b09fdd77114c1970f4ec1354e08b326f012af")
VERSION_LIST = dict(path=str(reader.PACKET.with_name("epoch162-twentyfirst-input-20261130-v1")
                             / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


def following_interval():
    interval = successor_interval(INTERFACE, (70_124_614, 70_131_572), BOOT_READ, reader,
                                  name="twentysecond", previous="twentyfirst",
                                  bootstrap_generation="1634787223831986",
                                  terminal_generation="1634787226137517")
    terminal = bind(TERMINAL)
    need(interval.invocation == "78e677d9dc7746e6b38b8f08eb37a291"
         and interval.grant["sha256"] == "829c0603f5f2d6bacb6957a02b8d5d3ba2d5d4bd3b0aa59a9ab2b00f88c0d2f0"
         and terminal["private_checkpoint_matched"] and terminal["held"] == interval.held
         and terminal["grant"] == interval.grant, "different drained twenty-first replay")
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
