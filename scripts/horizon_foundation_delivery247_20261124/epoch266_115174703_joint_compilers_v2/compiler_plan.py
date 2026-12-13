"""Deterministic E266 compiler recipes from the accepted E212 retry."""
import ast
import copy
import json
from pathlib import Path
import re
import runpy
import stat

HERE=Path(__file__).resolve().parent
GATE=HERE.with_name('epoch266_115174703_peer_dispatch_v1')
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
OLD=runpy.run_path(str(HERE.with_name('epoch212_91692166_joint_compilers_v2')/'compiler_plan.py'))
CONTROL=HERE.with_name('epoch266_115174703_source_inhibited_v3')
PROJECTOR='714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a'
SEALER_SHA=OLD['SEALER_SHA']
kit,unit,ROLES,AUDIT=S['kit'],S['unit'],S['ROLES'],S['BASE_DIR']
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation266-115174703-production-private-dec13-v2final')
PROFILE_PATH=V/'horizon266-115174703-retained-disk-dec13-v1'
PARENT=OVERLAY['ROOT_RECOVERY_TIP']
STAGED=OLD['STAGED']
RELEASE=S['PRIOR_RELEASE']
DONOR_REVISIONS=dict.fromkeys(ROLES,S['DONOR'])
DONOR_REVISIONS['fleet']=S['FLEET_REVISION']
OLD_COUNTS=dict(OLD['COUNTS'],fleet=(735,81))
controls=OLD['controls']
assert ROLES==OLD['ROLES']==('native','collector','fleet')
assert SEALER_SHA==S['SEALER'] and S['ACTOR_SHA']==OLD['S']['ACTOR_SHA']
assert S['COLLECTOR']==B['ORIGINAL']['collector']['sha256']
ACTIVE=HERE.with_name('epoch266_115174703_after212_controls')
SUPPORT={'active212.py','retry_transition.py','retry_source_gate.py','retry_dispatch.py',
         'retry_account_controller.py','retry_account_controller_v1.py'}
HELPERS=OLD['HELPERS']|SUPPORT|{'phase264.py'}
FILES=HELPERS|{'admit.py','build.py','sources.json'}


def helpers():
    result=OLD['helpers']()
    assert result.keys()==OLD['HELPERS'] and len(result)==14
    for name in sorted(SUPPORT):
        path=ACTIVE/name
        assert path.is_file() and path.resolve(strict=True)==path
        result[name]=path.read_bytes()
    assert sha(result['active212.py'])=='b5a5d4bb43bb326f7096d3b184ce31fd60295b7515aaecf812b564c9c8c6f6d5'
    result['active212.py']=(HERE/'active212.py').read_bytes()
    result['phase264.py']=(HERE/'phase264.py').read_bytes()
    old=result['qualified_release.py'].decode()
    # Keep every historical, cadence and delivery check, selecting only the post-terminal owner predicate.
    updated=once(old,"    owner_fields(refs['registration'],read(refs['registration']),fleet,observer,staged_row)",
        "    registration_fields(read(refs['registration']))\n"
        "    runpy.run_path(str(Path(__file__).with_name('phase264.py')))['sampled']("
        "refs['registration'],read(refs['registration']),fleet,observer,config,staged_row,read)")
    assert 'import runpy' in updated or ',runpy' in updated
    result['qualified_release.py']=updated.encode()
    assert result.keys()==HELPERS and len(FILES)==24
    assert sha(result['account_controller.py'])==OLD['OLD']['PROJECTOR']
    assert sha(result['retry_account_controller.py'])==PROJECTOR
    return result


def admission(role):
    assert role in ROLES
    text=(HERE/'admit.py.in').read_text()
    for token,value in (('@KIT@',str(kit(role))),('@UNIT@',unit(role)),('@ROLE@',role),
                        ('@DURATION@',str(240 if role=='fleet' else 180)),('@TREE@',str(TREE)),
                        ('@MEMBERS@',repr(sorted(FILES))),('@PRIVATE@',S['PRIVATE']),('@RESTORED@',S['RESTORED'])):
        text=once(text,token,value)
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
        # The original native donor already has an exact invocation of this
        # regression selector. Assert its presence in the requirement list
        # and inherit the invocation, just as for the two fleet root tests.
        inherited=dict(name='native262::foundation_roster::focused::tests::startup264_control_memory_matches_the_exact_launch_and_retry',ignored=False)
        assert rows.count(inherited)==1
        return [x for x in rows if x!=inherited]
    if role=='fleet':
        # The two corrected-root selectors already execute inside the direct fleet donor.
        assert rows[-2:]==OVERLAY['ROOT_TESTS']
        return rows[:-2]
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
    if role=='fleet':
        return ('sources','source_revision',str(S['FLEET_TREE']),S['FLEET_DIR'],S['FLEET_UNIT'],[1,1,1],34)
    if role=='collector':
        return ('source_paths','revision',str(OLD['TREE']),OLD['kit'](role),OLD['unit'](role),[2,1,0,1,1],56)
    return ('sources','source_revision',str(OLD['TREE']),OLD['kit'](role),OLD['unit'](role),[1,1,1],34)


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
    if role=='fleet':
        assert selectors(role,rows+OVERLAY['ROOT_TESTS'])==rows
    elif role=='native':
        assert selectors(role,OVERLAY['render']()[1]['selectors'][role])==rows
    else:
        assert selectors(role,rows)==rows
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


def build(role,previous,revision,mapping,rows,expected):
    code,manifest=compiler(role,previous,revision,mapping,rows,expected)
    files=helpers()
    return {'build.py':code,'sources.json':manifest,'admit.py':admission(role),**files}


PRODUCTION=HERE.with_name('epoch266_115174703_retained')
D=PRODUCTION.relative_to(HERE.parents[2]).as_posix()+'/'
NR='tools/singleton211-launch/src/native262/foundation_roster'
CMP='tools/horizon266-overlap-compare/src/'
FLEET='jetstreamer-r2/src/fleet/focused_foundation.rs'
NATIVE=NR+'/retained266_115174703.rs'
COLLECTOR=CMP+'terminal/hourly266_115174703.rs'
CHANGED={NR+'.rs',NR+'/disk230.rs',NR+'/focused.rs',NR+'/verification_handoff.rs',FLEET,
         CMP+'main_retained230_next.rs',CMP+'terminal_retained230_next.rs',CMP+'terminal/hourly_retained230_next.rs'}
SHARED={D+'contract.rs',D+'production-contract.json'}
ROSTER=SHARED|{NATIVE,D+'verify_private.py',*OVERLAY['ACTORS'].values()}
OVERLAP=SHARED|{COLLECTOR,D+'epoch-hashes.txt'}
ADDITIONS=ROSTER|OVERLAP
DEPS={
    'native':{S['LIB']:ROSTER,'roster-tests.d':ROSTER,'horizon-native262-foundation-roster.d':set()},
    'collector':{'generate-overlap-visitor.d':set(),'horizon266-overlap-compare.d':OVERLAP,
                 'libjetstreamer_horizon.d':set(),'overlap-tests.d':OVERLAP},
    'fleet':{S['LIB']:ROSTER,'jetstreamer-r2.d':SHARED,'reader-tests.d':SHARED},
}
COUNTS={'native':(371,282),'collector':(173,405),'fleet':(741,84)}
REGISTRY=243


def expected_maps(role, prior, mapping, overlay):
    assert set(overlay['changed'])==CHANGED and len(overlay['paths'])==26
    assert prior.keys()==DEPS[role].keys()
    old=merge(prior)
    assert len(old)==OLD_COUNTS[role][0] and ADDITIONS.isdisjoint(old)
    changed=CHANGED & old.keys()
    assert {n for n,v in old.items() if mapping[n]!=v}==changed
    assert len(changed)=={'native':4,'collector':3,'fleet':5}[role]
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
        assert combined[S['WORKER212']]==S['WORKER212_SHA']
        assert all(combined[source]==digest for source,digest in S['PEERS'].values())
        assert combined[S['WORKER']]==Q['VERIFY_ACTOR']['sha256']
    return result


def public_inputs(previous, maps, overlay, retained):
    assert set(previous)==set(maps)==set(ROLES)
    before,compiled=merge(previous),merge(maps)
    assert len(before)==918 and len(compiled)==926 and len(retained)==1006
    assert before.keys()<=compiled.keys() and compiled.keys()-before.keys()==ADDITIONS
    assert {n for n,v in before.items() if compiled[n]!=v}==CHANGED
    assert overlay['paths'].keys()<=compiled.keys()
    aliases={n:r['compiled_copy'] for n,r in overlay['paths'].items() if n!=r['compiled_copy']}
    assert len(aliases)==len(set(aliases.values()))==18
    current={aliases.get(n,n):digest for n,digest in compiled.items()}
    assert len(current)==len(compiled)
    assert set(current)-retained.keys()==ADDITIONS|{aliases[n] for n in CHANGED}
    published=merge(dict(old=retained,current=current))
    assert len(published)==1022 and overlay['retained_aliases'].items()<=retained.items()
    return compiled,published,aliases
