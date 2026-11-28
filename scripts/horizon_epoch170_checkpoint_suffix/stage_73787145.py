"""Seal the private 73,787,146 registration against a pinned complete roster and its sole writer."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage_adjacent_hourly170 as shared
import hourly170_from_73787145 as route
import operator_73787145 as operator
import registration_73787145 as observer
from following_prepare import need, read

components = (route, observer, observer, operator, operator)
sources = ("stage_73787145.py", "qualify_73787145.py", "handoff_73787145.py", "registration_73787145.py", "operator_73787145.py",
           "runways_73787145.py", "hourly170_from_73787145.py",
           "../horizon_epoch143_bounded_entry_20261126_v1/writer/stage_recorder143_replacement.py",
           "../horizon_epoch143_bounded_entry_20261126_v1/writer/recorder143_replacement.py")


def stage(component, price=None, owner=None, passed=None):
    if component != "receiver":
        need(passed or not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt")
             and all(os.path.ismount(path) for path in (shared.PRICES, shared.WRITERS, route.ROOT)),
             "unqualified registration outside the private fixture")
    if passed:
        evidence = read(passed)
        need((evidence["previous_writer"]["sha256"] == owner or component == "operator") and evidence["scope"] == observer.INTERFACE
             and evidence["receiver"] == shared.frozen(route.ROOT / "observer-modules-v1/deployment-seal-receipt.json")
             and evidence["held_projection"]["registered"] and evidence["held_projection"]["postguard_refused"]
             and evidence["negative_ram"] < 0 and evidence["cutover"]["old_process"]
             and evidence["recorder"]["phase"] == "standby" and evidence["recorder"]["operator"] == observer.RECORDER
             and not evidence["producer_mutations"], "wrong receiver or incomplete native registration fixture")
    return shared.stage(component, observer.INTERFACE["sha256"], price, owner, passed, registration=sys.modules[__name__])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=("receiver", "price", "writer", "operator"))
    parser.add_argument("--price-sha256")
    parser.add_argument("--writer-owner-sha256")
    parser.add_argument("--qualification", nargs=2, metavar=("PATH", "SHA256"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the validated native sealer")
    need(args.component == "receiver" or (args.qualification and args.price_sha256 and args.writer_owner_sha256),
         "supply the qualified source price and writer hashes")
    if args.component != "receiver":
        passed = dict(zip(("path", "sha256"), args.qualification, strict=True))
    else:
        passed = None
    os.umask(0o077)
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        result = stage(args.component, args.price_sha256, args.writer_owner_sha256, passed)
    print(json.dumps(result), flush=True)
