"""Keep the completed fifth interval visible while the sole writer follows interval six."""
import ast
import json
from pathlib import Path
import re

from sixth162_packages import HERE, INDEX, INTERFACE, bindings, checked, encoded, funcs, header, need, one, op, read
from following169_writer import after_line
from stage_next_hourly170_cadence import lift


def route(base, fifth, info):
    start = base.index('    from fifth162_retry_route import earlier_fleet')
    finish = base.index('    row = fleet.get(', start)
    base = base[:start] + base[finish:]
    # Only the new reader is projected out. All previous rows remain in the predecessor view.
    base = one(base, funcs(base,"earlier_fleet").strip(), funcs(fifth,"earlier_fleet").strip())
    base = base.replace("fifth162_route", "sixth162_route").replace("fifth162_", "sixth162_")
    base = base.replace("from sixth162_bindings import INTERFACE, OPERATOR, READER, SCOPE",
                        "from sixth162_bindings import INTERFACE, OPERATOR, READER, SCOPE, INDEX, COLLECTION")
    base = one(base, "import fourth162_route as prior", "import fifth162_third_route as prior")
    base = base.replace("prior.fourth", "prior.fifth")
    base = base.replace("private162_fifth_", "private162_sixth_").replace("private162_fourth_", "private162_fifth_third_")
    base = base.replace("fourth_terminal", "completed_fifth")
    for old, new in ((read(op.PRIOR)["unit"].replace("20261128-v3","20261128-v1"), op.UNIT),
                     ("51a6bb9ffc6940d691d01dfce97aff7a",op.IID),("693ba53bbc297cda01b8a8757f92ed958067c163c21e61b3e127656c112428a1",info["previous"]["sha256"]),
                     ("70_019_040","70_025_974"),("70_011_989","70_019_041"),("7052","6934")):
        need(old in base,"missing inherited 162 binding "+old)
        base = base.replace(old, new)
    marker = '    return dict(sixth162_interface=INTERFACE,'
    return one(base, marker, '''    need(info["previous_collection"] == COLLECTION and checked(COLLECTION)["custody"] == TERMINAL
         and checked(INDEX)["interface"] == info["prior_operator_interface"] and not checked(INDEX)["production_started"],
         "different sixth held gate or fifth collection")
    return dict(sixth162_indexes=INDEX, sixth162_collection=COLLECTION, sixth162_interface=INTERFACE,''')


def writer(files, old, target, number, owner, active, ready, revision):
    info = checked()
    need(ready["fifth162_third_interface"] == op.PRIOR and ready["checkpoint169_73272879_postguard_interface"]
         and "sixth162_interface" not in ready, "stale sixth writer parent")
    def source(name):
        return files[name][0].decode()
    newest = source("fifth162_third_route.py")
    changes = {"sixth162_bindings.py":header(bindings(info) | dict(OPERATOR=info["provider"])),
               "sixth162_progress.py":source("fifth162_third_progress.py").replace("162-fifth-replay-20261128-v3","162-sixth-replay-20261128-v1")
                    .replace("70_011_989 <= slot <= 70_019_040","70_019_041 <= slot <= 70_025_974").replace(read(op.PRIOR)["guard"]["sha256"],info["guard"]["sha256"]),
               "sixth162_status.py":Path(info["reader"]["path"]).read_text(), "sixth162_provider.json":json.dumps(info["provider"],sort_keys=True)+"\n",
               "sixth162_route.py":route(source("fifth162_route.py"),newest,info)}
    anchor = "    row = fleet.get(fifth.FIELD)"
    changes["fifth162_third_route.py"] = one(newest,anchor,"    from sixth162_route import earlier_fleet as before_sixth\n    fleet = before_sixth(fleet)\n"+anchor)
    cycle = lift(source("status_cycle.py"),number,number+1)
    cycle = after_line(cycle,"import fifth162_third_route as second162_route",["fifth162_third_route = second162_route",
                       f"if FAILED166_VERSION >= {number+1}:","    import sixth162_route as second162_route"])
    modules = "modules.extend([second162_route,second162_route.fifth,second162_route.progress,fifth162_third_bindings])"
    keep = modules.replace("second162_route","fifth162_third_route")
    cycle = one(cycle,modules,keep)
    changes["status_cycle.py"] = after_line(cycle,keep,[f"if FAILED166_VERSION >= {number+1}:", "    import sixth162_bindings",
                      "    "+modules.replace("fifth162_third_bindings","sixth162_bindings")])
    transition = source("transition_v91.py")
    transition = one(transition,"import transition_v90 as prior",f"import transition_v{number} as prior")
    transition = one(transition,"import fifth162_third_route as route","import sixth162_route as route")
    transition = one(transition,"route.failed_fifth(fleet)","route.completed_fifth(fleet)")
    transition = one(transition,"inherited['checkpoint169_73265924_third_interface']", "inherited['checkpoint169_73272879_postguard_interface']")
    for name, value in (("OWNER",owner),("PACKAGE",ready["package"]),("READY",active["ready"]["sha256"])):
        transition,count = re.subn("^"+name+" = .*?$", name+" = "+repr(value),transition,flags=re.M)
        need(count==1,"different writer transition "+name)
    changes[f"transition_v{number+1}.py"] = transition.replace("V90_SHA",f"V{number}_SHA").replace("V90_SEAL",f"V{number}_SEAL")
    cut = re.sub(r"(cutover|[vV])("+str(number-1)+"|"+str(number)+")",lambda m:m[1]+str(int(m[2])+1),source(f"cutover{number}.py"))
    for name,path in (("OLD",old),("NEW",target)):
        cut,count = re.subn("^"+name+" = BASE / [^\n]+",name+" = BASE / "+repr(path.name),cut,flags=re.M)
        need(count==1,"different cutover "+name)
    previous = read(read(ready["old_owner"])["ready"])["package"]
    cut = one(cut,previous["sha256"],ready["package"]["sha256"])
    changes[f"cutover{number+1}.py"] = one(cut,ready["old_owner"]["sha256"],owner["sha256"])
    for name, count in (("full170_status.py",1),("cold170_status.py",5),("joint168_status.py",3)):
        anchor = repr(old.name)+")"
        txt = source(name)
        need(txt.count(anchor)==count,"unexpected writer allowlist "+name)
        changes[name] = txt.replace(anchor,repr(old.name)+", "+repr(target.name)+")")
    result = {k:v for k,v in files.items() if k not in ("SHA256SUMS","SOURCE.json")}
    for name, body in changes.items():
        if name.endswith(".py"):
            ast.parse(body,filename=name)
        result[name] = (body.encode(),files.get(name,(None,0o444))[1])
    result["SOURCE.json"] = (encoded(dict(source_commit=revision,previous_writer=owner,previous_package=ready["package"],
                 interface=INTERFACE,indexes=INDEX,changed=sorted(changes))),0o444)
    return result
