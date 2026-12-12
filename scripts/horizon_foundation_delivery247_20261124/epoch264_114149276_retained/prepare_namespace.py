"""Bind the seven held inputs and measured closure to a workerless epoch 264 fixture."""
from pathlib import Path
import argparse
import json
import os
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
helpers=runpy.run_path(str(HERE/'prepare_source.py'))
ref,bound,pinned,put=(helpers[k] for k in ('ref','bound','pinned','put'))
V=helpers['V']
SOURCE_KIT=helpers['KIT']
KIT=V/'horizon264-114149276-retained-workerless-dec12-v1'
OLD=V/'horizon264-114141852-retained-workerless-dec11-v1'
PRODUCTION=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1')
FIXTURE=PRODUCTION.with_name(PRODUCTION.name+'-fixture-v1')
STAGE=helpers['A']/'workerless-stage-dec12-v1'

def translate(row,oldroot,newroot):
    return dict(row,path=str(newroot/Path(row['path']).relative_to(oldroot)))

def prepare(accept,native):
    helpers['published']()
    build=bound(accept)
    assert accept['path']==str(SOURCE_KIT/'accepted-build.json')
    assert build['build_checkout_revision']=='efdf9991541fae27b44fe3c1b4fb2e5921cfe9c9'
    assert build['tests_passed'] and build['normal_test_count']==6 and build['actual_source_validation_succeeded']
    assert build['pid1_success'].startswith('s=') and build['cgroup_drained']
    source_ref=build['proposal']
    assert source_ref['path']==str(SOURCE_KIT/'output/source-candidate.json')
    c=bound(source_ref)
    src=runpy.run_path(str(HERE/'build_source.py')); src['validate_tests'](build['test_output'])
    packet=bound(c['source_inputs']); binder=runpy.run_path(str(HERE/'bind_closure.py'))
    assert c['source_inputs']==pinned(binder['PLAN'],binder['PLAN_SHA'])
    b=bound(c['closure_binding']); receipts=c['closed_predecessor']; assert receipts==b['receipts']
    docs={k:bound(v) for k,v in receipts.items()}
    prior=bound(packet['prior_prospect'])
    assert binder['validate'](receipts,docs,packet,prior)==c['seam']==b['actual_predecessor_checkpoint']
    src['validate_expected'](c,src['candidate_fields'](c['source_inputs'],packet,c['closure_binding'],b,prior,bound(packet['census']),docs['full_poh']))
    profile=bound(packet['profile']); oldroot=Path(profile['run_root'])
    for key,suffix in (('archive',''),('manifest','.segment.json')):
        binder['output'](c['verified_'+key],profile['archive']+suffix)
    original=bound(pinned(OLD/'prospective-inputs.json','472a0377115471118c028250b0ce26c869cd74bb2749ac808ab5625f43f08925'))
    assert original['read_only_source_bindings']==profile['readonly_bindings']==c['held_inputs']==packet['input_bindings']
    assert len(c['held_inputs'])==7
    assert c['cold']==packet['cold'] and original['bootstrap_bank_witness']==packet['bank']
    assert original['node']==c['node'] and original['worker']==c['worker']
    STAGE.mkdir(mode=0o700,exist_ok=True)
    members=[]
    def member(name,data):
        r=put(STAGE/name,data)
        members.append(dict(name=name,source=r['path'],sha256=r['sha256'],mode=0o444))
        return dict(path=str(KIT/name),sha256=r['sha256'])
    names=member('epoch-hashes.txt',(HERE/'epoch-hashes.txt').read_bytes())
    assert names['sha256']==c['checkpoint_names']['sha256'] and len((HERE/'epoch-hashes.txt').read_text().splitlines())==4
    manifest=bound(original['slot_ranges'])
    prod=member('production-slot-ranges.json',dict(manifest,entries=[translate(row,oldroot,PRODUCTION) for row in manifest['entries']]))
    member('slot-ranges-override.json',dict(manifest,entries=[translate(row,oldroot,FIXTURE) for row in manifest['entries']]))
    native_copy=member('native-roster-release.json',Path(native['path']).read_bytes())
    sealed_source=member('source-candidate.json',Path(source_ref['path']).read_bytes())
    def retarget(value):
        return value.replace(str(oldroot),str(PRODUCTION)).replace(str(OLD),str(KIT)).replace('--qualification-end-slot=114141852','--qualification-end-slot=114149276').replace('slots-114128537-114141852.jet','slots-114128537-114149276.jet')
    plan=dict(original)
    plan.update(schema='foundation-264-114149276-retained-prospective-inputs-v1',source=source_ref,source_acceptance=accept,source_build_revision=build['source_revision'],
        previous_profile=packet['profile'],predecessor_terminal=receipts['terminal'],predecessor_full_poh_completion=receipts['completion'],predecessor_full_poh_drain=receipts['drain'],predecessor_strict_overlap=receipts['strict_overlap'],
        first=114128537,last=114149276,**c['full'],overlap=c['overlap'],new_segment=c['new'],terminal_accounts_hash=c['terminal_accounts_hash'],terminal_blockhash=c['target_blockhash'],
        checkpoint_names=names,slot_ranges=prod,read_only_source_bindings=[dict(row,destination=str(PRODUCTION/Path(row['destination']).relative_to(oldroot))) for row in c['held_inputs']],
        argv=[retarget(x) for x in original['argv']],environment={k:retarget(v) for k,v in original['environment'].items()})
    plan['environment'].update(JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST=prod['path'],JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256=prod['sha256'])
    assert plan['argv'][5]=='--epoch-hashes='+names['path'] and plan['argv'][6]=='--qualification-end-slot=114149276'
    plan_ref=member('prospective-inputs.json',plan)
    actor=(HERE/'fixture.py').read_text()
    for key,value in [('__SEALED_PLAN_SHA__',plan_ref['sha256']),('__RELEASE_SHA__',native['sha256']),('__BUILD_SHA__',bound(native)['build']['sha256'])]:
        assert actor.count(key)==1
        actor=actor.replace(key,value)
    runner=member('fixture.py',actor.encode())
    member('source.json',dict(schema='foundation-264-114149276-retained-namespace-source-v1',epoch=264,source_revision=build['source_revision'],prospective_inputs=plan_ref,native_release=native_copy,original_native_release=native,runner=runner,source_acceptance=accept,source_candidate=sealed_source,bank_drain=packet['bank'],predecessor_terminal=receipts['terminal'],predecessor_full_poh=receipts['drain'],production_admitted=False,publication_authorized=False))
    deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members)
    plan_ref=put(STAGE/'deployment-plan.json',deployment)
    sealer=helpers['SEALER']; digest=helpers['SEA'];pinned(sealer,digest)
    if not KIT.exists():
        subprocess.run([sealer,plan_ref['path'],'--plan-sha256',plan_ref['sha256'],'--self-sha256',digest],check=True)
    seal=ref(KIT/'deployment-seal-receipt.json')
    assert bound(seal)['plan_sha256']==plan_ref['sha256']
    for row in members:
        p=KIT/row['name'];assert ref(p)['sha256']==row['sha256'] and p.stat().st_mode&0o7777==row['mode']
    return dict(kit_seal=seal,runner=runner,command=['sudo','-n','/usr/bin/python3','-IB',runner['path'],'qualify'],worker_started=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('accept_sha');p.add_argument('release',type=Path);p.add_argument('release_sha')
    args=p.parse_args();assert os.geteuid()==0 and __debug__
    print(json.dumps(prepare(pinned(SOURCE_KIT/'accepted-build.json',args.accept_sha),helpers['select_release'](args.release,args.release_sha))))
