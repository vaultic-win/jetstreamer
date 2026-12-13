"""Replace only the unused dispatcher. The accepted worker and collector keep their original scopes."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import sys
import time

V=Path('/var/lib/jetstreamer')
TOOLS=V/'horizon264-114156709-retained-disk-v1'
SOURCE='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/peer_dispatch.py'
GATE_SHA="e80923465f08e7f87b9eaebcfd30ba158f2421517060e5a16b3e8093acb5184a"
PROJECTOR='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'


LANES={'229': {'actor': '1ad2eb83733be157293d43445b840fe432bbc4ebbc872a47ae448293e5a8fc4e',
         'admin': 7,
         'collect': 'foundation-229-99001853-retained-verification-collect-v1.service',
         'directory': 'horizon229-99001853-retained-private-verification-v1',
         'dispatch': 'foundation-229-99001853-retained-verification-dispatch-v1.service',
         'origin': 'scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/verify_private.py',
         'producer': 'horizon-qualify-229-99001853-retained-disk-v1.service',
         'profile': '643f06a71023377edb8d8886b80a4a54814f9913f377bbb71f647dd4799afb99',
         'runtime': 'horizon229-99001853-retained-disk-v1',
         'seconds': 1300,
         'verifier_cpus': [0, 1]},
 '231': {'actor': 'c005689553157f6c39889cd535bb852a18b5031f1efebd73e833e8e64b3b982d',
         'admin': 27,
         'collect': 'foundation-231-99958116-retained-verification-collect-v1.service',
         'directory': 'horizon231-99958116-retained-private-verification-v1',
         'dispatch': 'foundation-231-99958116-retained-verification-dispatch-v1.service',
         'old_role': 'retained231_99958116',
         'origin': 'scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_v4/verify_private.py',
         'producer': 'horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service',
         'producer_invocation': '14166ff3fae64a5ebde694fc14d613bf',
         'profile': '591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313',
         'registration': '7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8',
         'release': '7d9332d2147aace1b63e4fe4decb0702cda8735bc9849e7946222010164b02d6',
         'runtime': 'horizon231-99958116-retained-runtime-dec12-v1',
         'seconds': 7200,
         'verifier_cpus': [16, 17, 18, 19],
         'watch': '66c30a12ca89aacdb29bfa772ac0961019431afa611474752137eeffaed44aa9',
         'watcher_invocation': '7084c56b7d19499dbd9a57905c55cd97',
         'worker_scope': 'fe86204b0abbbf564395b4abf188fffe90d943e75772986adddad1f39bd9a426'}}
def generation(epoch):
    lane = LANES[epoch]
    name = lane["directory"].split("-private-")[0]
    return V / (name + "-after264-114156709-dispatch-v1")


def identify(path):
    [epoch] = [e for e in LANES if path == generation(e)/"verify-private.py"]
    return epoch


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Verification must run with Python assertions enabled")
    EPOCH = identify(Path(__file__))
elif "EPOCH" not in globals():
    raise ValueError("Expected an explicit epoch for offline review")
L = LANES[EPOCH]
STATE = V / L["directory"]
NEW = generation(EPOCH)
RUNTIME = V / L["runtime"]
DISPATCH = L["dispatch"]
COLLECTION = L["collect"]
UNIT = STATE.name.replace("horizon", "qa-foundation-") + ".service"
ORIGINAL = L["origin"]
PREVIOUS = V / NEW.name.replace('after264-114156709-dispatch-v1','after227-dispatch-v1')
CPUS = L["verifier_cpus"]
AFFINITY = f"{CPUS[0]}-{CPUS[-1]}"
SIBLINGS = [cpu + 64 for cpu in CPUS]
ADMIN = str(L["admin"])
MEMORY = (16 if EPOCH == "231" else 5) << 30
EVIDENCE = (128 if EPOCH == "231" else 64) << 20

SCOPE="dispatch-scope.json"
CATALOG="deployment-seal-receipt.json"
ORIGINAL_NAMES={"verify-private.py",SCOPE,CATALOG,"SHA256SUMS",DISPATCH,COLLECTION,"installation.json"}
if EPOCH=="229":
    ORIGINAL_NAMES.update({"prepared.json","standing-fit.json","verification-release.json","terminal-onsuccess.conf"})
PREVIOUS_NAMES={'verify-private.py',SCOPE,CATALOG,'SHA256SUMS',DISPATCH,'installation.json','verified-installation.json'}

def ref(path, digest):
    return dict(path=str(path), sha256=digest)


def checked(path, digest):
    meta = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    return ref(path, digest)


def original():
    actor = STATE / "verify-private.py"
    checked(actor, L["actor"])
    return runpy.run_path(str(actor))



def members(h, path, names, unused):
    if unused:
        assert {p.name for p in path.iterdir()} == names
    rows={}
    for name in sorted(names):
        member=h["reference"](path/name)
        assert checked(path/name,member["sha256"]) == member
        rows[name]=member["sha256"]
    return rows



def check229(v,h,proof):
    assert EPOCH=="229"
    reg=h["bound"](proof["registration"])
    watcher=h["bound"](proof["watcher"])
    scope=ref(STATE/SCOPE,proof["original"][SCOPE])
    old=h["bound"](scope)
    installed=h["bound"](ref(STATE/"installation.json",proof["original"]["installation.json"]))
    prepared=h["bound"](ref(STATE/"prepared.json",proof["original"]["prepared.json"]))
    assert installed["prepared"]==ref(STATE/"prepared.json",proof["original"]["prepared.json"])
    assert installed["watcher"]==proof["watcher"]
    assert installed["watcher_onsuccess"]==ref(STATE/"terminal-onsuccess.conf",proof["original"]["terminal-onsuccess.conf"])
    assert installed["units"]=={k:ref(STATE/k,proof["original"][k]) for k in (DISPATCH,COLLECTION)}
    assert installed["standing_fit"]==ref(STATE/"standing-fit.json",proof["original"]["standing-fit.json"])
    assert installed["automatic_full_poh_installed"] is installed["producer_release_unchanged"] is True
    assert installed["verifier_admitted"] is installed["publication_authorized"] is False
    assert prepared["registration"]==watcher["registration"]==proof["registration"]
    assert prepared["release"]==old["roster_release"]==ref(STATE/"verification-release.json",proof["original"]["verification-release.json"])
    assert prepared["scope"]==scope and prepared["publication_authorized"] is False
    assert old["schema"]=="foundation-epoch229-99001853-private-verification-scope-v1"
    assert old["actor_source"]==ORIGINAL and old["actor"]==ref(STATE/"verify-private.py",L["actor"])
    assert old["publication_authorized"] is reg["canonical_epoch_publication_authorized"] is False
    assert old["producer"]==reg["unit"]==v["PRODUCER"]==L["producer"]
    assert reg["epoch"]==229 and reg["launched"] is reg["entry_replay_requested"] is True
    assert (reg["bootstrap_slot"],reg["first_replay_slot"],reg["terminal_slot"])==(98978468,98978469,99001853)
    assert reg["remote_mutations"] is reg["r2_mutations"] is False
    assert old["guarded_replay_profile"]==reg["profile"]==checked(RUNTIME/"profile.json",L["profile"])
    assert watcher["unit"]==v["WATCHER"] and watcher["publication_authorized"] is False
    iids={reg["invocation_id"],watcher["watcher"]["InvocationID"]}
    assert len(iids)==2 and all(re.fullmatch("[a-f0-9]{32}",iid) and int(iid,16) for iid in iids)
    assert old["handback_unit"]==DISPATCH and old["collection_unit"]==COLLECTION
    assert old["verifier_cpus"]==CPUS and old["reader"]==prepared["source_check"]["reader"]
    release=v["verification_release"]()
    assert release["registration"]==proof["registration"] and release["producer_invocation"]==reg["invocation_id"]
    assert release["native_builds"]["roster"]==old["verification_roster"]
    assert release["collector"]==watcher["artifact"] and release["source_revision"]==old["actor_revision"]
    assert v["verification_roster"](release,old["actor"])==release["roster"]
    return old,release


def capture(h,unused=False):
    prior=runpy.run_path(checked(PREVIOUS/'verify-private.py',PREVIOUS_ACTOR)['path'],init_globals={'EPOCH':EPOCH})
    assert prior['NEW']==PREVIOUS and prior['STATE']==STATE
    ancestor=prior['capture'](h,unused)
    replaced=members(h,PREVIOUS,PREVIOUS_NAMES,unused)
    assert replaced['verify-private.py']==PREVIOUS_ACTOR
    assert replaced['verified-installation.json']==PREVIOUS_ACCEPTED[EPOCH]
    accepted=h['bound'](ref(PREVIOUS/'verified-installation.json',PREVIOUS_ACCEPTED[EPOCH]))
    old=h['bound'](ref(PREVIOUS/SCOPE,replaced[SCOPE]))
    assert accepted['scope']==ref(PREVIOUS/SCOPE,replaced[SCOPE])
    assert accepted['installation']==ref(PREVIOUS/'installation.json',replaced['installation.json'])
    assert accepted['switched'] is accepted['original_link_retained'] is accepted['original_files_unchanged'] is True
    assert accepted['publication_authorized'] is accepted['admission_issued'] is accepted['unit_started_by_operator'] is False
    assert old['predecessor']==ancestor
    assert old['plan']==ref(V/'horizon227-checkpoint-98265248-retained-launch-tools-v1/launch-plan.json',PREVIOUS_PLAN)
    for name in ('registration','watcher'):
        assert old[name]==accepted[name]==ancestor[name]
    assert old['worker_scope']==accepted['worker_scope']==ref(STATE/SCOPE,ancestor['original'][SCOPE])
    return dict(original=ancestor['original'],replaced=replaced,ancestry=ancestor,
                registration=ancestor['registration'],watcher=ancestor['watcher'])


def check_original(v,h,proof):
    previous=runpy.run_path(checked(PREVIOUS/'verify-private.py',PREVIOUS_ACTOR)['path'],init_globals={'EPOCH':EPOCH})
    assert previous['NEW']==PREVIOUS and previous['STATE']==STATE
    assert proof['original']==proof['ancestry']['original']
    assert proof['registration']==proof['ancestry']['registration'] and proof['watcher']==proof['ancestry']['watcher']
    return previous['check_original'](v,h,proof['ancestry'])


def plan_review(h,reference):
    module=runpy.run_path(checked(TOOLS/"source_gate.py",GATE_SHA)["path"])
    return module["controls"](reference,h["bound"],h["reference"])


def qualify(v,h,scope):
    plan=plan_review(h,scope["plan"])
    assert scope["schema"]==f"foundation-epoch{EPOCH}-after264-114156709-dispatch-scope-v1"
    assert scope["publication_authorized"] is False
    assert scope["handback_unit"]==DISPATCH and scope["collection_unit"]==COLLECTION
    assert scope["actor"]==ref(NEW/"verify-private.py",h["bound"](plan["accepted_controls"]["native"])["source_hashes"][SOURCE])
    assert scope["actor_source"]==SOURCE and scope["verification_roster"]==scope["native"]==plan["accepted_controls"]["native"]
    assert scope["roster_release"]==plan["native_release"] and scope["fleet"]==plan["accepted_controls"]["fleet"]
    proof=capture(h)
    assert proof==scope["predecessor"]
    assert scope["registration"]==proof["registration"] and scope["watcher"]==proof["watcher"]
    assert scope["worker_scope"]==ref(STATE/SCOPE,proof["original"][SCOPE])
    old,release=check_original(v,h,proof)
    assert scope["reader"]==old["reader"] and scope["guarded_replay_profile"]==old["guarded_replay_profile"]
    assert scope["producer"]==v["PRODUCER"] and scope["verifier_cpus"]==CPUS
    assert scope["prior_installation"]==ref(STATE/"installation.json",proof["original"]["installation.json"])
    assert scope["replaced_scope"]==ref(PREVIOUS/SCOPE,proof["replaced"][SCOPE])
    label="verified-installation.json"
    assert scope["replaced_installation"]==ref(PREVIOUS/label,proof["replaced"][label])
    return plan["roster"],old


def previous_files(scope):
    return scope["predecessor"]


def checked_unit_link(unit, directory, fragment, expected):
    """Bind both possible PID 1 spellings to one direct root-owned unit link."""
    link = Path("/run/systemd/system") / unit
    target = directory / unit
    assert fragment in (str(link), str(target))
    assert link.parent.resolve(strict=True) == link.parent and directory.resolve(strict=True) == directory
    parent = directory.lstat()
    assert stat.S_ISDIR(parent.st_mode) and stat.S_IMODE(parent.st_mode) == 0o555
    assert (parent.st_uid, parent.st_gid) == (0, 0)
    initial = link.lstat()
    declared = os.readlink(link)
    resolved = link.resolve(strict=True)
    meta = target.lstat()
    validate_unit_link(link, target, initial, declared, resolved, meta, Path(fragment).stat(),
                       hashlib.sha256(target.read_bytes()).hexdigest(), expected, EPOCH=="229" and directory==STATE)
    final = link.lstat()
    assert os.path.samestat(initial, final) and initial.st_ctime_ns == final.st_ctime_ns
    after = target.lstat()
    assert os.path.samestat(meta, after) and meta.st_ctime_ns == after.st_ctime_ns
    assert os.path.samestat(parent, directory.lstat())
    assert os.path.samestat(meta, link.stat())


def validate_unit_link(link, target, entry, declared, resolved, meta, fragment_meta, actual, expected,old229=False):
    assert link.parent == Path("/run/systemd/system") and link.name == target.name
    assert stat.S_ISLNK(entry.st_mode) and stat.S_IMODE(entry.st_mode) == 0o777
    assert (entry.st_uid, entry.st_gid, entry.st_nlink) == (0, 0, 1)
    assert declared == str(target) and resolved == target
    assert stat.S_ISREG(meta.st_mode) and stat.S_IMODE(meta.st_mode) == (0o400 if old229 else 0o444)
    assert (meta.st_uid, meta.st_gid, meta.st_nlink) == (0, 0, 1)
    assert os.path.samestat(meta, fragment_meta) and actual == expected


def capacity_policy(census, bound):
    cap=census["capacity"]
    assert cap["fits"] and census["admission_issued"] is False and census["publication_authorized"] is False
    state=cap["protected_226_suffix_state"]
    assert state in ("verified-closed", "outside-quote")
    assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
    if state == "outside-quote":
        assert all(census[key] is None for key in ("active_delivery_226_claim", "active_suffix_226_registration",
            "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch"))
        fleet=bound(census["fleet"])
        assert (fleet["first_epoch"],fleet["last_epoch"]) == (201,300)
        [pair]=[row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]


def unit_properties(properties, unit, scope_sha=None):
    assert properties["LoadState"] == "loaded" and properties["DropInPaths"] == ""
    assert properties["FragmentPath"] in (str(STATE/unit), str(Path("/run/systemd/system")/unit))
    assert unit in (DISPATCH, COLLECTION)
    args = 'collect' if unit == COLLECTION else 'dispatch '+scope_sha
    command = f"argv[]=/usr/bin/python3 -IB {STATE/'verify-private.py'} {args} ;"
    assert properties["ExecStart"].count("argv[]=") == 1
    assert properties["ExecStart"].startswith("{ path=/usr/bin/python3 ; "+command)


def installed(v,h,scope_ref):
    scope=h["bound"](scope_ref)
    proof=previous_files(scope)
    assert scope_ref["path"]==str(NEW/SCOPE)
    result=h["bound"](h["reference"](NEW/"installation.json"))
    assert result["schema"]==f"foundation-epoch{EPOCH}-after264-114156709-dispatch-installation-v1"
    assert result["actor"]==scope["actor"]==h["reference"](NEW/"verify-private.py")
    assert result["scope"]==scope_ref
    assert result["admission_issued"] is result["publication_authorized"] is result["unit_started_by_operator"] is False
    for name in ("prior_installation","worker_scope","replaced_installation","replaced_scope","registration","watcher"):
        assert result[name]==scope[name]
    assert result["units"][COLLECTION]==ref(STATE/COLLECTION,proof["original"][COLLECTION])
    for unit, folder in ((DISPATCH, NEW), (COLLECTION, STATE)):
        props = h["props"](unit, "LoadState,FragmentPath,DropInPaths,ExecStart")
        expected = result["units"][unit]
        assert h["reference"](folder / unit) == expected
        checked_unit_link(unit, folder, props["FragmentPath"], expected["sha256"])
        if unit == COLLECTION:
            unit_properties(props, unit)
        else:
            assert props["LoadState"] == "loaded" and not props["DropInPaths"]
            command = f"argv[]=/usr/bin/python3 -IB {NEW / 'verify-private.py'} dispatch {scope_ref['sha256']} ;"
            assert props["ExecStart"].count("argv[]=") == 1
            assert props["ExecStart"].startswith("{ path=/usr/bin/python3 ; " + command)
    return result



def projection(v,payload):
    projector=runpy.run_path(checked(TOOLS/"account_controller.py",PROJECTOR)["path"])
    result,identity=projector["projected"](payload)
    assert result["capacity"]==payload["capacity"] and result["periodic_guards"]==payload["periodic_guards"]
    return payload,result,identity


@contextmanager
def admission_census(h,roster):
    folder=V/f"horizon262-foundation-roster-after264-114156709-{EPOCH}-{time.time_ns()}"
    reply=json.loads(h["run"](roster["path"],str(folder),"--active-census-ready-226",timeout=90))
    assert reply==h["reference"](folder/"roster.json")
    census=h["bound"](reply)
    with h["cycle_lock"]():yield reply,census


def dispatch(digest):
    v = original()
    h = v["helper"]()
    scope_ref = ref(NEW / "dispatch-scope.json", digest)
    scope = h["bound"](scope_ref)
    actor = h["reference"](Path(__file__).resolve())
    assert actor == scope["actor"] and Path(actor["path"]) == NEW / "verify-private.py"
    roster_bin, old = qualify(v, h, scope)
    installation = installed(v, h, scope_ref)
    owner = h["verify_owner"](DISPATCH, ADMIN, 1 << 30)
    closed = v["drained_inputs"]()
    assert closed["registration"] == scope["registration"] and closed["watcher"] == scope["watcher"]
    reg=h["bound"](scope["registration"])
    assert h["bound"](closed["terminal"])["invocation_id"]==reg["invocation_id"]
    dispatch_ref = h["publish"](NEW / f"dispatch-{owner['InvocationID']}.json", dict(
        owner=owner, closure=closed, actor=actor, scope=scope_ref, publication_authorized=False))
    s = v["plan"]()
    assert old["reader"] == s["reader"]
    shared = h["support_tools"]()
    held_receiver_ram = v["held_receiver_ram"]
    PRODUCER, WATCHER, GUARD, ARCHIVE = (v[k] for k in ("PRODUCER", "WATCHER", "GUARD", "ARCHIVE"))
    with admission_census(h, roster_bin) as (reply, payload):
        census,owner_snapshot,controller_identity=projection(v,payload)
        assert installed(v, h, scope_ref) == installation
        assert v["drained_inputs"]() == closed
        h["drained"](UNIT)
        h["drained"](COLLECTION)
        assert capture(h)==scope["predecessor"]
        assert census["verification_handoffs"][DISPATCH] == dispatch_ref
        owners,guards,extra,disk,ram=shared["live_scope"](owner_snapshot)
        mounts, mount_ram = held_receiver_ram(owners)
        ram += mount_ram
        assert {PRODUCER,WATCHER,UNIT,GUARD+".service"}.isdisjoint(owners)
        cpu=set(CPUS);excluded=cpu | set(SIBLINGS)
        for core in cpu:
            assert shared["cpus"](Path(f"/sys/devices/system/cpu/cpu{core}/topology/thread_siblings_list").read_text())=={core,core+64}
        assert all(excluded.isdisjoint(shared["cpus"](owner["AllowedCPUs"])) for owner in owners.values())
        assert all(excluded.isdisjoint(shared["cpus"](h["props"](g,"AllowedCPUs")["AllowedCPUs"])) for g in guards)
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask=os.sched_getaffinity(int(task.name))
                assert len(mask)==os.cpu_count() or mask.isdisjoint(excluded) or not (task/"cmdline").read_bytes(),task
            except (FileNotFoundError,ProcessLookupError):continue
        capacity_policy(census, h["bound"])
        cap=census["capacity"]
        assert census["filesystem_device"]==STATE.stat().st_dev==ARCHIVE.stat().st_dev
        fs=os.statvfs(STATE);mem=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")))*1024
        margins=dict(disk=min(fs.f_frsize*fs.f_bavail,cap["available_disk_bytes"])-cap["required_disk_bytes"]-disk-EVIDENCE,
                     hard_ram=cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-ram-MEMORY,
                     available_ram=min(mem,cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-ram-MEMORY)
        assert min(margins.values())>=0,margins
        shared["assert_same_running"](owners,owner_snapshot)
        assert projection(v,payload)==(census,owner_snapshot,controller_identity)
        assert h["reference"](RUNTIME / "terminal.json") == closed["terminal"]
        assert h["reference"](NEW / "dispatch-scope.json") == scope_ref
        assert h["reference"](scope["roster_release"]["path"]) == scope["roster_release"]
        assert h["verify_owner"](DISPATCH, ADMIN, 1 << 30) == owner
        assert 0 <= time.time() - census["recorded_unix_seconds"] <= 90
        assert capture(h)==scope["predecessor"]
        assert h["reference"](STATE / "dispatch-scope.json") == scope["worker_scope"]
        assert h["reference"](old["roster_release"]["path"])==old["roster_release"]
        fit = dict(controller227=controller_identity, ram_custody=mounts, additional_mount_ram_bytes=mount_ram,
                   census=reply, roster_release=scope["roster_release"], verification_roster=scope["native"],
                   fleet=scope["fleet"], margins=margins, owners=owners, supplemental=extra, cpus=sorted(cpu),
                   siblings=SIBLINGS, memory_bytes=MEMORY, evidence_bytes=EVIDENCE)
        a = h["publish"](STATE / "admission.json", dict(actor=old["actor"], terminal=closed["terminal"],
            closure=closed, verifier=s["reader"], dispatch=dispatch_ref, scope=scope["worker_scope"],
            joint_scope=scope_ref, fit=fit, publication_authorized=False))
        assert v["drained_inputs"]() == closed
        opts=worker_properties()
        h["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",old["actor"]["path"],"verify",a["sha256"])
        return dict(admission=a,owner=h["props"](UNIT,"Id,InvocationID,MainPID,AllowedCPUs,MemoryMax"),collection=COLLECTION)



def worker_properties():
    if EPOCH=="231":
        return ("AllowedCPUs=16-19","CPUAffinity=16-19","MemoryMax=16G","MemorySwapMax=0","TasksMax=64","RuntimeMaxSec=7200",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=64M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              f"ReadOnlyPaths={STATE}/verify-private.py {STATE}/dispatch-scope.json {STATE}/deployment-seal-receipt.json {STATE}/SHA256SUMS {STATE}/{DISPATCH} {STATE}/{COLLECTION}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")
    return (f"AllowedCPUs={AFFINITY}",f"CPUAffinity={AFFINITY}","MemoryMax=5G","MemorySwapMax=0","TasksMax=48",f"RuntimeMaxSec={L['seconds']}",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=24M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")


PREVIOUS_ACTOR='e6c1baa98823f83f79b51c5bb2a80129d106b3a657cff0a61fad1140404515bf'
PREVIOUS_ACCEPTED={'229':'6aa0ce8f4ab987fe69aac93fa5a6c61664db433ff5d4d6cf35bc941f3eded2f3','231':'7efec0e59cac5115973ddcb1dc9c5ef350ba2c982f424ab85d403cb47135c05e'}
PREVIOUS_PLAN='b265e3591c9c448116973c1b92369985d151ac20fa4178938deede3b83d1eee9'

if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] != "dispatch" or not re.fullmatch("[0-9a-f]{64}", sys.argv[2]):
        raise SystemExit("expected dispatch SCOPE_SHA256 with assertions enabled")
    print(json.dumps(dispatch(sys.argv[2]),sort_keys=True))
