"""Extend the installed whole-fleet price with the eighth epoch 162 interval."""

import ast
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch169_hourly_retry")]
from sixth162_packages import encoded, funcs, header, need, one, read
from eighth162_operator import PKG, SCOPE
from eighth162_scope import BASE, INVOCATION, PRIOR, SLOTS, UNIT
from qualify_eighth162_indexes import INTERFACE
from eighth162_scope import INTERFACE as PREVIOUS_INTERFACE

INDEX = dict(path=str(BASE / "HELD_INDEX_ACCESS.json"),
             sha256="d81cf90ff4c19f44ca792c7f5cc0116cb092876174a40e0cbc1ffbec8bf031d3")


def checked():
    info, proof, prior = map(read, (INTERFACE, INDEX, PREVIOUS_INTERFACE))
    need(info["scope"] == SCOPE and info["previous_interface"] == PREVIOUS_INTERFACE
         and info["provider"]["path"] == str(PKG / "deployment-seal-receipt.json")
         and proof["native"] == info["guard_validation"] and proof["interface"] == INTERFACE
         and proof["previous"] == info["previous"] and proof["production_unit"] == UNIT
         and proof["actual"]["invocation"] == proof["pid1"]["INVOCATION_ID"]
         and proof["pid1"]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
         and len(proof["actual"]["indexes"]) == 3 and proof["guard"]["validated"]
         and not proof["production_started"], "invalid eighth epoch 162 index binding")
    end = read(info["previous"])
    need(prior["scope"] == read(read(SCOPE)["original_inodes"])["scope"], "different seventh replay scope")
    need(end["private_checkpoint_matched"] and not end["complete_epoch"] and not end["canonical_writes"]
         and not end["resource_credit_bytes"] and end["held"] == info["previous_held"]
         and end["grant"] == info["previous_grant"] and read(end["held"])["producer_invocation_id"] == INVOCATION
         and end["archive"]["typed_manifest"]["terminal"]["slot"] == SLOTS[0],
         "different retained seventh checkpoint")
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
    content = one(content, "[64512, 115424309, 3221225472]", repr(end["image"]))
    content = one(content, "1_690_955_080", f'{end["archive"]["bytes"]:_}')
    content = one(content, "8deb9ca83cb4c1e1ba8035588ffe79a2e5aacb00a2138d5c32f8110a44a47fa2",
                  end["archive"]["sha256"])
    content = one(content, 'and final["sixth162_producer_residency"]["realized_bytes"] == final["fifth162_producer_residency"]["realized_bytes"] == 0',
                  'and final["seventh162_producer_residency"]["realized_bytes"] == final["sixth162_producer_residency"]["realized_bytes"] == final["fifth162_producer_residency"]["realized_bytes"] == 0')
    content = substitute(content, {
        "sixth_162_accounting": "seventh_162_accounting",
        "seventh_162_accounting": "eighth_162_accounting",
        '"seventh162_producer_residency" not in final': '"eighth162_producer_residency" not in final',
        'final["seventh162_producer_residency"] =': 'final["eighth162_producer_residency"] =',
        'quote["seventh162_producer_residency"]': 'quote["eighth162_producer_residency"]',
        "seventh_162_predecessor": "eighth_162_predecessor",
        "sixth_terminal": "seventh_terminal",
        "seventh162_": "eighth162_",
        'final["seventh162_producer_residency"]["realized_bytes"]': 'final["seventh162_producer_residency"]["realized_bytes"]',
        "162-seventh-replay-20261129-v1": "162-eighth-replay-20261129-v1",
        "162-sixth-replay-20261128-v1": "162-seventh-replay-20261129-v1",
        "horizon-private-162-seventh-enrollment-v1": "horizon-private-162-eighth-enrollment-v1",
        "70_025_974": f"{SLOTS[0]:_}", "70_025_975": f"{SLOTS[0]+1:_}", "70_032_960": f"{SLOTS[1]:_}",
        "retained sixth 162": "retained seventh 162",
    })
    include = inherited[:inherited.index("INTERFACE = ")]
    return include + header(bindings(info)) + header(dict(FIELD=info["field"], PREVIOUS_UNIT=previous["unit"])) + (
        f"ROOT = Path({str(BASE)!r})\nPRIOR = Path({str(PRIOR)!r})\nPKG = Path({str(PKG)!r})\n"
        'TERMINAL = PRIOR_TERMINAL\nIMAGE = Path("/home/sol/.jetstreamer-private")/PRIOR.name/"mutable.ext4"\n\n'
    ) + content


def lane_price(inherited, info):
    preamble = inherited[:inherited.index("INTERFACE = ")]
    preamble = preamble.replace(PRIOR.name, BASE.name).replace("seventh162_", "eighth162_")
    quote = substitute(funcs(inherited, "geometry", "quote"), {
        "sixth_162_accounting": "seventh_162_accounting",
        "seventh_162_accounting": "eighth_162_accounting",
        "seventh_162_predecessor": "eighth_162_predecessor",
        "operator-54-v1": PKG.name,
        "sixth_terminal": "seventh_terminal",
        "seventh162=": "eighth162=",
        "sixth checkpoint custody": "seventh checkpoint custody",
        "seventh 162": "eighth 162",
        "seventh registration": "eighth registration",
        "seventh gate": "eighth gate",
        "seventh output": "eighth output",
    })
    return preamble + header(bindings(info)) + "\n" + funcs(inherited, "headroom") + "\nDRAWDOWN = MEASURED\n\n" + quote + "\n"


def latest_lane(text, variable, count):
    pattern = rf'{variable}\["seventh_162_accounting"\] if {variable}\["seventh_162_accounting"\]\["charged"\] else \([^\n]+\)'
    text, updated = re.subn(pattern, lambda m: f'{variable}["eighth_162_accounting"] if '
                            f'{variable}["eighth_162_accounting"]["charged"] else ({m[0]})', text)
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

    put("eighth162_peer.py", peer(source("seventh162_peer.py"), info))
    put("eighth162_price.py", lane_price(source("seventh162_price.py"), info))
    base = source("fifth162_peer.py")
    marker = "def seventh_peer():"
    start, existing = base.split(marker, 1)
    existing = marker + existing
    for name in ("prior_fleet", "sample", "occupant", "apply_resident", "reserve"):
        existing = one(existing, "def " + name + "(", "def seventh_" + name + "(")
    put("fifth162_peer.py", latest_lane(start, "whole", 2) + existing + "\n" +
        (HERE / "eighth162_account.py").read_text())
    put("fifth162_runways.py", latest_lane(source("fifth162_runways.py"), "whole", 1))
    put("price143_floor_retry.py", latest_lane(source("price143_floor_retry.py"), "quote", 1))
    capacity = source("capacity.py")
    capacity = one(capacity,"seventh162=False,", "seventh162=False, eighth162=False,")
    capacity = one(capacity,"later_fifth,fifth162_third,sixth162,seventh162)", "later_fifth,fifth162_third,sixth162,seventh162,eighth162)")
    capacity = one(capacity,"'seventh162_price.py',", "'seventh162_price.py','eighth162_peer.py','eighth162_price.py',")
    put("capacity.py",capacity)
    gate = source("successor_price.py")
    old_unit = read(PREVIOUS_INTERFACE)["unit"]
    for quote in ("'", '"'):
        end = quote + old_unit + quote + ")"
        gate = one(gate,end,quote + old_unit + quote + ", " + quote + UNIT + quote + ")")
    put("successor_price.py",gate)
    history = json.loads(source("SOURCE.json"))
    need(history["seventh162_interface"] == PREVIOUS_INTERFACE and history["fourth_hourly143_v4"]
         and "eighth162_interface" not in history, "different shared price parent")
    history.update(revision=revision, prior_shared_price=previous, eighth162_revision=revision,
                   eighth162_interface=INTERFACE, eighth162_indexes=INDEX, eighth162_predecessor=info["previous"])
    out["SOURCE.json"] = encoded(history), 0o444
    return out
