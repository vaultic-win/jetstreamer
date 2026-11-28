"""Bind the proven held-gate operator to the adjacent 170 route and its actual issuers."""
from pathlib import Path

import hourly170_from_73780397 as route
from derive_ram170_writer import once
from following_prepare import need, read

OLD = route.PREVIOUS / "operator-v4"
OLD_SEAL = "50ed20069c01f4906a398e1c9c06e064a15a0e885cf523e5db16bea3d92ad1ee"
HERE = Path(__file__).resolve().parent


def issuer(text):
    text = once(text, "from next_hourly170 import ALIAS, OLD_IID, PREVIOUS, ROOT, UNIT",
                "import hourly170_from_73780397 as route\n"
                "from hourly170_from_73780397 import ALIAS, IID as OLD_IID, PREVIOUS, ROOT, UNIT")
    text = once(text, '"horizon-qualify-170-from-73766969-ram-20261128-v1.service"', repr(route.prior.UNIT))
    text = once(text, '"--enroll-next-hourly-170"', '"--enroll-adjacent-hourly-170"')
    start = text.index('PROVIDER = Path(BINDING["provider"]["path"]).parent')
    stop = text.index('prior = runpy.run_path(', start)
    text = text[:start] + '''PRICE_BASE = Path(BINDING["provider"]["path"]).parent
PRICES = PRICE_BASE.parent
def current_provider():
    import re
    issued = sorted((int(p.name[14:]),p) for p in PRICES.glob("issued-price-v*")
                    if re.fullmatch(r"issued-price-v[1-9][0-9]*",p.name) and (p/"deployment-seal-receipt.json").is_file())
    floor = int(PRICE_BASE.name[14:])
    ancestors = [(n, p) for n, p in issued if n >= floor]
    need(OPERATOR==ROOT/"operator-v1" and len(ancestors)==ancestors[-1][0]-floor+1
         and BINDING["interface"]["path"]==str(ROOT/"NEXT_HOURLY_WRITER_INTERFACE.json"),
         "unexpected adjacent operator or price lineage")
    anchor = None
    for n,p in ancestors:
        pin = reference(p/"deployment-seal-receipt.json")
        entries = package(p,pin)
        source = checked(dict(path=str(p/"SOURCE.json"),sha256=entries["SOURCE.json"]))
        need(source["next_hourly170_interface"] == route.SCOPE
             and source["adjacent_hourly170_interface"] == BINDING["interface"]
             and source["adjacent_hourly170_receiver"] == BINDING["receiver"]
             and (pin==BINDING["provider"] if n==floor else source["prior_shared_price"]==anchor),
             "shared price lost its predecessor or adjacent 170 booking")
        anchor = pin
    return ancestors[-1][1], anchor

PROVIDER, ACTUAL_PROVIDER = current_provider()
''' + text[stop:]
    a = text.index('    need(ready["after_floor170_interface"]')
    b = text.index('    modules = package(', a)
    text = text[:a] + '''    need(ready["next_hourly170_interface"] == route.SCOPE,"writer lost its 170 predecessor")
    if "adjacent_hourly170_interface" not in ready and not require_registration:
        need(active==BINDING["preceding_writer"], "unregistered writer after staging")
        return active,None
    original = checked(BINDING["preceding_writer"])
    base = Path(original["new"]["program"]).parent
    number = int(base.name.split("-failed166-v",1)[1].split("-",1)[0])
    first = checked(reference(WRITERS/f"FAILED166_CADENCE_V{number+1}_ACTIVE.json"))
    initial_ready = checked(first["ready"])
    need(initial_ready["old_owner"]==BINDING["preceding_writer"] and first["old"]==original["new"]
         and initial_ready["adjacent_hourly170_interface"]==ready["adjacent_hourly170_interface"]==BINDING["interface"],
         "the sole writer lost the adjacent 170 registration")
''' + text[b:]
    text = once(text, 'whole["package"] == BINDING["provider"]', 'whole["package"] == ACTUAL_PROVIDER')
    text = once(text, "scope_ref,DRAW,phase=phase)", "scope_ref,DRAW,phase=phase,route=route)")
    text = once(text, "    fit = candidate(", '    need(current_provider()==(PROVIDER,ACTUAL_PROVIDER),"price lineage advanced during quote")\n    fit = candidate(')
    return text


def members(files):
    need(set(files) >= {"bounded_successor.py","next_hourly170_issuer.py","continuation_dispatch.py",
                        "continuation_progress.py","ram170_workspace.py","closed_successor.py"}, "incomplete sealed launcher")
    op = files["bounded_successor.py"][0].decode()
    op = once(op, f"{route.PREVIOUS.name}/operator-v4", f"{route.ROOT.name}/operator-v1")
    op = once(op, 'q = load("next_hourly170_issuer")','q = load("adjacent_hourly170_issuer")')
    progress = files["continuation_progress.py"][0].decode()
    progress = once(progress, route.PREVIOUS.name, route.ROOT.name)
    progress = progress.replace('HOURLY_RAM_ROOT/"operator-v4"', 'HOURLY_RAM_ROOT/"operator-v1"')
    progress = once(progress, 'ROOT/("operator-v4" if ROOT == HOURLY_RAM_ROOT', 'ROOT/("operator-v1" if ROOT == HOURLY_RAM_ROOT')
    new = {"bounded_successor.py":op.encode(), "continuation_progress.py":progress.encode(),
           "adjacent_hourly170_issuer.py":issuer(files["next_hourly170_issuer.py"][0].decode()).encode()}
    for name in ("continuation_dispatch.py","ram170_workspace.py","closed_successor.py"):
        new[name] = files[name][0]
    for name in ("next_hourly170_price.py","next_hourly170.py","following_prepare.py","hourly170_from_73780397.py"):
        new[name] = (HERE/name).read_bytes()
    return new
