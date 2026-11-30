"""Enroll the private epoch 170 interval after Bank 73,814,094 in the current cadence."""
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
    return next_writer(files, owner, package, active, sealed, before, ready, settings,
                       f"    import {OLD}_status as next170", "eighth170", "seventh")
