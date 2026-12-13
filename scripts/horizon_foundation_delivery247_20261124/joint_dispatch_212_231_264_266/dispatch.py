"""Select an idle verification dispatcher for the census that includes retained E229."""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import sys
import time

SOURCE = "scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_231_264_266/dispatch.py"
GATE = "e8ba527851a7ba972c1656d373ceefeebb0c85ebf93dd49a56a33d37de7d18f4"
SOURCE_MAP = "31fef90ae78ca2ffbaa34b32d94cc54ab7011bd5cb71f892875576334cf08da0"
BEFORE_ACTOR = "ca8f1bf1be3faad0667934769864ed2f011c03d3b49e85727af56c010a6621da"
BEFORE_SOURCE = "scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_264_266_v4/dispatch.py"
KIT = "horizon229-99001853-controls-v1029-dec13-v1-"
GUARD = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
OLD_ALIASES = "scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_v4/aliases.json"
OLD_ALIASES_SHA = "e50842dd5cebf20550e380758e975c1c31a2a892efb1ebbb5d5c645c7e7e1411"
SELECTORS = {
    "native262::foundation_roster::roster_tests::retained231_99958116_quote_charges_the_four_producers_guard_and_watcher",
    "native262::foundation_roster::verification_handoff::tests::after229_dispatch_preserves_all_four_workers_and_collectors",
    "native262::foundation_roster::verification_handoff::tests::after229_dispatch_rejects_unbound_scopes_and_units",
}
# The launcher and dispatcher use identical depfile and selector transformations.
DONOR = 'cd11aaf27616d08e8a229750a4f1dc4b8e615c45'
RESTORED = '5cce23aff86ed5b86317be2e72e2ec9f7ad75a1f'
V = Path('/var/lib/jetstreamer')
DONOR_KITS = 'horizon231-99958116-controls-v1023-dec13-v4-'
PACKAGE = 'scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/'
NATIVE = 'tools/singleton211-launch/src/native262/foundation_roster/'
COLLECTOR = 'tools/horizon266-overlap-compare/src/terminal/'
REGISTRY = NATIVE+'verification_handoff.rs'
HOURLY = COLLECTOR+'hourly_retained230_next.rs'
ROLE_COUNT = {'native':341, 'collector':151, 'fleet':712}
OLD_SELECTORS = {'native':207, 'collector':331, 'fleet':69}
NEW_SELECTORS = {'native':9, 'collector':37, 'fleet':4}
NATIVE_INPUTS = (NATIVE+'retained229_99001853.rs', NATIVE+'strict229_99001853.rs',
                 PACKAGE+'verify_private.py',
                 'scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_231_264_266/dispatch.py')
COLLECTOR_INPUTS = (COLLECTOR+'hourly229_99001853_retained.rs', COLLECTOR+'hourly229_99001853_causal.rs',
                    COLLECTOR+'causal229_99001853_poh.rs')


def additional(kind, donor, selectors):
    old = set(donor['additional_exact_tests'])
    assert len(old) == OLD_SELECTORS[kind]
    names = set()
    selected = []
    for row in selectors[kind]:
        assert set(row) == {'selector','ignored'} and type(row['ignored']) is bool
        name = row['selector']
        assert re.fullmatch(r'[A-Za-z0-9_:]+',name) and name not in names
        names.add(name)
        if name not in old:
            selected.append(dict(name=name,ignored=row['ignored']))
    assert len(selected)==NEW_SELECTORS[kind]
    assert sum(x['ignored'] for x in selected)==dict(native=1,collector=6,fleet=2)[kind]
    return selected


def translated(before, aliases, additions):
    """Apply the same transform separately to every test and production depfile."""
    assert set(additions)==set(NATIVE_INPUTS+COLLECTOR_INPUTS) and len(aliases)==14
    assert not set(before)&set(additions)
    result=before.copy()
    for name in aliases.keys() & before.keys():
        assert before[name]==aliases[name]['donor_sha256'],name
        result[name]=aliases[name]['compiled_sha256']
    for sentinel,names in ((REGISTRY,NATIVE_INPUTS),(HOURLY,COLLECTOR_INPUTS)):
        if sentinel in before:
            result.update({key:additions[key] for key in names})
    return result


def check_compiled(kind, build, donor, aliases, additions, selectors):
    assert kind in ROLE_COUNT and donor['source_revision']==DONOR
    assert len(donor['source_hashes'])==ROLE_COUNT[kind]
    assert re.fullmatch('[0-9a-f]{40}',build['source_revision']) and build['source_revision']!=DONOR
    for item in (build,donor):
        assert item['tests_passed'] is True and item['publication_authorized'] is False
        for name,result in item['additional_exact_tests'].items():
            assert f'test {name} ... ok' in result.splitlines(), name
            assert re.search(r'^test result: ok\. 1 passed; 0 failed; 0 ignored;',result,re.M),name
    predicted=translated(donor['source_hashes'],aliases,additions)
    assert len(predicted)==ROLE_COUNT[kind]+(3 if kind=='collector' else 4)
    assert build['source_hashes']==predicted
    field='compiled_depfiles' if kind=='collector' else 'per_depfile_source_hashes'
    maps={key:translated(v,aliases,additions) for key,v in donor[field].items()}
    assert build[field]==maps
    assert predicted=={k:v for sub in maps.values() for k,v in sub.items()}
    assert all(sub.items()<=predicted.items() for sub in maps.values())
    old=set(donor['additional_exact_tests'])
    current={x['name'] for x in additional(kind,donor,selectors)}
    assert set(build['additional_exact_tests'])==old|current
    return True


ALIASES = PACKAGE + "prepared/aliases.json"
CHECKS = PACKAGE + "prepared/control-selectors.json"
ROLES = tuple(ROLE_COUNT)
LANES = {'212': {'actor': '344e811072aaff62020cd5877e655691af092a3f649083b44c6f50f544530a5e',
         'admin': 25,
         'collect': 'foundation-212-91685157-retained-verification-collect-v1.service',
         'collector': '4650db702b13e7ee67781b5d16b03dec1f259e251a39c6a8856f00ff4cb47725',
         'directory': 'horizon212-91685157-retained-private-verification-v1',
         'dispatch': 'foundation-212-91685157-retained-verification-dispatch-v1.service',
         'old_role': 'retained212_91685157',
         'origin': 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_retained/verify_private.py',
         'producer': 'horizon-qualify-212-91685157-retained-disk-v1.service',
         'producer_invocation': '81595794aea3435482d5e644561d7f1f',
         'profile': '489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40',
         'registration': 'b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce',
         'release': '7dd0e62d7d77323067ac54619dfad1d1fd95cbe6a37f747c3199723bc3a1889e',
         'runtime': 'horizon212-91685157-retained-disk-dec12-v1',
         'seconds': 8100,
         'startup': 'bf9afcd95ea015e31134e7d56fe416b3db7609fa3689391d3d4ea0e3a0520ab5',
         'verifier_cpus': [20, 21],
         'watch': '7fb1739ab70785a7b398e4e63e8141927f2776770d8326ba70e2751f3342f6a9',
         'watcher_invocation': '310364a7234e4eabb37559d9e3788387',
         'worker_scope': 'd8ec55236571bf3a35079d832e41d72caa18959c1103aa6faebf768d1e19d6ae'},
 '231': {'actor': 'c005689553157f6c39889cd535bb852a18b5031f1efebd73e833e8e64b3b982d',
         'admin': 27,
         'producer_invocation': '14166ff3fae64a5ebde694fc14d613bf',
         'watcher_invocation': '7084c56b7d19499dbd9a57905c55cd97',
         'registration': '7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8',
         'watch': '66c30a12ca89aacdb29bfa772ac0961019431afa611474752137eeffaed44aa9',
         'worker_scope': 'fe86204b0abbbf564395b4abf188fffe90d943e75772986adddad1f39bd9a426',
         'release': '7d9332d2147aace1b63e4fe4decb0702cda8735bc9849e7946222010164b02d6',
         'collect': 'foundation-231-99958116-retained-verification-collect-v1.service',
         'directory': 'horizon231-99958116-retained-private-verification-v1',
         'dispatch': 'foundation-231-99958116-retained-verification-dispatch-v1.service',
         'old_role': 'retained231_99958116',
         'origin': 'scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_v4/verify_private.py',
         'producer': 'horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service',
         'profile': '591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313',
         'runtime': 'horizon231-99958116-retained-runtime-dec12-v1',
         'seconds': 7200,
         'verifier_cpus': [16, 17, 18, 19]},
 '264': {'actor': '6f01c175e4c013e7d917551ec7c38956b68baf5698232721ef6f98a99ade445b',
         'admin': 35,
         'collect': 'foundation-264-114149276-retained-verification-collect-v3.service',
         'collector': '1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33',
         'directory': 'horizon264-114149276-retained-private-verification-v3',
         'dispatch': 'foundation-264-114149276-retained-verification-dispatch-v3.service',
         'old_role': 'retained264_114149276_startup3',
         'origin': 'scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3/verify_private.py',
         'producer': 'horizon-qualify-264-114149276-retained-disk-v3.service',
         'producer_invocation': 'b89da0d1590444719e8a5f9fd574f6a4',
         'profile': 'c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8',
         'registration': 'e2a709a7062c64fa7692075fdb5cf7a93d2d8621601b357ee10c11874e93c75e',
         'release': '5107fd6a5989a6b72b4e3cfc44161723586b6fc1e456156d17e0304c301dc96e',
         'runtime': 'horizon264-114149276-retained-disk-v3',
         'seconds': 3600,
         'startup': '0ec0416606ec12ca7651894e0b60bb0bd1b10a71c5fae66a472a72cd409a7d4d',
         'verifier_cpus': [28, 29],
         'watch': '70a94033ce6294b192ad238f03fb515a153a990d5a513936c9818a71ab885407',
         'watcher_invocation': '3ed60fd6a26d45868fa73bcfb0dfacec',
         'worker_scope': '8cde570eb7b49883b1cb9c3ab68c2c3ea04c40ae0f63907067020d5c151edd71'},
 '266': {'actor': '3a07eeeffab97ddbdd4695dd2b26363088139853585b8744fa7075e7f645cc72',
         'admin': 63,
         'collect': 'foundation-266-115167580-retained-verification-collect-v1.service',
         'collector': '1b2c760e426611e3dc043be3e2eaa6c35cc5dff16650e0cdd0d6cb73f5f0b75b',
         'directory': 'horizon266-115167580-retained-private-verification-v1',
         'dispatch': 'foundation-266-115167580-retained-verification-dispatch-v1.service',
         'old_role': 'retained266_115167580',
         'origin': 'scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/verify_private.py',
         'producer': 'horizon-qualify-266-115167580-retained-disk-v1.service',
         'producer_invocation': 'b2a851cce4094015bf98df5d67debdb2',
         'profile': 'b102a2561a740baeffd2ff253c5d3a4690be9674f1d525906fa81fbcbd55a381',
         'registration': '1d905246e4d3ff5a8b6c70d006aae2d20811ef13dcb0ba78a27e99bb4670673e',
         'release': '6376cd9fdc4e571117c470614692523e8ddc400693f2eb4e427090536b37fdcc',
         'runtime': 'horizon266-115167580-retained-disk-dec12-v1',
         'seconds': 4800,
         'startup': 'f6a5f289135435f3df864a9f987b3067635b8e293eacf856b2c6937fca57b197',
         'verifier_cpus': [56, 57],
         'watch': 'fd44bebf9b347d844027f394b0f94658d282561022b0f75cf91b788284ce67a5',
         'watcher_invocation': 'e342232fb7784a81a360ae5025121463',
         'worker_scope': '161001c245f86ccc02dfb55602ef23e1bfb0b567aaef8b4034778910e5e09f73'}}


def generation(epoch):
    lane = LANES[epoch]
    name = lane["directory"].split("-private-")[0]
    return V / (name + "-after229-dispatch-v1")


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
PREVIOUS = STATE if EPOCH == "231" else V / NEW.name.replace("after229-dispatch-v1","after231-dispatch-v4")
CPUS = L["verifier_cpus"]
AFFINITY = f"{CPUS[0]}-{CPUS[-1]}"
SIBLINGS = [cpu + 64 for cpu in CPUS]
ADMIN = str(L["admin"])
MEMORY = (16 if EPOCH == "231" else 5) << 30
EVIDENCE = (128 if EPOCH == "231" else 64) << 20
PREVIOUS_CONFIRMATION = {
    "212": "fa8c761ab3a6aa7b0644889733ba4993b27667a202eab7216ed0e17bbba43a07",
    "231": "b2907ae95d8e7c030f1f5d4c8925fc406e3b137aa1f04aa0cd02171bf8f21d60",
    "264": "fa83d9ec4da812e0fb7f605877df1a3171da8dd7924ea355e946714b2e87f2db",
    "266": "c4412904a262be46a25e2d1eddf1ab2f8482d49236c70476264c2b68541ad454",
}[EPOCH]
CONFIRMATION_NAME = "installation.json" if PREVIOUS == STATE else "verified-installation.json"
SCOPE = "dispatch-scope.json"
CATALOG = "deployment-seal-receipt.json"
ORIGINAL_NAMES = {"verify-private.py", SCOPE, CATALOG, "SHA256SUMS", DISPATCH, COLLECTION, "installation.json"}
PREVIOUS_NAMES = (ORIGINAL_NAMES if PREVIOUS == STATE else
                  (ORIGINAL_NAMES - {COLLECTION}) | {"source-gate.py", "verified-installation.json"})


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



def earlier():
    """Use the exact predecessor actor to authenticate its original packages."""
    assert EPOCH != "231"
    path=PREVIOUS/"verify-private.py"
    checked(path, BEFORE_ACTOR)
    actor=runpy.run_path(str(path),init_globals={"EPOCH":EPOCH})
    assert actor["NEW"] == PREVIOUS and actor["STATE"] == STATE and actor["SOURCE"] == BEFORE_SOURCE
    return actor


def members(h, path, names, unused):
    if unused:
        assert {p.name for p in path.iterdir()} == names
    rows={}
    for name in sorted(names):
        member=h["reference"](path/name)
        assert checked(path/name,member["sha256"]) == member
        rows[name]=member["sha256"]
    return rows


def capture(h, unused=True):
    """Bind future immutable inputs without guessing another launch's hashes or PIDs."""
    worker=members(h,STATE,ORIGINAL_NAMES,unused)
    replaced=worker if STATE==PREVIOUS else members(h,PREVIOUS,PREVIOUS_NAMES,unused)
    assert worker["verify-private.py"]==L["actor"]
    assert replaced[CONFIRMATION_NAME]==PREVIOUS_CONFIRMATION
    registration=h["reference"](RUNTIME/"cadence-registration.json")
    watcher=h["reference"](RUNTIME/"terminal-watcher.json")
    for r in (registration,watcher):
        assert checked(Path(r["path"]),r["sha256"])==r
    proof=dict(original=worker,replaced=replaced,registration=registration,watcher=watcher)
    if EPOCH != "231":
        previous=earlier()
        if unused:previous["unused"]()
        previous["check_predecessor"](h)
        assert worker==previous["ORIGINAL_FILES"] and worker[SCOPE]==L["worker_scope"]
        assert registration["sha256"]==L["registration"] and watcher["sha256"]==L["watch"]
        assert replaced["verify-private.py"]==BEFORE_ACTOR and replaced["source-gate.py"]==GATE
        verify=h["bound"](ref(PREVIOUS/"verified-installation.json",replaced["verified-installation.json"]))
        assert verify["schema"]==f"foundation-epoch{EPOCH}-after231-dispatch-verified-installation-v1"
        assert verify["switched"] is verify["original_link_retained"] is verify["original_files_unchanged"] is True
        assert verify["unit_started_by_operator"] is verify["publication_authorized"] is verify["admission_issued"] is False
        assert verify["registration"]==registration and verify["watcher"]==watcher
        assert verify["scope"]==ref(PREVIOUS/SCOPE,replaced[SCOPE])
        assert verify["worker_scope"]==ref(STATE/SCOPE,worker[SCOPE])
        assert verify["prior_installation"]==ref(STATE/"installation.json",worker["installation.json"])
        assert verify["installation"]==ref(PREVIOUS/"installation.json",replaced["installation.json"])
        previous_install=h["bound"](verify["installation"])
        for k in ("scope","worker_scope","prior_installation","registration","watcher","prepared","seal"):
            assert verify[k]==previous_install[k]
        assert previous_install["actor"]==ref(PREVIOUS/"verify-private.py",BEFORE_ACTOR)
        assert previous_install["units"]=={DISPATCH:ref(PREVIOUS/DISPATCH,replaced[DISPATCH]),
                                           COLLECTION:ref(STATE/COLLECTION,worker[COLLECTION])}
    return proof


def width_231(h, reg, release, scope, install):
    """Reconcile the already-admitted six-CPU producer with its retained verifier."""
    read=h["bound"]
    producer_sha="42bcb6e345e688bbb8841b3bfd403149a29bc31c92b8b044163b8647069f3958"
    producer=ref(RUNTIME/("producer-release-"+producer_sha+".json"),producer_sha)
    assert reg["producer_control_release"]==producer
    assert reg["admission"]==ref(RUNTIME/"admitted/admission.json",
        "6144740da02887a3494967a48d6b120e6c6eb93523f75f89d6bbfefe32352369")
    issued=read(producer)
    assert issued["preserved_verification_scope"]==scope
    assert issued["preserved_verification_installation"]==install
    assert issued["verification_release"]==reg["dispatch_release"]
    rules=V/"horizon231-99958116-retained-producer-width-dec13-v2"/"width_contract.py"
    digest="e36c283be31f3edeec89c9de270590fe70be902aa98e79fe39bd8f202f17585b"
    assert issued["operator_hashes"][rules.name]==digest
    contract=runpy.run_path(checked(rules,digest)["path"])
    accepted={role:read(value) for role,value in issued["producer_builds"].items()}
    donors={role:read(release["native_builds"][key]) for role,key in (("native","roster"),("fleet","fleet"))}
    effective=contract["release"](producer,issued,release,accepted,donors)
    assert effective["producer_control_release"]==producer
    assert effective["roster"]==release["roster"] and effective["producer_roster"]==issued["roster"]
    assert effective["native_builds"]==release["native_builds"]
    rec=release[L["old_role"]]
    a=read(reg["admission"])
    assert a["schema"]=="jetstreamer-epoch231-adjacent-admission-v1" and a["epochs"]==[231]
    assert a["boot_id"]==issued["boot_id"]==release["boot_id"]
    for k in ("dispatch_release","producer_control_release","profile","run_root"):
        assert a[k]==reg[k]
    assert a["producer_unit"]==reg["unit"] and a["preflight"]==rec["preflight"]
    assert a["production_namespace_qualification"]==rec["production_actor_qualification"]
    assert a["publication_authorized"] is False
    assert a["admitted"] is a["actual_guard_and_owner_qualified"] is a["complete_fleet_and_century_floor_bound"] is True
    assert (a["first_slot"],a["last_slot"])==(99919375,99958116)
    quote=read(a["roster"])
    assert sorted(quote["focused_231_quote"]["candidate_cpus"])==[16,17,18,19,26,27]
    assert quote["focused_231_quote"]["preflight"]==rec["preflight"]
    assert quote["capacity"]["fits"] is True and quote["admission_issued"] is quote["candidate_held"] is False
    assert quote["capacity"]["guard_floor_bytes"]==a["minimum_free_bytes"]>0
    initial=read(a["full_roster_fit"])
    held=read(reg["guard_release_fit"])
    assert a["roster"]==initial["quote"]==held["roster"]
    assert held["invocation_id"]==reg["invocation_id"] and held["guard_plan"]==reg["guard_plan"]
    assert held["publication_authorized"] is False
    for view in (initial["fit"],held["fit"]):
        assert set(view["margins"])=={"hard_ram","live_ram","home"} and min(view["margins"].values())>=0
        assert view["held_receiver_ram_bytes"]>=0 and view["startup_memory_bytes"]==512<<20
    start=read(reg["startup_scope"])
    boot=read(reg["startup_bootstrap_proof"])
    assert start["admission"]==reg["admission"] and start["node_plan"]==held["node_plan"]==reg["node_plan"]
    assert start["production_profile"]==reg["profile"] and start["production_namespace_qualification"]==a["production_namespace_qualification"]
    assert start["mount_helper"]==rec["mount_helper"] and start["publication_authorized"] is False
    assert boot["scope_sha256"]==reg["startup_scope"]["sha256"] and boot["guarded_token"]==reg["launch_token"]
    assert boot["pid"]==reg["main_pid"] and boot["invocation"]==reg["invocation_id"]
    assert boot["private_mount_namespace"]!=start["host_mount_namespace"] and boot["root_propagation_private"] is True
    bindings=start["profile"]["file_bindings"]
    assert len(bindings)==len(boot["after"])==20
    assert bindings[:18]==read(reg["profile"])["readonly_bindings"]
    assert [r["destination"] for r in bindings[18:]]==[reg["admission"]["path"],reg["node_plan"]["path"]]
    assert {r["destination"] for r in bindings}=={r["target"] for r in boot["after"]}
    assert all(not r["optional"] and {"ro","nosuid","nodev","noexec"}<=set(r["flags"]) for r in boot["after"])


def check_231(v,h,proof):
    reg=h["bound"](proof["registration"])
    watch=h["bound"](proof["watcher"])
    scope=ref(STATE/SCOPE,proof["original"][SCOPE])
    old=h["bound"](scope)
    install=ref(STATE/"installation.json",proof["original"]["installation.json"])
    installed=h["bound"](install)
    assert proof["registration"]==ref(RUNTIME/"cadence-registration.json",L["registration"])
    assert proof["watcher"]==ref(RUNTIME/"terminal-watcher.json",L["watch"])
    assert reg["invocation_id"]==L["producer_invocation"] and watch["watcher"]["InvocationID"]==L["watcher_invocation"]
    assert (reg["main_pid"],reg["process_start_ticks"],watch["watcher"]["MainPID"])==(835932,26318912,"835982")
    assert scope["sha256"]==L["worker_scope"] and reg["dispatch_release"]["sha256"]==L["release"]
    assert reg["schema"]=="jetstreamer-historical-performance-launch-receipt-v1"
    assert reg["epoch"]==231 and reg["kind"]=="epoch231-private-hourly-checkpoint"
    assert reg["launched"] is reg["diagnostic_only"] is True and reg["canonical_epoch_publication_authorized"] is False
    assert reg["r2_mutations"] is reg["remote_mutations"] is False
    assert reg["unit"]==v["PRODUCER"]==old["producer"]==L["producer"]
    assert reg["profile"]==old["guarded_replay_profile"]==ref(RUNTIME/"profile.json",L["profile"])
    assert h["reference"](RUNTIME/"profile.json")==reg["profile"]
    assert watch["registration"]==proof["registration"] and watch["unit"]==v["WATCHER"]
    assert watch["schema"]=="foundation-epoch231-hourly-terminal-watcher-v1"
    assert watch["private_verification_installed"]==install and watch["publication_authorized"] is False
    assert watch["watcher"]["InvocationID"]!=reg["invocation_id"]
    for iid in (reg["invocation_id"],watch["watcher"]["InvocationID"]):
        assert re.fullmatch("[a-f0-9]{32}",iid)
    assert reg["main_pid"]>1 and reg["process_start_ticks"]>0 and int(watch["watcher"]["MainPID"])>1
    assert installed["scope"]==scope and installed["source_revision"]==old["actor_revision"]
    assert installed["actor"]==old["actor"]==ref(STATE/"verify-private.py",L["actor"])
    assert installed["units"]=={k:ref(STATE/k,proof["original"][k]) for k in (DISPATCH,COLLECTION)}
    assert installed["admission_issued"] is installed["publication_authorized"] is False
    assert old["schema"]=="foundation-epoch231-99958116-private-verification-scope-v1"
    assert old["actor_source"]==ORIGINAL and old["publication_authorized"] is False
    assert old["verifier_cpus"]==CPUS and old["admin_cpu"]==int(ADMIN) and old["timeout_seconds"]==L["seconds"]
    assert old["memory_bytes"]==MEMORY and old["evidence_bytes"]==EVIDENCE
    assert old["handback_unit"]==DISPATCH and old["collection_unit"]==COLLECTION
    assert old["full_positions"]==38742 and old["strict_positions"]==30675
    assert old["raw_write_range"]==[118278697028,118376056735]
    assert old["checkpoint_slots"]==[99919374,99926737,99934488,99941839,99950049,99958116]
    assert old["reader"]["sha256"]=="123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a"
    rr=reg["dispatch_release"]
    assert rr==old["roster_release"]==ref(RUNTIME/("dispatch-release-"+rr["sha256"]+".json"),rr["sha256"])
    release=h["bound"](rr)
    assert release["schema"]=="foundation-231-99958116-retained-dispatch-release-v1"
    assert release["publication_authorized"] is release["admission_issued"] is False
    assert release["native_builds"]["roster"]==old["verification_roster"]
    assert release["native_builds"]["collector"]==watch["acceptance"]
    assert release[L["old_role"]]["profile"]==reg["profile"] and release[L["old_role"]]["collector"]==watch["artifact"]
    assert release[L["old_role"]]["preflight"]==ref(RUNTIME/"production-preflight.json",
        "0278f1a124b3cb32d38dbda73b738cf2d615026f7986f011b672bd5e1971007d")
    width_231(h,reg,release,scope,install)
    return old,release


def prior(v,h,proof):
    assert capture(h)==proof
    if EPOCH!="231":return earlier()["prior"](v,h)
    old,release=check_231(v,h,proof)
    assert v["verification_roster"](release,old["actor"])==release["roster"]
    tip=v["git"]("rev-parse","origin/account-updates").decode().strip()
    v["git"]("merge-base","--is-ancestor",old["actor_revision"],tip)
    for revision in {old["actor_revision"],tip}:
        assert hashlib.sha256(v["git"]("show",revision+":"+ORIGINAL)).hexdigest()==L["actor"]
    return old,release


ALIASES_SHA = 'd34eaa5ba0fa73a0a70a58af347348ad843979246e2af28167dccc941f26c77b'
CHECKS_SHA = 'ba0dd8c7f0e83650e1bb40e84a7f6787464d32b99408190fe52588894e3d2b01'
WORKER_229 = '1ad2eb83733be157293d43445b840fe432bbc4ebbc872a47ae448293e5a8fc4e'

def public_rows(paths, compiled):
    result={k:h for k,h in compiled.items() if k not in paths}
    for name,row in paths.items():
        assert row["compiled_sha256"]==compiled[name]
        links=[(name,row["original_sha256"]), (row["compiled_copy"],row["compiled_sha256"])]
        for key,digest in links+list(row["retained"].items()):
            assert result.setdefault(key,digest)==digest
    result.update({OLD_ALIASES:OLD_ALIASES_SHA,ALIASES:ALIASES_SHA,
                   CHECKS:CHECKS_SHA,PACKAGE+"source_map.py":SOURCE_MAP})
    return result


def alias_rows(git,private):
    def doc(rev,path,digest):
        raw=git("show",rev+":"+path)
        assert hashlib.sha256(raw).hexdigest()==digest
        return json.loads(raw)
    old=doc(DONOR,OLD_ALIASES,OLD_ALIASES_SHA)["paths"]
    aliases=doc(private,ALIASES,ALIASES_SHA)
    assert aliases["schema"]=="foundation-229-99001853-controls-aliases-v1"
    assert aliases["donor"]==DONOR and aliases["restored_donor"]==RESTORED
    paths=aliases["paths"]
    # The original fleet entry was unchanged before the V4 registration correction.
    fleet="jetstreamer-r2/src/fleet.rs"
    focused="jetstreamer-r2/src/fleet/focused_foundation.rs"
    original="0e2369c89b3b77de2d211cbc834f0acc3e7d4c63eb82b46813f007082970b968"
    assert fleet not in old and len(old)==13
    old[fleet]=dict(original_sha256=original,compiled_copy=fleet,compiled_sha256=original,retained={})
    corrections={fleet:"4006d65b880b2adbf633608b98f50b51269130b146ca86dd50b9c00dbcec5eb7",
                 focused:"6e0b0b6df6cb58e6ee5dc915929283fc5c229978254e3621167347c7678e3275"}
    assert len(paths)==14 and set(paths)==set(old)
    assert paths[fleet]["compiled_sha256"]==corrections[fleet]
    changed=set()
    for name,row in paths.items():
        prior=old[name]
        assert row["original_sha256"]==prior["original_sha256"]
        assert row["donor_sha256"]==prior["compiled_sha256"] and row["donor_copy"]==prior["compiled_copy"]
        kept={**prior["retained"],prior["compiled_copy"]:prior["compiled_sha256"]}
        if name in corrections:
            kept[name[:-3]+"_launch231_v1029.rs"]=corrections[name]
        assert row["retained"]==kept
        if row["compiled_sha256"]!=row["donor_sha256"]:
            assert row["compiled_copy"]==name[:-3]+"_retained229_99001853.rs"
            changed.add(name)
        else:
            assert row["compiled_copy"]==row["donor_copy"]
    assert REGISTRY in changed and set(corrections)<=changed and len(changed)==8
    return paths


def validate_sources(gate, builds, previous, private, published, tip, actor_sha):
    git=gate["git"]
    assert all(re.fullmatch("[a-f0-9]{40}",rev) for rev in (private,published,tip))
    assert git("show","-s","--format=%P",private).decode().strip()==DONOR
    for left,right in ((private,published),(published,tip),(RESTORED,tip)):
        git("merge-base","--is-ancestor",left,right)
    paths=alias_rows(git,private)
    raw=git("show",private+":"+CHECKS)
    assert hashlib.sha256(raw).hexdigest()==CHECKS_SHA
    manifest=json.loads(raw)
    assert manifest["schema"]=="foundation229-retained-99001853-control-selectors-v1"
    assert manifest["compiled_tests_run"] is False and all(manifest[k] is True for k in manifest.keys()-set(ROLES)-{"schema","compiled_tests_run"})
    chosen={k:manifest[k] for k in ROLES}
    assert set(chosen)==set(builds)==set(previous)==set(ROLES)
    assert SELECTORS<={t["selector"] for t in chosen["native"] if not t["ignored"]}
    new_rows={};old_rows={}
    for kind in ROLES:
        row,old=builds[kind],previous[kind]
        assert row["source_revision"]==private and old["source_revision"]==DONOR
        for dest,src in ((new_rows,row),(old_rows,old)):
            for name,digest in src["source_hashes"].items():
                assert dest.setdefault(name,digest)==digest
    assert len(old_rows)==878 and len(new_rows)==885 and set(new_rows)==set(old_rows)|set(NATIVE_INPUTS+COLLECTOR_INPUTS)
    extra={name:new_rows[name] for name in NATIVE_INPUTS+COLLECTOR_INPUTS}
    assert new_rows[SOURCE]==actor_sha and new_rows[BEFORE_SOURCE]==BEFORE_ACTOR
    assert new_rows[PACKAGE+"verify_private.py"]==WORKER_229
    for owner in LANES.values():
        assert new_rows[owner["origin"]]==old_rows[owner["origin"]]==owner["actor"]
    for kind in ROLES:
        check_compiled(kind,builds[kind],previous[kind],paths,extra,chosen)
    gate["verify_rows"](old_rows,DONOR)
    gate["verify_rows"]({**new_rows,ALIASES:ALIASES_SHA,CHECKS:CHECKS_SHA,PACKAGE+"source_map.py":SOURCE_MAP},private)
    public=public_rows(paths,new_rows)
    for rev in {published,tip}:
        gate["verify_rows"](public,rev)
    return public


def previous_files(scope):
    """Bind each historical package separately, including the original E264 handoff."""
    proof=scope["predecessor"]
    assert set(proof)=={"original","replaced","registration","watcher"}
    orig,old=proof["original"],proof["replaced"]
    assert set(orig)==ORIGINAL_NAMES and set(old)==PREVIOUS_NAMES
    assert orig["verify-private.py"]==L["actor"]
    assert old[CONFIRMATION_NAME]==PREVIOUS_CONFIRMATION
    assert old["verify-private.py"]==(L["actor"] if EPOCH=="231" else BEFORE_ACTOR)
    assert scope["registration"]==proof["registration"] and scope["watcher"]==proof["watcher"]
    for name,key in (("cadence-registration.json","registration"),("terminal-watcher.json","watcher")):
        assert proof[key]["path"]==str(RUNTIME/name) and re.fullmatch("[a-f0-9]{64}",proof[key]["sha256"])
    assert scope["prior_installation"]==ref(STATE/"installation.json",orig["installation.json"])
    assert scope["worker_scope"]==ref(STATE/SCOPE,orig[SCOPE])
    assert scope["replaced_scope"]==ref(PREVIOUS/SCOPE,old[SCOPE])
    assert scope["replaced_installation"]==ref(PREVIOUS/"installation.json",old["installation.json"])
    assert orig[SCOPE]==L["worker_scope"]
    assert proof["registration"]["sha256"]==L["registration"] and proof["watcher"]["sha256"]==L["watch"]
    if EPOCH=="231":
        assert old==orig
    return proof


def validate_controls(scope, builds, release, old):
    previous_files(scope)
    assert scope["schema"]==f"foundation-epoch{EPOCH}-after229-dispatch-v1"
    assert scope["admission_issued"] is scope["publication_authorized"] is False
    assert scope["handback_unit"]==DISPATCH and scope["collection_unit"]==COLLECTION
    assert scope["previous_release"]["path"]==str(V/(DONOR_KITS+"native")/"native-roster-release.json")
    assert scope["actor"]["path"]==str(NEW/"verify-private.py")
    assert scope["worker_scope"]["path"]==str(STATE/SCOPE)
    assert scope["verifier_unit"]==UNIT and scope["verifier_cpus"]==old["verifier_cpus"]==CPUS
    assert scope["admin_cpu"]==int(ADMIN) and scope["runtime_seconds"]==L["seconds"]
    assert scope["producer"]==L["producer"]==old["producer"] and scope["reader"]==old["reader"]
    assert scope["guarded_replay_profile"]==old["guarded_replay_profile"]==ref(RUNTIME/"profile.json",L["profile"])
    assert release["schema"]=="foundation-private-verification-roster-release-v1"
    assert release["producer_admitted"] is release["publication_authorized"] is False
    assert release["build"]==scope["native"] and release["roster"]==builds["native"]["artifact"]
    assert scope["roster_release"]["path"]==str(V/(KIT+"native")/"native-roster-release.json")
    assert set(scope["previous"])==set(builds)==set(ROLES)
    assert len({build["invocation_id"] for build in builds.values()})==3
    for name,build in builds.items():
        assert scope["previous"][name]["path"]==str(V/(DONOR_KITS+name)/"accepted-build.json")
        assert scope[name]["path"]==str(V/(KIT+name)/"accepted-build.json")
        assert build["source_revision"]==release["source_revision"]==scope["private"]
        assert build["tests_passed"] is True and build["publication_authorized"] is False
        assert re.fullmatch("[a-f0-9]{32}",build["invocation_id"]) and build["pid1_success"].startswith("s=")
    lib="libhorizon_singleton211_launch.d"
    assert builds["native"]["per_depfile_source_hashes"][lib]==builds["fleet"]["per_depfile_source_hashes"][lib]


def qualify(v,h,scope,gate):
    proof=previous_files(scope)
    old,initial_release=prior(v,h,proof)
    assert initial_release["boot_id"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    builds={k:h["bound"](scope[k]) for k in ROLES}
    release=h["bound"](scope["roster_release"])
    validate_controls(scope,builds,release,old)
    previous={k:h["bound"](scope["previous"][k]) for k in ROLES}
    roster=h["bound"](scope["previous_release"])
    assert roster["source_revision"]==DONOR and roster["build"]==scope["previous"]["native"]
    if EPOCH=="231":
        assert {k:scope["previous"][k] for k in ROLES}=={
            k:initial_release["native_builds"]["roster" if k=="native" else k] for k in ROLES}
    else:
        last=h["bound"](scope["replaced_scope"])
        assert all(last[k]==scope["previous"][k] for k in ROLES)
        assert last["roster_release"]==scope["previous_release"]
    tip=v["git"]("rev-parse","origin/account-updates").decode().strip()
    validate_sources(gate,builds,previous,scope["private"],scope["published"],tip,scope["actor"]["sha256"])
    for build in builds.values():
        assert build["artifact"]==h["reference"](build["artifact"]["path"])
    return release["roster"],old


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
                       hashlib.sha256(target.read_bytes()).hexdigest(), expected)
    final = link.lstat()
    assert os.path.samestat(initial, final) and initial.st_ctime_ns == final.st_ctime_ns
    after = target.lstat()
    assert os.path.samestat(meta, after) and meta.st_ctime_ns == after.st_ctime_ns
    assert os.path.samestat(parent, directory.lstat())
    assert os.path.samestat(meta, link.stat())


def validate_unit_link(link, target, entry, declared, resolved, meta, fragment_meta, actual, expected):
    assert link.parent == Path("/run/systemd/system") and link.name == target.name
    assert stat.S_ISLNK(entry.st_mode) and stat.S_IMODE(entry.st_mode) == 0o777
    assert (entry.st_uid, entry.st_gid, entry.st_nlink) == (0, 0, 1)
    assert declared == str(target) and resolved == target
    assert stat.S_ISREG(meta.st_mode) and stat.S_IMODE(meta.st_mode) == 0o444
    assert (meta.st_uid, meta.st_gid, meta.st_nlink) == (0, 0, 1)
    assert os.path.samestat(meta, fragment_meta) and actual == expected


def projected_controller(v,census):
    rows=census["checkpoint_227_controllers"]
    if rows and rows[0]["Id"]=="qa-227-checkpoint-98257605-retained-controller-v1.service":
        support=Path("/var/lib/jetstreamer/horizon227-98257605-verifier-projection-v1/verification-controller.py")
        checked(support,"9d7e2709f1a5a677e6125cb49383be12e0767b0dd34ee0d21bd599523a71b9ae")
        return runpy.run_path(str(support))["projected"](census)
    return v["projected_controller"](census)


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
    assert result["schema"]==f"foundation-epoch{EPOCH}-after229-dispatch-installation-v1"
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
    if EPOCH=="231":
        census,owner_snapshot,identity=payload
        assert v["project_registered_controller"](census)==(owner_snapshot,identity)
    else:
        census=payload
        owner_snapshot,identity=projected_controller(v,census)
    assert owner_snapshot["capacity"]==census["capacity"] and owner_snapshot["periodic_guards"]==census["periodic_guards"]
    return census,owner_snapshot,identity


def dispatch(digest):
    v = original()
    h = v["helper"]()
    scope_ref = ref(NEW / "dispatch-scope.json", digest)
    scope = h["bound"](scope_ref)
    actor = h["reference"](Path(__file__).resolve())
    assert actor == scope["actor"] and Path(actor["path"]) == NEW / "verify-private.py"
    gate = checked(NEW / "source-gate.py", GATE)
    roster_bin, old = qualify(v, h, scope, runpy.run_path(gate["path"]))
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
    with v["admission_census"](h, roster_bin) as (reply, payload):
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


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] != "dispatch" or not re.fullmatch("[0-9a-f]{64}", sys.argv[2]):
        raise SystemExit("expected dispatch SCOPE_SHA256 with assertions enabled")
    print(json.dumps(dispatch(sys.argv[2]),sort_keys=True))
