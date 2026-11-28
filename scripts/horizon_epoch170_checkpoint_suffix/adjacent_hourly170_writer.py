"""Add the adjacent 170 receiver to the current sole cadence writer."""
import ast
from pathlib import Path
import re

from adjacent_hourly170_receiver import ENROLL, PREFIX
from derive_ram170_writer import once
from following_prepare import need, read
from stage_next_hourly170_cadence import lift

HERE = Path(__file__).resolve().parent


def cycle(source, before):
    after = before + 1
    # V81 groups its transition with the independent third-143 receiver.
    group = f"modules.extend([transition_v{before}, third_hourly143])"
    if group in source:
        match, = re.finditer(r"^( *)" + re.escape(group) + "$", source, re.M)
        line = match.group()
        source = once(source, line, match[1] + f"modules.append(transition_v{before})\n" +
                      match[1] + "modules.append(third_hourly143)")
    code = lift(source, before, after)
    gate = f"FAILED166_VERSION >= {after}"

    def after_line(old, new):
        nonlocal code
        code = once(code, old, old + "\n" + new)

    def sibling(old, replacement):
        pattern = r"^( *)" + re.escape(old) + "$"
        line, = re.finditer(pattern, code, re.M)
        after_line(line.group(), line[1] + f"if {gate}:\n" + line[1] + "    " + replacement)

    sibling("import next_hourly170_status", "import adjacent_hourly170_status")
    modules = "modules += [next_hourly170_status,next_hourly170_status.contract,next_hourly170_status.gap,next_hourly170_status.gap.workspace]"
    sibling(modules, modules.replace("next_hourly170", PREFIX))
    code = once(code, "    next_hourly_prior = None\n    after_floor_prior",
                "    adjacent_hourly_prior = None\n    next_hourly_prior = None\n    after_floor_prior")
    after_line("        ram_cfg = c.cfg", f"        if {gate}:\n"
        "            adjacent_hourly_prior = adjacent_hourly170_status.retained_population(c.fleet,ram_cfg)\n"
        "            ram_cfg = adjacent_hourly170_status.history_config(c.fleet,ram_cfg)")
    for anchor in ("private_successor=next_hourly_prior", "c.bridge170_prior = next_hourly_prior",
                   "            prior = next_hourly_prior"):
        code = once(code, anchor, anchor.replace("next_hourly_prior", "adjacent_hourly_prior or next_hourly_prior"))
    start = code.index("    if FAILED166_VERSION >= 76:\n        c.next_hourly170 = next_hourly170_status.observe")
    end = code.index("        next_hourly170_status.project(c, c.next_hourly170)",start)
    end = code.index("\n",end)
    old = code[start:end]
    new = old.replace("FAILED166_VERSION >= 76",gate).replace("next_hourly170", PREFIX)
    new = new.replace("c.after_floor170", "c.next_hourly170").replace("next_hourly_prior", "adjacent_hourly_prior")
    after_line(old, new)
    for expression in ("next_hourly170_status.recheck(c.next_hourly170)",
                       "if c.next_hourly170: cap[next_hourly170_status.FIELD] = c.next_hourly170",
                       "diagnostic_count += int(next_hourly170_status.active(c.next_hourly170))",
                       "next_hourly170_status.install(fleet,c.next_hourly170)"):
        after_line("        "+expression, f"    if {gate}:\n        "+expression.replace("next_hourly170", PREFIX))
    after_line("            extra.update(next_hourly170_status.status_fields(c.next_hourly170))",
               f"        if {gate} and epoch == 170 and c.adjacent_hourly170:\n"
               "            extra.update(adjacent_hourly170_status.status_fields(c.adjacent_hourly170))")
    anchor = "            next_hourly_prior = None\n"
    code = once(code, anchor, f"""            adjacent_hourly_prior = None
            if {gate}:
                need(ready['adjacent_hourly170_interface'] == adjacent_hourly170_status.INTERFACE, 'unregistered adjacent hourly 170 receiver')
                adjacent_hourly_prior = adjacent_hourly170_status.retained_population(fleet,previous_cfg)
                previous_cfg = adjacent_hourly170_status.history_config(fleet,previous_cfg)
""" + anchor)
    pattern = (r"^    if FAILED166_VERSION >= 76 and len\(sys.argv\) == 4 and sys.argv\[1\] == '--enroll-next-hourly-170':\n"
               r"(?:        [^\n]*\n)+")
    block, = re.finditer(pattern, code, re.M)
    new = block[0].replace("FAILED166_VERSION >= 76", gate).replace("--enroll-next-hourly-170", ENROLL)
    new = new.replace("next_hourly170_status", PREFIX + "_status")
    code = code[:block.end()] + new + code[block.end():]
    ast.parse(code)
    return code


def build(files, owner, package, active, receiver, before):
    after = before + 1
    old = Path(package["path"]).parent
    next_dir = old.with_name(f"tools-cold168-retry5-failed166-v{after}-entry146")
    inherited = read(active["ready"])
    need(inherited["package"] == package and "adjacent_hourly170_interface" not in inherited
         and active["new"]["program"] == str(old / "status_cycle.py") and inherited["next_hourly170_interface"]
         and inherited["fourth162_interface"] and inherited["successor169_interface"] and inherited["publication168"],
         "current writer omitted a registered assignment")
    sealed = read(receiver)
    raw = {r["name"]: (Path(sealed["destination"]) / r["name"]).read_bytes() for r in sealed["members"]}
    from hashlib import sha256
    need(all(sha256(raw[r["name"]]).hexdigest() == r["sha256"] for r in sealed["members"]),
         "changed adjacent observer sources")
    raw["status_cycle.py"] = cycle(files["status_cycle.py"][0].decode(), before).encode()
    transition = (HERE / "transition_v76.py").read_text()
    transition = transition.replace("transition_v75 as prior", f"transition_v{before} as prior")
    transition = transition.replace("from transition_v74 import assembly", "assembly = prior.assembly")
    transition = transition.replace("next_hourly170_status as route", "adjacent_hourly170_status as route")
    transition = transition.replace("V75_", f"V{before}_").replace("V76 observer", f"V{after} observer")
    for key, value in (("OWNER", owner), ("PACKAGE", package), ("READY_SHA", active["ready"]["sha256"])):
        transition = once(transition, f"V{before}_{key} = None", f"V{before}_{key} = {value!r}")
    anchor = f"V{before}_READY_SHA = " + repr(active["ready"]["sha256"])
    transition = once(transition,anchor,anchor+f"\nV{before}_SHA = V{before}_OWNER['sha256']\nV{before}_SEAL = V{before}_PACKAGE['sha256']")
    transition = once(transition, "next_hourly170_interface=route.INTERFACE", "adjacent_hourly170_interface=route.INTERFACE")
    raw[f"transition_v{after}.py"] = transition.encode()
    previous = read(read(inherited["old_owner"])["ready"])["package"]
    cut = files[f"cutover{before}.py"][0].decode()
    cut = re.sub(r"(cutover|[vV])(" + str(before-1) + "|" + str(before) + ")",
                 lambda m:m[1] + str(int(m[2])+1), cut)
    for role, name in (("OLD", old.name), ("NEW", next_dir.name)):
        cut, n = re.subn("^"+role+r" = BASE / [^\n]+", role+" = BASE / "+repr(name), cut, flags=re.M)
        need(n == 1, "unknown " + role + " writer path")
    cut = once(cut, previous["sha256"], package["sha256"])
    cut = once(cut, inherited["old_owner"]["sha256"], owner["sha256"])
    raw[f"cutover{after}.py"] = cut.encode()
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        text = files[name][0].decode()
        anchor = repr(old.name) + ")"
        need(anchor in text, "missing predecessor writer in " + name)
        raw[name] = text.replace(anchor, repr(old.name) + ", " + repr(next_dir.name) + ")").encode()
    for name, body in raw.items():
        ast.parse(body, filename=name)
    return next_dir, raw
