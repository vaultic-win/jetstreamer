"""Bind the accepted source candidate and Rust-seal the exact four-checkpoint fixture."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
V = Path('/var/lib/jetstreamer')
KIT = V/'horizon266-115150480-retained-workerless-dec12-v1'
COMPILER = V/'horizon266-115150480-retained-source-build-dec12-v1'
SEALER = V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
SOURCE_REV = '7ed7ee0f64e40dd3946593793e034c8731c78db4'
SOURCE_PATH = 'tools/horizon257-source-profile/src/bin/epoch266_115150480_retained_source.rs'
SOURCE_SHA = '594d89b6fa1bd7fdad78467b4450c1a0dc10433b75b80d2e34b0f9218cd29c6c'
STAGE = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115150480/sealed-namespace-inputs-dec12-v1')

def ref(path):
    p = Path(path)
    assert p.resolve()==p and p.is_file() and p.stat().st_nlink==1
    return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())

def save(path, obj):
    data=(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()
    if path.exists():
        assert path.resolve()==path and path.stat().st_uid==0 and not path.stat().st_mode&0o222 and path.read_bytes()==data
    else:
        with path.open('xb') as f:
            f.write(data)
            os.fchmod(f.fileno(),0o400)
            f.flush()
            os.fsync(f.fileno())
    return ref(path)

def check_source(sha):
    p=COMPILER/'accepted-build.json'
    assert p.stat().st_uid==0 and not p.stat().st_mode&0o222 and ref(p)['sha256']==sha
    accepted=json.loads(p.read_bytes())
    assert accepted['build_checkout_revision']==SOURCE_REV and accepted['source_hashes']=={SOURCE_PATH:SOURCE_SHA}
    assert accepted['cgroup_drained'] and accepted['pid1_success'] and accepted['actual_source_validation_succeeded']
    assert accepted['normal_test_count']==12 and accepted['tests_passed']
    build_ref=accepted['build'];assert ref(COMPILER/'output/build.json')==build_ref
    built=json.loads(Path(build_ref['path']).read_bytes())
    assert all(accepted[k]==v for k,v in built.items())
    launch=accepted['launch'];assert ref(COMPILER/'launch.json')==launch
    assert json.loads(Path(launch['path']).read_bytes())['owner']['InvocationID']==built['invocation_id']
    candidate=COMPILER/'output/source-candidate.json'
    assert ref(candidate)==built['proposal'] and candidate.stat().st_uid==0 and not candidate.stat().st_mode&0o222
    return dict(schema='foundation-266-115150480-fixture-source-binding-v1',acceptance=ref(p),proposal=ref(candidate))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('source_acceptance_sha256');opt=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    binding=check_source(opt.source_acceptance_sha256)
    git=['git','-c','safe.directory='+str(ROOT),'-C',str(ROOT)]
    assert not subprocess.check_output([*git,'status','--porcelain'])
    tip=subprocess.check_output([*git,'rev-parse','origin/account-updates'],text=True).strip()
    current=subprocess.check_output(['sudo','-n','-u','ubuntu','--preserve-env=SSH_AUTH_SOCK',*git,'ls-remote','origin','refs/heads/account-updates'],text=True).split()[0]
    assert tip==current
    for name in ['fixture.py','epoch-hashes.txt','seal_namespace.py']:
        path=HERE/name
        assert hashlib.sha256(subprocess.check_output([*git,'show',tip+':'+str(path.relative_to(ROOT))])).hexdigest()==ref(path)['sha256']
    STAGE.mkdir(mode=0o700,exist_ok=True)
    assert STAGE.resolve()==STAGE and STAGE.stat().st_uid==0 and STAGE.stat().st_mode&0o7777==0o700
    save(STAGE/'source-binding.json',binding)
    for name in ['fixture.py','epoch-hashes.txt']:
        to=STAGE/name;data=(HERE/name).read_bytes()
        if not to.exists():
            with to.open('xb') as f:
                f.write(data);os.fchmod(f.fileno(),0o400);f.flush();os.fsync(f.fileno())
        assert to.read_bytes()==data and to.resolve()==to and to.stat().st_uid==0 and not to.stat().st_mode&0o222
    # Assemble the exact profile against real accepted inputs before creating the canonical kit.
    fixture=runpy.run_path(str(STAGE/'fixture.py'))
    profile=fixture['profile'];profile.__globals__['KIT']=STAGE
    prepared=profile()
    assert prepared['source']==binding['proposal'] and prepared['last_slot']==115150480
    assert prepared['argv'][7].endswith('115133734-115150480.jet') and len(prepared['readonly_bindings'])==5
    members=[dict(name=name,source=str(STAGE/name),sha256=ref(STAGE/name)['sha256'],mode=292)
             for name in ['fixture.py','epoch-hashes.txt','source-binding.json']]
    plan=save(STAGE/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members))
    assert ref(SEALER)['sha256']==SEALER_SHA
    if not KIT.exists():
        subprocess.run([str(SEALER),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER_SHA],check=True)
    receipt=json.loads((KIT/'deployment-seal-receipt.json').read_bytes())
    assert receipt['plan_sha256']==plan['sha256'] and receipt['sealer_sha256']==SEALER_SHA
    for item in members:
        assert ref(KIT/item['name'])['sha256']==item['sha256']
    actual=runpy.run_path(str(KIT/'fixture.py'))['profile']()
    assert actual['source_acceptance']==binding['acceptance'] and actual['argv'][5]=='--epoch-hashes='+str(KIT/'epoch-hashes.txt')
    print(json.dumps(dict(seal=ref(KIT/'deployment-seal-receipt.json'),source=actual['source'],argv=['sudo','-n','/usr/bin/python3','-IB',str(KIT/'fixture.py'),'qualify'],fixture_started=False)))

if __name__=='__main__':
    main()
