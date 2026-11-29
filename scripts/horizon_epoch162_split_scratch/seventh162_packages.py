"""Extend the installed whole-fleet price with the seventh epoch 162 interval."""

import ast
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch169_hourly_retry")]
from sixth162_packages import encoded, funcs, header, need, one, read
from seventh162_operator import PKG, SCOPE
from seventh162_scope import BASE, INVOCATION, PRIOR, SLOTS, UNIT
from qualify_seventh162_indexes import INTERFACE
from seventh162_scope import INTERFACE as PREVIOUS_INTERFACE

INDEX = dict(path=str(BASE / "HELD_INDEX_ACCESS.json"),
             sha256="1a5db49b3b13d777a63f8c4df40f6ba196e7c22e3a3512bb447243347ee71f44")


def checked():
    info, proof, prior = map(read, (INTERFACE, INDEX, PREVIOUS_INTERFACE))
    need(info["scope"] == SCOPE and info["previous_interface"] == PREVIOUS_INTERFACE
         and info["provider"]["path"] == str(PKG / "deployment-seal-receipt.json")
         and proof["native"] == info["guard_validation"] and proof["interface"] == INTERFACE
         and proof["previous"] == info["previous"] and proof["production_unit"] == UNIT
         and proof["actual"]["invocation"] == proof["pid1"]["INVOCATION_ID"]
         and proof["pid1"]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
         and len(proof["actual"]["indexes"]) == 3 and proof["guard"]["validated"]
         and not proof["production_started"], "invalid seventh epoch 162 index binding")
    end = read(info["previous"])
    need(prior["scope"] == read(read(SCOPE)["input_pair"])["previous_scope"], "different sixth replay scope")
    need(end["private_checkpoint_matched"] and not end["complete_epoch"] and not end["canonical_writes"]
         and not end["resource_credit_bytes"] and end["held"] == info["previous_held"]
         and end["grant"] == info["previous_grant"] and read(end["held"])["producer_invocation_id"] == INVOCATION
         and end["archive"]["typed_manifest"]["terminal"]["slot"] == SLOTS[0],
         "different retained sixth checkpoint")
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
    old = read(PREVIOUS_INTERFACE)
    content = inherited[inherited.index("def need("):]
    collection = '''    record = peer["bound"](COLLECTION)
    need(record["custody"] == TERMINAL and record["private_checkpoint_matched"]
         and end["held"] == PRIOR_HELD and end["grant"] == PRIOR_GRANT and owner["lease"] == PRIOR_LEASE,
         "different captured fifth 162 output")'''
    content = one(content, collection, '''    need(end["held"] == PRIOR_HELD and end["grant"] == PRIOR_GRANT and owner["lease"] == PRIOR_LEASE,
         "different retained sixth 162 output")''')
    content = one(content, ' and spec["previous_collection"] == COLLECTION', '')
    content = one(content, 'ready["sixth162_collection"] == COLLECTION and ', "")
    content = one(content, 'and previous["owner"]["lease"] == dict(path=str(PRIOR/"split-v1/LEASE.json"),\n'
                  '             sha256="77faa85007c8d5363b520b8b9672bb2cebd3f37237360d6fbaacac895db575aa")',
                  'and previous["owner"]["lease"] == PRIOR_LEASE')
    content = one(content, 'and final["fifth162_producer_residency"]["realized_bytes"] == 0',
                  'and final["sixth162_producer_residency"]["realized_bytes"] == final["fifth162_producer_residency"]["realized_bytes"] == 0')
    content = substitute(content, {
        "fifth_162_third_accounting": "sixth_162_accounting", "sixth_162_accounting": "seventh_162_accounting",
        "sixth162_producer_residency": "seventh162_producer_residency",
        'and final["sixth162_producer_residency"]': 'and final["sixth162_producer_residency"]',
        "sixth_162_predecessor": "seventh_162_predecessor",
        "fifth_terminal": "sixth_terminal", "sixth162_": "seventh162_",
        "162-sixth-replay-20261128-v1": "162-seventh-replay-20261129-v1",
        "162-fifth-replay-20261128-v3": "162-sixth-replay-20261128-v1",
        "horizon-private-162-sixth-enrollment-v1": "horizon-private-162-seventh-enrollment-v1",
        '"d9549a048bdc4673947294053acf3826"': "PRIOR_IID",
        "70_019_040": f"{SLOTS[0]:_}", "70_019_041": f"{SLOTS[0]+1:_}", "70_025_974": f"{SLOTS[1]:_}",
        "[64512,115419006,OUTPUT]": repr(end["image"]),
        "1_725_260_851": f'{end["archive"]["bytes"]:_}',
        "1b814968f65325668323c3b32448bae61e598b3064b001dd209a7f700f5af3cf": end["archive"]["sha256"],
    })
    include = inherited[:inherited.index("INTERFACE = ")]
    return include + header(bindings(info)) + header(dict(FIELD=info["field"], PREVIOUS_UNIT=old["unit"])) + (
        f"ROOT = Path({str(BASE)!r})\nPRIOR = Path({str(PRIOR)!r})\nPKG = Path({str(PKG)!r})\n"
        'TERMINAL = PRIOR_TERMINAL\nIMAGE = Path("/home/sol/.jetstreamer-private")/PRIOR.name/"mutable.ext4"\n\n'
    ) + content


def lane_price(inherited, info):
    preamble = inherited[:inherited.index("INTERFACE = ")]
    preamble = preamble.replace(PRIOR.name, BASE.name).replace("sixth162_", "seventh162_")
    quote = funcs(inherited, "geometry", "quote")
    quote = one(quote, 'and scope["previous_collection"] == spec["previous_collection"] == COLLECTION and spec["held_indexes"] == INDEX',
                'and spec["held_indexes"] == INDEX')
    quote = substitute(quote, {
        "fifth_162_third_accounting": "sixth_162_accounting",
        "sixth_162_accounting": "seventh_162_accounting", "sixth_162_predecessor": "seventh_162_predecessor",
        "operator-54-v3": PKG.name, "fifth_terminal": "sixth_terminal", "sixth162=": "seventh162=",
        "fifth checkpoint custody": "sixth checkpoint custody",
        "sixth 162": "seventh 162", "sixth registration": "seventh registration",
        "sixth gate": "seventh gate", "sixth output": "seventh output",
    })
    return preamble + header(bindings(info)) + "\n" + funcs(inherited, "headroom") + "\nDRAWDOWN = MEASURED\n\n" + quote + "\n"


def latest_lane(text, variable, count):
    pattern = rf'{variable}\["sixth_162_accounting"\] if {variable}\["sixth_162_accounting"\]\["charged"\] else \([^\n]+\)'
    text, updated = re.subn(pattern, lambda m: f'{variable}["seventh_162_accounting"] if '
                            f'{variable}["seventh_162_accounting"]["charged"] else ({m[0]})', text)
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

    put("seventh162_peer.py", peer(source("sixth162_peer.py"), info))
    put("seventh162_price.py", lane_price(source("sixth162_price.py"), info))
    base = source("fifth162_peer.py")
    marker = "def sixth_peer():"
    start, existing = base.split(marker, 1)
    existing = marker + existing
    for name in ("prior_fleet", "sample", "occupant", "apply_resident", "reserve"):
        existing = one(existing, "def " + name + "(", "def sixth_" + name + "(")
    put("fifth162_peer.py", latest_lane(start, "whole", 2) + existing + "\n" +
        (HERE / "seventh162_account.py").read_text())
    put("fifth162_runways.py", latest_lane(source("fifth162_runways.py"), "whole", 1))
    put("price143_floor_retry.py", latest_lane(source("price143_floor_retry.py"), "quote", 1))
    capacity = source("capacity.py")
    capacity = one(capacity,"sixth162=False,", "sixth162=False, seventh162=False,")
    capacity = one(capacity,"later_fifth,fifth162_third,sixth162)", "later_fifth,fifth162_third,sixth162,seventh162)")
    capacity = one(capacity,"'sixth162_price.py',", "'sixth162_price.py','seventh162_peer.py','seventh162_price.py',")
    put("capacity.py",capacity)
    gate = source("successor_price.py")
    old_unit = read(PREVIOUS_INTERFACE)["unit"]
    for quote in ("'", '"'):
        end = quote + old_unit + quote + ")"
        gate = one(gate,end,quote + old_unit + quote + ", " + quote + UNIT + quote + ")")
    put("successor_price.py",gate)
    history = json.loads(source("SOURCE.json"))
    need(history["sixth162_interface"] == PREVIOUS_INTERFACE and history["fourth_hourly143_v4"]
         and "seventh162_interface" not in history, "different shared price parent")
    history.update(revision=revision, prior_shared_price=previous, seventh162_revision=revision,
                   seventh162_interface=INTERFACE, seventh162_indexes=INDEX, seventh162_predecessor=info["previous"])
    out["SOURCE.json"] = encoded(history), 0o444
    return out
