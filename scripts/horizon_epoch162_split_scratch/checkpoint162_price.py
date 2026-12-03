"""Extend the incumbent capacity package and retain every earlier checkpoint's physical custody."""
import ast
import json
from pathlib import Path
import re

from checkpoint162_registration import HERE, bind, header, need, substitute
from sixth162_packages import encoded, funcs, one


def peer(inherited, c):
    old, end = bind(c.old["previous"]), c.closure
    body = inherited[inherited.index("def need("):]
    for earlier, now in ((repr(old["image"]), repr(end["image"])),
                         (f'{old["archive"]["bytes"]:_}', f'{end["archive"]["bytes"]:_}'),
                         (old["archive"]["sha256"], end["archive"]["sha256"])):
        body = one(body, earlier, now)
    # Retain the existing chain of zero residency for all terminated owners.
    prior = f'final["{c.ancestor}162_producer_residency"]["realized_bytes"]'
    additional = f'final["{c.previous}162_producer_residency"]["realized_bytes"]'
    body = one(body, "and " + prior, "and " + additional + " == " + prior)
    body = substitute(body, {
        f"{c.ancestor}_162_accounting": f"{c.previous}_162_accounting",
        f"{c.previous}_162_accounting": f"{c.name}_162_accounting",
        additional: additional,
        f"{c.previous}_162_predecessor": f"{c.name}_162_predecessor",
        f"{c.ancestor}_terminal": f"{c.previous}_terminal", f"{c.previous}162_": f"{c.name}162_",
        f"162-{c.previous}-replay-": f"162-{c.name}-replay-", f"162-{c.ancestor}-replay-": f"162-{c.previous}-replay-",
        f"162-{c.previous}-enrollment": f"162-{c.name}-enrollment",
        f"retained {c.ancestor} 162": f"retained {c.previous} 162", **c.endpoint_changes(),
    })
    need(f'interface["first_slot"] == {c.start:_} and interface["last_slot"] == {c.last:_}' in body
         and f'["terminal"]["slot"] == {c.boot:_}' in body, "peer lost its two checkpoint boundaries")
    return (inherited[:inherited.index("INTERFACE = ")] + header(c.bindings())
            + header(dict(FIELD=c.info["field"], PREVIOUS_UNIT=c.old["unit"]))
            + f"ROOT = Path({str(c.base)!r})\nPRIOR = Path({str(c.prior_root)!r})\nPKG = Path({str(c.package)!r})\n"
            + 'TERMINAL = PRIOR_TERMINAL\nIMAGE = Path("/home/sol/.jetstreamer-private")/PRIOR.name/"mutable.ext4"\n\n'
            + body)


def lane_price(inherited, c):
    preamble = inherited[:inherited.index("INTERFACE = ")]
    preamble = preamble.replace(c.prior_root.name, c.base.name).replace(c.previous+"162_", c.name+"162_")
    # This is the qualified 54 GiB gate geometry. Both interval ends come from the sealed interfaces.
    geometry = (HERE / "twelfth162_geometry.py").read_text()
    geometry = substitute(geometry, {"eleventh": c.previous, "twelfth": c.name,
                                   "(70_061_148, 70_068_166)": f"({c.boot:_}, {c.last:_})"})
    quote = substitute(funcs(inherited, "quote"), {
        c.previous+"_162_accounting": c.name+"_162_accounting",
        c.previous+"_162_predecessor": c.name+"_162_predecessor", c.ancestor+"_terminal": c.previous+"_terminal",
        c.previous+"162=": c.name+"162=", c.previous+" registration": c.name+" registration",
        c.previous+" gate": c.name+" gate", c.previous+" output": c.name+" output"})
    return price_layout(preamble + header(c.bindings()) + "\n" + geometry + "\n" + quote + "\n", c.package)


def price_layout(source, package):
    versions = ("operator-54-v1", "operator-54-v2")
    need(package.name in versions, "different sealed lane operator")
    paths = [f'ROOT / "{version}/layout.py"' for version in versions]
    found = [path for path in paths if path in source]
    need(len(found) == 1, "different lane price layout binding")
    new = f'ROOT / "{package.name}/layout.py"'
    return one(source, found[0], new)


def latest_lane(text, variable, count, c):
    old, new = (f'{variable}["{name}_162_accounting"]' for name in (c.previous, c.name))
    pattern = re.escape(f'{old} if {old}["charged"] else (') + r'[^\n]+\)'
    text, n = re.subn(pattern, lambda m: f'{new} if {new}["charged"] else ({m[0]})', text)
    need(n == count, "different shared epoch 162 operand")
    return text


def account_chain(source, c):
    marker = f"def {c.previous}_peer():"
    need(source.count(marker) == 1, "different incumbent accountant")
    start, tail = source.split(marker)
    previous = marker + tail
    later = c.advance_names(previous)
    # The existing function's callers pass every prior prospective booking in order.
    # Advancing its last two names must retain the old argument between the two.
    args = next(node.args.args for node in ast.parse(previous).body if isinstance(node, ast.FunctionDef) and node.name == "reserve")
    parameters = [item.arg for item in args[3:]]
    need(parameters[-2:] == ["prospective_"+c.ancestor, "prospective_"+c.previous], "different reserve parameters")
    inherited = ", ".join(parameters)
    extended = inherited + ", prospective_" + c.name
    later = one(later, f"def reserve(whole, before, after, {c.advance_names(inherited)}):",
                f"def reserve(whole, before, after, {extended}):")
    inherited_call = ", ".join(parameters[:-1])
    later = one(later, f"{c.previous}_reserve(whole, old, new, {c.advance_names(inherited_call)})",
                f"{c.previous}_reserve(whole, old, new, {inherited})")
    for name in ("prior_fleet", "sample", "occupant", "apply_resident", "reserve"):
        previous = one(previous, "def "+name+"(", f"def {c.previous}_{name}(")
    doc = f'"""Keep the {c.previous} image charged while the {c.name} interval uses the same compute allowance."""\n\n\n'
    return latest_lane(start, "whole", 2, c) + previous + "\n" + doc + later


def physical(files, c):
    physical_name = f"{c.previous}162_physical.py"
    # P93's eleventh price contains the first physical helper under its common name.
    source = files[physical_name if physical_name in files else "next162_physical.py"][0].decode()
    if c.name == "twelfth":
        return (HERE / "next162_physical.py").read_text()
    # The base history ends at the tenth Bank. Include the exact eleventh terminal
    # between that base and the required twelfth custody, with its hash bound to the interface.
    previous = c.old["previous"]
    body = f'    historical = {previous!r}\n    path = Path(historical["path"])\n    need(reference(path) == historical, "changed earlier 162 terminal")\n    paths = (*INTERVALS, path)'
    if c.name == "thirteenth":
        return one(source, "    paths = INTERVALS", body)
    # Extend the retained history just before the current predecessor is added.
    anchor = "    if predecessor is not None:"
    extension = (f"    historical = {previous!r}\n"
                 '    path = Path(historical["path"])\n'
                 '    need(reference(path) == historical, "changed earlier 162 terminal")\n'
                 '    paths = (*paths, path)\n')
    return one(source, anchor, extension + anchor)


def price(files, parent, dest, parent_pin, revision, c):
    out = {name:(data.replace(bytes(parent), bytes(dest)) if name.endswith(".py") else data, mode)
           for name, (data, mode) in files.items() if name != "SHA256SUMS"}
    def source(name):
        return out[name][0].decode()
    def put(name, text):
        ast.parse(text, filename=name)
        out[name] = (text.encode(), out.get(name, (None, 0o444))[1])

    old, new = c.previous+"162", c.name+"162"
    put(new+"_peer.py", peer(source(old+"_peer.py"), c))
    put(new+"_price.py", lane_price(source(old+"_price.py"), c))
    put(new+"_physical.py", physical(out, c))
    put("fifth162_peer.py", account_chain(source("fifth162_peer.py"), c))
    put("fifth162_runways.py", latest_lane(source("fifth162_runways.py"), "whole", 1, c))
    put("price143_floor_retry.py", latest_lane(source("price143_floor_retry.py"), "quote", 1, c))
    capacity = one(source("capacity.py"), old+"=False,", old+"=False, "+new+"=False,")
    capacity = one(capacity, ","+c.ancestor+"162,"+old+")", ","+c.ancestor+"162,"+old+","+new+")")
    capacity = one(capacity, repr(old+"_price.py")+",", repr(old+"_price.py")+","+
                   "".join(repr(new+suffix)+"," for suffix in ("_peer.py", "_price.py", "_physical.py")))
    put("capacity.py", capacity)
    gate = source("successor_price.py")
    for quote in ("'", '"'):
        tail = quote + c.old["unit"] + quote + ")"
        gate = one(gate, tail, tail[:-1] + ", " + quote + c.unit + quote + ")")
    put("successor_price.py", gate)
    ledger = json.loads(source("SOURCE.json"))
    need(ledger[old+"_interface"] == c.prior_interface and ledger["fourth_hourly143_v4"] and new+"_interface" not in ledger,
         "different shared price parent")
    ledger.update(revision=revision, prior_shared_price=parent_pin)
    ledger.update({new+"_revision": revision, new+"_interface": c.interface,
                   new+"_indexes": c.indexes, new+"_predecessor": c.info["previous"]})
    out["SOURCE.json"] = encoded(ledger), 0o444
    return out
