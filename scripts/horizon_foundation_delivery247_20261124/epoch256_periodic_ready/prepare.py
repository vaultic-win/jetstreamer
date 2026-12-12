"""Render inert fleet qualification metadata after the real plan exists.

No executable is described or invoked. No staging in any active kit.
The owner separately reviews, seals, admits and checks the real build.
"""
from pathlib import Path
import argparse
import ast
import json
import os
import re
import runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'review.py'))
Q,REV=M['Q'],M['REV']
digest,git,blobs,raw,doc=(M[k] for k in ('digest','git','blobs','raw','doc'))
ROOTS=('tools/horizon257-source-profile','tools/singleton211-launch','jetstreamer-r2/src',
       'jetstreamer-horizon-observe/src','scripts/horizon_foundation_delivery247_20261124')
OLD=Path(Q['accepted']['fleet']['path']).parent
TARGET=Path('/var/lib/jetstreamer/horizon256-periodic-ready-fleet-build-v1')
OLD_UNIT='qa-foundation-256-delivery-controls-v1002-dec12-v1-fleet.service'
UNIT='qa-foundation-256-periodic-ready-fleet-build-v1.service'
OLD_RELEASE='horizon212-91677935-controls-retained-v998-dec12-v1-native/native-roster-release.json'
OLD_SHA='4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111'
PLAN=Path(Q['plan_location'])

def encode(obj):
    return (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()

def once(src,old,new):
    assert old!=new and src.count(old)==1,(old[:80],src.count(old))
    return src.replace(old,new)

def valid_digest(s):
    assert re.fullmatch('[a-f0-9]{64}',s) and int(s,16)>0
    return s

def relocate_commands(tree):
    assert tree.is_absolute() and not any(s.isspace() for s in str(tree))
    assert str(tree)!=Q['donor_tree']
    outputs=[]
    for command in Q['commands']:
        assert sum(Q['donor_tree'] in arg for arg in command)==1
        outputs.append([arg.replace(Q['donor_tree'],str(tree)) for arg in command])
    return outputs

def guard(plan_sha,registry_sha):
    return ("assert sh("+repr(str(PLAN))+")=="+repr(valid_digest(plan_sha))+"\n"
            "assert sh(kit/'native-registry-tests.json')=="+repr(valid_digest(registry_sha))+"\n")

def new_tests():
    extra=''
    for name,ignored in M['NEW_TESTS'].items():
        args=(['--ignored'] if ignored else [])+['--exact',name,'--test-threads=1']
        extra+=("output=run(tests,*"+repr(args)+")\n"
                "assert output.splitlines().count('running 1 test')==1\n"
                "assert output.splitlines().count("+repr('test '+name+' ... ok')+")==1\n"
                "assert '1 passed; 0 failed; 0 ignored;' in output\n"
                "additional_tests["+repr(name)+"]=output\n")
    return extra

def metadata(tree,mapping,plan_sha):
    prior=doc('description')
    assert prior['source_revision']==Q['donor_revision'] and set(prior['sources'])<=set(mapping)
    for key,sha in prior['sources'].items():
        assert mapping[key]==(M['PRIVATE_STATUS'] if key==M['MODULE'] else sha),key
    assert mapping[M['NEW']]==M['NEW_SHA'] and mapping[M['COPY']]==M['PRIVATE_STATUS']
    for key,sha in M['predict'](doc('fleet')['source_hashes']).items():
        assert mapping[key]==sha,key
    for key in ['commands','additional_env','dependency_hashes','compiler']:
        assert prior[key]==Q[key]
    desc=dict(prior,sources=mapping,commands=relocate_commands(tree),source_revision=REV)
    registry=doc('registry')
    assert registry['native_source_revision']==registry['source_revision']==Q['donor_revision']
    assert registry['native_acceptance']==Q['accepted']['native']
    assert registry['native_release']==Q['accepted']['release']
    assert len(registry['selectors'])==88 and registry['fleet_test_execution_claimed'] is False
    updated=encode(dict(registry,source_revision=REV))
    checks=guard(plan_sha,digest(updated))
    source=raw('build_actor').decode()
    for a,b in [(str(OLD),str(TARGET)),(Q['donor_tree'],str(tree)),(OLD_UNIT,UNIT),(Q['donor_revision'],REV)]:
        source=once(source,a,b)
    begin=source.rindex('assert set(sources) <= set(')
    end=source.index('coverage_names=sorted(sources)',begin)
    def coverage(names):
        scope=repr(sorted(names))
        return ('assert set(sources) <= set('+scope+')\nfor coverage_name in '+scope+':\n'
                '    sources[coverage_name]=ref(tree/coverage_name)["sha256"]\n')
    assert source[begin:end]==coverage(prior['sources'])
    source=source[:begin]+coverage(mapping)+source[end:]
    source=once(source,"registry=json.loads((kit/'native-registry-tests.json').read_bytes())",
                checks+"registry=json.loads((kit/'native-registry-tests.json').read_bytes())")
    source=once(source,"\ncompiled={}","\n"+new_tests()+checks+"compiled={}")
    assert 'periodic_suite=run(tests,' in source
    assert 'os.sched_getaffinity(0)=={0,1,2,3}' in source
    ast.parse(source)
    release=Q['accepted']['release']
    admit=raw('admit_actor').decode()
    for a,b in [(OLD.name,TARGET.name),(OLD_UNIT,UNIT),
                (OLD_RELEASE,str(Path(release['path']).relative_to('/var/lib/jetstreamer'))),
                (OLD_SHA,release['sha256']),
                ('256-delivery-v1002-fleet-compile-','256-periodic-ready-fleet-compile-')]:
        admit=once(admit,a,b)
    for text in ['CPUS={0,1,2,3}','DURATION=240','RAM=6<<30','DISK=128<<20','MemorySwapMax=0',
                 "fitter['live'](snapshot,KIT,CPUS,RAM,DISK)",Q['accepted']['fitter']['sha256'],
                 Q['accepted']['projector']['sha256']]:
        assert text in admit,text
    ast.parse(admit)
    return {'build.py':source.encode(),'admit.py':admit.encode(),'sources.json':encode(desc),
            'native-registry-tests.json':updated,'account_controller.py':raw('projector')}

def prepare(tree,tip,stage,plan_sha):
    assert tree.is_absolute() and tree.resolve()==tree
    assert stage.is_absolute() and stage.parent.resolve()==stage.parent and not stage.exists()
    report=M['review'](tip,tree,checkout=True)
    # Parent must explicitly fetch and prove containment before preparing this
    # stage. Only the already populated local Git tracking ref is inspected.
    assert git(tree,'rev-parse','origin/account-updates').decode().strip()==tip
    operator={str(p.relative_to(M['TREE'])):digest(p.read_bytes()) for p in HERE.iterdir()
              if p.is_file() and p.suffix in ('.py','.json')}
    assert blobs(tree,tip,operator)==operator
    plan_ref={'path':str(PLAN),'sha256':valid_digest(plan_sha)}
    plan=json.loads(M['bound'](plan_ref))
    assert PLAN.lstat().st_mode & 0o7777 == 0o400 and PLAN.stat().st_size <= 16 << 10
    assert plan['schema']=='jetstreamer-r2-foundation256-periodic-ready-status-plan-v1' and plan['epoch']==256
    assert plan['status_delete_authorized'] is True and plan['archive_or_sidecar_mutations'] is False
    assert plan['delivery256']['path']=='/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/completion.json'
    valid_digest(plan['delivery256']['sha256'])
    names=set(doc('description')['sources'])|set(git(tree,'ls-files','--',*ROOTS).decode().splitlines())
    mapping=blobs(tree,REV,names,checkout=True)
    bundle=metadata(tree,mapping,plan_sha)
    deployment={'schema':'jetstreamer-sealed-deployment-plan-v1','destination':str(TARGET),
        'members':[{'name':n,'source':str(stage/n),'sha256':digest(b),'mode':0o444} for n,b in bundle.items()]}
    bundle['deployment-plan.json']=encode(deployment)
    report.update(controls=Q['accepted'],source_count=len(mapping),plan=plan_ref,expected_tests=Q['new_exact_tests'],
                  proposed=Q['proposed'],kit=str(TARGET),unit=UNIT,operator_source=operator,
                  worktree=str(tree),sealed=False,fitted=False,authorized_to_launch=False,
                  deployment_sha256=digest(bundle['deployment-plan.json']))
    bundle['prepared.json']=encode(report)
    return bundle

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private-tree',type=Path,required=True)
    p.add_argument('--tip',required=True)
    p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--plan-sha256',required=True)
    a=p.parse_args()
    members=prepare(a.private_tree,a.tip,a.stage,a.plan_sha256)
    assert os.geteuid()==0
    a.stage.mkdir(mode=0o700)
    for name,data in members.items():
        with (a.stage/name).open('xb') as f:
            os.fchmod(f.fileno(),0o400)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    fd=os.open(a.stage,os.O_DIRECTORY|os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    print(json.dumps({'prepared':str(a.stage/'prepared.json'),'sha256':digest(members['prepared.json']),
                      'compiled':False,'sealed':False,'authorized_to_launch':False}))
