"""Derive isolated provider and cadence enrollment sources for epoch 170."""

import argparse
import ast
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from enroll146 import capacity_helper, member, shared
from prepare170 import CLOSURE, EPOCH, LENGTH, REPO, SEALER, SEALER_SHA, SHA, STATE
from prepare170 import checked, deployment_plan, git, pin, qualified_log, save, sealed_member
from prepare170 import workspace_options, workspace_state, workspace_version

need, once = shared.need, shared.once
ROUTE = "publication170"
UNIT = "horizon-retained-publish-170-20261203-v1.service"
WORKSPACE = STATE / "VERIFIED_INPUTS_FOR_ADMISSION.json"


def registration(status_seal, status_sha, status_qa, qa_sha, *, state=STATE):
    version = workspace_version(state)
    if version >= 3:
        from refresh170 import verify_workspace

        refreshed = verify_workspace(state)
    operator = pin(state / "admission-tools-v1/deployment-seal-receipt.json")
    build = checked(sealed_member(operator, "BUILD.json"), uid=0)
    binary = sealed_member(operator, "publication")
    workspace = pin(state / WORKSPACE.name)
    closure = pin(CLOSURE)
    need(build["workspace"] == workspace and build["verified_scan"] == closure
         and build["bits"]["sha256"] == binary["sha256"] and build["publication_authorized"] is False,
         "different native publication build")
    if version >= 3:
        need(workspace == refreshed and build["workspace_state"] == state.name
             and build["workspace_version"] == version and qualified_log(build["tests"])
             and "publication_epoch170_versioned_workspace" in build["release"],
             "different fresh versioned epoch 170 build")
        git(REPO, "merge-base", "--is-ancestor", build["source"], "origin/account-updates")
    workspace_doc = checked(workspace, uid=0)
    pin(workspace_doc["uploader_qualification"]["path"], workspace_doc["uploader_qualification"]["sha256"])
    status_tool = pin(status_seal, status_sha)
    status_exe = sealed_member(status_tool, "jetstreamer-r2")
    q = pin(status_qa, qa_sha)
    qa = checked(q, uid=0)
    need(qa["epoch"] == EPOCH and qa["native_binary"]["sha256"] == status_exe["sha256"]
         and not any(qa[field] for field in ("archive_mutations", "status_mutations", "publication_authorized")),
         "status tool lacks epoch 170 qualification")
    if version >= 2:
        need(Path(status_tool["path"]) == state / "fallback-ready-tools-v1/deployment-seal-receipt.json"
             and q == sealed_member(status_tool, "STATUS_TOOL_QA.json")
             and qa["native_binary"]["sha256"] == "56232d70cc8648dbcf117aba154197c445de50ca68364caf572e3e869c724066"
             and workspace_doc["uploader"] == sealed_member(workspace_doc["uploader_seal"], "jetstreamer-r2"),
             "different versioned publisher or independently qualified epoch 170 status retirement tool")
    if version >= 3:
        from refresh170 import STATUS_QA_SHA

        need(q["sha256"] == STATUS_QA_SHA, "different versioned status qualification")
    return dict(operator=operator, operator_binary=binary, verified_inputs=workspace,
                verified_scan=closure, status_tool=status_tool, status_qualification=q)


def derive_provider(parent, enrollment, revision):
    old = Path(parent["path"]).parent
    version = int(old.name.removeprefix("issued-price-v"))
    destination = old.with_name(f"issued-price-v{version + 1}")
    files = shared.package(parent)
    helper = "capacity170.py"
    physical = "compiler_funding_146.py"
    history = json.loads(files["SOURCE.json"][0])
    need(ROUTE not in history and helper not in files, "epoch 170 publisher already enrolled")
    need("publication172" in history and "private_verification170_source" in history and physical in files,
         "preserve the incumbent publisher and verification accounting")
    original = {name: body for name, (body, _) in files.items() if name.endswith(".py")}
    output = {name: (body.replace(bytes(old), bytes(destination)) if name.endswith(".py") else body, mode)
              for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    body, mode = output["capacity.py"]
    source = once(body.decode(), "'verification170_roster.py'", "'verification170_roster.py', 'capacity170.py'")
    tree = ast.parse(source)
    roster, = (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "complete_roster")
    finish = roster.body[-1]
    need(isinstance(finish, ast.Return) and isinstance(finish.value, ast.Name) and finish.value.id == "whole",
         "unexpected complete roster terminal")
    settle = (
        '    if not prep143:\n'
        '        return runpy.run_path(str(STOPPED.parent / "closed167_serial_return.py"))["settle"](whole, core.bound)\n'
    )
    lines = source.splitlines(keepends=True)
    start = finish.lineno - 1
    if "".join(lines[start - 2:start]) == settle:
        start -= 2
        settlement = settle.replace("return ", "whole = ", 1)
    else:
        settlement = "    if not prep143:\n"
    lines[start:finish.lineno] = [
        settlement,
        '        whole = runpy.run_path(str(Path(__file__).with_name("capacity170.py")))["account"](whole, immutable)\n',
        "    return whole\n",
    ]
    source = "".join(lines) + '''

def publication170_roster():
    whole = complete_roster(False, active143_for_retry=True)
    helper = runpy.run_path(str(Path(__file__).with_name("capacity170.py")))
    whole["publication170_geometry"] = helper["geometry"](whole)
    return whole
'''
    member(output, "capacity.py", source, mode)
    helper_body = capacity_helper(enrollment)
    helper_body = once(helper_body, '"horizon-retained-publish-146-20261202-v1.service"', repr(UNIT))
    helper_body = helper_body.replace("epoch 146", "epoch 170").replace("epoch=146", "epoch=170")
    helper_body = once(helper_body, '"publication146_allocation"', '"publication170_allocation"')
    member(output, helper, helper_body)

    body, mode = output[physical]
    anchor = "    writes = helper['named_writes'](whole)"
    add = f'''
    publisher170 = whole.get("publication170_allocation")
    if publisher170 and publisher170["charged"]:
        unit = {UNIT!r}
        need(unit not in writes and publisher170["unit"] == unit
             and publisher170["additional_home"] == 16 << 20
             and publisher170["archive_scratch_bytes"] == 0,
             "different epoch 170 publisher metadata booking")
        writes[unit] = publisher170["additional_home"]
'''
    member(output, physical, once(body.decode(), anchor, anchor + "\n" + add), mode)
    shared.propagate_member_hashes(original, output)
    history.update(revision=revision, prior_shared_price=parent, publication170=enrollment)
    member(output, "SOURCE.json", json.dumps(history, sort_keys=True, indent=2) + "\n")
    return destination, output


def cadence_module(state=STATE):
    body = (HERE / "cadence167.py").read_text().replace("167", "170")
    body = once(body, '"epoch170-exact-publication-v1"', repr(state.name))
    body = once(body, '"horizon-retained-publish-170-20261129-v1.service"', repr(UNIT))
    body = once(body, "118_648_483_090", f"{LENGTH:_}")
    body = once(body, "36794abc2e5d96ea751fee8fc0272ac2facddd0d93b8468bd0ea34c4f8c55460", SHA)
    body = once(body, 'acceptance["archive_bytes"]', str(LENGTH))
    body = once(body, '    need(old["epoch"] == 170 and old["jet_size_bytes"] == LENGTH and age >= 0',
                '    need(old["epoch"] == 170 and 0 < old["jet_size_bytes"] <= LENGTH and age >= 0')
    body = once(body, "    after = dict(old, sampled_at_utc=c.stamp, phase=phase, estimated_remaining_millis=remaining,",
                "    after = dict(old, sampled_at_utc=c.stamp, phase=phase, estimated_remaining_millis=remaining,\n"
                "                 jet_size_bytes=LENGTH,")
    body = once(body, '''    entry, = (row for row in c.fleet["epochs"] if row["epoch"] == 170)
    need(publisher and length == LENGTH and entry["current_status"]["jet_size_bytes"] == length,''',
                '''    need(publisher and length == LENGTH,''')
    template = (HERE / "cadence.py").read_text()
    fn, = (node for node in ast.parse(template).body if isinstance(node, ast.FunctionDef) and node.name == "estimate")
    return body + "\n\n" + ast.get_source_segment(template, fn).replace("168", "170") + "\n"


def cadence_source(source, version):
    successor = version + 1
    gate = f"FAILED166_VERSION >= {successor}"
    source = shared.lift(source, version, successor)
    inserts = (
        ("    import publication172_bindings", f"\nif {gate}:\n    import publication170\n    import publication170_bindings"),
        ("        c.publication172 = publication172.sample(c.now)",
         f"\n    if {gate}:\n        c.publication170 = publication170.sample(c.now)"),
        ("            modules += [publication172, publication172_bindings]",
         f"\n        if {gate}:\n            modules += [publication170, publication170_bindings]"),
        ("        publication172.install(fleet, a['receipts'].get('172'), c.publication172)",
         f"\n    if {gate}:\n        publication170.install(fleet, a['receipts'].get('170'), c.publication170)"),
    )
    for marker, insertion in inserts:
        source = once(source, marker, marker + insertion)
    marker = "        elif epoch == 170 and getattr(c, 'stopped170', None):"
    source = once(source, marker, f'''        elif epoch == 170 and {gate} and c.publication170:
            after,extra=publication170.forecast(c,old,None)
''' + marker)
    marker = "    need(extra <= publishers.keys()"
    source = once(source, marker, f'''    if {gate}:
        publishers = publication170.publishers(c.publication170, publishers)
''' + marker)
    marker = "        unit, invocation = publishers[epoch]"
    source = once(source, marker, f'''        if epoch == 170 and {gate}:
            proof = publication170.staged(c, archives.pop(epoch))
            prior = c.staged_deliveries.setdefault(epoch, proof)
            need(prior == proof, 'epoch 170 staged identity changed during status refresh')
            continue
''' + marker)
    marker = "        c.completed_deliveries = ready_delivery.reconcile("
    if "            c, store, store.inventory(), refs, publishers," in source:
        source = once(source, "            c, store, store.inventory(), refs, publishers,",
                      "            c, store, snapshot, refs, publishers,")
        source = once(source, marker, "        snapshot = store.inventory()\n" + marker)
    source = once(source, marker, f'''        if {gate}:
            publishers = publication170.publishers(c.publication170, publishers)
            receipts[170] = publication170.RECEIPTS
            terminal_before170 = terminal
            terminal = lambda unit, invocation: (publication170.terminal(c, unit, invocation)
                if unit == publication170.UNIT else terminal_before170(unit, invocation))
            tools[170] = publication170.status_tool
            if 170 in snapshot[1] and c.publication170 and '170' in refs:
                # The publisher can land before the first coordinated status refresh.
                plan170 = ready_delivery.ROOT / '170' / 'plan.json'
                if not plan170.exists() and checked(refs['170'])['after_status']['jet_size_bytes'] != publication170.LENGTH:
                    one170 = {{'170': refs['170']}}
                    read_statuses(store, one170, target)
                    publish(c, store, one170, target, 170)
                    refs['170'] = one170['170']
                    snapshot = store.inventory()
''' + marker)
    return source


def bound_assignment(source, symbol, value):
    node, = (item for item in ast.parse(source).body if isinstance(item, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == symbol for target in item.targets))
    return once(source, ast.get_source_segment(source, node), f"{symbol} = {value!r}")


def derive_writer(owner, enrollment, revision, *, price_parent):
    old = shared.read(owner)
    inherited = shared.read(old["ready"])
    parent = inherited["package"]
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    destination = root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
    files = shared.package(parent)
    need(old["new"]["program"] == str(root / "status_cycle.py") and not old["producer_mutations"]
         and "publication172" in inherited and "epoch170_assembly_observer" in inherited
         and f"{ROUTE}.py" not in files, "different incumbent writer or epoch 170 already enrolled")
    output = {name: item for name, item in files.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    member(output, "status_cycle.py", cadence_source(files["status_cycle.py"][0].decode(), version),
           files["status_cycle.py"][1])
    state = Path(enrollment["verified_inputs"]["path"]).parent
    workspace_version(state)
    member(output, f"{ROUTE}.py", cadence_module(state))
    member(output, f"{ROUTE}_bindings.py", "from pathlib import Path\n"
           f"OPERATOR = Path({enrollment['operator_binary']['path']!r})\n"
           f"BINARY_SHA = {enrollment['operator_binary']['sha256']!r}\nREGISTRATION = {enrollment!r}\n")
    transition = (HERE / "transition170.py").read_text()
    for label, value in (("OWNER", owner), ("PACKAGE", parent), ("READY", old["ready"])):
        transition = bound_assignment(transition, label, value)
    transition = once(transition, "import transition_previous as prior", f"import transition_v{version} as prior")
    transition += f"\nV{version}_SHA = OWNER['sha256']\nV{version}_SEAL = PACKAGE['sha256']\n"
    member(output, f"transition_v{successor}.py", transition)

    for template in range(version, version - 5, -1):
        candidate = files.get(f"cutover{template}.py")
        if candidate and b'need(still_old,' in candidate[0]:
            cut, mode = candidate[0].decode(), candidate[1]
            break
    else:
        raise ValueError("no supported live-incumbent cadence cutover source")
    cut = re.sub(rf"(cutover|[vV])({template-1}|{template})(?!\d)",
                 lambda match: match[1] + str(version + (match[2] == str(template))), cut)
    cut = bound_assignment(cut, "OLD", root.name).replace(f"OLD = {root.name!r}", f"OLD = BASE / {root.name!r}")
    cut = bound_assignment(cut, "NEW", destination.name).replace(f"NEW = {destination.name!r}", f"NEW = BASE / {destination.name!r}")
    for label, value in (("AUDIT_PROVIDER", price_parent), ("ORIGINAL_SEAL", parent["sha256"]),
                         ("OLD_OWNER", owner["sha256"])):
        cut = bound_assignment(cut, label, value)
    marker = f"        publication172=transition_v{successor}.publisher172(),"
    cut = once(cut, marker, f"        publication170=transition_v{successor}.publisher170(),\n" + marker)
    member(output, f"cutover{successor}.py", cut, mode)
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        body, mode = output[name]
        anchor = repr(root.name) + ")"
        need(anchor in body.decode(), "missing incumbent writer ancestry in " + name)
        output[name] = body.replace(anchor.encode(), (repr(root.name) + ", " + repr(destination.name) + ")").encode()), mode
    ledger = dict(source_commit=revision, preceding_writer=owner, preceding_package=parent,
                  prior_shared_price=price_parent, publication170=enrollment)
    member(output, "SOURCE.json", json.dumps(ledger, sort_keys=True, indent=2) + "\n")
    return destination, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    register = actions.add_parser("registration")
    register.add_argument("out", type=Path)
    workspace_options(register)
    for option in ("status-seal", "status-qa"):
        register.add_argument("--" + option, type=Path, required=True)
        register.add_argument("--" + option + "-sha", required=True)
    for verb in ("provider", "writer"):
        action = actions.add_parser(verb)
        action.add_argument("registration", type=Path)
        action.add_argument("registration_sha")
        action.add_argument("scratch", type=Path)
        action.add_argument("revision")
    args = parser.parse_args()
    need(os.geteuid() == 0, "native enrollment reads sealed root evidence")
    if args.action == "registration":
        state = workspace_state(args.workspace_version)
        enrollment = registration(args.status_seal, args.status_seal_sha, args.status_qa, args.status_qa_sha, state=state)
        if args.workspace_version >= 3:
            need(args.out == state / "REGISTRATION.json", "use the exact versioned registration path")
        print(json.dumps(save(args.out, enrollment)))
        return
    enrollment = checked(pin(args.registration, args.registration_sha), uid=0)
    parents = shared.current()
    if args.action == "provider":
        parent = parents[0]
        destination, files = derive_provider(parent, enrollment, args.revision)
    else:
        parent = parents[1]
        destination, files = derive_writer(parent, enrollment, args.revision, price_parent=parents[0])
    need(shared.current() == parents, "a shared owner moved during derivation")
    need(args.scratch.parent.resolve() == args.scratch.parent and args.scratch.is_relative_to(shared.PRIVATE),
         "use a fresh isolated HOME directory")
    for name, (body, _) in files.items():
        if name.endswith(".py"):
            compile(body, str(destination / name), "exec")
    args.scratch.mkdir(mode=0o700)
    manifest = []
    for name, (body, mode) in sorted(files.items()):
        with (args.scratch / name).open("xb") as out:
            out.write(body)
        manifest.append(dict(name=name, sha256=shared.sha256(body).hexdigest(), mode=mode))
    plan = deployment_plan(args.scratch / "DEPLOYMENT_PLAN.json", destination, [
        (entry["name"], {"path": str(args.scratch / entry["name"]), "sha256": entry["sha256"]}, entry["mode"])
        for entry in manifest
    ])
    need(pin(SEALER, SEALER_SHA)["sha256"] == SEALER_SHA, "different native deployment sealer")
    print(json.dumps(dict(predecessor=parent, destination=str(destination),
                          isolated_source=str(args.scratch), members=manifest, deployment_plan=plan,
                          seal_argv=[str(SEALER), plan["path"], "--plan-sha256", plan["sha256"],
                                     "--self-sha256", SEALER_SHA], observation_only=True)))


if __name__ == "__main__":
    main()
