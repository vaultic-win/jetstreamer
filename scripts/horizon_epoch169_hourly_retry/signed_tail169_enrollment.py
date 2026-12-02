"""Derive the signed-tail enrollment from the actual sealed Anza parents."""
import ast
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from checkpoint169_registration import frozen, json_bytes, read
from checkpoint169_retry_price import change
from derive143_bootstrap_retry import read_package
from following169_writer import after_line
from registered169_after_73327837 import price_target, writer_target
from stage_next_hourly170_cadence import lift
import signed_tail169_account as tail

OLD = "checkpoint169_73430871"
OLD_MODULE = "checkpoint169_from_73430871"
SOURCE_MEMBERS = ("signed_tail169_account.py", "signed_tail169_peer.py", "signed_tail169_price.py")
PHYSICAL_MODEL = "physical169_73437750.py"
ACTIVE_WRITER = tail.RT / "survivor172-cadence-20261122-v1"


def parents(price_pin, owner_pin, version):
    active = read(owner_pin)
    ready = read(active["ready"])
    package = ready["package"]
    price_dir = Path(price_pin["path"]).parent
    writer_dir = Path(package["path"]).parent
    ledger = read(frozen(price_dir / "SOURCE.json"))
    tail.need(ledger[OLD + "_interface"] == ready[OLD + "_interface"] == tail.PREVIOUS_INTERFACE
              and all(ledger[OLD + "_" + k] == ready[OLD + "_" + k]
                      for k in ("predecessor", "donor", "provider", "held_index_access"))
              and ledger["publication172"] == ready["publication172"]
              and ready["publication167"] and ready["fourteenth_hourly143_contract"]
              and ready["twentyseventh162_interface"] == ledger["twentyseventh162_interface"]
              and tail.KEY + "_interface" not in ledger and tail.KEY + "_interface" not in ready,
              "price and writer disagree about protected owners or predecessor")
    return (read_package(price_dir, price_pin["sha256"]),
            read_package(writer_dir, package["sha256"]), active, ready,
            price_target(price_pin), writer_target(owner_pin, package, active, version))


def derive_price(files, parent, target, revision):
    base = Path(parent["path"]).parent
    result = {n: (b.replace(bytes(base), bytes(target)) if n.endswith(".py") else b, m)
              for n, (b, m) in files.items() if n != "SHA256SUMS"}

    def get(name):
        return result[name][0].decode()

    def put(name, source):
        ast.parse(source, filename=name)
        result[name] = source.encode(), result.get(name, (None, 0o444))[1]

    def edit(name, point, replacement, count=1):
        put(name, change(get(name), point, replacement, count))

    for name in SOURCE_MEMBERS:
        put(name, (HERE / name).read_text())
    physical = get("physical169_73430871.py")
    physical = change(physical, "BANK=73_430_871", "BANK=73_437_750")
    physical = change(physical, "LAST=73_437_750", "LAST=73_439_999")
    put(PHYSICAL_MODEL, physical)

    name = "following_peers.py"
    point = f"    bank73430871 = runpy.run_path(str(Path(__file__).with_name('{OLD}_peer.py')))"
    edit(name, point, point + '''
    final169 = runpy.run_path(str(Path(__file__).with_name('signed_tail169_peer.py')))''')
    point = "bank73430871['prior_fleet'](peer162,full)"
    edit(name, point, "bank73430871['prior_fleet'](peer162,final169['prior_fleet'](peer162,full))", 2)
    point = "    earlier73430871_view = bank73430871['prior_fleet'](peer162,fleet)"
    edit(name, point, "    final169_view = final169['prior_fleet'](peer162,fleet)\n" +
         point.replace("peer162,fleet", "peer162,final169_view"))
    point = "    bank73430871_before = bank73430871['sample'](peer162,fleet,writer)"
    edit(name, point, point.replace("peer162,fleet", "peer162,final169_view") +
         "\n    final169_before = final169['sample'](peer162,fleet,writer)")
    point = tail.OLD_ACCOUNT.removesuffix("_accounting") + "=bank73430871_before,"
    edit(name, point, point + " signed_tail_169=final169_before,")

    name = "after_stop.py"
    point = f'    bank73430871 = runpy.run_path(str(directory/"{OLD}_peer.py"))'
    edit(name, point, point + '\n    final169 = runpy.run_path(str(directory/"signed_tail169_peer.py"))')
    point = '    earlier73430871_fleet=bank73430871["prior_fleet"](operations[2],fleet)'
    edit(name, point, '    final169_fleet=final169["prior_fleet"](operations[2],fleet)\n' +
         point.replace("operations[2],fleet", "operations[2],final169_fleet"))
    point = '    census169 = bank73430871["live"](first["checkpoint_169_73430871"])'
    edit(name, point, '''    core.need(not bank73430871["live"](first["checkpoint_169_73430871"])
              and first["checkpoint_169_73430871"]["phase"] == "terminal",
              "preceding epoch 169 still occupies the signed-tail reservation")
    census169 = final169["live"](first["signed_tail_169"])''')
    point = '    last_bank73430871 = bank73430871["sample"](operations[2],fleet,first["writer"])'
    edit(name, point, point.replace("operations[2],fleet", "operations[2],final169_fleet"))
    point = '    bank73430871["apply"](native,first["checkpoint_169_73430871"],last_bank73430871)'
    edit(name, point, point + '''
    last_final169 = final169["sample"](operations[2],fleet,first["writer"])
    final169["apply"](native,first["signed_tail_169"],last_final169)''')

    point = repr(tail.OLD_UNIT) + ")"
    edit("successor_price.py", point, repr(tail.OLD_UNIT) + ", " + repr(tail.UNIT) + ")", 2)
    point = repr(OLD + "_price.py") + ","
    edit("capacity.py", point, point + "".join(repr(name) + "," for name in (*SOURCE_MEMBERS, PHYSICAL_MODEL)))
    point = OLD + "=False,"
    edit("capacity.py", point, point + " signed_tail169=False,")
    point = '    bank73430871["checked_reserve"](custody,checkpoint169_73430871)'
    edit("capacity.py", point, point + '''
    final169 = runpy.run_path(str(STOPPED.parent/'signed_tail169_peer.py'))
    final169["checked_reserve"](custody,signed_tail169)''')
    point = "    successor=whole['checkpoint_169_73430871_accounting']"
    edit("fifth162_runways.py", point, point.replace(tail.OLD_ACCOUNT, tail.ACCOUNT))
    point = "0 <= runway169 <= 4*G"
    edit("fifth162_runways.py", point, "0 <= runway169 <= 8*G")
    point = "def protect170(candidate,whole):\n    lane = whole['checkpoint_169_73430871_accounting']"
    edit("fifth162_runways.py", point, point.replace(tail.OLD_ACCOUNT, tail.ACCOUNT))
    point = repr(OLD + "_joint_guard_requirement")
    edit("fifth162_runways.py", point, repr(tail.KEY + "_joint_guard_requirement"), 2)
    point = repr(OLD + "_joint_guard_requirement") + ")"
    edit("fourth143_account.py", point, point[:-1] + "," + repr(tail.KEY + "_joint_guard_requirement") + ")")
    name = "fifth162_runways.py"
    point = "def report169(whole, bound):"
    edit(name, point, "def completed_73430871_report(whole, bound):")
    put(name, get(name) + '''

def report169(whole, bound):
    previous = completed_73430871_report(whole, bound)
    final = runpy.run_path(str(Path(__file__).with_name("signed_tail169_peer.py")))["report"](whole, bound)
    return final if final is not None else previous
''')
    ledger = json.loads(get("SOURCE.json"))
    launch = tail.launch_profile(read)
    ledger.update(revision=revision, prior_shared_price=parent)
    ledger.update({tail.KEY + "_" + k: v for k, v in dict(interface=tail.INTERFACE, predecessor=tail.PREVIOUS,
                  donor=tail.DONOR, provider=launch["native"], node=launch["node"]).items()})
    result["SOURCE.json"] = json_bytes(ledger), 0o444
    return result


def derive_writer(files, owner, active, ready, version, target, revision):
    def read_source(name):
        return files[name][0].decode()

    before = version
    after = version + 1
    cycle = lift(read_source("status_cycle.py"), before, after)
    point = "import checkpoint169_73430871_route as retry169_status"
    cycle = after_line(cycle, point, [f"{OLD_MODULE} = retry169_status", f"if FAILED166_VERSION >= {after}:",
                                     "    import signed_tail169_route as retry169_status"])
    point = "modules += [checkpoint169_from_73423877,checkpoint169_from_73423877.live,checkpoint169_from_73423877.progress,checkpoint169_from_73423877.refs]"
    cycle = after_line(cycle, point, [f"if FAILED166_VERSION >= {after}:",
        f"    modules += [{OLD_MODULE},{OLD_MODULE}.live,{OLD_MODULE}.progress,{OLD_MODULE}.refs,retry169_status.peer]"])
    projected = change(read_source(OLD + "_route.py"), "def legacy_fleet(fleet):\n", """def legacy_fleet(fleet):
    from signed_tail169_route import legacy_fleet as next_projection
    fleet = next_projection(fleet)
""")
    source = read_source(f"transition_v{before}.py")
    source = change(source, f"import transition_v{before - 1} as prior", f"import transition_v{before} as prior")
    source = change(source, "import twentyseventh162_route as route", "import signed_tail169_route as route")
    first = source.index("def native_assignments(fleet):")
    last = source.index("\ndef ready(api", first)
    source = source[:first] + '''def native_assignments(fleet):
    active, closed = prior.native_assignments(route.legacy_fleet(fleet))
    row = route.current(fleet)
    if row:
        unit, iid = row["unit"]["Id"], row["producer_invocation_id"]
        need(unit not in active and unit not in closed, "duplicate signed-tail invocation")
        if row["phase"] == "terminal":
            closed[unit] = iid
        else:
            active[unit] = dict(unit=unit, iid=iid, pid=row["unit"]["MainPID"], intent=row["held_owner"])
    return active, closed

''' + source[last:]
    source = change(source, "         and inherited['checkpoint169_73293577_interface']",
        "         and inherited['checkpoint169_73430871_interface'] == route.tail.PREVIOUS_INTERFACE\n"
        "         and inherited['checkpoint169_73293577_interface']")
    source = change(source, """    need(not fleet.get(route.fifth.FIELD) and not route.fifth.current(fleet) and route.UNIT not in active,
         'twentyseventh 162 is already occupied')""", """    need(not fleet.get(route.FIELD) and route.tail.UNIT not in active
         and closed.get(route.tail.OLD_UNIT) == route.tail.OLD_IID, 'signed tail is occupied or predecessor undrained')""")
    for name, value in dict(OWNER=owner, PACKAGE=ready["package"], READY=active["ready"]["sha256"]).items():
        point, = re.findall(r"^" + name + r" = .+$", source, re.M)
        source = change(source, point, f"{name} = {value!r}")
    source = source.replace(f"V{before - 1}_SHA", f"V{before}_SHA").replace(
        f"V{before - 1}_SEAL", f"V{before}_SEAL")
    cutover = re.sub(r"(cutover|[vV])(" + str(before - 1) + "|" + str(before) + r")(?!\d)",
                     lambda m: m[1] + str(int(m[2]) + 1), read_source(f"cutover{before}.py"))
    cutover = change(cutover, read(read(ready["old_owner"])["ready"])["package"]["sha256"], ready["package"]["sha256"])
    cutover = change(cutover, ready["old_owner"]["sha256"], owner["sha256"])
    progress = read_source(OLD + "_progress.py")
    progress = (progress.replace(tail.OLD_UNIT, tail.UNIT)
                .replace(tail.OLD_BASE.name, tail.NAME)
                .replace("73_430_872 <= slot <= 73_437_750", "73_437_751 <= slot <= 73_439_999")
                .replace("83bc55c0d5364ad6149baa50156625b8c53845cc637179b1989dbfd52a1ea5eb", tail.GUARD_SHA))
    wire = change(read_source("split_wire.py"), repr(tail.OLD_UNIT) + "):",
                  repr(tail.OLD_UNIT) + ", " + repr(tail.UNIT) + "):")
    changed = dict(status_cycle=cycle, signed_tail169_progress=progress, split_wire=wire,
                   **{OLD + "_route": projected, f"transition_v{after}": source, f"cutover{after}": cutover})
    for name in ("signed_tail169_account", "signed_tail169_peer", "signed_tail169_route"):
        changed[name] = (HERE / (name + ".py")).read_text()
    for name, count in (("full170_status", 1), ("cold170_status", 5), ("joint168_status", 3)):
        old = Path(ready["package"]["path"]).parent
        changed[name] = change(read_source(name + ".py"), repr(old.name) + ")",
                               repr(old.name) + ", " + repr(target.name) + ")", count)
    result = {n: v for n, v in files.items() if n not in ("SOURCE.json", "SHA256SUMS")}
    for name, source in changed.items():
        name += ".py"
        ast.parse(source, filename=name)
        result[name] = source.encode(), files.get(name, (None, 0o444))[1]
    result["SOURCE.json"] = json_bytes(dict(source_commit=revision, preceding_writer=owner,
         preceding_package=ready["package"], interface=tail.INTERFACE, previous=tail.PREVIOUS,
         changed=sorted(name + ".py" for name in changed))), 0o444
    return result
