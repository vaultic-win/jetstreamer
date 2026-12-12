"""Bind the accepted source candidate and Rust-seal the exact five-checkpoint fixture."""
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
KIT = V/'horizon266-115155416-retained-workerless-dec12-v2'
COMPILER = V/'horizon266-115155416-retained-source-build-dec12-v1'
SEALER = V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
SOURCE_REV = '4cac80288c4577fe5dd362f9b67a058dc326c7cc'
SOURCE_PATH = 'tools/horizon257-source-profile/src/bin/epoch266_115155416_retained_source.rs'
SOURCE_SHA = 'e79dcfa3e17be181010ad75d7e56decdca9fda9158c8afb85ada4c24bc897429'
STAGE = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115155416/sealed-namespace-inputs-dec12-v2')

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
    directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(directory)
    finally:os.close(directory)
    return ref(path)

def check_source(sha):
    return runpy.run_path(str(HERE/'namespace_inputs.py'))['source_binding'](sha)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('source_acceptance_sha256');opt=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    binding=check_source(opt.source_acceptance_sha256)
    check=runpy.run_path(str(HERE/'namespace_inputs.py'))
    assert opt.source_acceptance_sha256==check['ACCEPTED_SOURCE']
    failure=check['validate_failure_binding'](check['failure_binding']())
    git=['git','-c','safe.directory='+str(ROOT),'-C',str(ROOT)]
    assert not subprocess.check_output([*git,'status','--porcelain'])
    tip=subprocess.check_output([*git,'rev-parse','origin/account-updates'],text=True).strip()
    current=subprocess.check_output(['sudo','-n','-u','ubuntu','--preserve-env=SSH_AUTH_SOCK',*git,'ls-remote','origin','refs/heads/account-updates'],text=True).split()[0]
    assert tip==current
    for name in ['fixture.py','namespace_inputs.py','mount_namespace.py','epoch-hashes.txt','seal_namespace.py']:
        path=HERE/name
        assert hashlib.sha256(subprocess.check_output([*git,'show',tip+':'+str(path.relative_to(ROOT))])).hexdigest()==ref(path)['sha256']
    STAGE.mkdir(mode=0o700,exist_ok=True)
    assert STAGE.resolve()==STAGE and STAGE.stat().st_uid==0 and STAGE.stat().st_mode&0o7777==0o700
    save(STAGE/'source-binding.json',binding)
    save(STAGE/'failure-binding.json',failure)
    for name in ['fixture.py','namespace_inputs.py','mount_namespace.py','epoch-hashes.txt']:
        to=STAGE/name;data=(HERE/name).read_bytes()
        if not to.exists():
            with to.open('xb') as f:
                f.write(data);os.fchmod(f.fileno(),0o400);f.flush();os.fsync(f.fileno())
        assert to.read_bytes()==data and to.resolve()==to and to.stat().st_uid==0 and not to.stat().st_mode&0o222
    # Assemble the exact profile against real accepted inputs before creating the canonical kit.
    fixture=runpy.run_path(str(STAGE/'fixture.py'))
    profile=fixture['profile'];profile.__globals__['KIT']=STAGE
    prepared=profile()
    assert prepared['source']==binding['proposal'] and prepared['last_slot']==115155416
    assert prepared['argv'][7].endswith('115133734-115155416.jet') and len(prepared['readonly_bindings'])==5 and prepared['worker_binding']['kind']=='worker'
    members=[dict(name=name,source=str(STAGE/name),sha256=ref(STAGE/name)['sha256'],mode=292)
             for name in ['fixture.py','namespace_inputs.py','mount_namespace.py','epoch-hashes.txt','source-binding.json','failure-binding.json']]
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
