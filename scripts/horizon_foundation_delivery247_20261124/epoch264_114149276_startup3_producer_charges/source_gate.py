"""Verify each compiled byte against its private build and published representation."""
from pathlib import Path
import hashlib
import re
import subprocess

BASE = "54949a8a15f9fcee45e09a246a62f35916f10f15"
REPO = "/home/ubuntu/workspace/jetstreamer"
N = "tools/singleton211-launch/src/native262/foundation_roster"
CANONICAL = (N+".rs", N+"/disk230.rs", N+"/focused.rs", N+"/verification_handoff.rs",
             "jetstreamer-r2/src/fleet/focused_foundation.rs")
SUPPLEMENTS = {name: name[:-3]+"_startup264_v3.rs" for name in CANONICAL}
C = "tools/horizon266-overlap-compare/src/"
ROOTS = {C+k for k in ("main_retained230_next.rs","terminal_retained230_next.rs",
                      "terminal/hourly_retained230_next.rs","terminal/hourly230_99698428.rs")}
ACTOR = "scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/verify_private.py"


SUPPLEMENTS.update({'tools/horizon266-overlap-compare/src/main_retained230_next.rs': 'tools/horizon266-overlap-compare/src/main_retained230_next_startup264_v3.rs', 'tools/horizon266-overlap-compare/src/terminal_retained230_next.rs': 'tools/horizon266-overlap-compare/src/terminal_retained230_next_startup264_v3.rs', 'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs': 'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next_startup264_v3.rs'})

def git(*args, stdin=None):
    return subprocess.check_output(["git","-c","safe.directory="+REPO,"-C",REPO,*args],input=stdin,timeout=60)


def verify_rows(rows, revision, call=git):
    assert rows and re.fullmatch("[a-f0-9]{40}",revision)
    # Batches keep the Python controller far below its 512 MiB limit.
    names = sorted(rows)
    assert all(re.fullmatch(r"[a-zA-Z0-9_./+-]+",p) and not p.startswith(("/", "-")) and ".." not in p.split("/")
               and re.fullmatch("[a-f0-9]{64}",rows[p]) for p in names)
    for start in range(0,len(names),32):
        paths=names[start:start+32]
        out=call("cat-file","--batch",stdin="".join(revision+":"+n+"\n" for n in paths).encode())
        index=0
        for name in paths:
            end=out.index(b"\n",index)
            oid,kind,n=out[index:end].split()
            assert kind==b"blob" and len(oid)==40
            index=end+1
            body=out[index:index+int(n)]
            assert hashlib.sha256(body).hexdigest()==rows[name],(revision,name)
            index+=len(body)
            assert out[index:index+1]==b"\n"
            index+=1
        assert index==len(out)


# A single new private blob. The restored alias coexists with both previous generations.
F = N + "/focused.rs"
PRIVATE = "5a69ae127541567f81aa8a94d69ead1d8c061b3b"
PARENT = "5df6680d5786cde8c283dff07c9ba7d747be4524"
RESTORED = "bd06797272ef805ff0a6727cd7938a51508a0f5e"
BASELINE = "199a5c6fd5a4c69308d17cc7c7adf9d039f4baaa"
F_ALIAS = N + "/focused_startup264_charges_v1.rs"
F_OLD = "c90c13676d09c32c6f4221256fa3abb0fb8a7f0127c1e15089ea576089064466"
F_NEW = "909548a5142626088ef1cbfcd5f1034408204bbe9fbf2752e04b67ed2288b6fb"
LEDGER = "scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3_producer_charges/charge-relocations.json"
LEDGER_SHA = "8c1c85e777e867a2ad3b152039364c692f086b21c29b8a0e6c6cb1847b80c138"
PREVIOUS = {
    "roster": "d362045c8cbab5764f6428e084d32873528ae8293a2933e2d42b1c10049e9f2c",
    "fleet": "d05782ba619d453ed56fcd9e5c4bbc1f3727a29825ce851786c46a5834196d8c",
}
COLLECTOR = "1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33"
VERIFIER = "5107fd6a5989a6b72b4e3cfc44161723586b6fc1e456156d17e0304c301dc96e"
INSTALL = "fa4164a1bdf93c3067a0766ca79ab103057f31cb86aa35c9142a5e426ae68eb5"
CHARGE_TESTS = (
    "native262::foundation_roster::focused::tests::startup264_control_memory_matches_the_exact_launch_and_retry",
    "native262::foundation_roster::focused::tests::startup264_terminal_requires_actual_producer_drain_and_preserves_retry",
)
V = "/var/lib/jetstreamer/"
DONOR = V + "horizon230-99698428-dispatch-controls-v1014-dec12-v1-"
CURRENT = V + "horizon264-114149276-memory-controls-v1015-dec12-v1-"


def passed(value):
    if isinstance(value, dict):
        value=list(value.values())
    if isinstance(value, list):
        return set().union(*(passed(x) for x in value))
    if not isinstance(value, str):
        return set()
    return {m[1] for line in value.splitlines() if (m:=re.fullmatch(r"test (\S+) \.\.\. ok",line))}


def delta(label, old, build):
    assert label in PREVIOUS and old["source_revision"] == PARENT and build["source_revision"] == PRIVATE
    assert old["tests_passed"] is build["tests_passed"] is True
    assert old["publication_authorized"] is build["publication_authorized"] is False
    prior=old["per_depfile_source_hashes"]
    expected={k:dict(v) for k,v in prior.items()}
    assert prior["libhorizon_singleton211_launch.d"][F] == F_OLD
    assert old["source_hashes"][F]==F_OLD
    for group in expected.values():
        if F in group:
            assert group[F]==F_OLD
            group[F]=F_NEW
    assert build["per_depfile_source_hashes"] == expected
    assert build["source_hashes"] == old["source_hashes"]|{F:F_NEW}
    assert build["source_hashes"] == {k:v for row in expected.values() for k,v in row.items()}
    required=set(CHARGE_TESTS) if label=="roster" else set()
    tests=build["additional_exact_tests"]
    assert tests.keys()==old["additional_exact_tests"].keys()|required
    assert len(tests)==(166 if label=="roster" else 62)
    assert passed(old)|required <= passed(build)
    for name,result in tests.items():
        assert "test "+name+" ... ok" in result.splitlines()
        assert "1 passed; 0 failed; 0 ignored" in result


def check_receipt(label, receipt, build, bound):
    if label=="collector":
        assert receipt["sha256"]==COLLECTOR
        assert build["source_revision"]=="af822499d0b938a3631be6de889aa9202b0f2d95"
        return
    kind="native" if label=="roster" else "fleet"
    assert receipt["path"]==CURRENT+kind+"/accepted-build.json"
    old=bound(dict(path=DONOR+kind+"/accepted-build.json",sha256=PREVIOUS[label]))
    delta(label,old,build)


def charge_source(published,tip,call=git):
    assert call("rev-parse",PRIVATE+"^").decode().strip()==PARENT
    assert call("show","-s","--format=%P",RESTORED).decode().split()==[BASELINE,PRIVATE]
    assert call("diff","--name-status",PARENT,PRIVATE).decode().splitlines()==["M\t"+F]
    assert set(call("diff","--name-status",BASELINE,RESTORED).decode().splitlines())=={"A\t"+F_ALIAS,"A\t"+LEDGER}
    call("merge-base","--is-ancestor",RESTORED,published)
    pins={F_ALIAS:F_NEW, SUPPLEMENTS[F]:F_OLD, LEDGER:LEDGER_SHA}
    # Preserve the historical shared names and all V3 and joint copies.
    aliases=set(CANONICAL)|set(SUPPLEMENTS.values())|{N+"_joint230_dispatch_v1.rs",N+"/verification_handoff_joint230_dispatch_v1.rs"}
    for name in aliases:
        digest=hashlib.sha256(call("show",BASELINE+":"+name)).hexdigest()
        assert pins.setdefault(name,digest)==digest
    for rev in {RESTORED,published,tip}:
        verify_rows(pins,rev,call)


def verify(label, build, published, tip, call=git):
    private=build["source_revision"]
    rows=build["source_hashes"]
    for lower,higher in ((BASE,private),(private,published),(published,tip)):
        call("merge-base","--is-ancestor",lower,higher)
    if label=="collector":
        assert ROOTS <= rows.keys() and not set(CANONICAL)&rows.keys()
    else:
        assert label in ("roster","fleet") and ACTOR in rows
        assert N+"/retained230_99698428.rs" in rows
        assert all(p in rows for p in CANONICAL[:4])
        if label=="fleet":
            assert CANONICAL[-1] in rows
    verify_rows(rows,private,call)
    mapping=dict(SUPPLEMENTS)
    if label in ('roster','fleet'):
        assert private==PRIVATE and rows[F]==F_NEW
        charge_source(published,tip,call)
        mapping[F]=F_ALIAS
        mapping[N+'.rs']=N+'_joint230_dispatch_v1.rs'
        mapping[N+'/verification_handoff.rs']=N+'/verification_handoff_joint230_dispatch_v1.rs'
    relocated={mapping.get(k,k):v for k,v in rows.items()}
    assert len(relocated)==len(rows)
    for name in CANONICAL:
        if name in rows:
            relocated[name]=hashlib.sha256(call("show",BASE+":"+name)).hexdigest()
    for revision in {published,tip}:
        verify_rows(relocated,revision,call)
    return private


def verify_pair(receipts, ref, bound):
    native=bound(receipts["roster"])
    fleet=bound(receipts["fleet"])
    lib="libhorizon_singleton211_launch.d"
    assert native["per_depfile_source_hashes"][lib]==fleet["per_depfile_source_hashes"][lib]
    assert native["invocation_id"]!=fleet["invocation_id"]
    release=ref(CURRENT+"native/native-roster-release.json")
    assert bound(release)==dict(schema="foundation-private-verification-roster-release-v1",build=receipts["roster"],
        roster=native["artifact"],source_revision=PRIVATE,producer_admitted=False,publication_authorized=False)
    registry=ref(CURRENT+"fleet/native-registry-tests.json")
    assert fleet["native_registry_test_prerequisite"]==registry
    donor=bound(dict(path=DONOR+"fleet/accepted-build.json",sha256=PREVIOUS["fleet"]))
    previous=bound(donor["native_registry_test_prerequisite"])
    selected=previous["selectors"]+list(CHARGE_TESTS)
    assert len(selected)==len(set(selected))==127 and set(selected)<=native["additional_exact_tests"].keys()
    assert bound(registry)==dict(schema=previous["schema"],source_revision=PRIVATE,native_source_revision=PRIVATE,
        native_acceptance=receipts["roster"],native_launch=native["launch"],native_release=release,
        selectors=selected,compiled_input_count=323,fleet_test_execution_claimed=False)
