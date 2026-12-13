"""Specialize the pinned parent sources for two post-clone roles. Never issue a clone."""
from pathlib import Path
import ast
import hashlib
import runpy

if not __debug__:
    raise RuntimeError('Assertions required')
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'lineage.py'))


def edit(s,old,new,count=1):
    assert s.count(old)==count,old
    return s.replace(old,new)


def replace_function(s,name,stop,body):
    start=s.index('def '+name+'(')
    end=s.index('def '+stop+'(',start)
    return s[:start]+body.strip()+'\n\n\n'+s[end:]


def non_clone(s,count):
    """Resolve only the literal role=='clone' branches, keeping the other lines verbatim."""
    lines=s.splitlines(keepends=True)
    found=[]
    for n in ast.walk(ast.parse(s)):
        if not isinstance(n,ast.If):continue
        test=ast.unparse(n.test)
        if test not in ("role == 'clone'","role != 'clone'"):continue
        found.append(n)
    assert len(found)==count
    for n in sorted(found,key=lambda row:row.lineno,reverse=True):
        body=n.body if isinstance(n.test.ops[0],ast.NotEq) else n.orelse
        kept=[]
        if body:
            kept=lines[body[0].lineno-1:n.end_lineno]
            if kept[0].lstrip().startswith('elif '):
                kept[0]=kept[0].replace('elif ','if ',1)
            else:
                level=body[0].col_offset-n.col_offset
                assert level==4
                kept=[line[level:] if line.strip() else line for line in kept]
        lines[n.lineno-1:n.end_lineno]=kept
    return ''.join(lines)


def contract(s):
    s=edit(s,"SERIES='"+H['OLD']+"'",
           "H=runpy.run_path(str(HERE/'lineage.py'))\nSERIES=H['NEW']\nPRIOR=H['PRIOR']")
    s=edit(s,"ACCEPTANCE=W['state']('worker')/'accepted.json'","ACCEPTANCE=H['ACCEPTANCE']")
    s=edit(s,"IMAGE=ROOT/'clone'","IMAGE=PRIOR/'clone'")
    s=edit(s,"ROLES=('clone','compiler','readback')","ROLES=('compiler','readback')")
    s=edit(s,"EXPECTED='"+H['OLD_CATALOG']+"'","EXPECTED=H['NEW_CATALOG']")
    s=edit(s,'def state(role):',"def state(role):\n    if role=='clone':return PRIOR/'clone'")
    s=edit(s,'def budget(role,allocated=0):','def budget(role,allocated=0):\n    assert role in ROLES')
    # The original wrapper and checkpoint file remain sealed, authenticated and read-only.
    for name in ('parent-link.py','epoch-hashes.txt'):
        s=edit(s,"str(CONTROL/'"+name+"')","str(PRIOR/'controls/"+name+"')")
    s=edit(s,'units={r:unit(r) for r in ROLES}',"units={'clone':H['old_unit']('clone')}|{r:unit(r) for r in ROLES}")
    s=replace_function(s,'worker','publication_check',"""
def worker(I,expected):
    return H['worker'](I,globals(),expected)
""")
    s=edit(s,"b['schema']=='foundation-e230-parent-controls-v1'",
           "b['schema']=='foundation-e230-parent-after-worker-v3'")
    s=edit(s,"    if owner:publication_check(b['operator_revision'],b['source_files'])","""    if owner:
        publication_check(b['operator_revision'],b['source_files'])
        assert b['lineage']==H['lineage'](I,globals())""")
    return s


PREREQUISITES="""
def prerequisites(role,kit,requested):
    assert role in ROLES
    worker_sha,clone_sha=requested
    expected=C['pin'](C['ACCEPTANCE'],worker_sha)
    original=C['pin'](H['CLONE'],clone_sha)
    result=dict(compiler=None,clone=original,donor=kit[0]['donor'])
    if role=='compiler':
        result['worker']=C['worker'](I,expected)
        result['image']=H['clone'](I,C,original,result['donor'])
    else:
        # receipt verifies both original issuers and the entire post-compiler chain.
        assert role=='readback'
        result['compiler']=receipt('compiler',kit)
        previous=I['read'](result['compiler'])
        assert previous['worker']['acceptance']==expected and previous['prior_clone']==original
        result['worker']=previous['worker']
        result['image']=previous['image']
    result['budget']=checked_budget(role,result['image'])
    return result
"""


def admit(s):
    s=edit(s,'Independent, sequential E230 clone, compiler','Independent, sequential E230 compiler')
    s=edit(s,"ROLES=C['ROLES']","ROLES=C['ROLES']\nH=C['H']")
    s=replace_function(s,'prerequisites','pending',PREREQUISITES)
    start=s.index('def pending(')
    s=s[:start]+edit(s[start:],'worker_sha','requested',5)
    s=non_clone(s,6)
    s=edit(s,"    C['worker_kit'](I)","    H['unissued'](I)")
    s=edit(s,"    assert a['clone']==ref(C['state']('clone')/'accepted.json')",
           "    historical=H['clone'](I,C,a['clone'],b['donor'])")
    s=edit(s,"    clone=read(a['clone'])","    clone=read(a['clone'])\n    assert historical==clone['image']")
    s=edit(s,"            P['confirm'](I,census,report,fit)","""            H['unissued'](I)
            assert I['ref'](H['CLONE'])==a['clone']
            assert I['ref'](C['ACCEPTANCE'])==a['worker']['acceptance']
            P['confirm'](I,census,report,fit)""")
    s=edit(s,"    a=args.parse_args()","""    args.add_argument('--clone',help='Original accepted clone receipt SHA-256')
    a=args.parse_args()""")
    s=edit(s,'assert not a.completion and not a.worker','assert not a.completion and not a.worker and not a.clone')
    s=edit(s,'        assert a.completion','        assert a.completion and a.worker and a.clone')
    s=edit(s,'a.role,r,kit,a.worker)','a.role,r,kit,(a.worker,a.clone))',2)
    s=edit(s,'foundation-e230-parent-admission-v1','foundation-e230-parent-admission-v3',2)
    s=edit(s,'foundation-e230-stock-parent-accepted-v1','foundation-e230-stock-parent-accepted-v3')
    return s


def kit(old):
    actual={k:hashlib.sha256(v).hexdigest() for k,v in old.items()}
    assert H['digest'](actual)==H['CLONE_MEMBERS']
    out=dict(old)
    out['contract.py']=contract(old['contract.py'].decode()).encode()
    out['admit.py']=admit(old['admit.py'].decode()).encode()
    out['entry.py']=non_clone(old['entry.py'].decode(),2).encode()
    out['lineage.py']=(HERE/'lineage.py').read_bytes()
    for name,data in out.items():
        if name.endswith('.py'):compile(data,name,'exec')
    return out
