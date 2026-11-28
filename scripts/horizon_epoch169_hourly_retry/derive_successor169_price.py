"""Derive V44 from the complete V43 roster for the interval after Bank 73,259,077."""
import ast
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import derive_next169_price as prior
from successor169_operator import Successor

operator = prior.operator
need, one = operator.need, operator.one
ROOT, OLD, NEW = prior.ROOT, prior.ROOT/"issued-price-v43", prior.ROOT/"issued-price-v44"
INTERFACE = operator.pinned(Successor.base/"INTERFACE_48.json", "6e0f373ff218e09660f615f00ae3711c1de6620d64d6af5762a90862ed473486")
TERMINAL = operator.pinned(Successor.previous_root/"split-v1/TERMINAL.json", "461a5b9979a2631f95210210934ef4a2169b3a466ce63ede0b8cdfb5c3f5a0b7")
PEER_SHA = "f57b9c11b432dd393b2eede4a4614417b0b4e5c9db6ca666a8cca16ad5df6399"
PRICE_SHA = "717fbeeff4d80f871fce90e63fdca7f396827b998d191f73a6605cf8d4d390ff"


def same_generation(text):
    return (text.replace("next169_", "successor169_").replace("next_169_", "successor_169_")
            .replace("from-73252243", "from-73259077").replace("NEXT169_ENROLLMENT", "SUCCESSOR169_ENROLLMENT")
            .replace("169-next-enrollment", "169-successor-enrollment"))


def peer(source, info):
    need(hashlib.sha256(source.encode()).hexdigest() == PEER_SHA, "different predecessor peer")
    functions = prior.functions(source)
    history = operator.bind(TERMINAL)
    archive = history["archive"]
    previous = operator.bind(info["previous_interface"])
    need(info["previous"] == TERMINAL and previous["unit"] == operator.UNIT
         and archive["sha256"] == "074926649aad84d9d49ed26303c396bc03d064fc1c21f925425ddd9c4237742c"
         and archive["bytes"] == 1_972_076_966 and archive["typed_manifest"]["terminal"]["slot"] == 73_259_077,
         "different registered predecessor archive")
    custody = functions["custody"].replace("current_private169_adjacent_hourly", operator.FIELD)
    for before, after in (("1_924_893_119", "1_972_076_966"),
                          ("5e3cb1f4e8c6eb768544e51a4afe0fd2b73eca744f068cd776edbc9a4500176f", archive["sha256"]),
                          ("c266d07c3b9b18d6d151e20cfe5f8ecd853a1a799ed097a5285e325538d74bec", archive["manifest_sha256"]),
                          ("73_252_243", "73_259_077"), ("from-73245218", "from-73252243")):
        custody = one(custody,before,after)
    apply = same_generation(functions["apply"])
    apply = one(apply, 'cap["interface"] == OLD_INTERFACE', 'cap["interface"] == ORIGINAL_COMPACT_INTERFACE')
    for key in ("after","resident_bytes","owner"):
        apply = apply.replace('"adjacent_169_'+key+'"', '"next_169_'+key+'"')
    reserve = one(functions["checked_reserve"], 'whole["adjacent_169_accounting"]', 'whole["next_169_accounting"]')
    bindings = dict(INTERFACE=INTERFACE, PROVIDER=info["provider"], READER=info["reader"],
        OLD_INTERFACE=info["previous_interface"], ORIGINAL_COMPACT_INTERFACE=operator.INTERFACE, OLD_UNIT=operator.UNIT,
        OLD_IID=Successor.previous_iid, UNIT=Successor.unit, FIELD=Successor.field, TERMINAL=TERMINAL,
        HELD=info["previous_held"], GRANT=info["previous_grant"], DONOR=info["previous_lease"])
    parts = ["from pathlib import Path\nimport os\nimport runpy\nimport stat",
             "G = 1 << 30\nOUTPUT = 4*G\nCONTROL = 64 << 20", f"ROOT = Path({str(Successor.base)!r})\nPKG = ROOT/'operator-48-v1'",
             "\n".join(f"{k} = {v!r}" for k,v in bindings.items()), custody, apply, reserve]
    for name in ("need","prior_fleet","enrollment","measure_resident","sample","live","stable","reserve",
                 "runways","protect","protect_170","registered_writer","sample_retry"):
        body = same_generation(functions[name])
        if name == "sample_retry":
            body = one(body, "73_252_244", "73_259_078")
            body = one(body, "73_259_077", "73_265_924")
        parts.append(body)
    return "\n\n".join(parts)+"\n"


def price(source):
    need(hashlib.sha256(source.encode()).hexdigest() == PRICE_SHA, "different predecessor price")
    text = same_generation(source).replace("next169=", "successor169=").replace("169-next-fleet", "169-successor-fleet")
    text = one(text, "NEXT_PRICE_DECLINED_", "SUCCESSOR_PRICE_DECLINED_")
    # Both predecessors must be genuinely drained. The original 8 GiB cap
    # adjustment remains applied once. Only this worker can contribute residency.
    text = one(text, 'effective["previous_required_ram"]-8*G-native["successor_169_resident_bytes"]',
               'native["next_169_resident_bytes"]==0 and effective["previous_required_ram"]-8*G-native["successor_169_resident_bytes"]')
    return text


def assemble(files, directory, revision, predecessor):
    info = operator.bind(INTERFACE)
    need(info["previous"] == TERMINAL and info["previous_interface"] == prior.INTERFACE, "different next operator")
    files = {name:(raw.replace(bytes(directory),bytes(NEW)) if name.endswith(".py") else raw,mode)
             for name,(raw,mode) in files.items()}
    history = json.loads(files["SOURCE.json"][0])
    need(history["next169_interface"] == prior.INTERFACE and history["next169_predecessor"] == operator.HISTORY
         and history["fourth162_interface"]["sha256"] == "d0aeddbde2ebef0a6a015dfd06e8917c0842cd7701f1b559fdb3887acd88d396",
         "parent 162/169 registrations changed")
    files["successor169_peer.py"] = peer(files["next169_peer.py"][0].decode(),info).encode(),0o444
    files["successor169_price.py"] = price(files["next169_price.py"][0].decode()).encode(),0o444

    def edit(name, old, fresh):
        raw,mode = files[name]
        files[name] = one(raw.decode(),old,fresh).encode(),mode

    name = "following_peers.py"
    a = "    nxt = runpy.run_path(str(Path(__file__).with_name('next169_peer.py')))"
    edit(name,a,a+"\n    succ = runpy.run_path(str(Path(__file__).with_name('successor169_peer.py')))")
    raw,mode = files[name]
    a = b"nxt['prior_fleet'](peer162,full)"
    need(raw.count(a)==2,"different original 169 live projections")
    files[name] = raw.replace(a,b"nxt['prior_fleet'](peer162,succ['prior_fleet'](peer162,full))"),mode
    a = "    prior_view = nxt['prior_fleet'](peer162,fleet)"
    edit(name,a,"    next_view = succ['prior_fleet'](peer162,fleet)\n"+a.replace("peer162,fleet","peer162,next_view"))
    a = "    next_before = nxt['sample'](peer162,fleet,writer)"
    edit(name,a,a.replace("peer162,fleet","peer162,next_view")+"\n    successor_before = succ['sample'](peer162,fleet,writer)")
    edit(name,"next_169=next_before, writer=writer","next_169=next_before, successor_169=successor_before, writer=writer")
    name = "after_stop.py"
    a = '    prior_view = nxt["prior_fleet"](operations[2],fleet)'
    edit(name,a,'    succ = runpy.run_path(str(directory/"successor169_peer.py"))\n    next_169_fleet = succ["prior_fleet"](operations[2],fleet)\n'+a.replace('operations[2],fleet','operations[2],next_169_fleet'))
    a = "    census169 = next_owner or new169 or retry169"
    edit(name,a,'''    succ_owner = succ["live"](first["successor_169"])
    core.need(not next_owner and first["next_169"]["phase"] == "terminal", "the preceding compact 169 booking is occupied")
    census169 = succ_owner''')
    a = '    last_next = nxt["sample"](operations[2],fleet,first["writer"])'
    edit(name,a,a.replace('operations[2],fleet','operations[2],next_169_fleet'))
    a = '    nxt["apply"](native,first["next_169"],last_next)'
    edit(name,a,a+'\n    last_succ = succ["sample"](operations[2],fleet,first["writer"])\n    succ["apply"](native,first["successor_169"],last_succ)')
    name = "successor_price.py"
    raw,mode = files[name]
    unit = repr(operator.UNIT).encode()+b")"
    need(raw.count(unit)==2,"different accepted 169 unit and cap lists")
    files[name] = raw.replace(unit,repr(operator.UNIT).encode()+b", "+repr(Successor.unit).encode()+b")"),mode
    edit("price143_floor_retry.py",'"next_169_owner", "after_floor170"', '"next_169_owner", "successor_169_owner", "after_floor170"')
    name = "capacity.py"
    edit(name,"'next169_peer.py','next169_price.py'", "'next169_peer.py','next169_price.py','successor169_peer.py','successor169_price.py'")
    edit(name,"fourth162=False, next169=False):","fourth162=False, next169=False, successor169=False):")
    a = '    nxt["checked_reserve"](custody,next169)'
    edit(name,a,a+'\n    succ = runpy.run_path(str(STOPPED.parent/"successor169_peer.py"))\n    succ["checked_reserve"](custody,successor169)')
    a = "    finished = nxt['protect'](finished)"
    edit(name,a,a+'''
    need(finished["next_169_accounting"]["phase"] == "terminal" and
         finished["next_169_accounting"]["additional_home"] == (4 << 30)+(64 << 20) and
         "next169_joint_guard_requirement" not in finished, "different retained preceding 169 runway")
    finished["next169_joint_guard_requirement"] = 0
    finished = succ["protect"](finished)''')
    a = '    return runpy.run_path(str(STOPPED.parent/"next169_peer.py"))["protect_170"](result,whole)'
    edit(name,a,a.replace("return ","result = ")+"\n"+a.replace("next169_peer","successor169_peer"))
    name = "fourth162_price.py"
    a = '    need(0 <= runway169 <= 4*G, "unbounded adjacent 169 output")'
    edit(name,a,'''    later = whole["successor_169_accounting"]
    need(following["phase"] == "terminal" and runway169 == 0, "overlapping sequential 169 bookings")
    runway169 = later["remaining_output"] if later["charged"] and later["phase"] != "terminal" else 0
'''+a)
    a = 'whole.get("next169_joint_guard_requirement",0),floor+growth'
    edit(name,a,'whole.get("next169_joint_guard_requirement",0),whole.get("successor169_joint_guard_requirement",0),floor+growth')
    history.update(revision=revision,prior_shared_price=predecessor,successor169_interface=INTERFACE,
        successor169_predecessor=TERMINAL,successor169_donor=info["previous_lease"])
    files["SOURCE.json"]=(json.dumps(history,indent=2)+"\n").encode(),0o444
    for name,(body,_) in files.items():
        if name.endswith(".py"):
            ast.parse(body,filename=name)
    return files


def extend(files,revision,predecessor):
    history = json.loads(files["SOURCE.json"][0])
    need(predecessor==operator.reference(OLD/"deployment-seal-receipt.json")
         and history["prior_shared_price"]["path"]==str(ROOT/"issued-price-v42/deployment-seal-receipt.json")
         and history["private_scan_167"] and history["private_scan_167_turnover"] and history["new_167_scan_physical_credit"]==0
         and "scan167_price.py" in files and "released167_ram.py" in files,"missing V43 custody and reservation")
    out=assemble(files,OLD,revision,predecessor)
    capacity=out["capacity.py"][0]
    need(b'scan167["early"](base)' in capacity and b'''scan167['allocate'](returned,scan167['claimant'](returned['package']))''' in capacity
         and out["verification157.py"][0]==files["verification157.py"][0].replace(bytes(OLD),bytes(NEW))
         and out["released167_ram.py"][0]==files["released167_ram.py"][0].replace(bytes(OLD),bytes(NEW))
         and out["scan167_price.py"][0]==files["scan167_price.py"][0].replace(bytes(OLD),bytes(NEW)),
         "lost V43 scan ownership, early controller debit or post-return scan allocation")
    return out
