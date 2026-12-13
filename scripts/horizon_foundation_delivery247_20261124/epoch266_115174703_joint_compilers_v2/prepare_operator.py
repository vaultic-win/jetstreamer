"""Prepare only the four corrective controls. All original package files remain sealed."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat

HERE=Path(__file__).resolve().parent
PROD=HERE.with_name('epoch266_115174703_retained')
D=runpy.run_path(str(PROD/'prepare_deployment.py'))
POLICY=runpy.run_path(str(PROD/'source_policy.py'))
OPERATOR=POLICY['STATE']
STATE=POLICY['RUNTIME']
BASE='34f9de1eebefb3f04f6e5151f380c6be9b67452d'
STAGE=Path('/home/ubuntu/.jetstreamer-private/266-115174703-operator-stage-dec13-v2')
ORIGINAL=POLICY['ORIGINAL_SEALS']
SOURCES={name:PROD/name for name in ('launch.py','source_policy.py','source-policy.json')}
SOURCES['source_gate.py']=HERE.with_name('epoch266_115174703_peer_dispatch_v1')/'source_gate.py'
FAILURE=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-115174703-joint-controls-dec13-v1/native-failure.json')
FAIL_SHA='56e2679ddb6820f458c51d93863253c55a075ccec8df6f527264175f3d431b5a'
FAILED_TEST='native262::foundation_roster::focused::tests::startup264_control_memory_matches_the_exact_launch_and_retry'
M=runpy.run_path(str(HERE.with_name('epoch266_115174703_source_inhibited_v3')/'metadata.py'))


def failure(read):
    reference=dict(path=str(FAILURE),sha256=FAIL_SHA)
    d=read(reference)
    assert d['schema']=='foundation-266-115174703-compiler-v1-failure-v1'
    assert d['invocation_id']=='75f75fd92505428794c45a776ca45666'
    assert d['physically_drained'] is d['empty_output'] is True
    assert d['producer_admitted'] is d['publication_authorized'] is d['qualification_accepted'] is False
    assert d['failed_selector']==FAILED_TEST and d['observed_bytes']==244276264960 and d['expected_bytes']==209916526592
    assert d['post']['ExecMainStatus']=='1' and d['post']['Result']=='exit-code'
    assert d['post']['MainPID']==d['post']['ControlPID']=='0' and not d['post']['ControlGroup']
    assert read(d['launch'])==dict(owner=d['owner'],admission=d['admission'])
    admission=read(d['admission'])
    assert admission['unit']==d['unit'] and admission['deployment_plan']==read(d['plan'])['native']['plan']
    assert read(d['contract'])['prepared']==d['plan']
    assert read(d['contract'])['prepared']['sha256']=='94dcdbb07fb781af0e9fc938da0869376f9a36b685c32ca905b87e62fe23f205'
    return reference


def original(read,ref):
    restored=[]
    for folder,digest in ORIGINAL.items():
        binding=dict(path=str(folder/'deployment-seal-receipt.json'),sha256=digest)
        seal=read(binding)
        assert seal['destination']==str(folder) and seal['sealer_sha256']==D['SEALER_SHA']
        assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
        assert all(seal[k] is False for k in ('publication_authorized','remote_mutations','r2_mutations','replay_launch_authorized'))
        assert len(seal['members'])==(13 if folder==STATE else 6)
        for entry in seal['members']:
            p=folder/entry['name']
            assert p.parent==folder and p.resolve(strict=True)==p
            st=p.lstat()
            assert stat.S_ISREG(st.st_mode) and st.st_uid==st.st_gid==0 and st.st_nlink==1
            assert st.st_size==entry['bytes'] and stat.S_IMODE(st.st_mode)==int(entry['mode'],8) and not st.st_mode&0o222
            assert ref(p)==dict(path=str(p),sha256=entry['sha256'])
            if p.name in D['EXPECTED_METADATA']:
                assert entry['sha256']==D['EXPECTED_METADATA'][p.name]
        restored.append(binding)
    return restored


def plan(revision):
    items=[]
    for name,p in SOURCES.items():
        D['source'](p,revision)
        items.append(dict(name=name,source=str(p),mode=0o444,sha256=D['sha'](p)))
    return dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(OPERATOR),members=items)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--revision',required=True)
    args=p.parse_args()
    assert __debug__ and os.geteuid()==0
    git=D['git']
    assert git('rev-parse','HEAD').decode().strip()==args.revision and not git('status','--porcelain')
    git('merge-base','--is-ancestor',BASE,args.revision)
    git('merge-base','--is-ancestor',args.revision,'origin/account-updates')
    for item in (OPERATOR,STAGE,STATE/'admission.json',STATE/'cadence-registration.json',
                 STATE/'qualified-controls-handoff.json',STATE.parent/'horizon266-115174703-retained-private-verification-v1'):
        assert not os.path.lexists(item)
    assert D['sha'](D['SEALER'])==D['SEALER_SHA']
    earlier=failure(M['bound'])
    sources=original(M['bound'],M['reference'])
    body=plan(args.revision)
    STAGE.mkdir(mode=0o700)
    link=D['put'](STAGE/'deployment-plan.json',body)
    cmd=[str(D['SEALER']),link['path'],'--plan-sha256',link['sha256'],'--self-sha256',D['SEALER_SHA']]
    result=dict(revision=args.revision,plan=link,seal_command=cmd,v1_seals=sources,
                failed_compiler=earlier,compiler_started=False,publication_authorized=False)
    proof=D['put'](STAGE/'prepared.json',result)
    print(json.dumps(dict(result,prepared=proof),sort_keys=True))


if __name__=='__main__':
    main()
