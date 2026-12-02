"""Repair signed-tail sibling pricing while retaining the incumbent writer."""
import ast
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from checkpoint169_registration import json_bytes, read
from checkpoint169_retry_price import change
from following169_writer import function
import signed_tail169_account as tail

PROJECTION = '''    signed_tail = runpy.run_path(str(Path(__file__).with_name("signed_tail169_peer.py")))["sibling_guard"](core, quote)
    if signed_tail is not None:
        unit = signed_tail["unit"]
        core.need(unit not in guards or guards[unit] == signed_tail, "conflicting signed-tail guard")
        guards[unit] = signed_tail
'''
ENROLLMENT = '''    version = Path(__file__).resolve().parent.name.removeprefix("issued-price-v")
    name = tail.BASE / ("SIGNED_TAIL169_ENROLLMENT_P" + version + ".json")'''


def derive_price(files, parent, target, revision):
    base = Path(parent["path"]).parent
    version = int(base.name.removeprefix("issued-price-v"))
    tail.need(version >= 172 and target == base.with_name(f"issued-price-v{version + 1}"),
              "price recovery must descend from the accepted shared price")
    result = {name: (body.replace(bytes(base), bytes(target)) if name.endswith(".py") else body, mode)
              for name, (body, mode) in files.items() if name != "SHA256SUMS"}

    def get(name):
        return result[name][0].decode()

    def put(name, source):
        ast.parse(source, filename=name)
        result[name] = source.encode(), result[name][1]

    ledger = json.loads(get("SOURCE.json"))
    tail.need(ledger["signed_tail169_interface"] == tail.INTERFACE
              and ledger["signed_tail169_predecessor"] == tail.PREVIOUS
              and ledger["signed_tail169_donor"] == tail.DONOR
              and "signed_tail169_guard_repair" not in ledger,
              "price source omitted the exact signed-tail registration or already has this repair")
    put("signed_tail169_peer.py", change(get("signed_tail169_peer.py"),
        '    name = tail.BASE / "SIGNED_TAIL169_ENROLLMENT.json"', ENROLLMENT) + "\n\n" +
        function((HERE / "signed_tail169_peer.py").read_text(), "sibling_guard") + "\n")
    old = '    other162 = quote.get("second_162_accounting")'
    source = change(get("price143_floor_retry.py"), old, PROJECTION + old)
    source = change(source, '        floor = guards[unit]\n        core.need((floor.get("producer_invocation_id")',
        '        floor = guards.get(unit)\n        core.need(floor is not None and (floor.get("producer_invocation_id")')
    put("price143_floor_retry.py", source)
    compiler = "compiler_funding_146.py"
    put(compiler, change(get(compiler),
        "if key.startswith('checkpoint_169_') and key.endswith('_accounting')",
        "if (key.startswith('checkpoint_169_') or key == 'signed_tail_169_accounting') and key.endswith('_accounting')"))
    ledger.update(revision=revision, prior_shared_price=parent, signed_tail169_guard_repair=tail.INTERFACE)
    result["SOURCE.json"] = json_bytes(ledger), 0o444
    return result


def enrollment(price, writer, revision):
    body = read(price)
    active = read(writer)
    ready = read(active["ready"])
    path = Path(price["path"]).parent
    source, = (r for r in body["members"] if r["name"] == "SOURCE.json")
    history = read(tail.pin(path / source["name"], source["sha256"]))
    member, = (r for r in body["members"] if r["name"] == "signed_tail169_price.py")
    launch = tail.launch_profile(read)
    pins = dict(interface=tail.INTERFACE, predecessor=tail.PREVIOUS, donor=tail.DONOR,
                provider=launch["native"], node=launch["node"])
    tail.need(history["signed_tail169_guard_repair"] == tail.INTERFACE and history["revision"] == revision
              and body["destination"] == str(path)
              and all(history[tail.KEY + "_" + k] == ready[tail.KEY + "_" + k] == v for k, v in pins.items()),
              "current price and writer disagree about the repaired signed-tail registration")
    return dict(schema="horizon-169-signed-tail-enrollment-v1", writer_active=writer, whole_roster=price,
                source_commit=revision, capacity=tail.pin(path / member["name"], member["sha256"]),
                interface=tail.INTERFACE, previous=tail.PREVIOUS, donor=tail.DONOR, provider=launch["native"],
                node=launch["node"])
