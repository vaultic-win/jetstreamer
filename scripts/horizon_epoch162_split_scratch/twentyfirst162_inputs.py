"""Prepare the next checkpoint under epoch 162’s twentieth replay grant."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_source import RT
from second_interval import need
from thirteenth162_inputs import successor_interval
import twentyfirst162_read as reader
from twelfth162_inputs import run_action


PREVIOUS = RT / "epoch162-twentieth-replay-20261130-v1"
PREVIOUS_INTERFACE = "7a0ceb604825c77e3f667d0187ea95ea5721bbf057f1b03a6ca1d68727e73968"
STREAM_SEAL = "a0941c082f03ce1106d0326c8bccc335ab00351d7c3b1148bcd9c9172c6ce2d9"
NATIVE_PLAN = "5c1840326c97975a90a04cf4b91ec45b9dd7628bd572a4cfb9979c6ab6bb462f"
BOOT_READ = dict(path=str(RT / "epoch162-twentieth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="4ba5396789d888383c022c64b6b4e3315ca971c7f7a2f0a2f135f2c98bace159")
VERSION_LIST = dict(path=str(reader.PACKET / "NY5_HOURLY_ALL_VERSIONS.txt"),
                    sha256="b6ddc814355e015b9d515bca50908a88a7b32f14d7f9d1cd89d06a6a3493b3ee")


def following_interval():
    interface = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=PREVIOUS_INTERFACE)
    interval = successor_interval(interface, (70_117_621, 70_124_613), BOOT_READ, reader,
                                  name="twentyfirst", previous="twentieth", bootstrap_generation="1634787220657506",
                                  terminal_generation="1634787223831986")
    need(interval.invocation == "b759d9406270487e9cc2c2c899b5f2c8"
         and interval.grant["sha256"] == "00eebf86cfa156fd1f3b0e131055480f809437a81a13f9b1772308c1ec652afe",
         "different guarded twentieth replay")
    return replace(interval, version_list=VERSION_LIST)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore",
                                          "bind", "native", "check-static"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    os.umask(0o077)
    interval = following_interval()
    if args.action == "native":
        from qualify_twelfth162_native import run
        print(json.dumps(run(interval, NATIVE_PLAN)), flush=True)
    elif args.action == "check-static":
        from qualify_twelfth162_static import qualify
        qualify(interval.name, interval.previous, NATIVE_PLAN)
    else:
        run_action(args.action, interval, reader, STREAM_SEAL)
