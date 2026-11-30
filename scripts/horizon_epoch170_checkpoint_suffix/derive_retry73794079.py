"""Derive the V106 observer and P75 roster for the qualified same-unit 170 retry."""
import argparse
from dataclasses import dataclass, replace
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from following_prepare import git, need, read, reference, save
from closed_successor import persist
from derive_ram170_writer import once
from stage_next_hourly170_cadence import lift, read_package

ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data")
ROUTE = ROOT/"epoch170-from-73794079-ram-20261128-v1"
CONTROL = ROUTE/"retry-v2"
WRITER = ROOT/"survivor172-cadence-20261122-v1"
V105 = WRITER/"tools-cold168-retry5-failed166-v105-entry146"
V106 = WRITER/"tools-cold168-retry5-failed166-v106-entry146"
P74 = ROOT/"epoch162-first-hourly-completion-20261127-v2/issued-price-v74"
P75 = P74.with_name("issued-price-v75")
RECEIVER = CONTROL/"observer-modules"
ACTIVE = dict(path=str(WRITER/"FAILED166_CADENCE_V105_ACTIVE.json"),
              sha256="c4bcbd30388d0a5b7251803973b44637ade145df096b9e69a988b8bcf42a0e50")
V105_SEAL = dict(path=str(V105/"deployment-seal-receipt.json"),
                 sha256="909f04e27d808a8557bd8a22a53a74fed129b0bc496dcc03d58d61c4e538f2c4")
P74_SEAL = dict(path=str(P74/"deployment-seal-receipt.json"),
                sha256="d72fbcff69aecf51c001a962ab73f777f0e8f1b67d0b0f4140213df28f7ea8e6")
NAMESPACE = dict(path=str(CONTROL/"NAMESPACE.json"),
                 sha256="2644c9a83e5fa241a6a79aa1ff66ed58392631b5b36c471f4a561c6a63779cb3")
ORIGINAL = dict(path=str(ROUTE/"NEXT_HOURLY_WRITER_INTERFACE.json"),
                sha256="4066a2f6410199f4471eb16ef5a305ea5e20d50e74c929accc6dc8a56d8ec9d9")
IID = "6210c3443cf94245890e1dbb3ee7f61f"
DRAIN = dict(path=str(ROUTE/f"ROOT_UNRELEASED_DRAIN_{IID}.json"),
             sha256="7ab345e7f12cd53c2d830db5170c26cb3e6f18e632b359c8e52c5b27ef833674")
PREFIX = "hourly170_from_73794079"
KEY = PREFIX+"_retry_interface"
ROSTER = PREFIX+"_roster.py"
FAILURE_KEY = PREFIX+"_retry_drain"
TRACKED = ("derive_retry73794079.py", "retry73794079_contract.py", "retry73794079_status.py",
           "retry73794079_price.py", "retry73794079_transition.py")


@dataclass(frozen=True)
class Registration:
    writer_version: int
    owner: dict
    writer_seal: dict
    price_version: int
    price_seal: dict
    peer_bank: int

    def writer(self, step=0):
        return WRITER / f"tools-cold168-retry5-failed166-v{self.writer_version + step}-entry146"

    def price(self, step=0):
        return P74.parent / f"issued-price-v{self.price_version + step}"

    @property
    def peer_field(self):
        return f"checkpoint169_{self.peer_bank}_interface"


ORIGINAL_PARENTS = Registration(105, ACTIVE, V105_SEAL, 74, P74_SEAL, 73286733)
LIVE_PARENTS = Registration(
    106,
    dict(path=str(WRITER/"FAILED166_CADENCE_V106_ACTIVE.json"),
         sha256="4d6fc73e6c3f9568f4e5753f6cb72b078824683ab45adaf1bc2dae898d4273f7"),
    dict(path=str(V106/"deployment-seal-receipt.json"),
         sha256="ba20295b8a0954f6d52aeba4c540bef462a03d0be68c16d6339ea38295bda420"),
    75,
    dict(path=str(P75/"deployment-seal-receipt.json"),
         sha256="5c8a787dd74ba23696d7b60ebd916c3382db2aed683290a77dc347fcd0a6dd20"),
    73293577,
)
SETTLED_PARENTS = replace(
    LIVE_PARENTS, price_version=76,
    price_seal=dict(path=str(P75.with_name("issued-price-v76")/"deployment-seal-receipt.json"),
                    sha256="8f6992d5e58aa41db5e1116cb784492032d3fecc6ddd61bc0c123ee287bc6a36"),
)


def interface_document():
    namespace = read(NAMESPACE)
    prior = read(ORIGINAL)
    read(DRAIN)
    need(namespace["prior_drain"] == DRAIN and namespace["predecessor_namespace"] == prior["namespace"]
         and namespace["seal"] == prior["guard_seal"] and namespace["source"] == prior["source_packet"]
         and namespace["parser_preflight"] == prior["source_preflight"], "different qualified retry namespace")
    return dict(prior, previous_interface_for_retry=ORIGINAL, unreleased_failed_attempt=DRAIN,
                actor_path=str(CONTROL/"SUCCESSOR_ACTOR.json"), plan_path=str(CONTROL/"ACTUAL_GUARD_PLAN.json"),
                release_path=str(CONTROL/"SUCCESSOR_RELEASE.json"), enrollment_path=str(CONTROL/"WRITER_ENROLLMENT.json"),
                barrier=str(CONTROL/"barrier/allow"), log=str(Path(prior["run"])/"producer-attempt2.log"),
                namespace=NAMESPACE, profile=dict(prior["profile"], namespace=NAMESPACE), retry_service=namespace["service"])


def templates(parent, scope):
    code = parent[PREFIX+"_native.py"][0].decode()
    code = once(code, f"from {PREFIX}_contract import INTERFACE, ROOT, interface, checkpoint",
                "from retry73794079_contract import CONTROL, FAILURE_IID, INTERFACE, READY_KEY, interface, checkpoint")
    code = code.replace('= ROOT / "', '= CONTROL / "')
    code = once(code, "import json\n", "import json\nimport os\n")
    line = '    scratch = Path(scope["run"])/"scratch"'
    code = once(code, line, '''    barrier = proc/"root"/ALIAS.lstrip("/")/"barrier"
    namespace = checked(scope["namespace"])["report"]
    log = (proc/"fd/1").stat()
    fdinfo = (proc/"fdinfo/1").read_text().splitlines()
    flags, = (line.split()[1] for line in fdinfo if line.startswith("flags:"))
    need(barrier.samefile(Path(scope["barrier"]).parent) and os.statvfs(barrier).f_flag & os.ST_RDONLY
         and namespace["append_log"][:5] == [log.st_dev, log.st_ino, log.st_mode, log.st_uid, log.st_gid]
         and int(flags, 8) & os.O_APPEND, "retry lost its qualified readonly barrier or append stdout")
'''+line)
    line = '    checked(grant["post_guard_capacity"])'
    code = once(code, line, '''    funding = checked(grant["post_guard_capacity"])
    need(funding["phase"] == "post-guard" and funding["fits"] is True
         and funding["retained170_booking"] == actor_ref
         and funding["selected_guard_floor"] == plan["minimum_free_bytes"] >= funding["minimum_guard_floor"]
         and min(funding["home_margin"], funding["ram_margin"]) >= 0
         and funding["runway"]["drawdown_allowance"] == 20_011_974_656
         and funding["resource_credit_bytes"] == 0
         and not funding["archive_publication_authorized"], "retry has no funded armed-guard price")''')
    code = once(code, 'and actor["unit"] == UNIT and re.fullmatch("[0-9a-f]{32}", iid) and int(iid, 16)',
                'and actor["unit"] == UNIT and re.fullmatch("[0-9a-f]{32}", iid) and int(iid, 16) and iid != FAILURE_IID')
    code = once(code, f'checked(writer["ready"])["{PREFIX}_interface"]', 'checked(writer["ready"])[READY_KEY]')
    code = once(code, 'and 0 < plan["maximum_root_physical_bytes"] <= 8 << 30',
                'and plan["maximum_root_physical_bytes"] == (8 << 30) - (64 << 20)')
    anchor = '         and unit["CPUQuotaPerSecUSec"] == "1s"'
    code = once(code, anchor, anchor + '''
         and plan_ref["path"] == scope["plan_path"]
         and plan["unit"] == UNIT and plan["invocation_id"] == actor["producer_invocation_id"]
         and plan["worker_root"] == GUARD_ROOT and plan["filesystem"] == "/home/sol"
         and plan["receipt_directory"] == scope["guard_receipts"]
         and plan["maximum_root_physical_bytes"] == (8 << 30) - (64 << 20)''')
    code = once(code, '    sample_path = max(receipts.glob("sample-*.json"), key=lambda path: path.stat().st_mtime_ns)',
                '''    def matches(path):
        sample = checked(bound(path))
        return (sample["producer_invocation_id"] == actor["producer_invocation_id"]
                and sample["plan_sha256"] == plan_ref["sha256"])
    latest = sorted(receipts.glob("sample-*.json"), key=lambda path: path.stat().st_mtime_ns, reverse=True)
    sample_path = next((path for path in latest if matches(path)), None)
    need(sample_path is not None, "retry has no guard sample for this invocation and plan")''')
    # The match expression keeps old guard observations available for the audit.
    code = once(code, '         and sample["producer_invocation_id"] == sample["producer"]["invocation_id"] == iid',
                '         and sample["guard_sha256"] == scope["guard_sha"]\n'
                '         and sample["producer_invocation_id"] == sample["producer"]["invocation_id"] == iid')
    contract = once((HERE/"retry73794079_contract.py").read_text(), "INTERFACE = None", "INTERFACE = "+repr(scope))
    return {"retry73794079_contract.py":contract.encode(), "retry73794079_native.py":code.encode(),
            "retry73794079_status.py":(HERE/"retry73794079_status.py").read_bytes()}


def cycle(source, before=105):
    after = before + 1
    code = lift(source, before, after)
    point = "                                    import hourly170_from_73794079_status"
    code = once(code, point, point + "\n"
                f"                                    if FAILED166_VERSION >= {after}:\n"
                "                                        import retry73794079_status as hourly170_from_73794079_status")
    point = "        hourly170_from_73794079_status.install(fleet,c.hourly170_from_73794079)"
    code = once(code, point, f'''        if FAILED166_VERSION >= {after}:
            hourly170_from_73794079_status.install(fleet,c.hourly170_from_73794079,
                                                     getattr(c, "hourly170_retry_previous", None))
        else:
    '''+point)
    point = "                need(ready['hourly170_from_73794079_interface'] == hourly170_from_73794079_status.INTERFACE, 'unregistered private 170 receiver')"
    code = once(code, point,
                f"                key = 'hourly170_from_73794079_retry_interface' if FAILED166_VERSION >= {after} else 'hourly170_from_73794079_interface'\n"
                "                need(ready[key] == hourly170_from_73794079_status.INTERFACE, 'unregistered private 170 receiver')")
    point = f"modules.append(transition_v{after})"
    match, = re.finditer(r"^( *)"+re.escape(point)+r"$",code,re.M)
    indent = match[1]
    code = once(code, indent+point, indent+point+"\n"+indent+f"modules.append(transition_v{after}.route.history)")
    point = "    if FAILED166_VERSION >= 94 and len(sys.argv) == 4 and sys.argv[1] == '--enroll-170-from-73794079':"
    code = once(code, point, point.replace(">= 94", f">= {after}").replace("--enroll-170-from-73794079",
                 "--enroll-retry-170-from-73794079")+'''
        head = dict(path=str(Path(sys.argv[2])), sha256=sys.argv[3])
        os.umask(0o077)
        writer = bound(ROOT / f'FAILED166_CADENCE_V{FAILED166_VERSION}_ACTIVE.json')
        print(json.dumps(hourly170_from_73794079_status.enroll(globals(), head, writer)))
        return
'''+point.replace("FAILED166_VERSION >= 94", f"94 <= FAILED166_VERSION <= {before}"))
    return code


def writer(parent, scope, parents=ORIGINAL_PARENTS):
    before = parents.writer_version
    after = before + 1
    active = read(parents.owner)
    ready = read(active["ready"])
    need(ready["package"] == parents.writer_seal and ready[PREFIX+"_interface"] == ORIGINAL
         and ready[parents.peer_field] and ready["publication167"]
         and KEY not in ready, f"different V{before} roster")
    updates = templates(parent, scope)
    transition = (HERE/"retry73794079_transition.py").read_text()
    if parents.peer_bank == LIVE_PARENTS.peer_bank:
        transition = once(transition, "prior.prior.publication167.ready_fields(old)",
                          "prior.publication167.ready_fields(old)")
    transition = re.sub(r"([vV])(105|106)(?!\d)", lambda match:
                        match[1] + str(before if match[2] == '105' else after), transition)
    for name, value in (("OWNER",parents.owner),("PACKAGE",parents.writer_seal),("READY",active["ready"]["sha256"])):
        transition = once(transition, f"V{before}_{name} = None", f"V{before}_{name} = {value!r}")
    transition = once(transition, f"V{before}_SHA = V{before}_SEAL = None",
        f"V{before}_SHA = {parents.owner['sha256']!r}\nV{before}_SEAL = {parents.writer_seal['sha256']!r}")
    updates[f"transition_v{after}.py"] = transition.encode()
    updates["status_cycle.py"] = cycle(parent["status_cycle.py"][0].decode(),before).encode()
    old_transition = parent["transition_v94.py"][0].decode()
    updates["transition_v94.py"] = once(old_transition,
        '            need(row["native_terminal"] == route.gap.terminal(row["actor"]),"different next-hourly terminal")',
        f'''            if iid == {IID!r} and (route.contract.ROOT/"retry-v2/SUCCESSOR_ACTOR.json").exists():
                import retry73794079_contract as retry
                retry.require_failed(row)
            else:
                need(row["native_terminal"] == route.gap.terminal(row["actor"]),"different next-hourly terminal")''').encode()
    cutover = re.sub(rf"(cutover|[vV])({before-1}|{before})(?!\d)", lambda m:m[1]+str(int(m[2])+1), parent[f"cutover{before}.py"][0].decode())
    old_ready = read(read(ready["old_owner"])["ready"])
    cutover = once(cutover, old_ready["package"]["sha256"], parents.writer_seal["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], parents.owner["sha256"])
    updates[f"cutover{after}.py"] = cutover.encode()
    for name, count in (("full170_status.py",1),("cold170_status.py",5),("joint168_status.py",3)):
        original = parent[name][0].decode()
        anchor = repr(parents.writer().name)+")"
        need(original.count(anchor) == count, f"changed V{before} allowlist in "+name)
        updates[name] = original.replace(anchor, repr(parents.writer().name)+", "+repr(parents.writer(1).name)+")").encode()
    return updates


def price(parent, scope, receiver, revision, parents=ORIGINAL_PARENTS):
    history = json.loads(parent["SOURCE.json"][0])
    need(history[PREFIX+"_interface"] == ORIGINAL and history[parents.peer_field]
         and KEY not in history and history["closed_fourth_preparation"] and history["publication167"], "different epoch 170 price roster")
    out = {name:(raw.replace(bytes(parents.price()), bytes(parents.price(1))) if name.endswith(".py") else raw, mode)
           for name,(raw,mode) in parent.items() if name not in {"SOURCE.json", "SHA256SUMS"}}
    raw, mode = out[ROSTER]
    body = once(raw.decode(), "def owner(core, fleet):\n    scope = core.bound(SCOPE)",
                "def owner_view(core, fleet, scope_ref, resolver):\n    scope = core.bound(scope_ref)")
    body = once(body, """    callback = receiver(core)
    callback.contract.stopped_owner(fleet)""", """    callback = resolver(core)
    callback.contract.stopped_owner(fleet)
    core.need(scope == callback.interface(), "different priced retry or original interface")""")
    body = once(body, "phase=\"held\",actor=ref,interface=SCOPE", "phase=\"held\",actor=ref,interface=scope_ref")
    body = once(body, 'and actor["interface"] == owner["interface"] == SCOPE',
                'and actor["interface"] == owner["interface"] and actor["interface"] in (SCOPE, RETRY_SCOPE)')
    body = once(body, "interface=SCOPE,plan=actor", 'interface=actor["interface"],plan=actor')
    body = once(body, "def register(core, whole):", "def register_initial(core, whole):")
    adapter = (HERE/"retry73794079_price.py").read_text()
    adapter = once(adapter, '"checkpoint_169_73286733_accounting"',
                   f'"checkpoint_169_{parents.peer_bank}_accounting"')
    for key,value in (("RETRY_SCOPE",scope),("RETRY_RECEIVER",receiver),("FAILURE",DRAIN)):
        adapter = once(adapter,key+" = None",key+" = "+repr(value))
    out[ROSTER] = (body+"\n"+adapter).encode(),mode
    content, mode = out["after_stop.py"]
    out["after_stop.py"] = once(content.decode(), "next_slot_ops['receiver']", "next_slot_ops['selected_receiver']").encode(),mode
    history.update(revision=revision, prior_shared_price=parents.price_seal)
    history.update({KEY:scope, FAILURE_KEY:DRAIN, PREFIX+"_retry_receiver":receiver})
    out["SOURCE.json"] = (json.dumps(history,indent=2,sort_keys=True)+"\n").encode(),0o444
    return out


def plan(files, directory, destination):
    directory.mkdir(mode=0o700)
    entries = []
    for name, (raw, mode) in sorted(files.items()):
        need(Path(name).name == name, "indirect package member")
        if name.endswith(".py"):
            ast.parse(raw, filename=name)
        path = directory/name
        persist(path, raw)
        entries.append(dict(name=name,source=str(path),sha256=sha256(raw).hexdigest(),mode=mode))
    return save(directory.parent/(directory.name+"-plan.json"),
                dict(schema="jetstreamer-sealed-deployment-plan-v1", destination=str(destination), members=entries))


def derive(stage, part, receiver_sha, parents=ORIGINAL_PARENTS):
    repo = HERE.parents[1]
    revision = git(repo,"rev-parse","HEAD").decode().strip()
    for name in TRACKED:
        path = HERE/name
        need(git(repo,"show",f"{revision}:{path.relative_to(repo)}") == path.read_bytes(), "uncommitted source "+name)
    if part != "preview":
        git(repo,"merge-base","--is-ancestor",revision,"origin/account-updates")
    scope_path = CONTROL/"RETRY_WRITER_INTERFACE.json"
    expected = interface_document()
    if part == "interface":
        return save(scope_path,expected)
    scope = reference(scope_path) if part != "preview" else dict(path=str(scope_path),
        sha256=sha256((json.dumps(expected,indent=2)+"\n").encode()).hexdigest())
    if part != "preview":
        need(read(scope) == expected, "different persisted retry interface")
    parent = read_package(parents.writer(),parents.writer_seal["sha256"])
    if part == "receiver":
        files = {name:(data,0o444) for name,data in templates(parent,scope).items()}
        return plan(files,stage,RECEIVER)
    if part == "writer":
        updates = writer(parent,scope,parents)
        files = {name:entry for name,entry in parent.items() if name!="SHA256SUMS"}
        for name,data in updates.items():
            files[name] = data,parent.get(name,(None,0o444))[1]
        files["SOURCE.json"] = (json.dumps(dict(source_commit=revision, preceding_package=parents.writer_seal,
            preceding_writer=parents.owner, interface=scope, prior_drain=DRAIN, changed=sorted(updates)),indent=2)+"\n").encode(),0o444
        return plan(files,stage,parents.writer(1))
    receiver = dict(path=str(RECEIVER/"deployment-seal-receipt.json"), sha256=receiver_sha)
    pricer = read_package(parents.price(),parents.price_seal["sha256"])
    if part == "price":
        need(set(read_package(RECEIVER,receiver_sha)) == set(templates(parent,scope)), "wrong sealed retry receiver")
        return plan(price(pricer,scope,receiver,revision,parents),stage,parents.price(1))
    outputs = writer(parent,scope,parents) | {name:raw for name,(raw,_) in price(pricer,scope,receiver,revision,parents).items()}
    for name,raw in outputs.items():
        if name.endswith(".py"):
            ast.parse(raw,filename=name)
    return dict(interface=scope, prospective_writer=str(parents.writer(1)), prospective_price=str(parents.price(1)), members=len(outputs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part",choices=("preview","interface","receiver","writer","price"))
    parser.add_argument("--stage",type=Path)
    parser.add_argument("--receiver-sha256")
    lineage = parser.add_mutually_exclusive_group()
    lineage.add_argument("--after-live169",action="store_true")
    lineage.add_argument("--after-settled172",action="store_true")
    args = parser.parse_args()
    need(args.part in ("preview","interface") or args.stage and args.stage.is_absolute(), "absolute stage required")
    need(args.part != "price" or args.receiver_sha256, "sealed receiver SHA required")
    chosen = SETTLED_PARENTS if args.after_settled172 else LIVE_PARENTS if args.after_live169 else ORIGINAL_PARENTS
    print(json.dumps(derive(args.stage,args.part,args.receiver_sha256,chosen),indent=2))
