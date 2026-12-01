"""Enroll the private interval after Bank 73,868,047 in the current cadence."""
from pathlib import Path

from derive_ram170_writer import once
import receiver_73868047 as receiver
from following_prepare import need, read
from writer_73807326 import next_writer

PREFIX, OLD = receiver.PREFIX, receiver.OLD
ENROLL = "--enroll-170-from-73868047"


def build(files, owner, package, active, sealed, before):
    ready = read(active["ready"])
    need(ready[receiver.OLD_READY] == receiver.route.SCOPE and ready[receiver.OLDER + "_interface"]
         and ready["publication167"] and ready["seventeenth162_interface"] and ready["eighth_hourly143_contract"]
         and ready["checkpoint169_73361960_retry_interface"], "missing fifteenth 170 interface or an existing sibling registration")
    settings = dict(old=OLD, old_prior="slot73861391_prior", predecessor=receiver.OLDER,
                    old_version=171, old_enroll="--enroll-170-from-73861391", prefix=PREFIX,
                    newest_prior="slot73868047_prior", enroll=ENROLL)
    target, changes = next_writer(files, owner, package, active, sealed, before, ready, settings,
                                  f"    import {OLD}_status as fifteenth170", "sixteenth170", "fifteenth")
    sibling_routes = [name for name in ("twelfth_hourly143", "thirteenth_hourly143")
                      if name + "_contract" in ready]
    if sibling_routes:
        helper = "eighth170_sibling143.py"
        need(files[helper][0] == Path(__file__).with_name(helper).read_bytes(),
             "different sealed inter-observation 143 reader")
        name = f"transition_v{before+1}.py"
        anchor = "    active, closed = prior.native_assignments(fleet)"
        addition = """
    import eighth170_sibling143
    head = bound(max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda path: path.stat().st_mtime_ns))"""
        for module in sibling_routes:
            contract = ready[module + "_contract"]
            addition += f"""
    import {module}
    eighth170_sibling143.reconcile(fleet, head, {module}, {contract!r},
                                  active, closed, checked, need)"""
        source = once(changes[name].decode(), anchor, anchor + addition)
        compile(source, name, "exec")
        changes[name] = source.encode()
    return target, changes
