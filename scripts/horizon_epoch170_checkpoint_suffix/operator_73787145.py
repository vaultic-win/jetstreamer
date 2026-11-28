"""Prepare the existing guarded launcher and sole-writer handoff for slot 73,787,146."""
from pathlib import Path

import adjacent_hourly170_writer
import hourly170_from_73787145 as route
import registration_73787145 as registration
from derive_ram170_writer import once
from following_prepare import need, read

HERE = Path(__file__).resolve().parent
OLD = route.PREVIOUS / "operator-v1"
OLD_SEAL = "3f865047e22ace4c2f0456933be64e11e69930a7529195503950394bc8039639"


def build(files, owner, package, active, receiver, before):
    previous = read(active["ready"])
    need(previous["adjacent_hourly170_interface"] == route.SCOPE and previous["fifth162_retry_interface"]
         and previous["checkpoint169_73265924_retry_interface"] and previous["closed169_retry"]
         and previous["third143_guard_retry"] and before >= 88, "different operational writer lineage")
    options = dict(old=registration.OLD_PREFIX, old_prior="adjacent_hourly_prior", predecessor="next_hourly170",
                   old_version=82, old_enroll=registration.OLD_ENROLL, prefix=registration.PREFIX,
                   newest_prior="slot73787145_prior", enroll=registration.ENROLL)
    return adjacent_hourly170_writer.build(files, owner, package, active, receiver, before, prefix=registration.PREFIX,
                                           preceding=registration.OLD_PREFIX, cycle_options=options)


def members(files):
    old_issuer = registration.OLD_PREFIX + "_issuer"
    new_issuer = registration.PREFIX + "_issuer"
    old = files[old_issuer + ".py"][0].decode()
    new = old.replace("hourly170_from_73780397", "hourly170_from_73787145")
    new = new.replace(registration.OLD_PREFIX, registration.PREFIX).replace("next_hourly170_interface", "adjacent_hourly170_interface")
    new = once(new, registration.OLD_ENROLL, registration.ENROLL)
    new = once(new, repr(route.preceding.prior.UNIT), repr(route.preceding.UNIT))
    new = once(new, '["whole_roster"]()', '["complete_roster"](False, active143_for_retry=True)')
    new = once(new, 'and source["' + registration.PREFIX + '_receiver"] == BINDING["receiver"]',
               'and source["live143_retry_source"] and source["closed169_retry"] and source["fifth162_retry_interface"]\n'
               '             and source["third143_replacement_recorder"] == ' + repr(registration.RECORDER) + '\n'
               '             and source["' + registration.PREFIX + '_receiver"] == BINDING["receiver"]')
    result = {new_issuer + ".py": new.encode()}
    for name in ("bounded_successor.py", "continuation_progress.py"):
        text = once(files[name][0].decode(), route.PREVIOUS.name, route.ROOT.name)
        if name == "bounded_successor.py":
            text = once(text, 'q = load("' + old_issuer + '")', 'q = load("' + new_issuer + '")')
        result[name] = text.encode()
    for name in ("continuation_dispatch.py", "ram170_workspace.py", "closed_successor.py"):
        result[name] = files[name][0]
    for name in ("next_hourly170_price", "runways_73787145", "next_hourly170", "following_prepare",
                 "hourly170_from_73780397", "hourly170_from_73787145"):
        result[name + ".py"] = (HERE / (name + ".py")).read_bytes()
    return result
