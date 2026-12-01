"""Enroll the private interval after Bank 73,834,369 in the current cadence."""
import receiver_73834369 as receiver
from following_prepare import need, read
from writer_73807326 import next_writer

PREFIX, OLD = receiver.PREFIX, receiver.OLD
ENROLL = "--enroll-170-from-73834369"


def build(files, owner, package, active, sealed, before):
    ready = read(active["ready"])
    need(ready[receiver.OLD_READY] == receiver.route.SCOPE and ready[receiver.OLDER + "_interface"]
         and ready["publication167"] and ready["seventeenth162_interface"] and ready["eighth_hourly143_contract"]
         and ready["checkpoint169_73361960_retry_interface"], "missing tenth 170 interface or an existing sibling registration")
    settings = dict(old=OLD, old_prior="slot73827564_prior", predecessor=receiver.OLDER,
                    old_version=138, old_enroll="--enroll-170-from-73827564", prefix=PREFIX,
                    newest_prior="slot73834369_prior", enroll=ENROLL)
    return next_writer(files, owner, package, active, sealed, before, ready, settings,
                       f"    import {OLD}_status as tenth170", "eleventh170", "tenth")
