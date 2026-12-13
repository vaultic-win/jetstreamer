"""Reproduce the failed V5 input set, then correct only four test modules."""
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
J=runpy.run_path(str(HERE/'joint.py'))
Q=J['Q']
K=J['K']
CHANGED=J['CHANGED']|Q['REPAIRS'].keys()
SHA=Q['sha']


def repaired(values,overlay):
    data=dict(values)
    for key,row in Q['REPAIRS'].items():
        raw=(HERE.parents[2]/row['compiled_copy']).read_bytes()
        assert SHA(raw)==row['compiled_sha256']
        name=raw.decode()
        marker='fn '+Q['UNION_TESTS'][list(Q['REPAIRS']).index(key)].split('::')[-1]+'()'
        before,rest=values[key].split(marker)
        old,after=rest.split('\n    }',1)
        assert '#[cfg(test)]' in before and name.startswith(before+marker) and name.endswith('\n    }'+after)
        assert SHA(values[key].encode())==overlay['paths'][key]['compiled_sha256']
        assert name.count('focused::RETAINED_99958116_RETRY_231_WATCHER.terminal_unit')==2
        data[key]=name
    return data,dict(overlay,paths=overlay['paths']|Q['REPAIRS'])


def from_actual(accepted_sha):
    values,overlay,pre=J['from_actual'](accepted_sha)
    fixed,tag=repaired(values,overlay)
    return fixed,tag,pre


def extend_maps(builds,preflight):
    maps,overlay=J['extend_maps'](builds,preflight)
    values,view=J['render'](preflight)
    assert overlay==view
    fixed,tag=repaired(values,view)
    for role in Q['ROLES']:
        changed=set()
        for rows in maps[role].values():
            for key in rows.keys()&Q['REPAIRS'].keys():
                assert rows[key]==SHA(values[key].encode())
                rows[key]=SHA(fixed[key].encode())
                changed.add(key)
        assert changed==(set() if role=='collector' else set(Q['REPAIRS']))
    return maps,tag


def public_inputs(maps,overlay,prior,base,private,restored):
    assert (base,private,restored)==(Q['BASE_REV'],Q['PRIVATE_REV'],Q['RESTORED_REV'])
    compiled=K['merge']({role:K['merge'](rows) for role,rows in maps.items()})
    aliases=dict(prior['aliases'])
    aliases.update({p:r['compiled_copy'] for p,r in overlay['paths'].items() if p!=r['compiled_copy']})
    current={aliases.get(k,k):h for k,h in compiled.items()}
    assert len(current)==len(compiled)==947 and not Q['SUPPLEMENTAL'].intersection(current)
    retained=overlay['retained_aliases']
    complete=K['merge'](dict(prior=prior['published'],retained=retained,current=current))
    supplement={key:complete.pop(key) for key in Q['SUPPLEMENTAL']}
    assert len(complete)==1070 and prior['published'].items()<=complete.items()
    assert current.items()<=complete.items()
    return dict(schema=Q['POLICY'],base=base,private=private,restored=restored,aliases=aliases,
        published=complete,supplemental_published=supplement,compiled_unique=947,failed_attempt=Q['FAILURE'],
        publication_authorized=False,admission_issued=False)


def check_tree(mapping,policy,git=None):
    if git is None:
        def git(*args):
            return subprocess.check_output(['git','--no-replace-objects','-C',str(Q['TREE']),*args],timeout=90)
    base,private,restored=(policy[k] for k in ('base','private','restored'))
    tip=git('rev-parse','origin/account-updates').decode().strip()
    assert (base,private,restored)==(Q['BASE_REV'],Q['PRIVATE_REV'],Q['RESTORED_REV'])
    git('merge-base','--is-ancestor',Q['PREVIOUS'][2],base)
    for before,after in ((base,private),(private,restored)):
        assert git('show','-s','--format=%P',after).decode().strip()==before
    git('merge-base','--is-ancestor',restored,tip)
    active,public,overlay=J['publication']()
    fixed,view=repaired({p:v.decode() for p,v in active.items()},overlay)
    assert len(active)==48 and len(public)==57
    def changes(a,b):
        return J['list_paths'](git('diff','--name-only','-z','--no-renames',a,b,'--'))
    changed={r['compiled_copy'] for r in Q['REPAIRS'].values()}
    assert changes(base,restored)==changed and all(not git('ls-tree','-z',base,'--',p) for p in changed)
    assert changes(base,private)<=set(active) and CHANGED<=changes(base,private)
    assert changes(private,restored)<=set(active)|changed
    complete=policy['published']|policy['supplemental_published']
    for path,content in public.items():
        assert content==git('show',base+':'+path)==git('show',restored+':'+path)==git('show',tip+':'+path)
        assert SHA(content)==complete[path]
    for path,text in fixed.items():
        copy=view['paths'][path]['compiled_copy']
        assert git('show',private+':'+path)==text.encode()==git('show',restored+':'+copy)==git('show',tip+':'+copy)
        assert mapping[path]==policy['published'][copy]==SHA(text.encode())
    return dict(private_changes=sorted(changes(base,private)),additive_restored=sorted(changed),checked_tip=tip)
