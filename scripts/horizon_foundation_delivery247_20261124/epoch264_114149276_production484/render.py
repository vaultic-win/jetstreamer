"""Add the E264 484 GiB retry after the actual E230 + E229 private renders.

The pure compose function changes existing sources by insertion only. Emit is an
explicit operator action; it requires genuine negative and EOF receipts.
"""
import argparse,ast,hashlib,json,os,re,runpy,subprocess
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
OP=HERE.relative_to(TREE).as_posix()+'/'
R=SimpleNamespace(**runpy.run_path(str(HERE/'render_profile.py')))
G=SimpleNamespace(**runpy.run_path(str(HERE/'source_gate.py')))
DONOR='89edde9223b8ed44ae03bbde8abeebc907d99fcf'
INSERT_DONOR='aa84cced9'
N=G.N;C=G.C
NATIVE=N+'/retained264_114149276_retry.rs'
SEMANTICS=C+'terminal/hourly264_114149276_retry.rs'
MAP={C+'main.rs':C+'main_retained230_next.rs',C+'terminal.rs':C+'terminal_retained230_next.rs',C+'terminal/hourly.rs':C+'terminal/hourly_retained230_next.rs'}
INSERTIONS=json.loads((HERE/'donor-insertions.json').read_text())
SLICES=tuple(MAP.get(x,x) for x in INSERTIONS)
MANIFEST=OP+'prepared/e264-render.json'
PYTHON=('disk_startup.py','launch.py','verify_private.py','prepare_deployment.py')
SOURCE_GATE_SHA='0dd7b67eedaf55dfa358a65938f14e6e787484f0e2198a3fcc92a370c14132c1'

def sha(text):return hashlib.sha256(text.encode() if isinstance(text,str) else text).hexdigest()
def encode(obj):return R.encode(obj).decode()
def git(*args):return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],timeout=60)

def shifted(text):
    return (text.replace('576 << 30','484 << 30').replace('all_cpus: "0-7"','all_cpus: "28-35"')
        .replace('exclusive: "0-7,64-71"','exclusive: "28-35,92-99"')
        .replace('guard_cpu: 6, terminal_cpu: 7, terminal_cores: "7,71"','guard_cpu: 34, terminal_cpu: 35, terminal_cores: "35,99"')
        .replace('CAP, 6, 7, "retained-disk"','CAP, 34, 35, "retained-disk"')
        .replace('admin_cores: ("7", "7,71")','admin_cores: ("35", "35,99")')
        .replace('verify_cores: ("0-1", "0-1,64-65")','verify_cores: ("28-29", "28-29,92-93")')
        .replace('epoch264_114149276_retained_retry/','epoch264_114149276_production484/'))

def insert_only(original,current,rows):
    """Map donor insertion positions through unchanged character runs; never replace."""
    inserts=[]
    for row in rows:
        pos=row['position'];before=row['before'];after=row['after']
        assert original[max(0,pos-len(before)):pos]==before and original[pos:pos+len(after)]==after
        choices=[]
        # Exact bounded context search avoids quadratic comparisons of giant files.
        for size in (500,256,128,64,32,24):
            left=before[-size:];right=after[:size]
            if len(left)>=24 and current.count(left)==1:
                choices.append((len(left),current.index(left)+len(left)))
            if len(right)>=24 and current.count(right)==1:
                choices.append((len(right),current.index(right)))
            joined=left+right
            if len(joined)>=24:
                previous=[m.start()+len(left) for m in re.finditer(re.escape(joined),original)]
                actual=[m.start()+len(left) for m in re.finditer(re.escape(joined),current)]
                if pos in previous and len(previous)==len(actual):
                    choices.append((len(joined)+1000,actual[previous.index(pos)]))
        assert choices,('donor insertion lost unique context',pos)
        score,at=max(choices)
        assert len({location for strength,location in choices if strength==score})==1,('ambiguous anchor',pos)
        inserts.append((at,shifted(row['insert'])))
    assert len({a for a,_ in inserts})==len(inserts)
    result=current
    for at,added in sorted(inserts,reverse=True):result=result[:at]+added+result[at:]
    stripped=result;offset=0
    for at,added in sorted(inserts):
        assert result[at+offset:at+offset+len(added)]==added
        offset+=len(added)
    for at,added in sorted(inserts,reverse=True):
        earlier=sum(len(t) for p,t in inserts if p<at)
        start=at+earlier
        assert stripped[start:start+len(added)]==added
        stripped=stripped[:start]+stripped[start+len(added):]
    assert stripped==current
    return result

def overlays(base,originals=None):
    assert set(base)==set(SLICES)
    originals=originals or {name:git('show',INSERT_DONOR+'^:'+name).decode() for name in INSERTIONS}
    changes={}
    for name,description in INSERTIONS.items():
        original=originals[name];assert sha(original)==description['donor_before_sha256']
        target=MAP.get(name,name)
        changes[target]=insert_only(original,base[target],description['insertions'])
    changes[NATIVE]=(HERE/'retained264_114149276_retry.rs.in').read_text()
    changes[SEMANTICS]=(HERE/'hourly264_114149276_retry.rs.in').read_text()
    return changes

def tests_in(text,prefix):
    out=[]
    for m in re.finditer(r'((?:\s*#\[[^\n]+\]\s*)+)fn\s+([A-Za-z0-9_]+)\s*\(',text):
        attrs,name=m.groups()
        if '#[test]' in attrs:out.append(dict(selector=prefix+name,ignored='#[ignore' in attrs))
    return out

def selectors():
    values={name:shifted(''.join(r['insert'] for r in rows['insertions'])) for name,rows in INSERTIONS.items()}
    n=tests_in((HERE/'retained264_114149276_retry.rs.in').read_text(),'native262::foundation_roster::retained264_114149276_retry::tests::')
    c=tests_in((HERE/'hourly264_114149276_retry.rs.in').read_text(),'terminal::hourly::retained264_114149276_retry_poh::tests::')
    c+=tests_in(values[C+'terminal/hourly.rs'],'terminal::hourly::tests::')
    f=tests_in(values[G.CANONICAL[-1]],'fleet::focused_foundation::tests::')
    result=dict(native=n,collector=c,fleet=f)
    assert (len(n),len(c),len(f))==(5,4,1)
    for rows in result.values():assert len({r['selector'] for r in rows})==len(rows)
    return result

def compose(revision,base,metadata,fixture_ranges_sha):
    assert re.fullmatch('[a-f0-9]{40}',revision) and re.fullmatch('[a-f0-9]{64}',fixture_ranges_sha)
    assert set(metadata)=={'profile.json','preflight.json','recorded-extent.json','production-slot-ranges.json'}
    profile=metadata['profile.json'];preflight=metadata['preflight.json']
    assert preflight['profile']==R.ref('profile.json',profile)
    assert profile['disk_bytes_whole_tree']==519691042816 and profile['placement_home_bytes']==530562678784
    assert profile['cpu_selection']==dict(producer=list(range(28,34)),guard=34,terminal=35)
    tokens={
        'E264_RETRY_PROFILE_SHA256':R.ref('profile.json',profile)['sha256'],
        'E264_RETRY_PREFLIGHT_SHA256':R.ref('preflight.json',preflight)['sha256'],
        'E264_RETRY_EXTENT_SHA256':R.ref('recorded-extent.json',metadata['recorded-extent.json'])['sha256'],
        'E264_RETRY_SLOT_RANGES_SHA256':R.ref('production-slot-ranges.json',metadata['production-slot-ranges.json'])['sha256'],
        'E264_RETRY_FIXTURE_RANGES_SHA256':fixture_ranges_sha,
    }
    def fill(text):
        for key,value in tokens.items():text=text.replace(key,value)
        return text
    startup=fill((HERE/'disk_startup.py.in').read_text())
    tokens['E264_RETRY_STARTUP_SHA256']=sha(startup)
    result={name:fill(text) for name,text in overlays(base).items()}
    result.update({OP+name:fill((HERE/(name+'.in')).read_text()) for name in PYTHON})
    result.update({OP+'prepared/'+name:encode(value) for name,value in metadata.items()})
    result[OP+'prepared/control-selectors.json']=encode(selectors())
    for name,text in result.items():
        assert not re.search('E264_RETRY_[A-Z_]+',text),name
        if name.endswith('.py'):ast.parse(text)
        elif name.endswith('.json'):json.loads(text)
    manifest=dict(schema='foundation-264-114149276-retry-render-v1',revision_before_retry=revision,control_ancestor=DONOR,
        source_gate_sha256=SOURCE_GATE_SHA,modified={k:sha(v) for k,v in base.items()},generated={k:sha(v) for k,v in result.items()},
        profile=R.ref('profile.json',profile),preflight=R.ref('preflight.json',preflight),
        negative=profile['exact_disk_namespace_fixture'],copied_worker_eof=profile['copied_worker_eof_drain'],
        sampled_tree_bytes=profile['disk_bytes_whole_tree'],home_bytes=profile['placement_home_bytes'],
        exclusive_cpus=profile['exclusive_cpus'],compiled_tests_run=False,producer_admitted=False,publication_authorized=False)
    return dict(result,**{MANIFEST:encode(manifest)})

def joint_base(revision):
    assert re.fullmatch('[a-f0-9]{40}',revision) and git('rev-parse','HEAD').decode().strip()==revision
    assert not git('status','--porcelain')
    git('merge-base','--is-ancestor',DONOR,revision)
    assert git('show',revision+':'+G.CANONICAL[1])==git('show',DONOR+':'+G.CANONICAL[1])
    e229=json.loads(git('show',revision+':scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675/prepared/sixth-render.json'))
    assert e229['control_ancestor']==DONOR and e229['source_gate_sha256']==SOURCE_GATE_SHA
    gate=git('show',revision+':scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/source_gate.py')
    assert sha(gate)==SOURCE_GATE_SHA and gate==(HERE/'source_gate.py').read_bytes()
    base={name:git('show',revision+':'+name).decode() for name in SLICES}
    for name,text in base.items():assert (TREE/name).read_text()==text and e229['generated'][name]==sha(text)
    assert 'retained266_115161723' in base[N+'.rs'] and 'sixth229' in base[N+'.rs'] and 'retained230_99698428' in base[N+'.rs']
    return base

def emit(changes,base,apply):
    for name,text in changes.items():
        path=TREE/name
        assert path.resolve()==path and path.is_absolute() and '..' not in path.parts
        if name in base:assert path.read_text()==base[name] and path.lstat().st_nlink==1
        else:assert not os.path.lexists(path),path
    if not apply:return
    (HERE/'prepared').mkdir(mode=0o755)
    os.chown(HERE/'prepared',1000,1000)
    os.chmod(HERE/'prepared',0o755)
    for name,text in changes.items():
        path=TREE/name;out=path.with_name('.'+path.name+'.retry264') if name in base else path
        with out.open('x') as f:
            os.fchown(f.fileno(),1000,1000);os.fchmod(f.fileno(),0o644)
            f.write(text);f.flush();os.fsync(f.fileno())
        if name in base:assert path.read_text()==base[name];os.replace(out,path)
        assert path.read_text()==text
    assert git('diff','--name-only').decode().splitlines()==sorted(base)
    assert git('show','HEAD:'+G.CANONICAL[1])==(TREE/G.CANONICAL[1]).read_bytes()

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for x in ('base-revision','negative-sha','eof-sha'):cli.add_argument('--'+x,required=True)
    cli.add_argument('--apply',action='store_true');a=cli.parse_args();assert __debug__ and os.geteuid()==0
    base=joint_base(a.base_revision)
    metadata=R.render(a.negative_sha,a.eof_sha)
    result=compose(a.base_revision,base,metadata,metadata['preflight.json']['fixture_slot_ranges']['sha256'])
    assert R.render(a.negative_sha,a.eof_sha)==metadata and joint_base(a.base_revision)==base
    emit(result,base,a.apply)
    print(json.dumps(dict(manifest=MANIFEST,sha256=sha(result[MANIFEST]),written=a.apply,**json.loads(result[MANIFEST])),sort_keys=True))
if __name__=='__main__':main()
