"""Exact E253 delivery pair, V3 collector and the post-cut strict handoff."""
from pathlib import Path
import hashlib
import json
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
KEYS=('native','collector','fleet','release','native_drain','collector_drain','fleet_drain')
ACCEPTED='e232b47b6444f718ec8efb21c53de880ff890f12adef3af17f97e6f937336bf3'
SPEC='fe85015e31840b6d947b5d15b03bbc0aef898dac3efe11e3159915dddf470b4b'
CLAIM='6cdc8bff16dc1df5bf512cf25f49184606ee895fdc2f8546509922a5a0dcbcfa'
DONOR='be6e7053fd53a50ce42f2723799cec519128d9eb71581dade188fec9432913dd'


def arguments(*digests):
    data=(HERE/'accepted-controls.json').read_bytes()
    assert hashlib.sha256(data).hexdigest()==ACCEPTED
    refs=json.loads(data)
    assert set(refs)==set(KEYS) and tuple(refs[k]['sha256'] for k in KEYS)==digests
    return refs


def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def ref(p):return dict(path=str(p),sha256=sha(p))


def tip():
    tree=Path('/home/ubuntu/workspace/jetstreamer')
    def git(*args):
        return subprocess.check_output(['runuser','-u','ubuntu','--','git','-c',
            'safe.directory='+str(tree),'-C',str(tree),*args],timeout=90,text=True).strip()
    rev=git('rev-parse','origin/account-updates')
    assert git('ls-remote','origin','refs/heads/account-updates').split()==[rev,'refs/heads/account-updates']
    return rev


def context(bound):
    return dict(sha=sha,ref=ref,tip=tip,bound=bound)


def selection_fields(refs,row):
    assert row['release']==refs['release'] and row['compiled_source_count']==854
    info=row['current_controls']
    assert info['route']=='upload_controls253' and info['joint_control']['sha256']==SPEC
    assert info['delivery253']['claim']['sha256']==CLAIM
    x=info['reviewed']
    pair=x['upload_controls253']
    assert pair['private']=='07acf786e60b46e32edc11dde81a2fd270dcbd55'
    assert pair['release']==refs['release'] and pair['collector']==refs['collector']
    for k in ('native','collector','fleet'):
        data=x['startup'] if k=='collector' else pair
        assert data['builds'][k]==refs[k] and data['drains'][k]==refs[k+'_drain']
    assert info['closed229']['strict']['sha256']=='ebb47b67bf3c61c0d6cec9bfd10d491ee9891823275fda9ab8547bd8acdc349e'
    assert info['closed229']['full']['sha256']=='f8ca3c1c459f52c2317d327f615c0a71ccfc019c48341c16914e59e8d95b24a4'


def validate(refs,report,bound):
    assert refs==arguments(*[refs[k]['sha256'] for k in KEYS])
    cur=runpy.run_path(str(HERE/'current_controls.py'))
    selection=cur['selections'](context(bound),refs['release'],report)
    selection_fields(refs,selection)
    prior=bound(dict(path='/var/lib/jetstreamer/horizon266-115167580-retained-source-build-dec12-v1/accepted-build.json',sha256=DONOR))
    recipe=bound(ref(HERE/'recipe.json'))
    assert prior['pid1_success'] and all(prior[k] is True for k in ('tests_passed','cgroup_drained',
        'actual_metadata_test_succeeded','actual_source_validation_succeeded'))
    assert all(recipe[k]==prior[k] for k in ('rustc','dependencies'))
    assert [c['phase'] for c in recipe['commands']]==[c['phase'] for c in prior['commands']]
    for i in (0,3):
        assert recipe['commands'][i]['argv'][:14]==prior['commands'][i]['argv'][:14]
    return selection


def evidence(census,delivery,docs):
    active=delivery['UNIT'] in census['owners']
    assert docs is not None
    expected=docs['claim']['evidence'][1] if active else None
    assert census.get('active_delivery_253_launch')==expected
    charged=census['capacity'].get('active_delivery_253_evidence_bytes',0)
    assert type(charged) is int and charged==((1<<30) if active else 0)
    assert (docs['completion'] is None)==active


def check_fit(census,fit,selection,bound,cpus,ram,disk):
    assert (cpus,ram,disk)==({0,1},1<<30,128<<20)
    cur=runpy.run_path(str(HERE/'current_controls.py'))
    C=context(bound)
    cur['fresh'](C,census,selection,fit)
    _,delivery,post=cur['modules'](C)
    cfg=bound(selection['current_controls']['configuration'])
    evidence(census,delivery,delivery['checked'](post,cfg,bound))
