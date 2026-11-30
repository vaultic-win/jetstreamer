"""Add the adjacent 170 receiver to the current sole cadence writer."""
import ast
from pathlib import Path
import re

from adjacent_hourly170_receiver import ENROLL, PREFIX
from derive_ram170_writer import once
from following_prepare import need, read
from stage_next_hourly170_cadence import lift

HERE = Path(__file__).resolve().parent


def cycle(source, before, *, old="next_hourly170", old_prior="next_hourly_prior",
          predecessor="after_floor170", old_version=76, old_enroll="--enroll-next-hourly-170",
          prefix=PREFIX, newest_prior="adjacent_hourly_prior", enroll=ENROLL, enrollment_version=None):
    after = before + 1
    group = f"modules.extend([transition_v{before}, third_hourly143])"
    if group in source:
        match, = re.finditer(r"^( *)" + re.escape(group) + "$", source, re.M)
        indent = match[1]
        source = once(source, match.group(), indent + f"modules.append(transition_v{before})\n" +
                      indent + "modules.append(third_hourly143)")
    code = lift(source, before, after)
    gate = f"FAILED166_VERSION >= {after}"
    old_gate = f"FAILED166_VERSION >= {old_version}"

    def after_line(anchor, new):
        nonlocal code
        code = once(code, anchor, anchor + "\n" + new)

    for line in (f"import {old}_status",
                 f"modules += [{old}_status,{old}_status.contract,{old}_status.gap,{old}_status.gap.workspace]"):
        match, = re.finditer(r"^( *)" + re.escape(line) + "$", code, re.M)
        after_line(match.group(), match[1] + f"if {gate}:\n" + match[1] + "    " + line.replace(old, prefix))
    code = once(code, f"\n    {old_prior} = None", f"\n    {newest_prior} = None\n    {old_prior} = None")
    after_line("        ram_cfg = c.cfg", f"        if {gate}:\n"
               f"            {newest_prior} = {prefix}_status.retained_population(c.fleet,ram_cfg)\n"
               f"            ram_cfg = {prefix}_status.history_config(c.fleet,ram_cfg)")
    for lead in ("private_successor=", "c.bridge170_prior = ", "            prior = "):
        code = once(code, lead + old_prior, lead + newest_prior + " or " + old_prior)
    start = code.index(f"    if {old_gate}:\n        c.{old} = {old}_status.observe")
    stop = code.index("\n", code.index(f"        {old}_status.project(c, c.{old})", start))
    block = code[start:stop]
    new = block.replace(old_gate, gate).replace(old, prefix).replace("c." + predecessor, "c." + old)
    after_line(block, new.replace(old_prior, newest_prior))
    for expression in (f"{old}_status.recheck(c.{old})",
                       f"if c.{old}: cap[{old}_status.FIELD] = c.{old}",
                       f"diagnostic_count += int({old}_status.active(c.{old}))",
                       f"{old}_status.install(fleet,c.{old})"):
        after_line("        " + expression, f"    if {gate}:\n        " + expression.replace(old, prefix))
    after_line(f"            extra.update({old}_status.status_fields(c.{old}))",
               f"        if {gate} and epoch == 170 and c.{prefix}:\n"
               f"            extra.update({prefix}_status.status_fields(c.{prefix}))")
    anchor = f"            {old_prior} = None\n"
    code = once(code, anchor, f"""            {newest_prior} = None
            if {gate}:
                need(ready['{prefix}_interface'] == {prefix}_status.INTERFACE, 'unregistered private 170 receiver')
                {newest_prior} = {prefix}_status.retained_population(fleet,previous_cfg)
                previous_cfg = {prefix}_status.history_config(fleet,previous_cfg)
""" + anchor)
    enrollment_gate = old_gate if enrollment_version is None else f"FAILED166_VERSION >= {enrollment_version}"
    command = f"    if {enrollment_gate} and len(sys.argv) == 4 and sys.argv[1] == '{old_enroll}':\n"
    block, = re.finditer(r"^" + re.escape(command) + r"(?:        [^\n]*\n)+", code, re.M)
    new = block[0].replace(enrollment_gate, gate).replace(old_enroll, enroll).replace(old + "_status", prefix + "_status")
    code = code[:block.end()] + new + code[block.end():]
    ast.parse(code)
    return code


def build(files, owner, package, active, receiver, before, *, prefix=PREFIX, preceding="next_hourly170",
          cycle_options=None):
    after = before + 1
    old = Path(package["path"]).parent
    next_dir = old.with_name(f"tools-cold168-retry5-failed166-v{after}-entry146")
    inherited = read(active["ready"])
    need(inherited["package"] == package and prefix + "_interface" not in inherited
         and active["new"]["program"] == str(old / "status_cycle.py") and inherited[preceding + "_interface"]
         and inherited["fourth162_interface"] and inherited["successor169_interface"] and inherited["publication168"],
         "current writer omitted a registered assignment")
    sealed = read(receiver)
    raw = {r["name"]: (Path(sealed["destination"]) / r["name"]).read_bytes() for r in sealed["members"]}
    from hashlib import sha256
    need(all(sha256(raw[r["name"]]).hexdigest() == r["sha256"] for r in sealed["members"]),
         "changed adjacent observer sources")
    raw["status_cycle.py"] = cycle(files["status_cycle.py"][0].decode(), before, **(cycle_options or {})).encode()
    transition = (HERE / "transition_v76.py").read_text()
    transition = transition.replace("transition_v75 as prior", f"transition_v{before} as prior")
    transition = transition.replace("from transition_v74 import assembly", "assembly = prior.assembly")
    transition = transition.replace("next_hourly170_status as route", prefix + "_status as route")
    transition = transition.replace("V75_", f"V{before}_").replace("V76 observer", f"V{after} observer")
    for key, value in (("OWNER", owner), ("PACKAGE", package), ("READY_SHA", active["ready"]["sha256"])):
        transition = once(transition, f"V{before}_{key} = None", f"V{before}_{key} = {value!r}")
    anchor = f"V{before}_READY_SHA = " + repr(active["ready"]["sha256"])
    transition = once(transition,anchor,anchor+f"\nV{before}_SHA = V{before}_OWNER['sha256']\nV{before}_SEAL = V{before}_PACKAGE['sha256']")
    transition = once(transition, "next_hourly170_interface=route.INTERFACE", prefix + "_interface=route.INTERFACE")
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
