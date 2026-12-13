"""Pure joint E231 and E229 transformations over all three accepted E227 maps.

The E231 amendment is an intermediate source view only. No synthesized view
is ever interpreted as a successful compiler run or a deployment receipt.
"""
from pathlib import Path
import ast
import re
import runpy

if not __debug__:
    raise RuntimeError('assertions required')
HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'joint_qualification.py'))
R=runpy.run_path(str(HERE/'render.py'))
E,M,K,P=(R[k] for k in ('E','M','K','P'))
NAME,ALIAS,ORIGINAL,SHA,ROLES,COUNTS=(Q[k] for k in ('NAME','ALIAS','ORIGINAL','sha','ROLES','COUNTS'))
ACTOR=Q['NAME229']
PREFLIGHT=Q['PREFLIGHT']['sha256']
PEER=Q['NAME227']
VERIFY=E['N']['VERIFY']
EXTEND={role:{leaf:paths|({PEER} if role!='collector' else set())
                    for leaf,paths in rows.items()} for role,rows in R['EXTEND'].items()}
PEER_FOLDER=HERE.with_name('epoch227_98265248_after231_229_dec13')
assert E['N']['ACTOR']==NAME and R['N']['vv']==ACTOR
assert M['PRIOR']==PREFLIGHT and P['V5']==Q['PARENT229']
CHANGED=R['CHANGED']|E['CHANGED']
ADDED=R['ADDED']|E['ADDED']|{PEER}
assert CHANGED.isdisjoint(ADDED)


def patch(raw,edits):
    active=raw
    for old,new in edits:
        assert active.count(old)==1 and new not in active and old!=new,old
        active=active.replace(old,new)
    restored=active
    for old,new in reversed(edits):
        assert restored.count(new)==1
        restored=restored.replace(new,old)
    assert restored==raw
    return active


def actor(raw):
    """Keep the private include path canonical and publish all changed bytes separately."""
    assert SHA(raw.encode())==ORIGINAL
    changes=[('8764662b89645f9f9ad351f1d08e83cdc380b398a8c9cd782e6082ebf3350aff',
              '3775dac894a0d9ff3c35685697d125afa9aa454db7b907e31ac06a7694f8ce3e'),
             ('policy["schema"]=="foundation-231-99958116-after227-source-policy-v1"',
              'policy["schema"]=="'+Q['POLICY']+'"'),
             ('policy["compiled_unique"]==940 and len(manifest)==1054',
              'policy["compiled_unique"]=='+str(Q['UNIQUE'])+' and len(manifest)=='+str(Q['PUBLISHED'])),
             ('assert expected_path=="'+NAME+'"','assert expected_path=="'+ALIAS+'"')]
    changed=patch(raw,changes)
    assert changed.count('ACTOR_SOURCE = "'+NAME+'"')==1
    assert 'build["source_hashes"][ACTOR_SOURCE] == actor["sha256"]' in changed
    ast.parse(changed)
    return changed


def original_paths(raw):
    return set(re.findall(r'"[^"\n]+[.](?:py|service)"',raw))


def render(preflight_sha=PREFLIGHT):
    assert preflight_sha==PREFLIGHT
    values,old=R['render']()
    assert old['paths'][NAME]==dict(compiled_copy=NAME,compiled_sha256=ORIGINAL)
    assert old['retained_aliases'][NAME]==ORIGINAL
    values[NAME]=actor(values[NAME])
    old['paths'][NAME]=dict(compiled_copy=ALIAS,compiled_sha256=SHA(values[NAME].encode()))
    assert 'policy["compiled_unique"]=='+str(Q['UNIQUE'])+' and len(manifest)=='+str(Q['PUBLISHED']) in values[ACTOR]
    peer_module=runpy.run_path(str(PEER_FOLDER/'registry.py'))
    registered,peer,content,test=peer_module['render'](values[VERIFY])
    assert peer==PEER and test==Q['EXTRA227'] and content==(PEER_FOLDER/'dispatch.py').read_text()
    assert registered!=values[VERIFY] and PEER in registered and NAME in registered and ACTOR in registered
    assert original_paths(values[VERIFY])<=original_paths(registered)
    ast.parse(content)
    values[VERIFY]=registered
    values[PEER]=content
    old['paths'][VERIFY]['compiled_sha256']=SHA(registered.encode())
    old['paths'][PEER]=dict(compiled_copy=PEER,compiled_sha256=SHA(content.encode()))
    old['added']=sorted(set(old['added'])|{PEER})
    peers=dict(native=[test],collector=[],fleet=[])
    old['selectors']['native'].append(test)
    combined={k:old['additional_231'][k]+old['additional_229'][k]+peers[k] for k in ROLES}
    for k in ROLES:
        assert len(combined[k])==COUNTS[k][1]-Q['P']['COUNTS'][k][1]
        assert old['selectors'][k][-len(combined[k]):]==combined[k]
    assert set(values)==old['paths'].keys()
    assert len({p['compiled_copy'] for p in old['paths'].values()})==len(values)
    assert all(SHA(v.encode())==old['paths'][p]['compiled_sha256'] for p,v in values.items())
    return values,dict(old,schema='foundation-229-99001853-joint-overlay-v5',additional_joint=combined,
        additional_peers=peers,expected_unique_published=Q['PUBLISHED'],
        expected_counts={k:list(v) for k,v in COUNTS.items()},joint_231_actor_alias=ALIAS,
        retained_231_actor_sha256=ORIGINAL,active_231_actor_sha256=old['paths'][NAME]['compiled_sha256'],
        qualified_predecessor=Q['QUAL227'],production_admitted=False,publication_authorized=False)


def from_actual(accepted_sha):
    # Recompute both genuine preflights, including the kernel and copied-worker evidence.
    assert accepted_sha==Q['ACTOR']['sha256']
    _,_,pre=E['from_actual'](accepted_sha)
    assert pre==Q['PREFLIGHT']
    before,old=R['from_actual']()
    final,overlay=render(pre['sha256'])
    assert {path for path in before if before[path]!=final[path]}=={NAME,VERIFY}
    assert set(final)-set(before)=={PEER}
    assert all(old['selectors'][k]+overlay['additional_peers'][k]==overlay['selectors'][k] for k in ROLES)
    return final,overlay,pre


def extend_maps(builds,preflight_sha=PREFLIGHT):
    assert preflight_sha==PREFLIGHT and set(builds)==set(ROLES)
    # Compose exact deltas on genuine receipts. The intermediate maps carry
    # no test results, acceptance schema, release, artifact, invocation or PID.
    maps,basis=E['extend_maps'](builds,preflight_sha)
    values,overlay=render()
    prior=E['D']['composed']()[0]
    joint={}
    assert set(values)-set(prior)==ADDED
    assert {p for p in prior if prior[p]!=values[p]}==CHANGED
    for role in ROLES:
        original=builds[role]
        with231=maps[role]
        old=original[K['DEPFILES'][role]]
        changed=EXTEND[role]
        assert changed.keys()<=old.keys() and with231.keys()==old.keys()
        for leaf,additions in changed.items():
            assert all(M['D'][next(k for k,v in R['N'].items() if v==path)] in with231[leaf] for path in additions-{PEER})
            if PEER in additions:assert VERIFY in with231[leaf] and PEER not in with231[leaf]
        for leaf,rows in old.items():
            assert not ADDED.intersection(rows)
            assert set(with231[leaf])==rows.keys()|E['EXTEND'][role].get(leaf,set())
        joint[role]={leaf:{k:SHA(values[k].encode()) if k in values else row[k]
                    for k in sorted(row.keys()|changed.get(leaf,set()))} for leaf,row in with231.items()}
        for name,rows in joint[role].items():
            assert rows.keys()==old[name].keys()|changed.get(name,set())|E['EXTEND'][role].get(name,set())
            assert {p for p in old[name] if rows[p]!=old[name][p]}==CHANGED&old[name].keys()
        selectors=overlay['additional_joint'][role]
        assert set(item['name'] for item in selectors).isdisjoint(original['additional_exact_tests'])
        assert overlay['selectors'][role]==basis['selectors'][role]+overlay['additional_229'][role]+overlay['additional_peers'][role]
        assert (len(K['merge'](joint[role])),len(original['additional_exact_tests'])+len(selectors))==COUNTS[role]
    assert joint['native'][K['LIB']]==joint['fleet'][K['LIB']]
    merged=K['merge']({r:K['merge'](row) for r,row in joint.items()})
    assert len(merged)==Q['UNIQUE']
    assert all(merged[p]==SHA(text.encode()) for p,text in values.items())
    return joint,overlay


def public_inputs(maps,overlay,prior,base,private,restored):
    assert prior['schema']=='foundation-227-98265248-after256-joint-source-policy-v1'
    assert tuple(prior[k] for k in ('base','private','restored'))==Q['PREVIOUS']
    assert len(prior['published'])==1043 and prior['compiled_unique']==936
    compiled=K['merge']({role:K['merge'](rows) for role,rows in maps.items()})
    aliases=dict(prior['aliases'])
    aliases.update({p:r['compiled_copy'] for p,r in overlay['paths'].items() if p!=r['compiled_copy']})
    assert aliases[NAME]==ALIAS and ACTOR not in aliases
    assert len(set(aliases.values()))==len(aliases) and set(aliases)<=compiled.keys()
    current={aliases.get(k,k):v for k,v in compiled.items()}
    assert len(current)==len(compiled)==Q['UNIQUE']
    published=K['merge'](dict(prior=prior['published'],retained=overlay['retained_aliases'],current=current))
    assert len(published)==overlay['expected_unique_published']==Q['PUBLISHED']
    assert published[NAME]==ORIGINAL and published[ALIAS]!=ORIGINAL
    assert len({base,private,restored})==3 and all(re.fullmatch('[0-9a-f]{40}',v) for v in (base,private,restored))
    return dict(schema=Q['POLICY'],base=base,private=private,restored=restored,aliases=aliases,
                published=published,compiled_unique=Q['UNIQUE'],publication_authorized=False,admission_issued=False)


def publication():
    """Return exact private source and additive restored siblings without Git writes."""
    values,overlay=render()
    intermediate,basis=E['render'](PREFLIGHT)
    retained={}
    for src,view in ((intermediate,basis),(values,overlay)):
        for path,row in view['paths'].items():
            public=row['compiled_copy']
            body=src[path].encode()
            assert SHA(body)==row['compiled_sha256']
            assert retained.setdefault(public,body)==body
    assert SHA(retained[NAME])==ORIGINAL
    for p,text in values.items():
        assert retained[overlay['paths'][p]['compiled_copy']]==text.encode()
    return {p:text.encode() for p,text in values.items()},retained,overlay


def verify(bindings,read,git,tip,expected_contract):
    return Q['validate_controls'](bindings,read,git,tip,expected_contract)


def list_paths(data):
    if data==b'':return set()
    assert data.endswith(b'\0')
    items=data[:-1].decode().split('\0')
    assert len(items)==len(set(items))
    for path in items:
        assert path==str(Path(path)) and not path.startswith('/') and '..' not in Path(path).parts
        assert path.isprintable() and ':' not in path
    return set(items)


def check_tree(mapping,policy,git=None):
    """Prove the exact two publication commits, including restoration of every original."""
    if git is None:
        import subprocess
        def git(*args):
            return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(Q['TREE']),
                                          '-C',str(Q['TREE']),*args],timeout=90)
    base,private,restored=(policy[k] for k in ('base','private','restored'))
    tip=git('rev-parse','origin/account-updates').decode().strip()
    assert all(re.fullmatch('[0-9a-f]{40}',r) for r in (base,private,restored,tip))
    for before,after in ((base,private),(private,restored)):
        assert git('show','-s','--format=%P',after).decode().strip()==before
    git('merge-base','--is-ancestor',Q['PREVIOUS'][2],base)
    git('merge-base','--is-ancestor',restored,tip)
    active,public,overlay=publication()
    assert all(mapping[p]==SHA(text) for p,text in active.items())
    def changes(a,z):
        return list_paths(git('diff','--name-only','-z','--no-renames',a,z,'--'))
    before=changes(base,private)
    after=changes(base,restored)
    # Preserve the exact V1-E227 registry and every historical alias.
    assert before<=set(active) and NAME in before and CHANGED<=before
    assert after<=set(public) and ALIAS in after
    assert all(not git('ls-tree','-z',base,'--',p) for p in after)
    assert changes(private,restored)<=(set(active)|set(public))
    assert SHA(git('show',base+':'+NAME))==ORIGINAL
    assert all(git('show',restored+':'+p)==body==git('show',tip+':'+p)
               for p,body in public.items())
    assert all(git('show',private+':'+p)==body for p,body in active.items())
    for p in before:
        row=overlay['paths'][p]
        if p!=row['compiled_copy']:
            assert git('show',base+':'+p)==git('show',restored+':'+p)==git('show',tip+':'+p)
        else:
            assert git('show',private+':'+p)==git('show',restored+':'+p)
    assert all(policy['published'][p]==SHA(value) for p,value in public.items())
    assert len(policy['published'])==Q['PUBLISHED'] and policy['aliases'][NAME]==ALIAS
    return dict(private_changes=sorted(before),additive_restored=sorted(after),checked_tip=tip)
