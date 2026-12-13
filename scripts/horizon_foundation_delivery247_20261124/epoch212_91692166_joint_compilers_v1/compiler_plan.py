"""Deterministic E212 compiler recipes from the accepted E264 and E253 generations."""
import ast
import copy
import json
from pathlib import Path
import re
import runpy
import stat

HERE=Path(__file__).resolve().parent
GATE=HERE.with_name('epoch264_114156709_after212_dispatch_v1')
S=runpy.run_path(str(GATE/'source_gate.py'))
OVERLAY=runpy.run_path(str(GATE/'render.py'))
DONOR_DIR=HERE.with_name('epoch264_114156709_after253_compilers_v1')
P=runpy.run_path(str(DONOR_DIR/'operators.py'))
PRIOR=P['K']
BRIDGE=PRIOR['BRIDGE']
Q,B,C=P['Q'],P['B'],P['C']
V=Q['V']
MC=P['L']['K']
COL=MC['K']
sha,encode,pin,merge,once,additional,coverage=(PRIOR[k] for k in ('sha','encode','pin','merge','once','additional','coverage'))
HELPERS,FILES,SEALER_SHA=PRIOR['HELPERS'],PRIOR['FILES'],PRIOR['SEALER_SHA']
PROJECTOR=PRIOR['PROJECTOR']
kit,unit,ROLES,AUDIT=S['kit'],S['unit'],S['ROLES'],S['BASE_DIR']
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation212-91692166-production-joint-private-dec13-v2')
PROFILE_PATH=V/'horizon212-91692166-retained-disk-dec13-v1'
PARENT='66191de1b5410d78082d942a5e4c49c08f563d9e'
STAGED=PRIOR['PAIR']
RELEASE=STAGED['release']
DONOR_REVISIONS={r:(Q['DONOR'] if r=='collector' else S['AFTER253']) for r in ROLES}
OLD_COUNTS=PRIOR['COUNTS']
assert P['ROLES']==('native','fleet') and ROLES==('native','collector','fleet')
assert SEALER_SHA==S['SEALER'] and S['ACTOR_SHA']==OVERLAY['ACTOR']
assert len(HELPERS)==6 and len(FILES)==9 and S['COLLECTOR']==B['ORIGINAL']['collector']['sha256']
assert MC['DONOR']==DONOR_REVISIONS['collector'] and PRIOR['REVISIONS'][1]==DONOR_REVISIONS['native']


def original_collector(reader=C['bound']):
    """Authenticate the four previous static members and reconstruct the legacy acceptance."""
    _,prepared,sealed=MC['prior']()
    row=sealed['collector']
    assert row==dict(prepared['collector'],seal=row['seal'],sealed=True)
    old_dir=COL['kit']('collector')
    old_audit=MC['LEGACY']/'collector'
    assert row['kit']==str(old_dir) and row['unit']==COL['unit']('collector')
    plan=reader(S['exact'](row['plan'],old_audit/'deployment-plan.json'))
    seal=reader(S['exact'](row['seal'],old_dir/'deployment-seal-receipt.json'))
    assert plan['destination']==seal['destination']==row['kit']
    assert seal['sealer_sha256']==SEALER_SHA and seal['plan_sha256']==row['plan']['sha256']
    assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'))
    members={v['name']:v for v in seal['members']}
    assert members.keys()==MC['FILES'] and len(members)==len(plan['members'])==len(seal['members'])==4
    files={}
    for item in plan['members']:
        name=item['name']
        path=old_audit/name
        assert item['source']==str(path) and name in MC['FILES'] and item['mode']==0o444
        st=path.lstat()
        assert path.resolve()==path and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1
        assert not st.st_mode&0o222 and st.st_size<=16<<20
        data=path.read_bytes()
        assert sha(data)==item['sha256'] and members[name]==dict(item,mode='0444',bytes=len(data))
        files[name]=data
    assert set(files)==MC['FILES'] and sha(files['account_controller.py'])==PROJECTOR
    r,drain=(B['ORIGINAL'][key] for key in ('collector','collector_drain'))
    old=reader(r)
    admitted,proof=S['receipt']('collector',r,old,drain,reader,old_dir,MC['DONOR'])
    assert admitted['source']==pin(old_dir/'sources.json',sha(files['sources.json']))
    assert admitted['actor']==pin(old_dir/'build.py',sha(files['build.py']))
    assert admitted['roster_release']==row['admission_release']
    assert (len(old['source_hashes']),len(old['additional_exact_tests']))==OLD_COUNTS['collector']
    assert old['compiled_depfiles']==row['compiled_depfiles']
    def spec(ref):
        assert ref==admitted['source']
        return json.loads(files['sources.json'])
    S['source_manifest']('collector',old,admitted,proof,spec)
    return files,old


def controls(completed=None):
    return PRIOR['controls'](PRIOR['DIGESTS'],PRIOR['CLAIM'],completed)['staged']


def helpers():
    return PRIOR['helpers']()


def base_role(role):
    assert role in ROLES
    return 'native' if role=='collector' else role


def identities(role):
    """Collector uses the staged-aware native admitter with the identical 180-second envelope."""
    base=base_role(role)
    return [(PRIOR['kit'](base).name,kit(role).name),(PRIOR['unit'](base),unit(role)),
            ('264-114156709-after253-v1-'+base+'-compile-','212-91692166-joint-v1-'+role+'-compile-')]


def admission(role,previous):
    text=previous.decode()
    for old,new in identities(role):
        text=once(text,old,new)
    assert 'CPUS={8,9,10,11}' in text and 'DURATION='+('240' if role=='fleet' else '180') in text
    for expected in [PROJECTOR, RELEASE['path'], RELEASE['sha256'], "bridge['report'](basis['completion'],links,metadata)",
                     "q['stage264'](basis,links['registration'],metadata)", "bridge['stage253'](basis,links,metadata)",
                     "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)", "check_fitted(basis,fit,now,CPUS,RAM,DISK)",
                     'time_window(observer,now,DURATION)', 'assert project(basis)[1]==initial',PRIOR['CLAIM'],*PRIOR['DIGESTS']]:
        assert expected in text,expected
    ast.parse(text)
    return text.encode()


def selectors(role, rows):
    assert role in ROLES and rows
    names=set()
    for row in rows:
        assert set(row)=={'name','ignored'} and type(row['ignored']) is bool
        assert re.fullmatch(r'[A-Za-z0-9_]+(?:::[A-Za-z0-9_]+)+',row['name'])
        assert row['name'] not in names
        names.add(row['name'])
    if role=='native':
        assert [dict(name=x['selector'],ignored=x['ignored']) for x in OVERLAY['SELECTORS']]==rows[-2:]
    return rows


def collector_extra(rows):
    lines=[]
    for row in rows:
        name=row['name']
        flags=['--exact',name,'--test-threads=1']+(['--ignored'] if row['ignored'] else [])
        lines.extend(['    output=command([str(harness)]+'+repr(flags)+',env).stdout',
                      '    full_results.append(output)',
                      '    assert '+repr('test '+name+' ... ok')+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output",
                      '    additional_tests['+repr(name)+']=output'])
    return ''.join(line+'\n' for line in lines)


def layout(role):
    if role=='collector':
        return ('source_paths','revision',COL['TREE'],COL['kit'](role),COL['unit'](role),[2,1,0,1,1],56)
    return ('sources','source_revision',str(P['TREE']),PRIOR['kit'](role),PRIOR['unit'](role),[1,1,1],34)


def relocations(role, revision):
    _,_,tree,folder,service,_,_=layout(role)
    return [(str(folder),str(kit(role))),(service,unit(role)),(tree,str(TREE)),(DONOR_REVISIONS[role],revision)]


def descriptor(role,old,revision,mapping):
    paths,revkey,tree,_,_,counts,ndeps=layout(role)
    assert old[revkey]==DONOR_REVISIONS[role] and old[paths].keys()<=mapping.keys()
    assert len(old['dependency_hashes'])==ndeps and len(old['commands'])==len(counts)
    assert [sum(s.count(tree) for s in command) for command in old['commands']]==counts
    result=copy.deepcopy(old)
    result.update({paths:mapping,revkey:S['hex_id'](revision,40)})
    result['commands']=[[s.replace(tree,str(TREE)) for s in command] for command in old['commands']]
    assert [[s.replace(str(TREE),tree) for s in cmd] for cmd in result['commands']]==old['commands']
    assert result['dependency_hashes']==old['dependency_hashes']
    return result


def dep_line(role,maps):
    return ('    ' if role=='collector' else '')+PRIOR['dep_line'](maps)


def compiler(role,previous,revision,mapping,rows,expected):
    """Replace just tree identities, coverage, dependency sets, and additive exact tests."""
    paths=layout(role)[0]
    selectors(role,rows)
    source=previous['build.py'].decode()
    spec=json.loads(previous['sources.json'])
    updated=descriptor(role,spec,revision,mapping)
    for name in (row['name'] for row in rows):
        assert repr(name) not in source,name
    for old,new in relocations(role,revision):
        source=once(source,old,new)
    prefix=('    ' if role=='collector' else '')+'expected_joint='
    line,=[s for s in source.splitlines() if s.startswith(prefix)]
    source=once(source,line,dep_line(role,expected))
    if role=='collector':
        source=once(source,repr(sorted(spec[paths])),repr(sorted(mapping)),2)
        source=once(source,'    compiled={}',collector_extra(rows)+'    compiled={}')
    else:
        source=once(source,coverage(spec[paths]),coverage(mapping))
        source=once(source,'\ncompiled={}\n','\n'+additional(rows)+'compiled={}\n')
    ast.parse(source)
    return source.encode(),encode(updated)


def build(role,previous,admitter,revision,mapping,rows,expected):
    code,manifest=compiler(role,previous,revision,mapping,rows,expected)
    files=helpers()
    assert previous['account_controller.py']==files['account_controller.py']
    return {'build.py':code,'sources.json':manifest,'admit.py':admission(role,admitter),**files}


PRODUCTION=HERE.with_name('epoch212_91692166_retained')
D=PRODUCTION.relative_to(HERE.parents[2]).as_posix()+'/'
NR='tools/singleton211-launch/src/native262/foundation_roster'
CMP='tools/horizon266-overlap-compare/src/'
FLEET='jetstreamer-r2/src/fleet/focused_foundation.rs'
NATIVE=NR+'/retained212_91692166.rs'
COLLECTOR=CMP+'terminal/hourly212_91692166.rs'
CHANGED={NR+'.rs',NR+'/focused.rs',NR+'/verification_handoff.rs',FLEET,
         CMP+'main_retained230_next.rs',CMP+'terminal_retained230_next.rs',CMP+'terminal/hourly_retained230_next.rs'}
SHARED={D+'lineage.rs',D+'basis.json'}
ROSTER=SHARED|{NATIVE,D+'verify_private.py',S['ACTOR']}
OVERLAP={COLLECTOR,D+'basis.json',D+'verified_prefix.rs',D+'finalized.bits',D+'epoch-hashes.txt'}
ADDITIONS=ROSTER|OVERLAP
DEPS={
    'native':{S['LIB']:ROSTER,'roster-tests.d':ROSTER,'horizon-native262-foundation-roster.d':set()},
    'collector':{'generate-overlap-visitor.d':set(),'horizon266-overlap-compare.d':OVERLAP,
                 'libjetstreamer_horizon.d':set(),'overlap-tests.d':OVERLAP},
    'fleet':{S['LIB']:ROSTER,'jetstreamer-r2.d':SHARED,'reader-tests.d':SHARED},
}
COUNTS={'native':(360,263),'collector':(164,390),'fleet':(730,77)}
REGISTRY=224


def expected_maps(role, prior, mapping, overlay):
    assert set(overlay['changed'])==CHANGED and len(overlay['paths'])==22
    assert prior.keys()==DEPS[role].keys()
    old=merge(prior)
    assert len(old)==OLD_COUNTS[role][0] and ADDITIONS.isdisjoint(old)
    changed=CHANGED & old.keys()
    assert {n for n,v in old.items() if mapping[n]!=v}==changed
    assert len(changed)=={'native':3,'collector':3,'fleet':4}[role]
    result={}
    for name,row in prior.items():
        added=DEPS[role][name]
        assert bool(added)==bool(CHANGED.intersection(row))
        result[name]={n:mapping[n] for n in sorted(row.keys()|added)}
    combined=merge(result)
    assert combined.keys()-old.keys()==(OVERLAP if role=='collector' else ROSTER)
    assert len(combined)==COUNTS[role][0]
    for n in combined.keys()&overlay['paths'].keys():
        assert combined[n]==overlay['paths'][n]['compiled_sha256'],n
    if role!='collector':
        assert combined[S['ACTOR']]==S['ACTOR_SHA']
        assert combined[S['WORKER']]==Q['VERIFY_ACTOR']['sha256']
    return result


def public_inputs(previous, maps, overlay, retained):
    assert set(previous)==set(maps)==set(ROLES)
    before,compiled=merge(previous),merge(maps)
    assert len(before)==900 and len(compiled)==909 and len(retained)==973
    assert before.keys()<=compiled.keys() and compiled.keys()-before.keys()==ADDITIONS
    assert {n for n,v in before.items() if compiled[n]!=v}==CHANGED
    assert overlay['paths'].keys()<=compiled.keys()
    aliases={n:r['compiled_copy'] for n,r in overlay['paths'].items() if n!=r['compiled_copy']}
    assert len(aliases)==len(set(aliases.values()))==18
    current={aliases.get(n,n):digest for n,digest in compiled.items()}
    assert len(current)==len(compiled)
    assert set(current)-retained.keys()==ADDITIONS|{aliases[n] for n in CHANGED}
    published=merge(dict(old=retained,current=current))
    assert len(published)==989 and overlay['retained_aliases'].items()<=retained.items()
    return compiled,published,aliases
