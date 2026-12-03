"""Install a checkpoint's observation and wire handoff on the current sole-writer package."""
import ast
import json
from pathlib import Path
import re

from checkpoint162_registration import bind, header, need, substitute
from following169_writer import after_line
from sixth162_packages import encoded, one
from stage_next_hourly170_cadence import lift


def route(inherited, c):
    old, new, earlier = c.previous, c.name, c.ancestor
    result = substitute(inherited, {
        f"import {earlier}162_route as prior": f"import {old}162_route as prior",
        "private162_"+earlier+"_held": "private162_"+old+"_held",
        "private162_"+old+"_": "private162_"+new+"_", old+"162_": new+"162_",
        "completed_"+earlier: "completed_"+old, c.old["unit"]: c.unit,
        c.old["previous"]["sha256"]: c.info["previous"]["sha256"],
        bind(c.old["previous_held"])["producer_invocation_id"]: c.iid,
        f"{c.old_start:_}": f"{c.start:_}", f"{c.old_last:_}": f"{c.last:_}",
        f'["position_count"] == {c.old_last-c.old_start+1}': f'["position_count"] == {c.last-c.start+1}',
        f"after the {earlier} checkpoint": f"after the {old} checkpoint",
        earlier+" replay custody": old+" replay custody", earlier+" terminal": old+" terminal",
        old+" 162": new+" 162", old+" interval": new+" interval",
    })
    need(f'bounds=({c.start:_},{c.last:_})' in result and f'["position_count"] == {c.last-c.start+1}' in result,
         "different writer range or position count")
    if c.name == "fourteenth":
        for entry in ("def earlier_fleet(fleet):", f"def completed_{old}(fleet):"):
            result = one(result, entry+"\n", entry+"\n    fleet = fifth.preceding_fleet(fleet)\n")
    return result


def transition(files, c, number, owner, package, ready_sha):
    old, new, earlier = c.previous, c.name, c.ancestor
    candidates = [body.decode() for name, (body, _) in files.items() if re.fullmatch(r"transition_v\d+\.py", name)
                  and f"\nimport {old}162_route as route\n".encode() in body
                  and f"route.completed_{earlier}(fleet)".encode() in body]
    need(len(candidates) == 1, "expected one inherited 162 transition")
    template, = candidates
    old_version, = re.findall(r"^import transition_v(\d+) as prior$", template, re.M)
    body = one(template, f"import transition_v{old_version} as prior", f"import transition_v{number} as prior")
    body = one(body, f"import {old}162_route as route", f"import {new}162_route as route")
    body = one(body, f"route.completed_{earlier}(fleet)", f"route.completed_{old}(fleet)")
    body = one(body, f"missing accepted {earlier} 162", f"missing accepted {old} 162")
    for prefix, suffix in (("foreign ", ""), ("different ", ""), ("", " has"), ("", " is")):
        body = body.replace(prefix+old+" 162"+suffix, prefix+new+" 162"+suffix)
    if c.name == "thirteenth":
        body = one(body, "epoch167_assembly_owner=assembly.owner_binding())",
                   "epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet))")
    for key, value in (("OWNER", owner), ("PACKAGE", package), ("READY", ready_sha)):
        body, n = re.subn("^"+key+" = .*$", lambda m: key+" = "+repr(value), body, flags=re.M)
        need(n == 1, "different writer transition binding "+key)
    return body.replace(f"V{old_version}_SHA", f"V{number}_SHA").replace(f"V{old_version}_SEAL", f"V{number}_SEAL")


def writer(files, old, target, number, owner, active, ready, revision, c):
    prev, name = c.previous+"162", c.name+"162"
    need(ready[prev+"_interface"] == c.prior_interface and ready["fourth_hourly143_v4_contract"]
         and name+"_interface" not in ready, "different shared writer parent")
    def source(member):
        return files[member][0].decode()

    prior_route = source(prev+"_route.py")
    progress = source(prev+"_progress.py").replace(c.prior_root.name.removeprefix("epoch"), c.base.name.removeprefix("epoch"))
    progress = one(progress, f"{c.old_start:_} <= slot <= {c.old_last:_}", f"{c.start:_} <= slot <= {c.last:_}")
    progress = one(progress, c.old["guard"]["sha256"], c.info["guard"]["sha256"])
    changes = {
        name+"_bindings.py": header(c.bindings() | dict(OPERATOR=c.info["provider"], PREVIOUS_INTERFACE=c.prior_interface)),
        name+"_status.py": Path(c.info["reader"]["path"]).read_text(),
        name+"_provider.json": json.dumps(c.info["provider"], sort_keys=True)+"\n",
        name+"_route.py": route(prior_route, c),
        name+"_progress.py": progress,
    }
    anchor = "    row = fleet.get(fifth.FIELD)"
    statement = f"    from {name}_route import earlier_fleet as before_{c.name}\n    fleet = before_{c.name}(fleet)\n"
    start, following = prior_route.split("def earlier_fleet(fleet):")
    boundary = f"def completed_{c.ancestor}(fleet):"
    earlier, rest = following.split(boundary)
    changes[prev+"_route.py"] = start+"def earlier_fleet(fleet):"+one(earlier, anchor, statement+anchor)+boundary+rest
    cycle = lift(source("status_cycle.py"), number, number+1)
    cycle = after_line(cycle, f"import {prev}_route as second162_route", [
        f"{prev}_route = second162_route", f"if FAILED166_VERSION >= {number+1}:", f"    import {name}_route as second162_route"])
    modules = f"modules.extend([second162_route,second162_route.fifth,second162_route.progress,{prev}_bindings])"
    keep = modules.replace("second162_route", prev+"_route")
    changes["status_cycle.py"] = after_line(one(cycle, modules, keep), keep, [
        f"if FAILED166_VERSION >= {number+1}:", f"    import {name}_bindings",
        "    "+modules.replace(prev+"_bindings", name+"_bindings")])
    if number == 146 and ready.get("saved_sample_recovery"):
        module = f"transition_v{number}.py"
        anchor = '    need(checked(head) == fleet, "different predecessor fleet for terminal recovery")'
        changes[module] = one(source(module), anchor,
            '    recovered_at = checked(sample)["recorded_at_utc"]\n'
            '    if fleet["sampled_at_utc"] >= recovered_at:\n'
            '        need(fleet["sampled_at_utc"] != recovered_at or fleet["observer"] == sample,\n'
            '             "different committed observer for terminal recovery")\n'
            '        return prior.native_assignments(fleet)\n'
            + anchor)
    transition_name = f"transition_v{number+1}.py"
    next_transition = transition(files, c, number, owner, ready["package"], active["ready"]["sha256"])
    peer170 = "checkpoint162_peer170.py"
    if c.name == "eighteenth" and peer170 not in files:
        changes[peer170] = Path(__file__).with_name(peer170).read_text()
        anchor = "    active, closed = prior.native_assignments(route.earlier_fleet(fleet))"
        next_transition = one(next_transition, anchor, anchor +
            "\n    from checkpoint162_peer170 import reconcile\n"
            "    reconcile(fleet, active, closed, checked, need)")
    if c.name == "nineteenth":
        changes[peer170] = Path(__file__).with_name(peer170).read_text()
        anchor = "    active, closed = prior.native_assignments(route.earlier_fleet(fleet))"
        next_transition = one(next_transition, anchor, anchor +
            "\n    import hourly170_from_73834369_status as peer170\n"
            "    from checkpoint162_peer170 import reconcile\n"
            "    reconcile(fleet, active, closed, checked, need, peer=peer170)")
    if c.name in ("twentysecond", "twentythird", "twentyfourth", "twentyfifth", "twentysixth", "twentyseventh", "twentyeighth", "twentyninth", "thirtieth", "thirtyfirst", "thirtysecond", "thirtythird", "thirtyfourth", "thirtyfifth"):
        need(peer170 in files and files[peer170][0] == Path(__file__).with_name(peer170).read_bytes(),
             "different sealed epoch 170 terminal reconciler")
        anchor = "    active, closed = prior.native_assignments(route.earlier_fleet(fleet))"
        peer = {
            "twentysecond": "hourly170_from_73841166_status",
            "twentythird": "hourly170_from_73847915_status",
            "twentyfourth": "hourly170_from_73854775_status",
            "twentyfifth": "hourly170_from_73861391_status",
            "twentysixth": "hourly170_from_73868047_status",
            "twentyseventh": "hourly170_from_73868047_status",
            "twentyeighth": "hourly170_from_73868047_status",
            "twentyninth": "hourly170_from_73868047_status",
            "thirtieth": "hourly170_from_73868047_status",
            "thirtyfirst": "hourly170_from_73868047_status",
            "thirtysecond": "hourly170_from_73868047_status",
            "thirtythird": "hourly170_from_73868047_status",
            "thirtyfourth": "hourly170_from_73868047_status",
            "thirtyfifth": "hourly170_from_73868047_status",
        }[c.name]
        if c.name == "twentyfourth" and "hourly170_from_73861391_status.py" in files:
            peer = "hourly170_from_73861391_status"
        need(peer + ".py" in files, "missing current epoch 170 status reader")
        next_transition = one(next_transition, anchor, anchor +
            f"\n    import {peer} as peer170\n"
            "    from checkpoint162_peer170 import reconcile\n"
            "    reconcile(fleet, active, closed, checked, need, peer=peer170)")
    if c.name in ("fifteenth", "sixteenth", "seventeenth", "eighteenth", "nineteenth", "twentieth",
                  "twentyfirst", "twentysecond", "twentythird", "twentyfourth", "twentyfifth", "twentysixth", "twentyseventh", "twentyeighth", "twentyninth", "thirtieth", "thirtyfirst", "thirtysecond", "thirtythird", "thirtyfourth", "thirtyfifth"):
        point = "    fleet = checked(head)"
        verify = ""
        if c.name == "fifteenth":
            verify = ("    import publication167\n"
                      "    need(all(inherited[k] == v for k, v in publication167.ready_fields(old).items()),\n"
                      "         'different epoch 167 publisher')\n")
        if "publication172" in ready and "def publisher172():" not in next_transition:
            point172 = "def native_assignments(fleet):"
            next_transition = one(next_transition, point172,
                "def publisher172():\n    from datetime import datetime, timezone\n"
                "    import publication172\n    return publication172.sample(datetime.now(timezone.utc))\n\n\n" + point172)
            verify += ("    import publication172\n"
                       "    need(all(inherited[k] == v for k, v in publication172.ready_fields(old).items()),\n"
                       "         'different epoch 172 publisher')\n")
            observed = "protected_167_publisher=adopt167_169.current(fleet)"
            next_transition = one(next_transition, observed, observed + ", protected_172_publisher=publisher172()")
        if "sixth_hourly143_contract" in ready and "eighth170_sibling143.py" not in files:
            # Eighth 170 also installs this reconciliation. Either writer can be first.
            sibling = "eighth170_sibling143.py"
            path = Path(__file__).resolve().parents[1] / "horizon_epoch170_checkpoint_suffix" / sibling
            changes[sibling] = path.read_text()
            anchor = "    active, closed = prior.native_assignments(route.earlier_fleet(fleet))"
            reconcile = ("\n    import sixth_hourly143\n    import eighth170_sibling143\n"
                         "    head = bound(max(BASE.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),"
                         "key=lambda p:p.stat().st_mtime_ns))\n"
                         f"    eighth170_sibling143.reconcile(fleet, head, sixth_hourly143, {ready['sixth_hourly143_contract']!r}, "
                         "active, closed, checked, need)")
            next_transition = one(next_transition, anchor, anchor + reconcile)
        if verify:
            next_transition = one(next_transition, point, verify + point)
    if c.name == "sixteenth":
        helper = Path(__file__).with_name("checkpoint162_recovery_clock.py")
        changes["sixteenth162_clock.py"] = helper.read_text()
        next_transition = one(next_transition, "    sample = clock(api,fleet,api['sealed'](config),timer,config)",
                              "    from sixteenth162_clock import inherit\n"
                              "    sample, recovery = inherit(api,head,fleet,config,timer,clock)")
        next_transition = one(next_transition, "timer=timer,completed_sample=sample,",
                              "timer=timer,completed_sample=sample,sixteenth162_recovery_clock=recovery,")
    changes[transition_name] = next_transition
    cut = re.sub(r"(cutover|[vV])("+str(number-1)+"|"+str(number)+")",
                 lambda m:m[1]+str(int(m[2])+1), source(f"cutover{number}.py"))
    for key, path in (("OLD",old), ("NEW",target)):
        cut, n = re.subn("^"+key+" = BASE / [^\n]+", key+" = BASE / "+repr(path.name), cut, flags=re.M)
        need(n == 1, "different writer cutover "+key)
    before = bind(bind(ready["old_owner"])["ready"])["package"]
    cut = one(cut, before["sha256"], ready["package"]["sha256"])
    stopped_recovery = ('    need(not old_process(old), "recovery requires the original writer to have drained")\n'
                        '    still_old = False')
    if stopped_recovery in cut:
        need(ready.get("bridge169_status_recovery"), "foreign stopped-writer cutover")
        cut = one(cut, stopped_recovery, "    still_old = old_process(old)")
    manager_recovery = ('    need(not old_process(old), "the failed writer must be drained before recovery")\n'
                        '    still_old = False')
    if number >= 209 and "sys.setrecursionlimit(" not in cut:
        anchor = "sys.path.insert(0, str(Path(__file__).resolve().parent))"
        cut = one(cut, anchor, anchor +
                  "\n# The sealed cutovers import their retained predecessors."
                  "\nsys.setrecursionlimit(max(sys.getrecursionlimit(), 3000))")
    if number >= 209:
        from verification170_writer import bind_live_audits
        cut = bind_live_audits(cut)
    if manager_recovery in cut:
        recovery = ready.get("manager_timeout_recovery")
        need(recovery and bind(recovery)["owner"] == ready["old_owner"],
             "different recovered writer predecessor")
        cut = one(cut, manager_recovery, '    still_old = old_process(old)\n'
                  '    need(still_old, "the recovered writer must be active for checkpoint handoff")')
    if c.name == "twentysixth":
        prior = f'    dropin = directory / ("z" + predecessor.name.replace("-v{number}-", "-v{number+1}-"))'
        if prior in cut:
            cut = one(cut, prior,
                      '    # Sort after the legacy z-prefix chain without growing the filename.\n'
                      '    version = int(NEW.name.split("-v", 1)[1].split("-", 1)[0])\n'
                      '    dropin = directory / f"~horizon-{version:08d}-v{version}-entry146.conf"')
        else:
            need('    dropin = directory / f"~horizon-' in cut, "different cadence drop-in naming rule")
        cut = one(cut, "    deadline = time.monotonic() + 20", "    deadline = time.monotonic() + 60")
    if c.name in ("fifteenth", "sixteenth", "seventeenth", "eighteenth", "nineteenth", "twentieth",
                  "twentyfirst", "twentysecond", "twentythird", "twentyfourth", "twentyfifth", "twentysixth",
                  "twentyseventh", "twentyeighth", "twentyninth", "thirtieth", "thirtyfirst", "thirtysecond", "thirtythird", "thirtyfourth", "thirtyfifth") and "publication172" in ready:
        sample = f"publication172=transition_v{number+1}.publisher172()"
        if sample not in cut:
            point = f"publication167=transition_v{number+1}.adopt167_169.current(fleet)"
            cut = one(cut, point, sample+", "+point)
    if c.name == "sixteenth":
        cut = one(cut, '    timer = proposed["timer"]', '    timer = proposed["timer"]\n'
                  '    recovery = proposed.get("sixteenth162_recovery_clock")\n'
                  '    if recovery and recovery["fleet"] == head and recovery["original"] == proposed["config"]:\n'
                  '        timer = recovery["timer"]')
    if c.name == "thirtyfirst":
        check = f'''    check = json.loads(
        command(
            "/usr/bin/python3",
            "-IB",
            NEW / "status_cycle.py",
            "--check-v{number+1}-handoff",
            head["path"],
            head["sha256"],
        )
    )'''
        replacement = check.replace("        command(", "        subprocess.check_output([", 1)
        replacement = replacement.replace("        )\n", "        ], timeout=100)\n", 1)
        cut = one(cut, "import sys\n", "import subprocess\nimport sys\n")
        cut = one(cut, check, replacement)
    changes[f"cutover{number+1}.py"] = one(cut, ready["old_owner"]["sha256"], owner["sha256"])
    for member, n in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        anchor = repr(old.name)+")"
        text = source(member)
        need(text.count(anchor) == n, "unexpected writer lineage in "+member)
        changes[member] = text.replace(anchor, repr(old.name)+", "+repr(target.name)+")")
    out = {name: value for name, value in files.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    for member, body in changes.items():
        if member.endswith(".py"):
            ast.parse(body, filename=member)
        out[member] = body.encode(), files.get(member, (None, 0o444))[1]
    out["SOURCE.json"] = encoded(dict(source_commit=revision, previous_writer=owner,
        previous_package=ready["package"], interface=c.interface, indexes=c.indexes, scope=c.scope, changed=sorted(changes))), 0o444
    return out
