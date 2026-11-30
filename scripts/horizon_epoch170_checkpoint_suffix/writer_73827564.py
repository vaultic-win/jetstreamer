"""Enroll the private interval after Bank 73,827,564 in the current cadence."""
import receiver_73827564 as receiver
from following_prepare import need, read
from writer_73807326 import next_writer

PREFIX, OLD = receiver.PREFIX, receiver.OLD
ENROLL = "--enroll-170-from-73827564"


def build(files, owner, package, active, sealed, before):
    ready = read(active["ready"])
    need(ready[receiver.OLD_READY] == receiver.route.SCOPE and ready[receiver.OLDER + "_interface"]
         and ready["publication167"] and ready["sixteenth162_interface"] and ready["seventh_hourly143_contract"]
         and ready["checkpoint169_73355110_interface"], "missing ninth 170 interface or an existing sibling registration")
    settings = dict(old=OLD, old_prior="slot73820715_prior", predecessor=receiver.OLDER,
                    old_version=134, old_enroll="--enroll-170-from-73820715", prefix=PREFIX,
                    newest_prior="slot73827564_prior", enroll=ENROLL)
    return next_writer(files, owner, package, active, sealed, before, ready, settings,
                       f"    import {OLD}_status as ninth170", "tenth170", "ninth")
