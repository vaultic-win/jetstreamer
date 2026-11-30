"""Enroll the private epoch 170 interval after Bank 73,814,094 in the current cadence."""
from pathlib import Path

from derive_ram170_writer import once
import receiver_73814094 as receiver
from following_prepare import need, read
from writer_73807326 import next_writer

PREFIX, OLD = receiver.PREFIX, receiver.OLD
ENROLL = "--enroll-170-from-73814094"


def build(files, owner, package, active, sealed, before):
    ready = read(active["ready"])
    need(ready[receiver.OLD_READY] == receiver.route.SCOPE and ready[receiver.OLDER + "_interface"]
         and ready["publication167"] and ready["thirteenth162_interface"] and ready["fifth_hourly143_contract"],
         "missing seventh 170 interface or an existing production registration")
    settings = dict(old=OLD, old_prior="slot73807326_prior", predecessor=receiver.OLDER,
                    old_version=124, enrollment_version=124, old_enroll="--enroll-170-from-73807326",
                    prefix=PREFIX, newest_prior="slot73814094_prior", enroll=ENROLL)
    target, changes = next_writer(files, owner, package, active, sealed, before, ready, settings,
                                  f"    import {OLD}_status as next170", "eighth170", "seventh")
    if "sixth_hourly143_contract" in ready:
        name = f"transition_v{before+1}.py"
        anchor = "    active, closed = prior.native_assignments(fleet)"
        addition = f"""
    import sixth_hourly143
    import eighth170_sibling143
    head = bound(max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns))
    eighth170_sibling143.reconcile(fleet, head, sixth_hourly143, {ready["sixth_hourly143_contract"]!r},
                                  active, closed, checked, need)"""
        changes[name] = once(changes[name].decode(), anchor, anchor+addition).encode()
        changes["eighth170_sibling143.py"] = Path(__file__).with_name("eighth170_sibling143.py").read_bytes()
    return target, changes
