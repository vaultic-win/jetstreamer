"""Derive depfile and test contracts from the accepted E266 trio, without running a compiler."""
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
O=SimpleNamespace(**runpy.run_path(str(HERE/"overlay.py")))
P,G=O.P,O.G
DONORS={role:P.REFS[role] for role in ("native","fleet")}
DONORS["collector"]=P.pin(P.V/"horizon266-115161723-controls-production-v1003-dec12-v2-collector/accepted-build.json",
    "c565ee147b2bcf0bb4adadd980930015dba517a5a44a942fa7ea70fdee7155a0")
DIMS={"native":(311,3,34,138,469),"collector":(127,5,56,259,270),"fleet":(684,3,34,53,78)}
NAMES={"native":"per_depfile_source_hashes","collector":"compiled_depfiles","fleet":"per_depfile_source_hashes"}
SIXTH=O.E229.split("epoch229_98994104_")[0]+"epoch229_98989676_candidate/"


def passed(obj):
    if isinstance(obj,str):
        return {row[5:-7] for row in obj.splitlines() if row.startswith("test ") and row.endswith(" ... ok")}
    group=obj.values() if isinstance(obj,dict) else obj if isinstance(obj,list) else ()
    return set().union(*(passed(x) for x in group))


def exact_passed(mapping,required):
    assert required<=mapping.keys(), sorted(required-mapping.keys())
    for key in required:
        output=mapping[key]
        assert isinstance(output,str) and passed(output)=={key},key
        assert "test result: ok. 1 passed; 0 failed; 0 ignored;" in output,key


def donor(kind):
    body=P.D.bound(DONORS[kind])
    admission=P.D.bound(P.D.bound(body["launch"])["admission"])
    source=P.D.bound(admission["source"])
    assert body["tests_passed"] and body["publication_authorized"] is False
    exact_passed(body["additional_exact_tests"],set(body["additional_exact_tests"]))
    assert DIMS[kind]==(len(body["source_hashes"]),len(source["commands"]),len(source["dependency_hashes"]),
                        len(body["additional_exact_tests"]),len(passed(body)))
    expected=body["source_hashes"]
    assert set(expected)==set().union(*(set(t) for t in body[NAMES[kind]].values()))
    for filemap in body[NAMES[kind]].values():
        assert all(expected[k]==v for k,v in filemap.items())
    assert body["source_revision"]==(P.N.BUILD if kind=="collector" else O.DONOR)
    G.verify_rows(expected,body["source_revision"])
    return body


def projected(paths,with_229,with_264=False,with_266=False):
    """Apply each added include only to the compilation unit that contains it."""
    assert type(with_229) is type(with_264) is type(with_266) is bool
    assert with_229 or not (with_264 or with_266)
    names={O.COPIED.get(p,p) for p in paths}
    if O.N in names:
        names.update((O.NATIVE,G.ACTOR,O.H+"checkpoint-chain.json"))
        if with_229:
            names.update((G.N+"/sixth229_98994104.rs",G.N+"/strict229_sixth.rs",O.E229+"verify_private.py"))
    if G.C+"main_retained230_next.rs" in names:
        names.update((O.SEMANTICS,O.H+"epoch-hashes.txt",O.H+"checkpoint-chain.json"))
        if with_229:
            names.update(G.C+"terminal/"+n+".rs" for n in ("causal229_sixth_poh","hourly229_98994104_sixth","hourly229_sixth_causal"))
            names.update(SIXTH+n for n in ("sixth_discriminator.rs","sixth_closure.rs","sixth-source-fixture.json"))
            if G.C+"terminal/fifth-terminal-policy-fixture.json" in names:
                names.add(G.C+"terminal/sixth-terminal-policy-fixture.json")
    if with_264:
        if O.N in names:
            names.update((O.E264_NATIVE,O.E264_ACTOR))
        if G.C+"main_retained230_next.rs" in names:
            names.add(O.E264_POH)
    if with_266 and O.V in names:
        assert O.E266_ORIGINAL in names
        names.add(O.E266_ACTOR)
    return names


def combined(suites,kind):
    merged={}
    for suite in suites:
        for row in suite[kind]:
            assert isinstance(row["selector"],str) and "::" in row["selector"] and type(row["ignored"]) is bool
            assert merged.setdefault(row["selector"],row["ignored"]) is row["ignored"]
    return [dict(selector=k,ignored=flag) for k,flag in sorted(merged.items())]


SELECTOR_COUNTS={
    O.SELECTORS: {"native":(5,3),"collector":(4,1),"fleet":(1,1)},
    O.E229_SELECTORS: {"native":(9,1),"collector":(37,6),"fleet":(4,1)},
    O.E264_SELECTORS: {"native":(5,2),"collector":(4,1),"fleet":(1,1)},
    O.E266_SELECTORS: {"native":(1,0),"collector":(0,0),"fleet":(0,0)},
}


def checked_suite(name,body):
    if name == O.E266_SELECTORS:
        assert P.equal(body,dict(native=[dict(selector=O.E266_TEST,ignored=False)],collector=[],fleet=[]))
    for kind,(count,ignored) in SELECTOR_COUNTS[name].items():
        tests=combined([body],kind)
        assert len(body[kind])==len(tests)==count,(name,kind,count)
        assert sum(t["ignored"] for t in tests)==ignored,(name,kind,ignored)
    return body


def added_tests(suites,kind,previous):
    tests=combined(suites,kind)
    # The E229 selector intersection contains only non-ignored donor tests.
    # Preserve their original calls. A changed flag requires a separate review.
    for test in tests:
        if test["selector"] in previous:
            assert test["ignored"] is False,test["selector"]
    return [test for test in tests if test["selector"] not in previous]


def compare_compiled(kind,previous,result,revision,with_229,with_264=False,with_266=False):
    assert result["source_revision"]==revision and result["tests_passed"]
    names=projected(previous["source_hashes"],with_229,with_264,with_266)
    actual=result["source_hashes"]
    assert set(actual)==names, (kind,sorted(set(actual)^names))
    G.verify_rows(actual,revision)
    key=NAMES[kind]
    assert set(result[key])==set(previous[key])
    for name,rows in previous[key].items():
        assert result[key][name]=={p:actual[p] for p in projected(rows,with_229,with_264,with_266)},name
    assert passed(previous)<=passed(result),sorted(passed(previous)-passed(result))
    exact_passed(result["additional_exact_tests"],set(previous["additional_exact_tests"]))
    if with_266:
        assert (O.E266_ACTOR in actual)==(kind!="collector")
        if kind=="native":
            exact_passed(result["additional_exact_tests"],{O.E266_TEST})
    return len(actual)


def review(revision,published):
    ledger=json.loads(O.tree_git("show",published+":"+O.RESTORATION))
    O.check_ledger(ledger)
    assert ledger["private_build"]==revision
    with_229=ledger["joined_229"]
    with_264=ledger["joined_264"]
    with_266=ledger["joined_266"]
    if with_266:
        O.check_dispatch_source(ledger["epoch266_base"],revision)
        for name in (O.E266_MANIFEST,O.E266_GENERATOR,O.E266_ACTOR,O.E266_ORIGINAL,*O.E266_TEMPLATES):
            assert O.tree_git("show",revision+":"+name)==O.tree_git("show",published+":"+name)
    selectors=O.selector_paths(with_229,with_264,with_266)
    assert ledger["selectors"]==selectors
    suites=[]
    for name in selectors:
        raw=O.tree_git("show",revision+":"+name)
        assert raw==O.tree_git("show",published+":"+name)
        suites.append(checked_suite(name,json.loads(raw)))
    expected={};added={}
    for kind in DONORS:
        body=donor(kind)
        paths=projected(body["source_hashes"],with_229,with_264,with_266)
        unchanged={p:h for p,h in body["source_hashes"].items() if p not in O.COPIED and p not in G.CANONICAL}
        G.verify_rows(unchanged,revision)
        G.verify_rows(unchanged,published)
        expected[kind]=dict(files=len(paths),depfiles={name:len(projected(rows,with_229,with_264,with_266))
            for name,rows in body[NAMES[kind]].items()},preserved_exact=len(body["additional_exact_tests"]),
            preserved_passed=len(passed(body)))
        added[kind]=added_tests(suites,kind,body["additional_exact_tests"])
        assert set(paths)==set().union(*(projected(rows,with_229,with_264,with_266) for rows in body[NAMES[kind]].values()))
        for name in paths-unchanged.keys():
            literal=O.tree_git("show",revision+":"+name)
            assert literal==O.tree_git("show",published+":"+G.SUPPLEMENTS.get(name,name))
    return dict(donors=DONORS,expected=expected,additional_exact_tests=added,collector_entry=G.C+"main_retained230_next.rs")


def configure(tree,revision,published):
    assert Path(tree).resolve()==O.TREE
    result=review(revision,published)
    join=json.loads(O.tree_git("show",published+":"+O.RESTORATION))
    with_229,with_264,with_266=join["joined_229"],join["joined_264"],join["joined_266"]
    return dict(result=result,expected_files=lambda role,paths:projected(paths,with_229,with_264,with_266),
                compare_compiled=lambda role,prior,actual,rev:compare_compiled(role,prior,actual,rev,with_229,with_264,with_266))
