"""Bind the 73,787,146–73,794,079 receiver and its single shared producer booking."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

import hourly170_from_73787145 as route
from derive_ram170_writer import once
from following_prepare import need, read

PREFIX = "hourly170_from_73787145"
OLD_PREFIX = "adjacent_hourly170"
ENROLL = "--enroll-170-from-73787145"
OLD_ENROLL = "--enroll-adjacent-hourly-170"
INTERFACE = dict(path=str(route.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
                 sha256="3dc073c4e48e25e34e7de484650a959264a8a52a073f2bbd0c8d8c871164198b")
OLD = route.PREVIOUS / "observer-modules-v1"
OLD_SEAL = dict(path=str(OLD / "deployment-seal-receipt.json"),
                sha256="3d55117b07ba3a599e8e88ed0480ade6069c70f31f0f23e852b39dc7bb29e149")
ROSTER = PREFIX + "_roster.py"
RECORDER_ROOT = route.ROOT.parent / "epoch143-third-hourly-20261128-v1/guard-retry-v2/recorder-replacement-v2"
RECORDER_SCOPE = dict(path=str(RECORDER_ROOT / "SCOPE.json"),
                      sha256="6a04fc6fb95a67dbb355bd1221eebd69e592298293ae9e54183018339e56c810")
RECORDER = dict(path=str(RECORDER_ROOT / "deployment-seal-receipt.json"),
                sha256="29a39596aa62d902ae34b5e08828938a3abf27245ef4ff28a217a2b7a3ed2f66")
RECORDER_CODE = "2e0d11dd4e3ba093b1ce975b339cc1ca14896876cdd9baaf84b61eef9d9069d5"


def receiver_files(scope):
    source = read(scope)
    preflight = read(source["source_preflight"])
    previous = read(source["predecessor"])
    custody = read(previous["custody"])
    drain = read(previous["drain"])
    need(scope == INTERFACE and source["previous_interface"] == route.SCOPE
         and source["expected_producer_unit"] == route.UNIT
         and (source["bootstrap"], source["last"]) == route.SLOTS
         and source["run"] == route.source()["run"] and not source["publication_authorized"]
         and preflight["seal"] == source["profile"]["sealed_package"] and preflight["route_accepted"]
         and preflight["namespace"] == source["profile"]["namespace"] and not preflight["worker_executed"]
         and source["retained_comparison"] == previous["closed_comparison"] == custody["comparison"]
         and custody["bindings"]["invocation"] == route.IID and drain["custody"] == previous["custody"]
         and all(drain[k] for k in ("guard_drained", "producer_drained", "scratch_released")),
         "different 170 scope, namespace, custody or drain")
    sealed = read(OLD_SEAL)
    names = {OLD_PREFIX + "_" + k + ".py" for k in ("contract", "native", "status", "workspace")}
    need(sealed["destination"] == str(OLD) and sorted(r["name"] for r in sealed["members"]) == sorted(names),
         "different predecessor receiver")
    files = {}
    for row in sealed["members"]:
        name = row["name"]
        raw = (OLD / name).read_bytes()
        need(sha256(raw).hexdigest() == row["sha256"], "modified predecessor " + name)
        code = raw.decode().replace(route.PREVIOUS.name.removeprefix("epoch170-"),
                                    route.ROOT.name.removeprefix("epoch170-"))
        if name.endswith("_contract.py"):
            code = once(code, "import next_hourly170_contract as previous", "import adjacent_hourly170_contract as previous")
            code = once(code, "current_private170_next_hourly", "current_private170_adjacent_hourly")
            code = once(code, route.preceding.IID, route.IID)
            code = once(code, repr(route.SCOPE["sha256"]), repr(scope["sha256"]))
            code = once(code, "73_780_397, 73_787_145", "73_787_145, 73_794_079")
        else:
            code = code.replace(OLD_PREFIX, PREFIX).replace("170_adjacent_hourly", "170_from_73787145")
        if name.endswith("_native.py"):
            code = once(code, route.OLD_ALIAS, route.ALIAS)
            code = once(code, read(route.SCOPE)["run"], source["run"])
        if name.endswith("_status.py"):
            code = once(code, 'ready["next_hourly170_interface"]', 'ready["adjacent_hourly170_interface"]')
            code = once(code, "73,780,398–73,787,145", "73,787,146–73,794,079")
            code = once(code, "6,748-position interval", "6,934-position interval")
        target = name.replace(OLD_PREFIX, PREFIX)
        ast.parse(code, filename=target)
        files[target] = code.encode()
    return files


def roster_module(code, scope, receiver):
    code = once(code, "SCOPE = " + repr(route.SCOPE), "SCOPE = " + repr(scope))
    code = once(code, "RECEIVER = " + repr(OLD_SEAL), "RECEIVER = " + repr(receiver))
    code = code.replace(OLD_PREFIX, PREFIX).replace(route.PREVIOUS.name, route.ROOT.name)
    code = once(code, route.preceding.UNIT, route.UNIT)
    code = once(code, 'old = whole["next_hourly170_accounting"]', 'old = whole["adjacent_hourly170_accounting"]')
    code = once(code, repr(route.preceding.IID), repr(route.IID))
    old_check = '              and native["next_hourly170_residency"]["realized_bytes"] == 0'
    code = once(code, old_check, '              and native["adjacent_hourly170_residency"]["realized_bytes"] == 0\n' + old_check)
    return code


def derive(files, prior, revision, scope, receiver):
    old = Path(prior["path"]).parent
    new = old.with_name(f"issued-price-v{int(old.name[14:]) + 1}")
    history = json.loads(files["SOURCE.json"][0])
    need(scope == INTERFACE and history["adjacent_hourly170_interface"] == route.SCOPE
         and history["adjacent_hourly170_receiver"] == OLD_SEAL and history["fifth162_retry_interface"]
         and history["checkpoint169_73265924_retry_interface"] and history["private_scan_167"]
         and history["closed169_retry"] and history["live143_retry_source"]
         and PREFIX + "_interface" not in history and ROSTER not in files
         and read(receiver)["destination"] == str(route.ROOT / "observer-modules-v1"),
         "different fleet, ancestor, or sealed observer")
    result = {k: (b.replace(bytes(old), bytes(new)) if k.endswith(".py") else b, mode)
              for k, (b, mode) in files.items() if k not in ("SHA256SUMS", "SOURCE.json")}

    def change(name, anchor, new_text):
        code, mode = result[name]
        result[name] = once(code.decode(), anchor, new_text).encode(), mode

    def append(name, anchor, extra):
        change(name, anchor, anchor + "\n" + extra)

    after = "after_stop.py"
    effective = "    effective = active_adjacent170 or active_next_hourly or active_hourly or live_successor"
    change(after, effective, """    slot170_ops = runpy.run_path(str(directory/'hourly170_from_73787145_roster.py'))
    slot170 = slot170_ops['owner'](core,fleet)
    live_slot170 = slot170 if slot170 and slot170['phase'] != 'terminal' else None
    core.need(not slot170 or (adjacent170 and adjacent170['phase'] == 'terminal'
              and not active_next_hourly and not active_hourly and not live_successor), 'overlapping private 170 owners')
    effective = live_slot170 or active_adjacent170 or active_next_hourly or active_hourly or live_successor""")
    append(after, "    adjacent170_before = residency['sample'](core,adjacent170_view,adjacent170)",
           "    slot170_view = {'receiver': slot170_ops['receiver']}\n"
           "    slot170_before = residency['sample'](core,slot170_view,slot170)")
    append(after, "    native['adjacent_hourly170'] = adjacent170", f"    native['{PREFIX}'] = slot170")
    append(after, "    adjacent170_ops['apply_residency'](core,native,residency,adjacent170_before,adjacent170_after)",
           "    slot170_after = residency['sample'](core,slot170_view,slot170)\n"
           "    slot170_ops['apply_residency'](core,native,residency,slot170_before,slot170_after)")
    append(after, "              and adjacent170_ops['stable'](adjacent170_ops['owner'](core,fleet))==adjacent170_ops['stable'](adjacent170)",
           "              and slot170_ops['stable'](slot170_ops['owner'](core,fleet))==slot170_ops['stable'](slot170)")
    change("price143_floor_retry.py", '"next_hourly170", "adjacent_hourly170")',
           f'"next_hourly170", "adjacent_hourly170", "{PREFIX}")')
    change("price143_floor_retry.py", 'newer = native.get("adjacent_hourly170")',
           f'newer = native.get("{PREFIX}") or native.get("adjacent_hourly170")')
    anchor = f'        if gap170 and gap170["unit"] == "{route.preceding.UNIT}" and gap170["phase"] in ("worker","bootstrap"):'
    change("successor_price.py", anchor, f'''        if gap170 and gap170["unit"] == "{route.UNIT}" and gap170["phase"] in ("worker","bootstrap"):
            need(phase == "start" and live_tree_bounds is None, "mixed guarded 170 scopes")
            module = runpy.run_path(str(Path(__file__).with_name("{ROSTER}")))
            after_ram_tree = module["guarded_bounds"](gap170,TREE,bound,state,cmd,Path(__file__).parent)
            old_lower, old_upper = after_ram_tree["bounds"]
        el''' + anchor.lstrip())
    change("successor_price.py", repr(route.preceding.UNIT) + "):", repr(route.preceding.UNIT) + ", " + repr(route.UNIT) + "):")
    change("capacity.py", "'adjacent_hourly170_roster.py',", "'adjacent_hourly170_roster.py'," + repr(ROSTER) + ",")
    append("capacity.py", "    registered = runpy.run_path(str(STOPPED.parent/'adjacent_hourly170_roster.py'))['register'](core,registered)",
           "    registered = runpy.run_path(str(STOPPED.parent/" + repr(ROSTER) + "))['register'](core,registered)")
    result[ROSTER] = roster_module(files[OLD_PREFIX + "_roster.py"][0].decode(), scope, receiver).encode(), 0o444
    paths = list(sys.path)
    try:
        from stage_recorder143_replacement import compose, MODULE
    finally:
        sys.path[:] = paths
    if MODULE not in result:
        result = compose(result)
        change("capacity.py", "'third143_guard.py',", "'third143_guard.py'," + repr(MODULE) + ",")
    recorder = read(RECORDER_SCOPE)
    need(read(RECORDER)["destination"] == str(RECORDER_ROOT)
         and sha256(result[MODULE][0]).hexdigest() == RECORDER_CODE
         and recorder["allocation"] == dict(memory=48 << 20, home=1 << 20, cpu=50_000)
         and recorder["invocation"] == "41c5ecff798649b58ca2c8a2fdd9971e"
         and result["capacity.py"][0].count(b"third['charge_recorder'](allocated, third['recorder_status'](fresh))") == 1
         and result["capacity.py"][0].count(repr(MODULE).encode()) == 1,
         "replacement recorder lost its previous producer or single charge")
    history.update(revision=revision, prior_shared_price=prior)
    history.update(third143_replacement_recorder=RECORDER, third143_replacement_recorder_scope=RECORDER_SCOPE)
    history[PREFIX + "_interface"], history[PREFIX + "_receiver"] = scope, receiver
    result["SOURCE.json"] = (json.dumps(history, indent=2, sort_keys=True) + "\n").encode(), 0o444
    for name, (body, _) in result.items():
        if name.endswith(".py"):
            ast.parse(body, filename=name)
    return result
