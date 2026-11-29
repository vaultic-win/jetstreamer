"""Derive the epoch 162 interval-six registration from the installed complete roster."""
import ast
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch169_hourly_retry")]
import sixth162_release as release
import sixth162_operator as op
from checkpoint169_registration import frozen, need, read
from fifth162_retry_packages import one, encoded

INTERFACE = dict(path=str(release.INTERFACE_FILE), sha256="8eec5f3c3dc3efff522187bcccb39685792d01c77bfe92d690af6947594ebb29")
INDEX = dict(path=str(op.BASE / "HELD_INDEX_ACCESS.json"), sha256="3a08f8851f1dc50208d50aa738eb7c4795dd2e727dac901ddf1d3d0a4fb1d89f")


def checked():
    info, baseline, evidence = map(read, (INTERFACE, release.BASELINE, INDEX))
    *_, collection, terminal = op.predecessor()
    need(info["prior_operator_interface"] == evidence["interface"] == release.BASELINE
         and info["previous_collection"] == collection and info["previous"] == evidence["previous"] == terminal
         and info["provider"] == frozen(release.PACKAGE / "deployment-seal-receipt.json")
         and info["reader"] == frozen(release.PACKAGE / "status162.py") and evidence["native"] == op.STATIC
         and all(info[k] == baseline[k] for k in ("scope","gate","guard","guard_validation","bootstrap","terminal","previous_held","previous_grant","previous_lease"))
         and evidence["actual"]["invocation"] == evidence["pid1"]["INVOCATION_ID"] and evidence["pid1"]["MESSAGE_ID"] == op.SUCCESS
         and evidence["helper"]["sha256"] == frozen(release.PACKAGE / "held162_outcome.py")["sha256"]
         and len(evidence["actual"]["indexes"]) == 3 and not evidence["production_started"], "unqualified sixth 162 interface")
    return info


def funcs(text, *names):
    nodes = {n.name:n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)}
    lines = text.splitlines(keepends=True)
    return "\n\n".join("".join(lines[nodes[n].lineno-1:nodes[n].end_lineno]) for n in names)


def bindings(info):
    return dict(INTERFACE=INTERFACE, SCOPE=op.SCOPE, INDEX=INDEX, UNIT=op.UNIT, PRIOR_IID=op.IID,
                PRIOR_HELD=info["previous_held"], PRIOR_LEASE=info["previous_lease"], PRIOR_GRANT=info["previous_grant"],
                PRIOR_TERMINAL=info["previous"], COLLECTION=info["previous_collection"], PROVIDER=info["provider"], READER=info["reader"])


def header(values):
    return "".join(f"{k} = {v!r}\n" for k,v in values.items())


def peer(base, recent, info):
    fifth = read(op.PRIOR)
    common = funcs(recent, "need", "prior_fleet", "custody", "occupant", "compare_samples", "apply_resident", "reserve",
                   "sample_retry", "sample", "process_ticks", "compact_resident")
    common += "\n\n" + funcs(base, "enrollment", "registered_writer")
    # Replace complete inherited identifiers together. The new predecessor has the former producer's name.
    replacements = {
        "fifth_162_third_accounting":op.ACCOUNT, "fourth_162_accounting":"fifth_162_third_accounting",
        "fifth162_producer_residency":"sixth162_producer_residency", "fifth_162_predecessor":"sixth_162_predecessor",
        "fifth162_":"sixth162_", "fourth_terminal":"fifth_terminal", "horizon-private-162-fifth-enrollment-v1":"horizon-private-162-sixth-enrollment-v1",
        "162-fourth-replay-20261128-v1":"162-fifth-replay-20261128-v3", "162-fifth-replay-20261128-v3":"162-sixth-replay-20261128-v1",
        "51a6bb9ffc6940d691d01dfce97aff7a":op.IID, "5eef5c4bb7dd2f3bb61203b816f7a1f1a553ca62d9a0dcd578cee851b0b2dd03":info["previous_lease"]["sha256"],
        "70_011_988":"70_019_040", "70_011_989":"70_019_041", "70_019_040":"70_025_974",
        "[64512,120259727,OUTPUT]":"[64512,115419006,OUTPUT]", "1_780_806_534":"1_725_260_851",
        "9818a81afd073dbab2ceb41ca21f30ab29db9ab9f1a27d4c78afb4aa7ae69546":"1b814968f65325668323c3b32448bae61e598b3064b001dd209a7f700f5af3cf",
    }
    need(all(k in common for k in replacements), "changed inherited fifth 162 observer")
    common = re.sub("|".join(re.escape(s) for s in sorted(replacements,key=len,reverse=True)),
                    lambda m:replacements[m[0]], common)
    common = one(common, '    return dict(terminal=TERMINAL,', '''    record = peer["bound"](COLLECTION)
    need(record["custody"] == TERMINAL and record["private_checkpoint_matched"]
         and end["held"] == PRIOR_HELD and end["grant"] == PRIOR_GRANT and owner["lease"] == PRIOR_LEASE,
         "different captured fifth 162 output")
    return dict(terminal=TERMINAL,''')
    common = one(common, '    need(spec["schema"]', '''    need(spec["held_indexes"] == INDEX and spec["previous_collection"] == COLLECTION
         and spec["bootstrap"] == info["bootstrap"]["verified_local_custody"]
         and ready["sixth162_collection"] == COLLECTION and ready["sixth162_indexes"] == INDEX
         and spec["schema"]''')
    common = one(common, 'and final["second_162_accounting"]["phase"]', 'and final["fifth162_producer_residency"]["realized_bytes"] == 0 and final["second_162_accounting"]["phase"]')
    return ("import os\nimport runpy\nimport stat\nfrom pathlib import Path\nG = 1 << 30\nOUTPUT = 3*G\nCONTROL = 64 << 20\n"
            + header(bindings(info)) + f"ROOT = Path({str(op.BASE)!r})\nPRIOR = Path({str(op.OLD)!r})\nPKG = Path({str(release.PACKAGE)!r})\n"
            + f"FIELD = {op.FIELD!r}\nPREVIOUS_UNIT = {fifth['unit']!r}\nTERMINAL = PRIOR_TERMINAL\n"
            + 'IMAGE = Path("/home/sol/.jetstreamer-private")/PRIOR.name/"mutable.ext4"\n\n' + common)


def price(files, parent, dest, prior, revision):
    info = checked()
    out = {name:(data.replace(bytes(parent),bytes(dest)) if name.endswith(".py") else data, mode)
           for name,(data,mode) in files.items() if name != "SHA256SUMS"}
    def source(name):
        return out[name][0].decode()
    def put(name, text):
        ast.parse(text, filename=name)
        out[name] = (text.encode(), out.get(name,(None,0o444))[1])

    base = source("fifth162_peer.py")
    put("sixth162_peer.py", peer(base,source("fifth162_third_peer.py"),info))
    inherited = source("fifth162_third_price.py")
    preamble = inherited[:inherited.index("def geometry(")].replace(op.OLD.name,op.BASE.name).replace("fifth162_third_", "sixth162_")
    put("sixth162_price.py", preamble + header(bindings(info)) + "\n" + funcs(inherited,"headroom")
        + "\nDRAWDOWN = MEASURED\n\n" + (HERE/"sixth162_quote.py").read_text())
    for old,new in (("prior_fleet","fifth_projection"),("sample","fifth_sample"),("occupant","fifth_occupant"),
                    ("apply_resident","fifth_apply_resident"),("reserve","fifth_reserve")):
        base = one(base, "def "+old+"(", "def "+new+"(")
    # Earlier accounts remain individually addressable by all previously issued providers.
    for name, var in (("fifth162_peer.py","whole"),("fifth162_runways.py","whole"),("price143_floor_retry.py","quote")):
        previous = f'{var}["fifth_162_third_accounting"] if {var}["fifth_162_third_accounting"]["charged"] else {var}["fifth_162_accounting"]'
        text = base if name == "fifth162_peer.py" else source(name)
        need(text.count(previous) == (2 if name == "fifth162_peer.py" else 1), "unknown 162 operand in "+name)
        text = text.replace(previous, f'{var}["sixth_162_accounting"] if {var}["sixth_162_accounting"]["charged"] else ({previous})')
        if name == "fifth162_peer.py":
            text += "\n" + (HERE/"sixth162_account.py").read_text()
        put(name,text)
    capacity = source("capacity.py")
    capacity = one(capacity,"fifth162_third=False,", "fifth162_third=False, sixth162=False,")
    capacity = one(capacity,"later_fifth,fifth162_third)", "later_fifth,fifth162_third,sixth162)")
    capacity = one(capacity,"'fifth162_third_peer.py',", "'fifth162_third_peer.py','sixth162_peer.py','sixth162_price.py',")
    put("capacity.py",capacity)
    gate = source("successor_price.py")
    old = read(op.PRIOR)["unit"]
    for quote in ("'", '"'):
        end = quote + old + quote + ")"
        gate = one(gate,end,quote + old + quote + ", " + quote + op.UNIT + quote + ")")
    put("successor_price.py",gate)
    put("held_guard_floors.py",one(source("held_guard_floors.py"),'not in (169,170):','not in (162,169,170):'))
    history = json.loads(source("SOURCE.json"))
    need(history["fifth162_third_interface"] == op.PRIOR and history["checkpoint169_73272879_postguard_interface"]
         and "sixth162_interface" not in history, "different fifth or 169 parent registration")
    history.update(revision=revision, prior_shared_price=prior, sixth162_revision=revision, sixth162_interface=INTERFACE,
                   sixth162_indexes=INDEX, sixth162_collection=info["previous_collection"], sixth162_predecessor=info["previous"])
    out["SOURCE.json"] = encoded(history), 0o444
    return out
