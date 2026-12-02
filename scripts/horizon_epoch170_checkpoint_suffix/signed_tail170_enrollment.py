"""Derive epoch 170's signed-tail price and cadence from the sealed incumbents."""

import ast
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch169_hourly_retry")]
from derive_ram170_writer import once
from following_prepare import need, read
from registered169_after_73327837 import price_target, writer_target
from stage_adjacent_hourly170 import frozen
from stage_next_hourly170_cadence import lift, read_package
import signed_tail170_account as tail

PRICE_MEMBERS = ("signed_tail170_account.py", "signed_tail170_launch.py", "closed_successor.py")
WRITER_MEMBERS = ("signed_tail170_account.py", "signed_tail170_route.py")


def parents(price_pin, owner_pin, version):
    active = read(owner_pin)
    ready = read(active["ready"])
    package = ready["package"]
    pdir = Path(price_pin["path"]).parent
    wdir = Path(package["path"]).parent
    ledger = read(frozen(pdir / "SOURCE.json"))
    previous = tail.OLD_KEY + "_retry_interface"
    need(version >= 182 and not active["producer_mutations"]
         and active["new"]["program"] == str(wdir / "status_cycle.py")
         and ready[previous] == ledger[previous] == tail.OLD_SCOPE
         and ready["twentyseventh162_interface"] == ledger["twentyseventh162_interface"]
         and ready["publication172"] == ledger["publication172"]
         and ready.get("publication167") and ready.get("fourteenth_hourly143_contract")
         and not any(tail.KEY + "_interface" in document for document in (ready, ledger)),
         "different retained epochs or signed-tail enrollment parents")
    sibling = "signed_tail169_interface"
    need((sibling not in ready and sibling not in ledger) if version == 182
         else ready[sibling] == ledger[sibling], "epoch 169 price and writer parents disagree")
    return (read_package(pdir, price_pin["sha256"]), read_package(wdir, package["sha256"]), active, ready,
            price_target(price_pin), writer_target(owner_pin, package, active, version))


def derive_price(files, parent, target, revision):
    base = Path(parent["path"]).parent
    result = {n:(b.replace(bytes(base), bytes(target)) if n.endswith(".py") else b,m)
              for n,(b,m) in files.items() if n != "SHA256SUMS"}

    def edit(name, *substitutions):
        body, mode = result[name]
        source = body.decode()
        for before, after in substitutions:
            source = once(source, before, after)
        ast.parse(source, filename=name)
        result[name] = source.encode(), mode

    module = "signed_tail170_account.py"
    for name in PRICE_MEMBERS:
        result[name] = (HERE / name).read_bytes(), 0o444
    edit("after_stop.py",
         ("    effective = live_sixteenth170", """    final170_ops = runpy.run_path(str(directory/'signed_tail170_account.py'))
    final170 = final170_ops['price_owner'](core,fleet)
    core.need(not (final170 and live_sixteenth170), 'two epoch 170 producers share the booking')
    effective = final170 or live_sixteenth170"""),
         ("    native['hourly170_from_73868047'] = sixteenth170",
          "    native['hourly170_from_73868047'] = sixteenth170\n    native['signed_tail170'] = final170"),
         ("              and sixteenth170_ops['stable']",
          "              and final170_ops['stable'](final170_ops['price_owner'](core,fleet)) == final170_ops['stable'](final170)\n"
          "              and sixteenth170_ops['stable']"))
    unit = repr(tail.OLD_UNIT) + "):"
    edit("successor_price.py", (unit, repr(tail.OLD_UNIT) + ", " + repr(tail.UNIT) + "):"))
    edit("capacity.py",
         ("'hourly170_from_73868047_roster.py',", "'hourly170_from_73868047_roster.py'," +
          ",".join(map(repr, PRICE_MEMBERS)) + ","),
         ("    registered[\"closed143_compute_return\"]",
          f"    registered = runpy.run_path(str(STOPPED.parent/{module!r}))['register'](core,registered)\n"
          "    registered[\"closed143_compute_return\"]"))
    edit("price143_floor_retry.py",
         ('"hourly170_from_73868047"):', '"hourly170_from_73868047", "signed_tail170"):'),
         ('newer = native.get("hourly170_from_73868047")',
          'newer = native.get("signed_tail170") or native.get("hourly170_from_73868047")'))
    edit("fourth143_account.py",
         ("current_170=whole['hourly170_from_73868047_accounting']['actor']",
          "current_170=whole['signed_tail170_accounting']['owner'] or whole['hourly170_from_73868047_accounting']['actor']"))
    edit("compiler_funding_146.py",
         ("    retry = retry_held_budget(api, whole, actors, guards)",
          f"    tail170 = runpy.run_path(str(provider/{module!r}))['disk_lane'](api, whole, actors, guards)\n"
          "    retry = retry_held_budget(api, whole, actors, guards)"),
         ("    need(len(units) == len(set(units)) and set(units) == set(guards) | unarmed",
          "    if tail170 and tail170['guard'] is None:\n        unarmed.add(tail170['unit'])\n"
          "    need(len(units) == len(set(units)) and set(units) == set(guards) | unarmed"),
         ("        if retry and (unit, iid) == (retry['unit'], retry['invocation']):",
          "        if tail170 and (unit, iid) == (tail170['unit'], tail170['invocation']):\n"
          "            lanes.append(tail170)\n            continue\n"
          "        if retry and (unit, iid) == (retry['unit'], retry['invocation']):"))
    ledger = json.loads(result["SOURCE.json"][0])
    profile = tail.profile(read)
    ledger.update(revision=revision, prior_shared_price=parent, signed_tail170_interface=tail.INTERFACE,
                  signed_tail170_drain=tail.DRAIN, signed_tail170_native=profile["native"], signed_tail170_node=profile["node"])
    result["SOURCE.json"] = encoded(ledger), 0o444
    return result


def encoded(document):
    return (json.dumps(document, sort_keys=True, indent=2) + "\n").encode()


def derive_writer(files, owner, active, ready, version, target, revision):
    parent = Path(ready["package"]["path"]).parent
    after = version + 1
    cycle = lift(files["status_cycle.py"][0].decode(), version, after)
    replacements = (
        ("def now():",
         f"if FAILED166_VERSION >= {after}:\n    import signed_tail170_route as final170\n\n\ndef now():"),
        ("        ram_cfg = c.cfg",
         f"        ram_cfg = final170.legacy_config(c.cfg) if FAILED166_VERSION >= {after} else c.cfg"),
        ("        hourly170_from_73868047_status.project(c, c.hourly170_from_73868047)",
         f"""        hourly170_from_73868047_status.project(c, c.hourly170_from_73868047)
    if FAILED166_VERSION >= {after}:
        c.signed_tail170 = final170.observe(c, cycle.observed_lane)
        if final170.active(c.signed_tail170):
            need(c.hourly170_from_73868047["phase"] == "terminal" and 170 not in c.new_rows
                 and not hourly170_from_73868047_status.active(c.hourly170_from_73868047),
                 "signed tail overlaps epoch 170 predecessor")
            native_owners = dict(native_owners, signed_tail170=c.signed_tail170)
        final170.project(c, c.signed_tail170)"""),
        ("        hourly170_from_73868047_status.recheck(c.hourly170_from_73868047)",
         f"        hourly170_from_73868047_status.recheck(c.hourly170_from_73868047)\n"
         f"    if FAILED166_VERSION >= {after}:\n        final170.recheck(c.signed_tail170)"),
        ("        if c.hourly170_from_73868047: cap[hourly170_from_73868047_status.FIELD] = c.hourly170_from_73868047",
         f"        if c.hourly170_from_73868047: cap[hourly170_from_73868047_status.FIELD] = c.hourly170_from_73868047\n"
         f"    if FAILED166_VERSION >= {after} and c.signed_tail170:\n        cap[final170.FIELD] = c.signed_tail170"),
        ("        diagnostic_count += int(hourly170_from_73868047_status.active(c.hourly170_from_73868047))",
         f"        diagnostic_count += int(hourly170_from_73868047_status.active(c.hourly170_from_73868047))\n"
         f"    if FAILED166_VERSION >= {after}:\n        diagnostic_count += int(final170.active(c.signed_tail170))"),
        ("            hourly170_from_73868047_status.install(fleet,c.hourly170_from_73868047)",
         f"            hourly170_from_73868047_status.install(fleet,c.hourly170_from_73868047)\n"
         f"    if FAILED166_VERSION >= {after}:\n        final170.install(fleet,c.signed_tail170)"),
        ("            previous_cfg = sealed(ready['config'])\n            gap_prior = None",
         f"            previous_cfg = sealed(ready['config'])\n"
         f"            if FAILED166_VERSION >= {after}:\n                previous_cfg = final170.legacy_config(previous_cfg)\n"
         "            gap_prior = None"),
        ("        if FAILED166_VERSION >= 176 and epoch == 170 and c.hourly170_from_73868047:\n"
         "            extra.update(hourly170_from_73868047_status.status_fields(c.hourly170_from_73868047))",
         f"        if FAILED166_VERSION >= 176 and epoch == 170 and c.hourly170_from_73868047:\n"
         f"            extra.update(hourly170_from_73868047_status.status_fields(c.hourly170_from_73868047))\n"
         f"        if FAILED166_VERSION >= {after} and epoch == 170 and c.signed_tail170:\n"
         "            extra.update(final170.status_fields(c.signed_tail170))"),
    )
    for before, replacement in replacements:
        cycle = once(cycle, before, replacement)
    point = f"    modules.append(transition_v{after})"
    match, = re.finditer(r"^([ ]*)" + re.escape(point.strip()) + r"$", cycle, re.M)
    cycle = once(cycle, match[0], match[0] + "\n" + match[1] + "modules.extend([final170, final170.tail])")

    source = files[f"transition_v{version}.py"][0].decode()
    source = re.sub(r"^import .* as route\n", "import signed_tail170_route as route\n", source, count=1, flags=re.M)
    source = once(source, f"import transition_v{version-1} as prior", f"import transition_v{version} as prior")
    start, end = source.index("def native_assignments(fleet):"), source.index("def ready(api")
    source = source[:start] + """def native_assignments(fleet):
    active, closed = prior.native_assignments(route.legacy_fleet(fleet))
    route.native_assignment(fleet, active, closed)
    return active, closed


""" + source[end:]
    source = re.sub(r"and all\(inherited\[k\] == v for k,v in route\.prior\.ready_fields\(old\)\.items\(\)\)",
                    "and inherited[route.tail.OLD_KEY + '_retry_interface'] == route.tail.OLD_SCOPE",
                    source, count=1)
    if "route.tail.PREVIOUS_INTERFACE" in source:
        source = once(source, "route.tail.PREVIOUS_INTERFACE", "route.prior169_interface(old)")
    source = re.sub(r"    need\(not fleet\.get\(route\.[^\n]+\n.*?\)\n(?=    config, timer)",
                    "    route.vacant(fleet, active, closed)\n", source, count=1, flags=re.S)
    need("    route.vacant(fleet, active, closed)" in source and "route.prior.ready_fields" not in source,
         "unrecognized preceding writer transition")
    for name, value in dict(OWNER=owner, PACKAGE=ready["package"], READY=active["ready"]["sha256"]).items():
        point, = re.findall(r"^" + name + r" = .+$", source, re.M)
        source = once(source, point, f"{name} = {value!r}")
    source = source.replace(f"V{version-1}_SHA", f"V{version}_SHA").replace(f"V{version-1}_SEAL", f"V{version}_SEAL")

    cut = re.sub(r"(cutover|[vV])(" + str(version-1) + "|" + str(version) + r")(?!\d)",
                 lambda m:m[1]+str(int(m[2])+1), files[f"cutover{version}.py"][0].decode())
    old_active = read(ready["old_owner"])
    cut = once(cut, read(old_active["ready"])["package"]["sha256"], ready["package"]["sha256"])
    cut = once(cut, ready["old_owner"]["sha256"], owner["sha256"])
    changed = {"status_cycle.py":cycle, f"transition_v{after}.py":source, f"cutover{after}.py":cut,
               **{name:(HERE/name).read_text() for name in WRITER_MEMBERS}}
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        count = {"full170_status.py":1,"cold170_status.py":5,"joint168_status.py":3}[name]
        body = files[name][0].decode()
        point = repr(parent.name) + ")"
        need(body.count(point) == count, "unexpected writer lineage in " + name)
        changed[name] = body.replace(point, repr(parent.name) + ", " + repr(target.name) + ")")
    result = {n:v for n,v in files.items() if n not in ("SHA256SUMS","SOURCE.json")}
    for name, text in changed.items():
        ast.parse(text, filename=name)
        result[name] = text.encode(), files.get(name, (None, 0o444))[1]
    result["SOURCE.json"] = encoded(dict(source_commit=revision, preceding_writer=owner,
        preceding_package=ready["package"], interface=tail.INTERFACE, previous=tail.DRAIN,
        changed=sorted(changed))), 0o444
    return result
