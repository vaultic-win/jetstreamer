"""Verify both real fixture exits and prepare input-only E227 guarded startup data."""
from pathlib import Path
import argparse
import json
import os
import re
import runpy

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/'selection.py'))
C=S['C']
NEG,KIT,UNIT,BASE=(C[k] for k in ('KIT','EOF','PROBE','BASE'))
R=S['R'];CODE=R['CODE']
pin,ref,bound=C['pin'],C['ref'],C['bound']
M=runpy.run_path(str(HERE/'mount_namespace.py'))
P=runpy.run_path(str(HERE/'worker_exec_probe.py'))
G=runpy.run_path(str(HERE/'guard_proof.py'))


def check_receipt(d,evidence,expected,scope,observed):
    assert d['schema']=='foundation-227-98265248-eof-namespace-drain-v2'
    owner=d['producer']
    assert owner['ActiveState']=='active' and owner['ControlGroup']=='/system.slice/'+UNIT
    assert owner['AllowedCPUs']==str(C['CPU']) and owner['MemorySwapMax']=='0'
    assert owner['MemoryMax']==str(2<<30) and int(owner['MainPID'])>1
    for iid in (owner['InvocationID'],d['guard_invocation']):
        assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    assert d['guard_invocation']!=owner['InvocationID']
    assert d['pid1_success_cursor'] and d['guard_pid1_success_cursor']!=d['pid1_success_cursor']
    assert d['guard_pid1_success_cursor']
    for key in ('fixture_drained','producer_drained','guard_drained','namespace_preflight_passed',
                'worker_started','copied_worker_eof_qualified','privileges_dropped'):
        assert d[key] is True
    for key in ('publication_authorized','production_admitted','replay_requested','initialize_request_sent','bank_witness'):
        assert d[key] is False
    assert d['stdin_bytes_sent']==0 and d['evidence']==evidence and d['negative_fixture']==evidence['denial']
    assert d['source']==C['SOURCE_REV']==expected['source_revision']
    assert d['parent']==expected['parent_source']
    assert d['parent_drain']==d['source_acceptance']==expected['source_acceptance']
    assert d['worker_acceptance']==C['WORKER_ACCEPTANCE']==expected['worker_acceptance']
    assert d['worker']==expected['worker'] and d['worker']['sha256']==C['EXECUTABLE']['sha256']
    assert d['source_candidate']==expected['source']==C['TEMPLATE']['source_census']
    assert scope['schema']=='foundation-227-98265248-eof-namespace-v2'
    assert scope['profile']==expected and scope['negative_fixture']==evidence
    assert observed['scope']==d['fixture_scope']['sha256'] and observed['invocation']==owner['InvocationID']
    assert observed['producer_pid']==int(owner['MainPID']) and observed['exit']==0
    assert observed['worker_started'] is observed['copied_worker_eof_qualified'] is observed['privileges_dropped'] is True
    assert observed['publication_authorized'] is False and observed['remount_proof']==d['remount_proof']
    assert d['consumed_root']==str(KIT/'consumed-fixture-root')
    proof=observed['worker_exec_proof']
    assert proof['guard_release']==d['guard_sample']==d['guard_copy']['original']
    P['validate_receipt'](proof,expected,observed['scope'],owner['InvocationID'],int(owner['MainPID']))
    return proof


def startup_inputs(source,scope,evidence,eof_ref,positive):
    assert scope['semantic_contract']==C['semantic_contract'](C['SOURCE'])
    assert source==scope['source'] and source['worker_acceptance']==C['WORKER_ACCEPTANCE']
    assert source['native_release']==C['native']() and source['fit_helper']==C['FIT']
    assert evidence['denial']==positive['negative_fixture'] and positive['parent_drain']==source['parent_verified_drain']
    assert eof_ref==pin(KIT/'verified-drain.json',eof_ref['sha256'])
    assert scope['node']['sha256']==positive['parent']['sha256'] and scope['worker']==positive['worker']
    assert tuple(r['kind'] for r in scope['bindings'])==C['ROLES']
    assert scope['argv']==C['exact_argv'](scope['node']['path'])
    assert scope['environment']==C['environment']()
    assert scope['production_admitted'] is scope['worker_started'] is scope['publication_authorized'] is False
    inputs=[dict(source=r['path'],target=r['destination'],stamp=[r[k] for k in ('device','inode','size','ctime_ns','mtime_ns')])
            for r in scope['bindings']]
    return dict(schema='foundation-epoch227-98265248-guarded-startup-inputs-v4',epoch=227,
        unit='horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service',run_root=str(C['HOST']),visible_root=str(C['ROOT']),
        retained_failure=source['prior'],retained_bootstrap_failure=source['failed_v3'],retained_eof_failure=positive['eof_retry']['failure'],eof_retry=positive['eof_retry'],namespace_alias=evidence['alias'],guard_qualification=source['guard_qualification'],
        node=scope['node'],worker=scope['worker'],argv=scope['argv'],environment=scope['environment'],
        source=C['TEMPLATE']['source_census'],source_revision=C['SOURCE_REV'],
        parent_drain=source['parent_verified_drain'],worker_acceptance=source['worker_acceptance'],
        source_controls=pin(NEG/'source.json',source_link(source)),execution_source_hashes=scope['execution_source_hashes'],
        namespace_preflight=evidence['denial'],namespace_scope=evidence['denial_scope'],
        copied_worker_eof_drain=eof_ref,worker_copy_proof=positive['stdout'],bootstrap=C['BOOTSTRAP'],
        bootstrap_slot=98217355,first_replay_slot=98217356,first_archive_slot=98217356,terminal_slot=98265248,
        checkpoint_names=scope['checkpoint_names'],predecessor_manifest=scope['predecessor_segment'],
        observed_checkpoints=C['SOURCE']['observed_checkpoints'],semantic_contract=scope['semantic_contract'],
        output_positions=47893,finalized_blocks=44900,skips=2993,inputs=inputs,bindings=scope['bindings'],
        required_strict_overlap=scope['semantic_contract']['required_strict_overlap'],
        previous_recovery={k:C['SOURCE'][k] for k in ('predecessor','full_drain','strict_recovery_drain','original_strict_unit_succeeded')},
        expected_capability=scope['expected_capability'],copied_worker_eof_qualified=True,namespace_qualified=True,
        producer_cpus=[38,39,40,41],guard_cpus=[44],controller_cpus=[45],excluded_siblings=list(range(102,110)),
        placement_proposed_only=True,resource_envelope_pending=True,guard_qualification_pending=False,
        guarded_startup_pending=True,control_enrollment_pending=True,bank_witness=False,
        launch_admitted=False,production_authorized=False,publication_authorized=False,
        replay_admitted=False,strict_overlap_verified=False,translation_authorized=False)


def source_link(source):
    return C['sha']((json.dumps(source,sort_keys=True,indent=2)+'\n').encode())


def real(source_sha,denial_sha,eof_sha):
    assert __debug__ and os.geteuid()==0 and HERE==CODE
    retry,_=R['publication']()
    q=S['root_gate']()
    source_ref=pin(NEG/'source.json',source_sha)
    source=bound(source_ref)
    assert source_link(source)==source_sha
    assert source['namespace_source_files']==S['published'](source['revision'],q['origin'](),q,NEG)
    parent,worker,cap,seals=S['parent_inputs'](source['parent_verified_drain'],source['worker_acceptance'],q)
    assert source['compiler_seals']==seals and source['worker_ledger']==worker['source_manifest']
    scope_ref=ref(NEG/'prospective-inputs.json')
    negative=C['scope_fields'](bound(scope_ref),source,parent,cap)
    assert S['lineage']['preserved'](source,negative,bound)
    eref=pin(KIT/'verified-drain.json',eof_sha)
    d=bound(eref)
    for k,name in (('fixture_scope','scope.json'),('fit','fit.json'),('guard_plan','guard-plan.json'),
                   ('guard_release','release.json'),('remount_proof','bootstrap-proof/remount.json')):
        assert d[k]==ref(KIT/name)
    for k,name in (('runner','fixture_eof.py'),('mount_helper','mount_namespace.py'),
                   ('guard_helper','guard_proof.py'),('worker_helper','worker_exec_probe.py')):
        assert d[k]==ref(CODE/name)
    scope=bound(d['fixture_scope'])
    fit=bound(d['fit'])
    selection=scope['selection']
    assert d['eof_retry']==selection['eof_retry']==retry
    assert selection==fit['selection'] and selection['scope']==scope_ref
    assert selection['source']==source_ref and selection['seal']==q['sealed'](NEG)
    assert selection['accepted']==fit['accepted']==selection['reviewed']['controls']
    S['archived_fit'](fit,90)
    assert selection['release']==fit['release']==S['CAP']['native'](bound) and selection['maximum_seconds']==90
    assert selection['parent_drain']==source['parent_verified_drain'] and selection['worker_acceptance']==C['WORKER_ACCEPTANCE']
    assert fit['disk']==144<<20 and fit['memory']==3<<30
    nested=fit['held_ram_fit']
    assert nested['cpus']==sorted(C['PLACEMENT']) and nested['siblings']==[102,103,104,105]
    assert nested['margins']==fit['margins'] and min(nested['margins'].values())>=0
    assert nested['ram_bytes']==fit['memory'] and nested['persistent_bytes']==fit['disk']
    evidence,expected=S['eof_inputs'](denial_sha,negative,selection)
    observed=S['stream'](d['stdout'],KIT)
    S['stream'](d['stderr'],KIT,'stderr')
    proof=check_receipt(d,evidence,expected,scope,observed)
    owner=d['producer']
    boot=scope['boot_id']
    assert boot==parent['boot_id']==worker['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    S['drain_event'](UNIT,owner['InvocationID'],d['pid1_success_cursor'],boot)
    S['drain_event'](UNIT.replace('.service','-guard.service'),d['guard_invocation'],d['guard_pid1_success_cursor'],boot)
    assert not any(os.path.lexists(p) for p in (C['RUN'],C['HOST']))
    S['alias']['check_original']()
    retained=S['retained_root'](d,KIT)
    release=bound(d['guard_release'])
    assert release['guard_copy']==d['guard_copy'] and release['guard_plan']==d['guard_plan']
    assert release['guard_sample']==d['guard_sample']==ref(KIT/'guard'/('sample-'+d['guard_invocation']+'.json'))
    ready=release['ready']
    assert ready['invocation']==owner['InvocationID'] and ready['pid']==int(owner['MainPID'])
    assert ready['privileges_dropped'] is True and ready['remount_proof']==d['remount_proof']
    assert ready['mount_namespace_inode']==proof['producer_mount_namespace']['inode']
    M['validate_proof'](bound(d['remount_proof']),scope,d['fixture_scope']['sha256'],owner['InvocationID'],ready['pid'],proof['producer_mount_namespace'])
    assert G['recheck'](d['guard_copy'],KIT,ready,d['fixture_scope']['sha256'],UNIT,d['guard_plan'],C['GUARD'])
    guard=bound(d['guard_sample'])
    plan=bound(d['guard_plan'])
    assert plan['unit']==UNIT and plan['invocation_id']==owner['InvocationID'] and plan['worker_root']==str(C['RUN'])
    assert plan['maximum_root_physical_bytes']==guard['maximum_root_physical_bytes']==64<<20
    assert plan['minimum_free_bytes']==guard['minimum_free_bytes']==scope['floor']==fit['minimum_free_bytes']
    copied=retained/'scratch/worker-execution-proof/bound-worker/historical-worker'
    assert P['identity'](copied)==proof['copy']['identity']
    assert ref(copied)['sha256']==C['EXECUTABLE']['sha256']
    assert d==bound(eref) and source==bound(source_ref)
    return startup_inputs(source,negative,evidence,eref,d)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('source','denial','eof'):
        ap.add_argument('--'+key+'-sha',required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    draft=real(args.source_sha,args.denial_sha,args.eof_sha)
    base=Path('/home/ubuntu/.jetstreamer-private')
    out=args.out
    assert out.parent.resolve(strict=True)==base==out.parent and not os.path.lexists(out)
    assert out.name=='227-retained-98265248-receipts-v4-eof5-after212v2'
    out.mkdir(mode=0o700)
    save=runpy.run_path(str(HERE/'fixture_eof.py'))['save']
    print(json.dumps(save(out/'startup-prerequisites.json',draft,0o400)))
