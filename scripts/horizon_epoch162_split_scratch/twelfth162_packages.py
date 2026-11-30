"""Extend the installed whole-fleet price with the twelfth epoch 162 interval."""

import ast
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch169_hourly_retry")]
from sixth162_packages import encoded, funcs, header, need, one, read
from twelfth162_operator import BASE, UNIT
from twelfth162_scope import TWELFTH
PKG = BASE / "operator-54-v1"
SCOPE_PATH = BASE / "SCOPE_54.json"
PRIOR = TWELFTH.predecessor
BOOT, LAST, IID = TWELFTH.boot, TWELFTH.last, TWELFTH.invocation
from qualify_twelfth162_indexes import INTERFACE
from twelfth162_scope import INTERFACE as PREVIOUS_INTERFACE
from second_interval import reference

INDEX = reference(BASE / "HELD_INDEX_ACCESS.json")
SCOPE = reference(SCOPE_PATH)
SLOTS = (BOOT, LAST)
INVOCATION = IID


def checked():
    info, proof, prior = map(read, (INTERFACE, INDEX, PREVIOUS_INTERFACE))
    need(info["scope"] == SCOPE and info["previous_interface"] == PREVIOUS_INTERFACE
         and info["provider"]["path"] == str(PKG / "deployment-seal-receipt.json")
         and proof["native"] == info["guard_validation"] and proof["interface"] == INTERFACE
         and proof["previous"] == info["previous"] and proof["production_unit"] == UNIT
         and proof["actual"]["invocation"] == proof["pid1"]["INVOCATION_ID"]
         and proof["pid1"]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
         and len(proof["actual"]["indexes"]) == 3 and proof["guard"]["validated"]
         and not proof["production_started"], "invalid twelfth epoch 162 index binding")
    end = read(info["previous"])
    need(read(prior["scope"])["original_inodes"] == read(SCOPE)["original_inodes"], "different eleventh replay scope")
    need(end["private_checkpoint_matched"] and not end["complete_epoch"] and not end["canonical_writes"]
         and not end["resource_credit_bytes"] and end["held"] == info["previous_held"]
         and end["grant"] == info["previous_grant"] and read(end["held"])["producer_invocation_id"] == INVOCATION
         and end["archive"]["typed_manifest"]["terminal"]["slot"] == SLOTS[0],
         "different retained eleventh checkpoint")
    return info


def bindings(info):
    return dict(INTERFACE=INTERFACE, SCOPE=SCOPE, INDEX=INDEX, UNIT=UNIT, PRIOR_IID=INVOCATION,
                PRIOR_HELD=info["previous_held"], PRIOR_LEASE=info["previous_lease"], PRIOR_GRANT=info["previous_grant"],
                PRIOR_TERMINAL=info["previous"], PROVIDER=info["provider"], READER=info["reader"])


def substitute(text, replacements):
    pattern = "|".join(re.escape(key) for key in sorted(replacements, key=len, reverse=True))
    return re.sub(pattern, lambda match: replacements[match[0]], text)


def peer(inherited, info):
    end = read(info["previous"])
    previous = read(PREVIOUS_INTERFACE)
    content = inherited[inherited.index("def need("):]
    older = read(previous["previous"])
    content = one(content, repr(older["image"]), repr(end["image"]))
    content = one(content, f'{older["archive"]["bytes"]:_}', f'{end["archive"]["bytes"]:_}')
    content = one(content, older["archive"]["sha256"], end["archive"]["sha256"])
    previous_ram = 'and final["tenth162_producer_residency"]["realized_bytes"]'
    with_previous = 'and final["eleventh162_producer_residency"]["realized_bytes"] == final["tenth162_producer_residency"]["realized_bytes"]'
    content = one(content, previous_ram, with_previous)
    content = substitute(content, {
        "tenth_162_accounting": "eleventh_162_accounting",
        "eleventh_162_accounting": "twelfth_162_accounting",
        '"eleventh162_producer_residency" not in final': '"twelfth162_producer_residency" not in final',
        'final["eleventh162_producer_residency"] =': 'final["twelfth162_producer_residency"] =',
        'quote["eleventh162_producer_residency"]': 'quote["twelfth162_producer_residency"]',
        "eleventh_162_predecessor": "twelfth_162_predecessor",
        "tenth_terminal": "eleventh_terminal",
        "eleventh162_": "twelfth162_",
        'final["eleventh162_producer_residency"]["realized_bytes"]': 'final["eleventh162_producer_residency"]["realized_bytes"]',
        "162-eleventh-replay-20261130-v1": "162-twelfth-replay-20261130-v1",
        "162-tenth-replay-20261130-v1": "162-eleventh-replay-20261130-v1",
        "horizon-private-162-eleventh-enrollment-v1": "horizon-private-162-twelfth-enrollment-v1",
        "70_054_025": f"{SLOTS[0]:_}", "70_054_026": f"{SLOTS[0]+1:_}", "70_061_148": f"{SLOTS[1]:_}",
        "retained tenth 162": "retained eleventh 162",
    })
    include = inherited[:inherited.index("INTERFACE = ")]
    return include + header(bindings(info)) + header(dict(FIELD=info["field"], PREVIOUS_UNIT=previous["unit"])) + (
        f"ROOT = Path({str(BASE)!r})\nPRIOR = Path({str(PRIOR)!r})\nPKG = Path({str(PKG)!r})\n"
        'TERMINAL = PRIOR_TERMINAL\nIMAGE = Path("/home/sol/.jetstreamer-private")/PRIOR.name/"mutable.ext4"\n\n'
    ) + content


def lane_price(inherited, info):
    preamble = inherited[:inherited.index("INTERFACE = ")]
    preamble = preamble.replace(PRIOR.name, BASE.name).replace("eleventh162_", "twelfth162_")
    quote = substitute(funcs(inherited, "quote"), {
        "eleventh_162_accounting": "twelfth_162_accounting",
        "eleventh_162_predecessor": "twelfth_162_predecessor",
        "tenth_terminal": "eleventh_terminal",
        "eleventh162=": "twelfth162=",
        "eleventh registration": "twelfth registration",
        "eleventh gate": "twelfth gate",
        "eleventh output": "twelfth output",
    })
    return preamble + header(bindings(info)) + "\n" + (HERE / "twelfth162_geometry.py").read_text() + "\n" + quote + "\n"


def latest_lane(text, variable, count):
    pattern = rf'{variable}\["eleventh_162_accounting"\] if {variable}\["eleventh_162_accounting"\]\["charged"\] else \([^\n]+\)'
    text, updated = re.subn(pattern, lambda m: f'{variable}["twelfth_162_accounting"] if '
                            f'{variable}["twelfth_162_accounting"]["charged"] else ({m[0]})', text)
    need(updated == count, "different shared epoch 162 operand")
    return text


def price(files, parent, dest, previous, revision):
    info = checked()
    out = {name:(data.replace(bytes(parent),bytes(dest)) if name.endswith(".py") else data, mode)
           for name,(data,mode) in files.items() if name != "SHA256SUMS"}

    def source(name):
        return out[name][0].decode()

    def put(name, text):
        ast.parse(text, filename=name)
        out[name] = (text.encode(), out.get(name,(None,0o444))[1])

    put("twelfth162_peer.py", peer(source("eleventh162_peer.py"), info))
    put("twelfth162_price.py", lane_price(source("eleventh162_price.py"), info))
    put("twelfth162_physical.py", (HERE / "next162_physical.py").read_text())
    base = source("fifth162_peer.py")
    marker = "def eleventh_peer():"
    start, existing = base.split(marker, 1)
    existing = marker + existing
    for name in ("prior_fleet", "sample", "occupant", "apply_resident", "reserve"):
        existing = one(existing, "def " + name + "(", "def eleventh_" + name + "(")
    put("fifth162_peer.py", latest_lane(start, "whole", 2) + existing + "\n" +
        (HERE / "twelfth162_account.py").read_text())
    put("fifth162_runways.py", latest_lane(source("fifth162_runways.py"), "whole", 1))
    put("price143_floor_retry.py", latest_lane(source("price143_floor_retry.py"), "quote", 1))
    capacity = source("capacity.py")
    capacity = one(capacity,"eleventh162=False,", "eleventh162=False, twelfth162=False,")
    capacity = one(capacity,"later_fifth,fifth162_third,sixth162,seventh162,eighth162,ninth162,tenth162,eleventh162)", "later_fifth,fifth162_third,sixth162,seventh162,eighth162,ninth162,tenth162,eleventh162,twelfth162)")
    capacity = one(capacity,"'eleventh162_price.py',", "'eleventh162_price.py','twelfth162_peer.py','twelfth162_price.py','twelfth162_physical.py',")
    put("capacity.py",capacity)
    gate = source("successor_price.py")
    old_unit = read(PREVIOUS_INTERFACE)["unit"]
    for quote in ("'", '"'):
        end = quote + old_unit + quote + ")"
        gate = one(gate,end,quote + old_unit + quote + ", " + quote + UNIT + quote + ")")
    put("successor_price.py",gate)
    history = json.loads(source("SOURCE.json"))
    need(history["eleventh162_interface"] == PREVIOUS_INTERFACE and history["fourth_hourly143_v4"]
         and "twelfth162_interface" not in history, "different shared price parent")
    history.update(revision=revision, prior_shared_price=previous, twelfth162_revision=revision,
                   twelfth162_interface=INTERFACE, twelfth162_indexes=INDEX, twelfth162_predecessor=info["previous"])
    out["SOURCE.json"] = encoded(history), 0o444
    return out
