"""Seal the 170 registration against the fourth 143 and fifth 162 witness lineage."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stage_adjacent_hourly170 as shared
import hourly170_from_73794079 as route
import registration_73794079 as observer
import operator_73794079 as operator
from following_prepare import need, read

components = (route,observer,observer,operator,operator)
sources = ("stage_73794079.py","registration_73794079.py","operator_73794079.py","registration_73787145.py",
           "qualify_73787145.py","handoff_73787145.py","hourly170_from_73787145.py","hourly170_from_73794079.py",
           "runways_73787145.py","runways_73794079.py","fixture_writer_cutover.py","fixture_73794079.py")


def stage(component, price=None, owner=None, passed=None):
    if component!="receiver":
        need(passed or not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt")
             and all(os.path.ismount(p) for p in (shared.PRICES,shared.WRITERS,route.ROOT)),
             "candidate-only until the isolated qualification passes")
    if passed:
        check = read(passed)
        cut = check["cutover"]["native"]
        need(check["previous_writer"]["sha256"]==observer.PARENT_WRITER and check["previous_price"]["sha256"]==observer.PARENT_PRICE
             and check["scope"]==observer.INTERFACE and check["receiver"]==shared.frozen(route.ROOT/"observer-modules-v1/deployment-seal-receipt.json")
             and check["held_projection"]["registered"] and check["held_projection"]["postguard_refused"]
             and check["negative_ram"]<0 and check["negative_disk"]<0 and check["cutover"]["old_process"]
             and cut["exact_cli_exit"]==0 and cut["fixture_lock_transferred"] and cut["source_clock"]==cut["end_clock"]
             and not cut["production_lock_transferred"] and not check["producer_mutations"]
             and check["cutover"]["projection"]["worker_projected"] and check["cutover"]["projection"]["bootstrap_projected"]
             and len(check["cutover"]["projection"]["foreign_refusals"]) == 11
             and check["recorder"]["operator"]==observer.RECORDER and check["candidate"]["verification172"]["started"],
             "incomplete guarded, peer, clock or operator qualification")
    return shared.stage(component,observer.INTERFACE["sha256"],price,owner,passed,registration=sys.modules[__name__])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component",choices=("receiver","price","writer","operator"))
    parser.add_argument("--price-sha256")
    parser.add_argument("--writer-owner-sha256")
    parser.add_argument("--qualification",nargs=2,metavar=("PATH","SHA256"))
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__ and (args.component=="receiver" or args.qualification and args.price_sha256 and args.writer_owner_sha256),
         "use checked issuance arguments")
    checked=dict(zip(("path","sha256"),args.qualification,strict=True)) if args.qualification else None
    os.umask(0o077)
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        print(json.dumps(stage(args.component,args.price_sha256,args.writer_owner_sha256,checked)),flush=True)
