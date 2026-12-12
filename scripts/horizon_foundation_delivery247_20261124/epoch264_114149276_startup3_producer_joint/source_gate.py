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
