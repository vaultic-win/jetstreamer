"""Add the 167 enrollment to already derived successor price and writer members.

The caller owns predecessor checks, namespace qualification, sealing and cutover.
Both functions operate on member bytes and leave the supplied mappings intact.
"""

import ast
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch167-exact-publication-v1")
OPERATOR = ROOT / "admission-tools-v1/publication"
BINARY_SHA = "0524219909f6f39734187379cbbe935077d52ce9c0f8e3145a3e18b3026dfcd0"


def binding(path, digest):
    return dict(path=str(path), sha256=digest)


OPERATOR_SEAL = binding(OPERATOR.with_name("deployment-seal-receipt.json"),
                        "c68840b4ee986aa70cc6d56998a282f26a87a52ba0d4a3a2484162ff8403fa76")
VERIFIED_INPUTS = binding(ROOT / "VERIFIED_INPUTS_FOR_ADMISSION.json",
                          "4b7116fbcfbcdde4e15d7d7f9e3f9a9d887a7b892c5f1c5534edfa91a31ca7ba")
VERIFIED_SCAN = binding(ROOT.parent / "epoch167-exact-private-verification-20261128-v1"
                        / "scan-1795884116084473335/ACCEPTANCE.json",
                        "4b37d48c92f0b65ceeb9c0ae3da55c580903f525b2d278b059df432b4a7021d4")


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("unexpected successor enrollment anchor: " + old)
    return text.replace(old, new, 1)


def member(files, name, source):
    if name.endswith(".py"):
        ast.parse(source, filename=name)
    files[name] = source.encode(), files.get(name, (None, 0o444))[1]


def provenance(files, pin):
    name = "SOURCE.json"
    history = json.loads(files[name][0])
    if "publication167" in history:
        raise ValueError("successor already has epoch 167 publication provenance")
    history["publication167"] = pin
    member(files, name, json.dumps(history, sort_keys=True, indent=2) + "\n")


def price(files, revision):
    """Debit 167 after all inherited allocations, guards and replay reservations."""
    result = dict(files)
    path = "capacity.py"
    body = files[path][0].decode()
    charge = 'runpy.run_path(str(Path(__file__).with_name("fifth162_capture_account.py")))["charge"](whole,audits["fifth162_capture"])'
    body = once(body, "    return " + charge, f"""    whole = {charge}
    publication = Path({str(OPERATOR)!r})
    immutable(publication, {BINARY_SHA!r})
    immutable(publication.with_name("deployment-seal-receipt.json"), {OPERATOR_SEAL["sha256"]!r})
    debit = subprocess.run([str(publication), "account"], input=json.dumps(whole), text=True,
                           check=True, capture_output=True, timeout=120)
    return json.loads(debit.stdout)""")
    member(result, path, body)
    provenance(result, dict(revision=revision, operator=OPERATOR_SEAL, verified_inputs=VERIFIED_INPUTS,
                            verified_scan=VERIFIED_SCAN))
    return result


def cycle(body, version):
    guard = f"FAILED166_VERSION >= {version}"
    line = "PUBLICATION_INVOCATIONS[168] = (publication168.UNIT, publication168.IID)"
    body = once(body, line, line + f"\nif {guard}:\n    import publication167\n    import publication167_bindings")
    line = "        modules = [bounded167_status, v32_transition]"
    body = once(body, line, line + f"\n        if {guard}:\n            modules += [publication167, publication167_bindings]")
    line = "           prior=checked(fleet['authenticated_status_audit']),new_rows={},rows={},metered168_row=None)"
    body = once(body, line, line + f"\n    if {guard}:\n        c.publication167 = publication167.sample(c.now)")
    line = "        elif epoch == 167 and FAILED166_VERSION >= 73 and assembly_cadence.owns(old):"
    body = once(body, line, f"""        elif epoch == 167 and getattr(c, 'publication167', None):
            after,extra=publication167.forecast(c,old,cold167_status.TERMINAL_FIELD)
""" + line)
    line = "    need(extra <= PUBLICATION_INVOCATIONS.keys()"
    body = once(body, line, f"""    publishers = PUBLICATION_INVOCATIONS
    if {guard}:
        publishers = publication167.publishers(c.publication167, publishers)
    need(extra <= publishers.keys()""")
    body = once(body, "        unit, invocation = PUBLICATION_INVOCATIONS[epoch]", """        if epoch == 167:
            proof = publication167.staged(c, archives[epoch])
            prior = c.staged_deliveries.setdefault(epoch, proof)
            need(prior == proof, 'epoch 167 staged identity changed during status refresh')
            del archives[epoch]
            continue
        unit, invocation = publishers[epoch]""")

    start = """        c.completed_deliveries = ready_delivery.reconcile(
            c, store, store.inventory(), refs, PUBLICATION_INVOCATIONS,
            ready_delivery.selected_tool(checked(entry())), external_event,
            receipt_specs={**ready_delivery.RECEIPTS, 168: publication168.RECEIPTS},
            terminal_owner=publication168.terminal, tool_for_epoch={168: publication168.status_tool})"""
    body = once(body, start, f"""        publishers = PUBLICATION_INVOCATIONS
        receipts = {{**ready_delivery.RECEIPTS, 168: publication168.RECEIPTS}}
        terminal = publication168.terminal
        tools = {{168: publication168.status_tool}}
        if {guard}:
            publishers = publication167.publishers(c.publication167, publishers)
            receipts[167] = publication167.RECEIPTS
            terminal = lambda unit, invocation: publication167.terminal(c, unit, invocation)
            tools[167] = publication167.status_tool
        c.completed_deliveries = ready_delivery.reconcile(
            c, store, store.inventory(), refs, publishers,
            ready_delivery.selected_tool(checked(entry())), external_event,
            receipt_specs=receipts, terminal_owner=terminal, tool_for_epoch=tools)""")
    line = "    publication168.install(fleet,a['receipts'])"
    return once(body, line, line + f"""
    if {guard}:
        publication167.install(fleet, a['receipts'].get('167'), c.publication167)""")


def writer(files, version, revision, status_seal, status_qualification):
    """Compose after any replay derivation, using its next-version transition."""
    result = dict(files)
    target = f"transition_v{version}.py"
    template = files[target][0].decode()
    anchor = "def ready(api,"
    if template.count(anchor) != 1:
        raise ValueError("different successor cadence handoff")
    ready = """


def ready(api, head, seal):
    proposal = replay_ready(api, head, seal)
    return proposal | publication167.ready_fields(api["CURRENT"].parent)
"""
    template = once(template, anchor, "def replay_ready(api,") + ready
    # Validate still calls ready() through its existing module globals.
    tree = ast.parse(template)
    after_imports = max(n.end_lineno for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)))
    lines = template.splitlines(keepends=True)
    lines.insert(after_imports, "import publication167\n")
    member(result, target, "".join(lines))
    member(result, "status_cycle.py", cycle(files["status_cycle.py"][0].decode(), version))

    # Keep the closed 168 reader byte-for-byte. Reuse its measured transfer
    # estimator for this scoped archive without changing its evidence checks.
    previous = files["publication168.py"][0].decode()
    estimator, = (node for node in ast.parse(previous).body
                  if isinstance(node, ast.FunctionDef) and node.name == "estimate")
    estimate = once(ast.get_source_segment(previous, estimator), "row['epoch'] == 168", "row['epoch'] == 167")
    estimate = estimate.replace("epoch 168", "epoch 167")
    member(result, "publication167.py", (HERE / "cadence167.py").read_text() + "\n\n" + estimate + "\n")

    values = dict(operator=OPERATOR_SEAL, verified_inputs=VERIFIED_INPUTS, verified_scan=VERIFIED_SCAN,
                  status_tool=status_seal, status_qualification=status_qualification)
    bindings = f"from pathlib import Path\n\nOPERATOR = Path({str(OPERATOR)!r})\nBINARY_SHA = {BINARY_SHA!r}\nREGISTRATION = {values!r}\n"
    member(result, "publication167_bindings.py", bindings)
    provenance(result, dict(revision=revision, **values))
    return result
