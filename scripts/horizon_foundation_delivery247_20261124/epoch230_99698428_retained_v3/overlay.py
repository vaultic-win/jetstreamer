"""Build a deterministic private E230 overlay of the accepted CPU-corrected source.

The slices below refer strictly to the pinned 89edde92 tree. We only insert arms.
The public descendant restores the five original paths and retains all five new
bodies byte-for-byte at sibling paths, including unchanged CPU-corrected disk230.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
H=HERE.relative_to(TREE).as_posix()+"/"


def module(name):
    return SimpleNamespace(**runpy.run_path(str(HERE/name)))


G,E,R = map(module,("source_gate.py","edit_base.py","render_profile.py"))
P=R.P
N,D,F,V,L=G.CANONICAL
C=G.C
DONOR=P.X.BUILD
PRIOR=P.N.CHANGED | P.X.CHANGED
COPIED={
    C+"main_retained266_next.rs":C+"main_retained230_next.rs",
    C+"terminal_retained266_next.rs":C+"terminal_retained230_next.rs",
    C+"terminal/hourly_retained266_next.rs":C+"terminal/hourly_retained230_next.rs",
}
NATIVE=G.N+"/retained230_99698428.rs"
SEMANTICS=C+"terminal/hourly230_99698428.rs"
SELECTORS=H+"control-selectors.json"
assert DONOR=="89edde9223b8ed44ae03bbde8abeebc907d99fcf" and set(PRIOR)==set(G.CANONICAL)
assert G.ROOTS==set(COPIED.values())|{SEMANTICS}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(text,key,new):
    assert text.count(key)==1,key
    return text.replace(key,new)


def shifted(text):
    return (E.new(text).replace("32-37,46-47,96-101,110-111","38-45,102-109")
        .replace("32-37,46-47","38-45").replace("guard_cpu: 46","guard_cpu: 44")
        .replace("terminal_cpu: 47","terminal_cpu: 45").replace('"47,111"','"45,109"')
        .replace('"47"','"45"').replace("32-33","38-39").replace("96-97","102-103")
        .replace("288 << 30","384 << 30").replace(", 46, 47,",", 44, 45,"))


def add(lines,start,end,convert=shifted):
    source="".join(lines[start-1:end])
    assert "99689371" in source or "91677935" in source, (start,end)
    projected=convert(source)
    assert projected!=source
    lines[end-1]+=projected


def add_entry(lines,line,key,separator):
    old=lines[line-1]
    lines[line-1]=replace_once(old,key,key+separator+E.new(key))


def fleet_branch(text):
    insertion=E.span(shifted(text)).replace("DISK_99681184_230","DISK_99689371_RETRY_230")
    return (insertion.replace("99_681_184","99_689_371").replace("117_377_034_019u64","117_404_387_187u64")
        .replace("== 653","== 662").replace('&& predecessor["unit"]',
          '''&& predecessor["invocation_id"] == "721f54b9866d4322bd4a0555b10ba887"
            && drain["verifier_invocation"] == "f5f31215664b4961afed22c28202f677"
            && completion["overlap_positions"] == 15540
            && completion["full_poh"] == profile["predecessor_full_poh"]
            && profile["producer_ram_bytes"] == 192_u64 << 30
            && profile["runtime_maximum_seconds"] == 28800
            && profile["strict_overlap_required"]["raw_write_end_exclusive"] == 117_404_387_187u64
            && profile["strict_overlap_required"]["raw_write_start"] == 117_325_814_527u64
            && profile["required_strict_scope"]["raw_write_translation"] == false
            && profile["required_strict_scope"]["all_record_fields_required"] == true
            && predecessor["unit"]'''))


def handoff_test(text):
    return (text.replace("212_91677935","230_99698428").replace("212-91677935","230-99698428")
        .replace("212_91677935","230_99698428").replace("212-","230-").replace("retained212","retained230")
        .replace("v1","v2").replace('replace("v2.", "v2.")','replace("v2.", "v1.")')
        .replace('replace("91677935", "91671049")','replace("99698428", "99689371")')
        .replace("20-21","38-39").replace("84-85","102-103").replace('"25"','"45"').replace('"25,89"','"45,109"')
        .replace("2400","1800").replace("3600","4350"))


def canonical(name):
    raw=P.D.git("show",DONOR+":"+name)
    assert digest(raw)==PRIOR[name]
    lines=raw.decode().splitlines(keepends=True)
    if name==N:
        for begin,end in ((137,137),(2386,2386),(5524,5527),(6927,6928),(7896,7896)):
            add(lines,begin,end)
        for line,field,sep in ((2480,"GUARD",", "),(6894,"UNIT",", "),(7306,"FLAG"," | "),(7761,"FLAG"," | ")):
            add_entry(lines,line,"retained230_99689371_retry::"+field,sep)
    elif name==F:
        for begin,end in ((604,609),(1839,1845),(3431,3431),(4635,4636),(4707,4708),(8633,8635),(9393,9395)):
            add(lines,begin,end)
        for line in (4737,6460):
            add_entry(lines,line,"retained230_99689371_retry::UNIT",", ")
    elif name==V:
        add(lines,432,446)
        add(lines,995,1024,handoff_test)
    elif name==L:
        for begin,end in ((199,205),(2862,2865),(3065,3066),(3194,3194),(3587,3592),(5966,5966),(6076,6077)):
            add(lines,begin,end)
        add_entry(lines,3666,"retained_99689371_retry_profile"," || ")
        add_entry(lines,3720,"DISK_99689371_RETRY_230_UNIT",", ")
        add(lines,6551,6578,fleet_branch)
        add(lines,6966,6966)
        add(lines,7851,7872,fleet_branch)
    else:
        assert name==D
    return "".join(lines)


def hourly_scope(text):
    chain=json.loads((HERE/"checkpoint-chain.json").read_text())
    assert len(chain)==4 and chain[3]["slot"]==99689371
    row=chain[3]
    message=("historical checkpoint slot={slot} bank_hash={bank_hash} accounts_hash={accounts_hash} "
        "last_blockhash={last_blockhash} capitalization={capitalization} transactions={transaction_count} "
        "tick_height={tick_height} complete=true writes={write_count} next_write_version={next_write_version}").format(**row)
    result=replace_once(shifted(text),'")],\n','"), (99_689_371, "'+message+'")],\n')
    return replace_once(result,"..EPOCH230_99681184_RETAINED_DISK","..EPOCH230_99689371_RETRY_RETAINED_DISK")


def hourly_test(text):
    result=E.span(shifted(text))
    return replace_once(result,"assert_eq!(scope.intermediate.len(), 2);",'''assert_eq!(scope.intermediate.len(), 3);
        let prior=&EPOCH230_99689371_RETRY_RETAINED_DISK;
        assert_eq!(&scope.intermediate[..2], prior.intermediate);
        assert_eq!(scope.intermediate[2].0, prior.last);
        assert!(scope.intermediate[2].1.ends_with("writes=662 next_write_version=117404387187"));
        assert!(authorize_manifest(scope, &fixture_manifest(prior)).is_err());''')


def copied(name):
    raw=P.D.git("show",DONOR+":"+name).decode()
    # The active collector is an additive descendant of retained212 + fifth229.
    assert "115161723" in raw and "91677935" in raw
    lines=raw.splitlines(keepends=True)
    if name==C+"main_retained266_next.rs":
        for n in (535,546,557,568,579,590):
            add(lines,n,n)
        return replace_once("".join(lines),'path = "terminal_retained266_next.rs"','path = "terminal_retained230_next.rs"')
    if name==C+"terminal_retained266_next.rs":
        add(lines,30,30)
        add(lines,1290,1292)
        return replace_once("".join(lines),'path = "terminal/hourly_retained266_next.rs"','path = "terminal/hourly_retained230_next.rs"')
    add(lines,37,38)
    add(lines,1256,1286,hourly_scope)
    for n in (2861,3046,4095):
        add_entry(lines,n,"EPOCH230_99689371_RETRY_RETAINED_DISK.unit",", ")
    add(lines,4763,4780,hourly_test)
    return "".join(lines)


MARKERS = ("__PROFILE_SHA__", "__PREFLIGHT_SHA__", "__EXTENT_SHA__", "__STARTUP_SHA__")
FILES = ("profile.json", "preflight.json", "recorded-extent.json")
PYTHON = ("disk_startup.py","launch.py","prepare_deployment.py","verify_private.py")
MAX_COMMAND_TIME = 240
OVERLAY = H+"emitted230.json"
RESTORATION = H+"source-relocations.json"
E229 = "scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675/"
E229_SELECTORS = E229+"prepared/control-selectors.json"
E229_MANIFEST = E229+"prepared/sixth-render.json"
E229_FILES = {E229+"verify_private.py",G.N+"/sixth229_98994104.rs",G.N+"/strict229_sixth.rs",
              C+"terminal/causal229_sixth_poh.rs",C+"terminal/hourly229_sixth_causal.rs",
              C+"terminal/hourly229_98994104_sixth.rs",C+"terminal/sixth-terminal-policy-fixture.json",E229_SELECTORS,E229_MANIFEST}
E229_FILES|={E229+n+".py" for n in ("disk_layout","project_controller","disk_startup","launch",
    "strict_prefix","first_progress","stage_deployment","verify_private","install_verification","prepare_verification","seal_dispatch")}
E229_FILES|={E229+"prepared/"+n+".json" for n in ("profile","preflight","runtime-deployment-plan","assets-deployment-plan")}


E264=E229.split("epoch229_98994104_")[0]+"epoch264_114149276_production484/"
E264_SELECTORS=E264+"prepared/control-selectors.json"
E264_MANIFEST=E264+"prepared/e264-render.json"
E264_NATIVE=G.N+"/retained264_114149276_retry.rs"
E264_POH=C+"terminal/hourly264_114149276_retry.rs"
E264_ACTOR=E264+"verify_private.py"
E264_STATE="/var/lib/jetstreamer/horizon264-114149276-retained-disk-v2/"
E264_FILES={E264_NATIVE,E264_POH,E264_MANIFEST,E264_SELECTORS,E264_ACTOR}
E264_FILES|={E264+n+".py" for n in ("disk_startup","launch","prepare_deployment")}
E264_FILES|={E264+"prepared/"+n+".json" for n in ("profile","preflight","recorded-extent","production-slot-ranges")}
MODIFIED=(set(G.CANONICAL)-{D})|set(COPIED.values())

E266=E229.split("epoch229_98994104_")[0]+"epoch266_115161723_joint/"
E266_ORIGINAL=E266.removesuffix("joint/")+"retained/verify_private.py"
E266_ACTOR=E266+"dispatch.py"
E266_SELECTORS=E266+"control-selectors.json"
E266_MANIFEST=E266+"emitted266.json"
E266_GENERATOR=E266+"overlay.py"
E266_TEMPLATES=(E266+"joint.rs.in",E266+"joint-test.rs.in")
E266_TEST="native262::foundation_roster::verification_handoff::tests::retained266_joint_dispatch_preserves_original_worker_and_collect"


def templates():
    bodies={name:canonical(name) for name in G.CANONICAL}
    bodies.update({target:copied(source) for source,target in COPIED.items()})
    bodies[NATIVE]=(HERE/"retained230_99698428.rs.in").read_text()
    bodies[SEMANTICS]=(HERE/"hourly230_99698428.rs.in").read_text()
    bodies.update({H+name:(HERE/(name+".in")).read_text() for name in PYTHON})
    guard=digest((HERE/"source_gate.py").read_bytes())
    assert all(guard in bodies[H+n] for n in ("launch.py","verify_private.py"))
    assert digest((HERE/"epoch-hashes.txt").read_bytes())==E.NEXT_CHECKPOINTS
    assert digest(bodies[D].encode())==PRIOR[D]
    assert G.ACTOR in bodies[V]
    all_text="\n".join(bodies.values())
    assert set(re.findall(r"__[A-Z]+_SHA__",all_text))==set(MARKERS)
    selectors=json.loads((TREE/SELECTORS).read_text())
    for suite,rows in module("seal_dispatch.py").REQUIRED_TESTS.items():
        recorded=selectors["native" if suite=="roster" else suite]
        assert [r["selector"] for r in recorded]==list(rows)
        for row in recorded:
            name=row["selector"].rsplit("::",1)[-1]
            subjects=[text for text in bodies.values() if "fn "+name+"(" in text]
            [text]=subjects
            attrs=text.split("fn "+name+"(")[0].rsplit("#[test]",1)[1]
            assert ("#[ignore" in attrs)==row["ignored"] and len(attrs)<200
    return bodies


def pins(refs):
    assert set(refs)==set(FILES)
    result={}
    for key,name in zip(MARKERS,FILES):
        entry=refs[name]
        assert set(entry)=={"path","sha256"} and entry["path"]==str(R.STATE/name)
        assert re.fullmatch("[a-f0-9]{64}",entry["sha256"]) and int(entry["sha256"],16)>0
        result[key]=entry["sha256"]
    assert len(set(result.values()))==3
    return result


def materialize(refs):
    strings=templates()
    markers=pins(refs)
    startup=strings[H+"disk_startup.py"]
    assert set(re.findall(r"__[A-Z]+_SHA__",startup))=={MARKERS[0]}
    markers[MARKERS[-1]]=digest(startup.replace(MARKERS[0],markers[MARKERS[0]]).encode())
    result={}
    for name,text in strings.items():
        for key,value in markers.items():
            text=text.replace(key,value)
        assert not re.search(r"__[A-Z]+_SHA__",text)
        if name.endswith(".py"):
            ast.parse(text)
        result[name]=text.encode()
    assert digest(result[H+"disk_startup.py"])==markers[MARKERS[-1]]
    return result


def tree_git(*args):
    import subprocess
    return subprocess.check_output(["git","-c","safe.directory="+str(TREE),"-C",str(TREE),*args],timeout=60)


def full(value):
    assert re.fullmatch("[0-9a-f]{40}",value)
    assert tree_git("rev-parse",value+"^{commit}").decode().strip()==value
    return value


def anchor():
    assert __debug__ and os.geteuid()==1000 and TREE.is_relative_to(P.HOME)
    assert TREE!=Path(G.REPO) and TREE.resolve(strict=True)==TREE
    assert tree_git("rev-parse","--abbrev-ref","HEAD")==b"HEAD\n"
    assert not tree_git("status","--porcelain","--untracked-files=all")
    head=full(tree_git("rev-parse","HEAD").decode().strip())
    for required in (G.BASE,DONOR,P.INTEGRATION):
        tree_git("merge-base","--is-ancestor",required,head)
    for name in ("overlay.py","render_profile.py","control-selectors.json"):
        assert tree_git("show",head+":"+H+name)==(HERE/name).read_bytes()
    return head


def unchanged(head):
    for name,sibling in G.SUPPLEMENTS.items():
        assert tree_git("show",head+":"+name)==tree_git("show",G.BASE+":"+name)
        assert not (TREE/sibling).exists() and not (TREE/sibling).is_symlink()


def write_fresh(updates, replacing):
    # One-use detached tree only. Read every precondition before writing any file.
    for name in updates:
        path=TREE/name
        assert path.parent.resolve(strict=True)==path.parent and not path.is_symlink()
        assert path.exists()==(name in replacing),name
        if path.exists():
            assert path.lstat().st_nlink==1 and path.is_file()
            assert path.read_bytes()==tree_git("show","HEAD:"+name)
    for name,body in sorted(updates.items()):
        path=TREE/name
        mode="wb" if name in replacing else "xb"
        with path.open(mode) as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        assert path.read_bytes()==body


def emit(args):
    import subprocess
    head=anchor()
    unchanged(head)
    assert not (TREE/OVERLAY).exists() and not (TREE/RESTORATION).exists()
    negative,eof=R.pin(P.NEG,args.negative_sha),R.pin(P.EOF,args.eof_sha)
    assert negative["sha256"]!=eof["sha256"]
    # Root reads the two private drains and emits only the three metadata references.
    # All Git working files are created by the checkout owner.
    refs=json.loads(subprocess.check_output(["sudo","-n","/usr/bin/python3","-IB",str(HERE/"render_profile.py"),
        args.negative_sha,args.eof_sha,str(args.stage)],timeout=MAX_COMMAND_TIME))
    changes=materialize(refs)
    proof=dict(schema="foundation-230-99698428-private-source-v1",generator_revision=head,
        cpu_donor=DONOR,profiles=refs,negative=negative,eof=eof,selector_sha=digest((TREE/SELECTORS).read_bytes()),
        generated={name:digest(raw) for name,raw in changes.items()},production_admitted=False,publication_authorized=False)
    write_fresh(changes|{OVERLAY:R.encode(proof)},set(G.CANONICAL))
    return dict(proof=OVERLAY,sha256=digest(R.encode(proof)),stage=str(args.stage),generated=sorted(changes))


def delta(lower,higher):
    tree_git("merge-base","--is-ancestor",lower,higher)
    changes={}
    for line in tree_git("diff","--name-status","--no-renames",lower,higher).decode().splitlines():
        status,path=line.split("\t")
        assert status in ("A","M"),line
        changes[path]=status
    return changes


def emitted(rev):
    report=json.loads(tree_git("show",rev+":"+OVERLAY))
    base=full(report["generator_revision"])
    assert report["schema"]=="foundation-230-99698428-private-source-v1" and report["cpu_donor"]==DONOR
    assert report["publication_authorized"] is report["production_admitted"] is False
    assert report["selector_sha"]==digest((TREE/SELECTORS).read_bytes())
    for name,phase in (("negative",P.NEG),("eof",P.EOF)):
        assert report[name]==R.pin(phase,report[name]["sha256"])
    assert report["negative"]["sha256"]!=report["eof"]["sha256"]
    bodies=materialize(report["profiles"])
    assert report["generated"]=={name:digest(raw) for name,raw in bodies.items()}
    expected={name:"M" if name in G.CANONICAL else "A" for name in bodies}
    assert delta(base,rev)==expected|{OVERLAY:"A"}
    G.verify_rows(report["generated"],rev)
    return report


def before_retry(rev,build,with_229):
    old=emitted(rev)
    changes=delta(rev,build)
    if with_229:
        altered={k for k,s in changes.items() if s=="M"}
        added={k for k,s in changes.items() if s=="A"}
        assert altered==MODIFIED,altered
        assert E229_FILES==added, E229_FILES^added
        tree_git("merge-base","--is-ancestor","60416b713c724c74f01073a4f4663970e3bb4cf0",rev)
        sixth=json.loads(tree_git("show",build+":"+E229_MANIFEST))
        assert sixth["schema"]=="foundation-229-98989675-sixth-render-v1"
        assert sixth["revision_before_sixth"]==rev and sixth["control_ancestor"]==DONOR
        assert sixth["source_gate_sha256"]==digest((HERE/"source_gate.py").read_bytes())
        assert set(sixth["modified"])==altered and set(sixth["generated"])==set(changes)-{E229_MANIFEST}
        G.verify_rows(sixth["modified"],rev)
        G.verify_rows(sixth["generated"],build)
    else:
        assert rev==build and not changes
    return old


E264_CPUS=[*range(28,36),*range(92,100)]
E264_BUDGET=(484<<30)+(10<<30)+(128<<20)


E264_DENIAL="6736057a55072f9c43b99f20de6724bc1dc83892866cec7e88008fd88a5abdc0"
E264_FAILED_EOF="1138a9797ccd6ecce20c2ee6ec0a003b0867dc6589cdd07952a224c311874b8c"


def retry_fixture(ref,phase):
    assert phase in ("workerless","worker-eof")
    generation="v3" if phase=="workerless" else "v4"
    directory=f"/var/lib/jetstreamer/horizon264-114149276-retained-{phase}-dec12-{generation}/"
    assert set(ref)=={"path","sha256"} and ref["path"]==directory+"verified-drain.json"
    assert re.fullmatch("[a-f0-9]{64}",ref["sha256"]) and int(ref["sha256"],16)>0
    if phase=="workerless":
        assert ref["sha256"]==E264_DENIAL
    else:
        assert ref["sha256"] not in (E264_DENIAL,E264_FAILED_EOF)


def check_retry_manifest(metadata,middle,changes):
    assert metadata["schema"]=="foundation-264-114149276-retry-render-v1"
    assert metadata["revision_before_retry"]==middle and metadata["control_ancestor"]==DONOR
    assert metadata["source_gate_sha256"]==digest((HERE/"source_gate.py").read_bytes())
    assert metadata["compiled_tests_run"] is metadata["producer_admitted"] is metadata["publication_authorized"] is False
    assert metadata["sampled_tree_bytes"]==484<<30 and metadata["home_bytes"]==E264_BUDGET
    assert metadata["exclusive_cpus"]==E264_CPUS
    assert changes=={name:"M" for name in MODIFIED}|{name:"A" for name in E264_FILES}
    assert set(metadata["modified"])==MODIFIED and set(metadata["generated"])==set(changes)-{E264_MANIFEST}
    for key in ("profile","preflight"):
        expected=metadata["generated"][E264+"prepared/"+key+".json"]
        assert metadata[key]==dict(path=E264_STATE+key+".json",sha256=expected)
    retry_fixture(metadata["negative"],"workerless")
    retry_fixture(metadata["copied_worker_eof"],"worker-eof")
    assert metadata["negative"]["sha256"]!=metadata["copied_worker_eof"]["sha256"]


def check_retry_profile(metadata,profile,preflight):
    # Bind only repository metadata here. Runtime acceptance independently checks
    # the source, kernel proofs and physical ownership of the sealed runtime.
    assert preflight["profile"]==metadata["profile"]
    for item in (profile,preflight):
        assert item["production_admitted"] is item["publication_authorized"] is False
        assert item["first_slot"]==114128537 and item["last_slot"]==114149276
        assert item["exact_disk_namespace_fixture"]==item["fixture_pid1_drain"]==metadata["negative"]
        assert item["copied_worker_eof_drain"]==metadata["copied_worker_eof"]
    assert preflight["native_mount_and_cli_preflight_passed"] is preflight["copied_worker_eof_qualified"] is True
    assert preflight["worker_started"] is False
    assert profile["disk_bytes_whole_tree"]==metadata["sampled_tree_bytes"]
    assert profile["placement_home_bytes"]==metadata["home_bytes"]
    assert profile["exclusive_cpus"]==metadata["exclusive_cpus"]
    assert profile["cpu_selection"]==dict(producer=list(range(28,34)),guard=34,terminal=35)
    assert profile["normalized_history_accepted"] is False and profile["retained_input_bytes_to_transfer"]==0
    assert len(profile["readonly_bindings"])==7
    for field,name in (("extent","recorded-extent.json"),("slot_ranges","production-slot-ranges.json")):
        pin=dict(path=E264_STATE+name,sha256=metadata["generated"][E264+"prepared/"+name])
        assert profile[field]==pin
    assert preflight["slot_ranges"]==profile["slot_ranges"]
    assert preflight["retry_after"]==profile["retry_after"]


def verify_retry_includes(verifiers,registry,collector,policy):
    assert E264_ACTOR in verifiers and "mod retained264_114149276_retry;" in registry
    assert "hourly264_114149276_retry.rs" in collector
    # No extra private compiler inputs are implicit in the retry.
    old_names="../../../../"+E264.split("epoch264_114149276_production484/")[0]+"epoch264_114149276_retained/epoch-hashes.txt"
    included=re.findall(r'include(?:_str|_bytes)?!\s*\(\s*"([^"]+)"',policy)
    assert included==[old_names],included


def before_dispatch(rev,build,with_229,epoch229_emitted=None):
    if epoch229_emitted is None:
        return before_retry(rev,build,with_229)
    assert with_229 is True
    middle=full(epoch229_emitted)
    old=before_retry(rev,middle,True)
    changes=delta(middle,build)
    metadata=json.loads(tree_git("show",build+":"+E264_MANIFEST))
    check_retry_manifest(metadata,middle,changes)
    check_retry_profile(metadata,*(json.loads(tree_git("show",build+":"+E264+"prepared/"+name+".json"))
                                   for name in ("profile","preflight")))
    verify_retry_includes(*(tree_git("show",build+":"+name).decode() for name in
                            (V,N,C+"terminal/hourly_retained230_next.rs",E264_POH)))
    G.verify_rows(metadata["modified"],middle)
    G.verify_rows(metadata["generated"],build)
    return old


def check_dispatch_manifest(metadata,base,changes,module,actor,selectors):
    assert changes=={V:"M",E266_MANIFEST:"A"}
    assert metadata["schema"]=="foundation-266-115161723-joint-dispatch-v1"
    assert metadata["control_ancestor"]==base and metadata["generated"]=={}
    assert metadata["modified"]=={V:digest(module)}
    assert metadata["actor"]==dict(path=E266_ACTOR,sha256=digest(actor))
    assert metadata["selectors"]==dict(path=E266_SELECTORS,sha256=digest(selectors))
    assert P.equal(json.loads(selectors),dict(native=[dict(selector=E266_TEST,ignored=False)],collector=[],fleet=[]))
    text=module.decode()
    includes=re.findall(r'include_bytes!\s*\(\s*"([^"]+)"\s*,?\s*\)',text)
    for name in (E266_ACTOR,E266_ORIGINAL):
        assert "../../../../../"+name in includes,name
    token=E266_TEST.rsplit("::",1)[-1]
    assert len(re.findall(r"\bfn\s+"+token+r"\s*\(",text))==1
    match=re.search(r"(?m)^\s*#\[test\]\s*fn\s+"+token+r"\s*\(",text)
    assert match is not None
    assert not re.search(r"#\[ignore[^\]]*\]\s*$",text[:match.start()])


def check_dispatch_source(base,build):
    # Only the fourth private commit may add this dispatch registration.
    # The generator, actor and selectors must already exist at its parent.
    assert full(base)!=full(build)
    assert tree_git("show","-s","--format=%P",build).decode().strip()==base
    changes=delta(base,build)
    assert changes=={V:"M",E266_MANIFEST:"A"},changes
    body=tree_git("show",build+":"+V)
    raw_manifest=tree_git("show",build+":"+E266_MANIFEST)
    manifest=json.loads(raw_manifest)
    def immutable(name):
        value=tree_git("show",base+":"+name)
        assert tree_git("show",build+":"+name)==value
        path=TREE/name
        assert path.resolve(strict=True)==path and path.is_file() and path.lstat().st_nlink==1
        assert path.read_bytes()==value
        return value
    actor=immutable(E266_ACTOR)
    selectors=immutable(E266_SELECTORS)
    check_dispatch_manifest(manifest,base,changes,body,actor,selectors)
    assert immutable(E266_ORIGINAL)==tree_git("show",DONOR+":"+E266_ORIGINAL)
    for name in (E266_GENERATOR,*E266_TEMPLATES):
        immutable(name)
    helper=SimpleNamespace(**runpy.run_path(str(TREE/E266_GENERATOR)))
    original=tree_git("show",base+":"+V).decode()
    regenerated=helper.overlay(original)
    assert regenerated.encode()==body
    assert P.equal(helper.manifest(base,regenerated),manifest)
    assert helper.encode(manifest)==raw_manifest
    return manifest


def joined(rev,build,with_229,epoch229_emitted=None,epoch266_base=None):
    if epoch266_base is None:
        return before_dispatch(rev,build,with_229,epoch229_emitted)
    assert with_229 is True
    base=full(epoch266_base)
    prior=before_dispatch(rev,base,True,epoch229_emitted)
    check_dispatch_source(base,build)
    return prior


def selector_paths(with_229,with_264,with_266=False):
    assert type(with_229) is type(with_264) is type(with_266) is bool
    assert with_229 or not (with_264 or with_266)
    return ([SELECTORS]+([E229_SELECTORS] if with_229 else [])+
            ([E264_SELECTORS] if with_264 else [])+([E266_SELECTORS] if with_266 else []))


def restore(args):
    build=anchor()
    rev=full(args.epoch230_emitted)
    proof=joined(rev,build,args.with_229,args.epoch229_emitted,args.epoch266_base)
    copies={};ledger={}
    for name,sibling in G.SUPPLEMENTS.items():
        literal=tree_git("show",build+":"+name)
        original=tree_git("show",G.BASE+":"+name)
        assert literal!=original and tree_git("show",proof["generator_revision"]+":"+name)==original
        copies[name],copies[sibling]=original,literal
        ledger[name]=dict(retained_path=sibling,build_sha256=digest(literal),public_sha256=digest(original))
    record=dict(schema="foundation-230-99698428-source-relocations-v1",epoch230_emitted=rev,private_build=build,
        joined_229=args.with_229,canonical=ledger,collector_entry=C+"main_retained230_next.rs",
        joined_264=args.epoch229_emitted is not None,epoch229_emitted=args.epoch229_emitted,
        joined_266=args.epoch266_base is not None,epoch266_base=args.epoch266_base,
        selectors=selector_paths(args.with_229,args.epoch229_emitted is not None,args.epoch266_base is not None),
        production_admitted=False,publication_authorized=False)
    write_fresh(copies|{RESTORATION:R.encode(record)},set(G.CANONICAL))
    return dict(proof=RESTORATION,sha256=digest(R.encode(record)),private_build=build,selectors=record["selectors"])


def check_ledger(record):
    assert record["schema"]=="foundation-230-99698428-source-relocations-v1"
    assert record["joined_264"] is (record["epoch229_emitted"] is not None)
    assert record["joined_266"] is (record["epoch266_base"] is not None)
    assert record["selectors"]==selector_paths(record["joined_229"],record["joined_264"],record["joined_266"])
    assert record["collector_entry"]==C+"main_retained230_next.rs"
    assert record["production_admitted"] is record["publication_authorized"] is False
    if record["joined_266"]:
        assert re.fullmatch("[0-9a-f]{40}",record["epoch266_base"])
        assert record["epoch266_base"] not in (record["private_build"],record["epoch229_emitted"],record["epoch230_emitted"])


def audit(args):
    assert __debug__ and os.geteuid()==0
    public=full(args.restored)
    record=json.loads(tree_git("show",public+":"+RESTORATION))
    build=full(record["private_build"])
    check_ledger(record)
    old=joined(full(record["epoch230_emitted"]),build,record["joined_229"],record["epoch229_emitted"],record["epoch266_base"])
    changes=delta(old["generator_revision"],public)
    assert all(s=="A" for s in changes.values())
    keys=set(G.SUPPLEMENTS.values())|{RESTORATION}
    assert delta(build,public)=={k:"M" for k in G.CANONICAL}|{k:"A" for k in keys}
    assert set(record["canonical"])==set(G.CANONICAL)
    for name,sibling in G.SUPPLEMENTS.items():
        original=tree_git("show",G.BASE+":"+name)
        assert tree_git("show",public+":"+name)==original
        literal=tree_git("show",build+":"+name)
        assert tree_git("show",public+":"+sibling)==literal
        assert record["canonical"][name]==dict(retained_path=sibling,build_sha256=digest(literal),public_sha256=digest(original))
    # No deployment or publication is required to check the exact local descendant.
    controls=P.controls(public)
    result=R.render(old["negative"]["sha256"],old["eof"]["sha256"])
    assert old["profiles"]=={name:R.ref(name,val) for name,val in result.items()}
    assert controls["cpu_correction"]["restored_inputs"]==836 and controls["reader_path_count"]==77
    contract=module("review_production.py").review(build,public)
    return dict(private_build=build,restored=public,added_paths=len(changes),contract=contract,
        prior_control_inputs_checked=836,prior_reader_paths_checked=77,selectors=record["selectors"],
        production_admitted=False,publication_authorized=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    actions=ap.add_subparsers(required=True)
    emit_cmd=actions.add_parser("emit")
    emit_cmd.add_argument("--negative-sha",required=True)
    emit_cmd.add_argument("--eof-sha",required=True)
    emit_cmd.add_argument("--stage",required=True,type=Path)
    emit_cmd.set_defaults(handler=emit)
    restore_cmd=actions.add_parser("restore")
    restore_cmd.add_argument("--epoch230-emitted",required=True)
    restore_cmd.add_argument("--with-229",action="store_true")
    restore_cmd.add_argument("--epoch229-emitted",help="Private E229 revision immediately before the optional E264 retry")
    restore_cmd.add_argument("--epoch266-base",help="Immediate private parent of the optional E266 dispatch commit")
    restore_cmd.set_defaults(handler=restore)
    verify=actions.add_parser("audit")
    verify.add_argument("--restored",required=True)
    verify.set_defaults(handler=audit)
    args=ap.parse_args()
    print(json.dumps(args.handler(args),sort_keys=True))


if __name__=="__main__":
    main()
