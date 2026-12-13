"""Recheck every compiled input at its build revision and retained public path."""
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess

V=Path('/var/lib/jetstreamer')
TOOLS=V/'horizon227-checkpoint-98265248-retained-launch-tools-v1'
PLAN=TOOLS/'launch-plan.json'
PROJECTOR='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'
REPO='/home/ubuntu/workspace/jetstreamer'
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch227_after229_dispatch_v1/'
ROLES={'native':(349,225),'collector':(157,377),'fleet':(719,74)}
HANDOFF='tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
PROFILE_SHA='320e3270a358031c464b9eac2056b7c9cc8cb8a6ab7d948cc30d591bb41d1a24'
PREFIX='horizon227-98265248-replay-build-dec13-v1-'


def git(*args,raw=None):
    return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects',
        '-c','safe.directory='+REPO,'-C',REPO,*args],input=raw,timeout=35)


def exact(revision,mapping):
    assert re.fullmatch('[0-9a-f]{40}',revision) and mapping
    keys=sorted(mapping)
    for index in range(0,len(keys),64):
        batch=keys[index:index+64]
        assert all(Path(k).as_posix()==k and not Path(k).is_absolute() and '..' not in Path(k).parts and
                   not any(c in k for c in ('\n','\r',':','\0')) for k in batch)
        data=git('cat-file','--batch',raw=''.join(revision+':'+k+'\n' for k in batch).encode())
        start=0
        for k in batch:
            end=data.index(b'\n',start)
            oid,kind,size=data[start:end].split()
            assert kind==b'blob' and len(oid)==40
            start=end+1;end=start+int(size)
            assert data[end:end+1]==b'\n' and hashlib.sha256(data[start:end]).hexdigest()==mapping[k],k
            start=end+1
        assert len(data)==start


def merge(compiled,files):
    for path,sha in files.items():
        assert re.fullmatch('[0-9a-f]{64}',sha)
        assert compiled.setdefault(path,sha)==sha,path


def published(overlay,compiled):
    assert overlay['schema']=='foundation-227-98265248-controls-triple-overlay-v1'
    assert len(overlay['paths'])==17 and overlay['compiled'] is False
    assert set(overlay['paths'])<=compiled.keys()
    public=dict(overlay['retained'])
    for name,value in compiled.items():
        if name in overlay['paths']:
            entry=overlay['paths'][name]
            assert name in public and entry['compiled_sha256']==value
            alias=entry['compiled_copy']
            assert name!=alias and alias not in compiled
            name=alias
        merge(public,{name:value})
    return public


def controls(reference,bound,ref):
    assert __debug__ and reference['path']==str(PLAN)
    plan=bound(reference)
    assert plan['schema']=='foundation-epoch227-checkpoint-98265248-first-launch-plan-v1'
    assert plan['profile']['sha256']==PROFILE_SHA and plan['publication_authorized'] is False
    assert plan['projector']==ref(TOOLS/'account_controller.py')==dict(path=str(TOOLS/'account_controller.py'),sha256=PROJECTOR)
    assert plan['source_gate']==ref(TOOLS/'source_proof.py') and plan['launcher']==ref(TOOLS/'launch.py')
    tip=git('rev-parse','origin/account-updates').decode().strip()
    rev=plan['source_revision']
    overlay=plan['source_overlay']
    assert plan['base']==overlay['base'] and plan['required_tests']==overlay['selectors']
    assert git('show','-s','--format=%P',rev).decode().strip()==plan['base']
    assert git('show','-s','--format=%P',plan['restored']).decode().strip()==rev
    git('merge-base','--is-ancestor',plan['restored'],tip)
    assert set(ROLES)==set(plan['accepted_controls'])==set(plan['control_drains'])
    compiled={}
    for role,(n,count) in ROLES.items():
        kit=V/(PREFIX+role)
        reference=plan['accepted_controls'][role]
        assert reference==ref(kit/'accepted-build.json')
        accepted=bound(reference)
        assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
        assert accepted['source_revision']==rev and accepted['pid1_success']
        assert len(accepted['source_hashes'])==n and len(accepted['additional_exact_tests'])==count
        for selector,out in accepted['additional_exact_tests'].items():
            assert out.splitlines().count('test '+selector+' ... ok')==1
        assert all(t in accepted['additional_exact_tests'] for t,_ in plan['required_tests'][role])
        review=plan['control_drains'][role]
        assert review['acceptance']==reference and review['drain']==ref(kit/'verified-drain.json')
        drain=bound(review['drain'])
        assert drain['physically_drained'] and drain['unit']==review['unit'] and drain['publication_authorized'] is False
        assert drain['invocation_id']==review['invocation_id']==accepted['invocation_id']
        assert drain['build']==accepted['native_build'] and drain['launch']==accepted['launch']
        assert drain['pid1_success']==accepted['pid1_success']
        assert accepted['artifact']==plan['roster' if role=='native' else role]==ref(accepted['artifact']['path'])
        if role!='collector':
            for file in ('dispatch.py','verify_private.py'):
                assert PACKAGE+file in accepted['source_hashes']
            assert HANDOFF in accepted['source_hashes']
        merge(compiled,accepted['source_hashes'])
    native=bound(plan['native_release'])
    assert native['build']==plan['accepted_controls']['native'] and native['roster']==plan['roster']
    assert native['source_revision']==rev and native['publication_authorized'] is False
    exact(rev,compiled)
    public=published(overlay,compiled)
    for name in ('source_proof.py','launch.py','account_controller.py'):
        merge(public,{PACKAGE+name:ref(TOOLS/name)['sha256']})
    exact(tip,public)
    return plan
