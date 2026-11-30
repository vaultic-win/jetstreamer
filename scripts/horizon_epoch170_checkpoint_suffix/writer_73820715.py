"""Enroll the private interval after Bank 73,820,715 in the current cadence."""
import receiver_73820715 as receiver
from following_prepare import need, read
from writer_73807326 import next_writer

PREFIX, OLD = receiver.PREFIX, receiver.OLD
ENROLL = "--enroll-170-from-73820715"


def build(files, owner, package, active, sealed, before):
    ready = read(active["ready"])
    need(ready[receiver.OLD_READY] == receiver.route.SCOPE and ready[receiver.OLDER + "_interface"]
         and ready["publication167"] and ready["fifteenth162_interface"] and ready["sixth_hourly143_contract"]
         and ready["successor169_interface"], "missing eighth 170 interface or an existing sibling registration")
    settings = dict(old=OLD, old_prior="slot73814094_prior", predecessor=receiver.OLDER,
                    old_version=129, old_enroll="--enroll-170-from-73814094", prefix=PREFIX,
                    newest_prior="slot73820715_prior", enroll=ENROLL)
    return next_writer(files, owner, package, active, sealed, before, ready, settings,
                       f"    import {OLD}_status as eighth170", "ninth170", "eighth")
