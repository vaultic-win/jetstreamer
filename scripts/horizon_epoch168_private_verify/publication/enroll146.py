"""Derive local epoch 146 price and cadence sources without issuing shared versions."""

import argparse
import ast
import inspect
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "horizon_epoch170_checkpoint_suffix"))
import mixed_assembly170_enrollment as shared
from stage_next_hourly170_cadence import require_live_incumbent

need, read, reference, once = shared.need, shared.read, shared.reference, shared.once
CAPACITY = "capacity146.py"
ROUTE = "publication146"
ARCHIVE_SIZE = 107_023_410_712
ARCHIVE_SHA = "022898966dabe337a78fc94e22a7080ff1398ffbf7128840b9c7a9a44fe6cd66"


def member(files, name, body, mode=0o444):
    files[name] = (body.encode(), mode)


def capacity_helper(registration):
    body = (HERE / CAPACITY).read_text()
    names = dict(OPERATOR=registration["operator"], OPERATOR_BINARY=registration["operator_binary"])
    for name, value in names.items():
        body = once(body, name + " = None", name + " = " + repr(value))
    body = once(body, "import json\n", '''import json
from datetime import datetime, timedelta, timezone
import math
import os
''')
    return body + '\n\nSCOPE = Path("/sys/fs/cgroup/system.slice")\n\n' + "\n\n".join(
        inspect.getsource(helper) for helper in (shared.native_limits, shared.cpu_headroom)
    )


def derive_provider(parent, registration, revision):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    destination = root.with_name(f"issued-price-v{version + 1}")
    files = shared.package(parent)
    need(CAPACITY not in files, "epoch 146 already enrolled in the provider")
    history = json.loads(files["SOURCE.json"][0])
    need("publication172" in history and "epoch170_assembly_operator" in history,
         "preserve the incumbent epoch 172 and epoch 170 reservations")
    original = {name: body for name, (body, _) in files.items() if name.endswith(".py")}
    output = {name: (body.replace(bytes(root), bytes(destination)) if name.endswith(".py") else body, mode)
              for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    body, mode = output["capacity.py"]
    source = once(body.decode(), "'mixed_assembly170_cadence.py'",
                  "'mixed_assembly170_cadence.py', 'capacity146.py'")
    anchor = '    return runpy.run_path(str(Path(__file__).with_name("mixed_assembly170_cadence.py")))["account"](whole)'
    account = '''    if not prep143:
        return runpy.run_path(str(Path(__file__).with_name("capacity146.py")))["account"](whole, immutable)
    return whole


def publication146_roster():
    whole = complete_roster(False, active143_for_retry=True)
    helper = runpy.run_path(str(Path(__file__).with_name("capacity146.py")))
    whole["publication146_geometry"] = helper["geometry"](whole)
    return whole'''
    if anchor in source:
        source = once(source, anchor, anchor.replace("return ", "whole = ", 1) + "\n" + account)
    else:
        prior_geometry = (
            '        whole["publication172_geometry"] = runpy.run_path(str(helper))["measure172"](whole, helper.parent)\n'
        )
        settlement = (
            '    if not prep143:\n'
            '        return runpy.run_path(str(STOPPED.parent / "closed167_serial_return.py"))["settle"](whole, core.bound)\n'
        )
        if settlement in source:
            source = once(source, prior_geometry + settlement + "    return whole",
                          prior_geometry + settlement.replace("return ", "whole = ", 1) + account)
        else:
            source = once(source, prior_geometry + "    return whole", prior_geometry + account)
    member(output, "capacity.py", source, mode)
    member(output, CAPACITY, capacity_helper(registration))
    shared.propagate_member_hashes(original, output)
    history.update(revision=revision, prior_shared_price=parent, publication146=registration)
    member(output, "SOURCE.json", json.dumps(history, sort_keys=True, indent=2) + "\n")
    return destination, output


def cadence_module():
    body = (HERE / "cadence167.py").read_text().replace("167", "146")
    body = once(body, '"epoch146-exact-publication-v1"', '"epoch146-exact-publication-20261202-v1"')
    body = once(body, "20261129-v1.service", "20261202-v1.service")
    body = once(body, "118_648_483_090", f"{ARCHIVE_SIZE:_}")
    body = once(body, "36794abc2e5d96ea751fee8fc0272ac2facddd0d93b8468bd0ea34c4f8c55460", ARCHIVE_SHA)
    start = body.index("    need(static[")
    end = body.index("    status_tool()", start)
    body = body[:start] + '''    need(static["maximum_archive_bytes"] == acceptance["archive"]["bytes"] == LENGTH
         and acceptance["epoch"] == 146 and acceptance["archive"]["sha256"] == ARCHIVE_SHA,
         "different epoch 146 verification enrollment")
''' + body[end:]
    body = once(body, '    need(old["epoch"] == 146 and old["jet_size_bytes"] == LENGTH and age >= 0',
                '    need(old["epoch"] == 146 and 0 < old["jet_size_bytes"] <= LENGTH and age >= 0')
    body = once(body, '''    after = dict(old, sampled_at_utc=c.stamp, phase=phase, estimated_remaining_millis=remaining,''',
                '''    need(c.full146 and c.full146["phase"] == "terminal", "epoch 146 replay is still live")
    after = dict(old, sampled_at_utc=c.stamp, phase=phase, estimated_remaining_millis=remaining,
                 jet_size_bytes=LENGTH,''')
    body = once(body, "producer_invocation_id=None, measured_canonical_progress=False)",
                '''producer_invocation_id=None, measured_canonical_progress=False,
                 full146_enrollment=c.full146["enrollment"])''')
    body = once(body, '''    entry, = (row for row in c.fleet["epochs"] if row["epoch"] == 146)
    need(publisher and length == LENGTH and entry["current_status"]["jet_size_bytes"] == length,''',
                '''    need(publisher and length == LENGTH,''')
    template = (HERE / "cadence.py").read_text()
    fn, = (node for node in ast.parse(template).body if isinstance(node, ast.FunctionDef) and node.name == "estimate")
    return body + "\n\n" + ast.get_source_segment(template, fn).replace("168", "146") + "\n"


def cadence_source(source, version):
    successor = version + 1
    gate = f"FAILED166_VERSION >= {successor}"
    source = shared.lift(source, version, successor)
    inserts = (
        ("    import publication172_bindings", f"\nif {gate}:\n    import publication146\n    import publication146_bindings"),
        ("        c.publication172 = publication172.sample(c.now)",
         f"\n    if {gate}:\n        c.publication146 = publication146.sample(c.now)"),
        ("            modules += [publication172, publication172_bindings]",
         f"\n        if {gate}:\n            modules += [publication146, publication146_bindings]"),
        ("        publication172.install(fleet, a['receipts'].get('172'), c.publication172)",
         f"\n    if {gate}:\n        publication146.install(fleet, a['receipts'].get('146'), c.publication146)"),
        ("    need(extra <= publishers.keys()",
         f"    if {gate}:\n        publishers = publication146.publishers(c.publication146, publishers)\n"),
    )
    for mark, insertion in inserts[:-1]:
        source = once(source, mark, mark + insertion)
    mark, insertion = inserts[-1]
    source = once(source, mark, insertion + mark)
    source = once(source, "        elif epoch == 146 and FULL146_CADENCE:", f'''
        elif epoch == 146 and {gate} and c.publication146:
            after,extra=publication146.forecast(c,old,None)
        elif epoch == 146 and FULL146_CADENCE:'''.lstrip("\n"))
    source = once(source, "            need(146 not in ready and 146 not in archives, 'full 146 status conflicts with a canonical archive')", f'''
            need((146 not in ready and 146 not in archives)
                 or ({gate} and c.publication146 and 146 in archives),
                 'full 146 status conflicts with an unbound canonical archive')'''.lstrip("\n"))
    marker = "        unit, invocation = publishers[epoch]"
    source = once(source, marker, f'''        if epoch == 146 and {gate}:
            proof = publication146.staged(c, archives.pop(epoch))
            prior = c.staged_deliveries.setdefault(epoch, proof)
            need(prior == proof, 'epoch 146 staged identity changed during status refresh')
            continue
''' + marker)
    source = once(source, "        statuses = statuses | completed",
                  f"        statuses = statuses | (completed - {{146}} if {gate} else completed)")
    source = once(source, "        c.status146 = full146_status.baseline(c, refs.pop('146', None))", f'''
        prior146 = refs.pop('146', None)
        c.status146 = None if {gate} and '146' in c.fleet.get(
            'retained_publication_completions', {{}}) else full146_status.baseline(c, prior146)'''.lstrip("\n"))
    marker = "        c.completed_deliveries = ready_delivery.reconcile("
    source = once(source, marker, f'''        snapshot = store.inventory()
        if {gate}:
            publishers = publication146.publishers(c.publication146, publishers)
            receipts[146] = publication146.RECEIPTS
            terminal_before146 = terminal
            terminal = lambda unit, invocation: (publication146.terminal(c, unit, invocation)
                if unit == publication146.UNIT else terminal_before146(unit, invocation))
            tools[146] = publication146.status_tool
            if 146 in snapshot[1] and c.publication146 and c.status146:
                refs['146'] = c.status146
                # A delivery may finish before its first standard status refresh.
                # Bind the exact archive length before building the conditional
                # status retirement plan, and recover an interrupted write first.
                plan146 = ready_delivery.ROOT / '146' / 'plan.json'
                if not plan146.exists() and checked(refs['146'])['after_status']['jet_size_bytes'] != publication146.LENGTH:
                    one146 = {{'146': refs['146']}}
                    read_statuses(store, one146, target)
                    publish(c, store, one146, target, 146)
                    c.status146 = refs['146'] = one146['146']
                    snapshot = store.inventory()
''' + marker)
    source = once(source, "            c, store, store.inventory(), refs, publishers,",
                  "            c, store, snapshot, refs, publishers,")
    source = once(source, "            refs.pop(epoch, None)\n", f"""            refs.pop(epoch, None)
        if {gate}:
            refs.pop('146', None)
            if '146' in c.completed_deliveries:
                c.status146 = None
""")
    source = once(source, "        full146_status.install(fleet, c.full146)", f"""
        if {gate} and '146' in c.completed_deliveries:
            fleet[full146_status.FIELD] = c.full146
        else:
            full146_status.install(fleet, c.full146)""".lstrip("\n"))
    return source


def derive_writer(owner, registration, revision, *, price_parent=None):
    price_parent = price_parent or shared.current()[0]
    old = read(owner)
    inherited = read(old["ready"])
    parent = inherited["package"]
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    destination = root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
    files = shared.package(parent)
    need(old["new"]["program"] == str(root / "status_cycle.py") and not old["producer_mutations"]
         and "publication172" in inherited and "epoch170_assembly_observer" in inherited
         and f"{ROUTE}.py" not in files, "different incumbent writer or existing epoch 146 enrollment")
    result = {name: item for name, item in files.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    member(result, "status_cycle.py", cadence_source(files["status_cycle.py"][0].decode(), version),
           files["status_cycle.py"][1])
    member(result, f"{ROUTE}.py", cadence_module())
    member(result, f"{ROUTE}_bindings.py", "from pathlib import Path\n"
           f"OPERATOR = Path({registration['operator_binary']['path']!r})\n"
           f"BINARY_SHA = {registration['operator_binary']['sha256']!r}\nREGISTRATION = {registration!r}\n")
    transition = (HERE / "transition146.py").read_text()
    for label, value in (("OWNER", owner), ("PACKAGE", parent), ("READY", old["ready"])):
        transition = once(transition, label + " = None", label + " = " + repr(value))
    transition = once(transition, "import transition_previous as prior", f"import transition_v{version} as prior")
    transition += f"\nV{version}_SHA = OWNER['sha256']\nV{version}_SEAL = PACKAGE['sha256']\n"
    member(result, f"transition_v{successor}.py", transition)
    cut, mode = files[f"cutover{version}.py"]
    cut = re.sub(rf"(cutover|[vV])({version-1}|{version})(?!\d)",
                 lambda match: match[1] + str(int(match[2])+1), cut.decode())
    if "sys.setrecursionlimit(" not in cut:
        module_path = "sys.path.insert(0, str(Path(__file__).resolve().parent))"
        cut = once(cut, module_path, module_path +
                   "\n# The sealed cutovers import their retained predecessors."
                   "\nsys.setrecursionlimit(max(sys.getrecursionlimit(), 3000))")
    audit, = (node for node in ast.parse(cut).body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == "AUDIT_PROVIDER" for target in node.targets))
    cut = once(cut, ast.get_source_segment(cut, audit), f"AUDIT_PROVIDER = {price_parent!r}")
    price_files = {item["name"] for item in read(price_parent)["members"]}
    if "verification170_roster.py" in price_files and '"verification170_roster.py"' not in cut:
        marker = '"fifth162_capture_account.py")'
        cut = once(cut, marker, '"fifth162_capture_account.py", "verification170_roster.py")')
    former = read(inherited["old_owner"])
    cut = once(cut, read(former["ready"])["package"]["sha256"], parent["sha256"])
    cut = once(cut, inherited["old_owner"]["sha256"], owner["sha256"])
    cut = require_live_incumbent(cut, inherited)
    marker = f"        publication172=transition_v{successor}.publisher172(),"
    cut = once(cut, marker, f"        publication146=transition_v{successor}.publisher146(),\n" + marker)
    member(result, f"cutover{successor}.py", cut, mode)
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        body, mode = result[name]
        anchor = repr(root.name) + ")"
        need(anchor in body.decode(), "missing incumbent writer ancestry in " + name)
        result[name] = body.replace(anchor.encode(), (repr(root.name) + ", " + repr(destination.name) + ")").encode()), mode
    ledger = dict(source_commit=revision, preceding_writer=owner, preceding_package=parent,
                  prior_shared_price=price_parent, publication146=registration)
    member(result, "SOURCE.json", json.dumps(ledger, sort_keys=True, indent=2) + "\n")
    return destination, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("provider", "writer"))
    parser.add_argument("registration", type=Path)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("revision")
    args = parser.parse_args()
    providers = shared.current()
    registration = json.loads(args.registration.read_bytes())
    if args.kind == "provider":
        parent = providers[0]
        destination, files = derive_provider(parent, registration, args.revision)
    else:
        parent = providers[1]
        destination, files = derive_writer(parent, registration, args.revision, price_parent=providers[0])
    need(shared.current() == providers, "incumbent provider or writer moved during derivation")
    need(args.scratch.resolve() == args.scratch and args.scratch.is_relative_to(shared.PRIVATE)
         and not args.scratch.exists(), "use a new isolated HOME source directory")
    for name, (body, _) in files.items():
        if name.endswith(".py"):
            compile(body, str(destination / name), "exec")
    args.scratch.mkdir(mode=0o700)
    manifest = []
    for name, (body, mode) in sorted(files.items()):
        path = args.scratch / name
        with path.open("xb") as out:
            out.write(body)
        manifest.append(dict(name=name, sha256=shared.sha256(body).hexdigest(), mode=oct(mode)))
    print(json.dumps(dict(predecessor=parent, destination=str(destination),
                          isolated_source=str(args.scratch), members=manifest, observation_only=True)))


if __name__ == "__main__":
    main()
