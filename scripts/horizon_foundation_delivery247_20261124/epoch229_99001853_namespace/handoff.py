"""Revalidate both guarded fixtures and their parent before selecting production inputs."""
import hashlib
import json
import re
import runpy
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
import argparse
import ast
import datetime
import os

PRIOR=HERE.parent/'epoch229_98994104_bank98989675'
NS=HERE
load=lambda p:SimpleNamespace(**runpy.run_path(str(p)))
SEL=load(NS/'selection.py')
Q=load(NS/'qualification.py')
EOF=load(NS/'fixture_eof.py')
MNT=load(NS/'mount_namespace.py')
PROBE=runpy.run_path(str(NS/'worker_exec_probe.py'))
STATE=SEL.V/'horizon229-99001853-retained-disk-v1'
NEG=Q.REC
KIT=EOF.KIT
pin=SEL.pin
digest=lambda data:hashlib.sha256(data).hexdigest()


def bound(row,path=None):
    if path is not None:
        assert row['path']==str(path)
    assert row==pin(row['path'],row['sha256'])
    return json.loads(SEL.checked(row['path'],row['sha256']))


def copy_check(d,expected,drain,owner,scope,observed):
    assert d['schema']=='foundation-229-99001853-eof-namespace-drain-v1'
    assert owner['ActiveState']=='active' and owner['AllowedCPUs']=='0' and owner['ControlGroup']=='/system.slice/'+Q.UNIT
    assert owner['MemoryMax']==str(2<<30) and owner['MemorySwapMax']=='0'
    assert d['producer']==owner and re.fullmatch('[0-9a-f]{32}',owner['InvocationID'])
    assert int(owner['InvocationID'],16) and int(owner['MainPID'])>1
    for key in ('fixture_drained','producer_drained','guard_drained','worker_started',
                'copied_worker_eof_qualified','namespace_preflight_passed','privileges_dropped'):
        assert d[key] is True
    for key in ('publication_authorized','production_admitted','replay_requested',
                'initialize_request_sent','causal_proof_complete'):
        assert d[key] is False
    assert d['stdin_bytes_sent']==0 and d['pid1_success_cursor'] and d['guard_pid1_success_cursor']
    assert d['source']==SEL.SOURCE and d['parent']==expected['parent_source']
    assert d['parent_drain']==d['source_acceptance']==expected['source_acceptance']
    assert d['negative_fixture']==d['source_candidate']==expected['source']==d['evidence']['denial']
    assert d['worker']==expected['worker'] and expected['worker']['sha256']==SEL.WORKER
    assert scope['schema']=='foundation-229-99001853-eof-namespace-v1'
    assert scope['negative_fixture']==d['evidence'] and scope['profile']==expected
    assert observed['scope']==d['fixture_scope']['sha256'] and observed['invocation']==owner['InvocationID']
    assert observed['exit']==0 and observed['producer_pid']==int(owner['MainPID'])
    assert observed['copied_worker_eof_qualified'] is observed['worker_started'] is observed['privileges_dropped'] is True
    assert observed['publication_authorized'] is False and observed['remount_proof']==d['remount_proof']
    proof=observed['worker_exec_proof']
    assert proof['guard_release']==d['guard_sample']
    PROBE['validate_receipt'](proof,expected,observed['scope'],owner['InvocationID'],observed['producer_pid'])
    assert d['consumed_root']==str(KIT/'consumed-fixture-root')
    assert d['consumed_root_inode']>0 and d['consumed_root_device']>0
    assert drain==pin(KIT/'verified-drain.json',drain['sha256'])


def real(parent,confirmation,accepted_sha,denial,eof,candidate):
    """Use only immutable receipts. No PID1 lookups, compilation, or resource census."""
    assert __debug__ and os.geteuid()==0
    dref,cref=pin(SEL.DRAIN,parent),pin(SEL.CONFIRM,confirmation)
    nref,eref=pin(NEG/'verified-drain.json',denial),pin(KIT/'verified-drain.json',eof)
    pref=pin(KIT/'copy-qualified-candidate-profile.json',candidate)
    result=bound(pref)
    d,c=bound(dref),bound(cref)
    a=SEL.adapter()
    SEL.parent_fields(a,dref,cref,d,c,bound(d['postexit_admission']),bound(d['build'],SEL.PARENT/'output/build.json'))
    assert d['preparation']==pin(SEL.CONTROL/'compiler-manifest.json',SEL.MANIFEST)
    manifest=bound(d['preparation'])
    source=bound(manifest['retained_source'])
    SEL.source_fields(source,manifest)
    records=source['closed_predecessor']
    SEL.continuity(source,manifest,{k:bound(records[k]) for k in ('terminal','completion','drain','strict_drain','strict_output')})
    doc=bound(eref)
    assert doc['parent_drain']==dref and doc['confirmation']==cref
    evidence=doc['evidence']
    assert evidence['denial']==nref and result['namespace_candidate']==evidence['candidate']
    path=Path(evidence['candidate']['path'])
    assert path.is_relative_to(Q.PRIVATE) and path.name=='fixture-qualified-candidate-profile.json'
    negative=bound(evidence['candidate'])
    assert result==dict(negative,copied_worker_eof_qualified=True,copied_worker_eof_drain=eref,
                        namespace_candidate=evidence['candidate'])
    assert result['compiler_drain']==dref and result['parent_confirmation']==cref
    assert result['worker_compiler_drain']==a['DRAIN'] and result['worker']==d['worker']
    assert evidence['accepted']==pin(Q.COMPILER/'accepted-build.json',accepted_sha)
    accepted=bound(evidence['accepted'])
    assert accepted['tests_passed']==16 and accepted['physical_drain']['MainPID']=='0'
    assert accepted['pid1_success']['INVOCATION_ID']==accepted['invocation_id']
    assert accepted['publication_authorized'] is False
    scope=bound(doc['fixture_scope'],KIT/'scope.json')
    selected=bound(scope['selection'])
    assert selected['parent']==d['parent'] and selected['worker']==d['worker']
    load(NS/'fixture.py').verify_build(accepted,selected)
    assert selected['release']==a['REFS']['release'] and selected['accepted']==a['ACCEPTED']
    assert SEL.version(selected['report'])>=1023
    report=a['Q']['bound'](selected['report'])
    when=a['Q']['bound'](report['observer'])['recorded_at_utc']
    a['Q']['report'](selected['report'],selected['accepted'],datetime.datetime.fromisoformat(when).timestamp())
    plan_ref=evidence['fixture_plan']
    plan=bound(plan_ref,Q.DENIED/'fixture-plan.json')
    prepared=bound(evidence['prepared'])
    assert prepared['parent_verified_drain']==dref and prepared['parent_confirmation']==cref
    assert prepared['worker_verified_drain']==a['DRAIN'] and prepared['helper']==accepted['artifact']
    assert prepared['fixture_plan']['sha256']==plan_ref['sha256'] and prepared['native_release']==selected['release']
    seal=bound(evidence['namespace_seal'],Q.DENIED/'deployment-seal-receipt.json')
    assert seal['destination']==str(Q.DENIED) and seal['sealer_sha256']==a['Q']['SEALER_SHA']
    assert seal['plan_sha256']==prepared['deployment_plan']['sha256']
    deployment=bound(prepared['deployment_plan'])
    declared={r['name']:r for r in deployment['members']}
    assert deployment['destination']==str(Q.DENIED)
    assert len(seal['members'])==len(declared)==len(deployment['members'])==8
    assert {r['name'] for r in seal['members']}==set(declared)
    for r in seal['members']:
        member=declared[r['name']]
        assert r==dict(member,mode=f"{member['mode']:04o}",bytes=r['bytes'])
    assert declared['jetstreamer-node']['sha256']==d['parent']['sha256']
    assert declared['epoch229-namespace']['sha256']==accepted['artifact']['sha256']
    assert declared['runtime-proposal.json']['sha256']==prepared['candidate_profile']['sha256']
    assert declared['fixture-plan.json']['sha256']==plan_ref['sha256']
    original=bound(pin(Q.DENIED/'runtime-proposal.json',prepared['candidate_profile']['sha256']))
    retired=evidence['retirement']
    Q.measured(plan,selected,bound(Q.DONOR),original,negative,plan_ref,nref,retired)
    nd=bound(nref)
    output=pin(NEG/'sealed-result.json',nd['evidence']['result.json'])
    Q.denial(plan,plan_ref,nref,nd,bound(output),bound(pin(NEG/'sealed-ready.json',nd['evidence']['ready.json'])),
             bound(retired,NEG/'retired.json'),bound(pin(NEG/'fit.json',nd['fit_sha256'])),
             bound(pin(NEG/'guarded-start.json',nd['start_sha256'])))
    for key,name in [('worker_helper','worker_exec_probe.py'),('runner','fixture_eof.py'),
                     ('mount_helper','mount_namespace.py'),('guard_helper','guard_proof.py')]:
        assert doc[key]==pin(Q.COMPILER/name,digest((NS/name).read_bytes()))
        SEL.checked(doc[key]['path'],doc[key]['sha256'])
    expected=Q.eof_profile(plan,selected,nref,doc['worker_helper'],PROBE)
    assert selected['parent_drain']==dref and selected['confirmation']==cref and selected['worker_drain']==a['DRAIN']
    assert selected['parent_controls']==dict(release=a['REFS']['release'],accepted=a['ACCEPTED'])
    assert selected['replay_admitted'] is selected['publication_authorized'] is False
    quote=bound(doc['fit'],KIT/'fit.json')
    assert quote['selection']==scope['selection'] and quote['release']==selected['release']
    assert quote['accepted']==selected['accepted'] and quote['minimum_free_bytes']==scope['floor']
    assert quote['memory']==3<<30 and quote['disk']==144<<20
    assert quote['production_admitted'] is quote['publication_authorized'] is False
    observed=bound(doc['stdout'],KIT/'stdout')
    copy_check(doc,expected,eref,doc['producer'],scope,observed)
    assert SEL.checked(KIT/'stderr',doc['stderr']['sha256'])==b''
    assert doc['stderr']['path']==str(KIT/'stderr')
    MNT.validate_proof(bound(doc['remount_proof'],KIT/'bootstrap-proof/remount.json'),scope,
                       doc['fixture_scope']['sha256'],doc['producer']['InvocationID'],
                       observed['producer_pid'],observed['worker_exec_proof']['producer_mount_namespace'])
    release=bound(doc['guard_release'],KIT/'release.json')
    guard_plan=bound(doc['guard_plan'],KIT/'guard-plan.json')
    assert guard_plan['unit']==Q.UNIT and guard_plan['invocation_id']==doc['producer']['InvocationID']
    assert guard_plan['worker_root']==str(Q.RUN) and guard_plan['minimum_free_bytes']==scope['floor']
    assert guard_plan['receipt_directory']==str(KIT/'guard') and guard_plan['maximum_root_physical_bytes']==64<<20
    assert release['guard_plan']==doc['guard_plan'] and release['guard_sample']==doc['guard_sample']
    assert release['ready']['invocation']==doc['producer']['InvocationID']
    assert release['ready']['pid']==observed['producer_pid']
    assert doc['guard_copy']['original']==doc['guard_sample']
    assert release['guard_copy']==doc['guard_copy']
    assert load(NS/'guard_proof.py').recheck(doc['guard_copy'],KIT,release['ready'],doc['fixture_scope']['sha256'],
                                             Q.UNIT,doc['guard_plan'],expected['guard'])
    assert bound(doc['guard_sample'])['guard_invocation_id']==doc['guard_invocation']
    assert result['node']==expected['node'] and result['worker']==expected['worker']
    assert result['environment']==plan['environment'] and result['argv']==plan['argv']
    assert result['parent_source_revision']==SEL.SOURCE==result['source_revision']
    assert result['closed_predecessor']==records and result['retained_checkpoints']==manifest['retained_checkpoints']
    assert result['strict_overlap_required']==source['overlap']
    assert result['finalized_source']==manifest['retained_source']==result['standalone_source_profile']
    assert result['predecessor_poh_drain']==records['drain'] and result['predecessor_terminal']==records['terminal']
    assert result['finalized_census_segments']==source['finalized_census_segments']
    assert result['prior_runtime_profile']==pin(SEL.V/'horizon229-98994104-bank98989675-disk-v1/profile.json',
        'a021c4cbb1f4d8348fb63d89fbf5c29b7c40a9e11eef201fad34215328fbc455')
    prior=bound(result['prior_runtime_profile'])
    for key in ('bootstrap_custody','bootstrap_bank_witness','expected_restored_write_cursor',
                'causal_checkpoint','second_causal_discriminator','third_causal_discriminator',
                'fourth_causal_discriminator','fifth_causal_discriminator','failed_retained_attempt',
                'retained_bank_reference','continuity','guard'):
        assert result[key]==prior[key],key
    assert result['prior_causal_checks']==prior['causal_checks']
    assert result['terminal_metadata_authority']==source['snapshot_metadata']['authority']
    assert result['terminal_metadata_receipt']==source['snapshot_metadata']['terminal_receipt']
    assert result['fresh_terminal_metadata_authenticated'] is True
    assert result['retained_checkpoints'][0]==prior['strict_overlap_required']['checkpoint']
    assert result['prior_finalized_source']==prior['finalized_source']==records['source']
    assert result['causal_checks'][3:]==prior['causal_checks'][3:]
    assert result['argv'][6]=='--qualification-end-slot=99001853'
    assert result['archive']==str(Q.ROOT/'output/epoch-229-slots-98978469-99001853.jet')
    assert result['trace_directory']==str(Q.PRIVATE/'qualification-229-99001853-retained-evidence-v1')
    assert result['trace_backing']==str(Q.ROOT/'trace') and result['trace_bytes_included_in_whole_tree'] is True
    assert result['state_root']==str(STATE) and result['run_root']==str(Q.ROOT)
    return result,pref,d,output


# Generate the next guarded runner only for a complete, independently placed profile.
# Existing launch, native enrollment, collector and verification logic are separate.
LAYOUT_SHA='b4527056d60340e8c1ef7a27ef175e46be405f67329ef3e0085f27af4f698455'
STARTUP_SHA='fe911a937a090c6ac7025b1ec9bf7a56e016e165050cf58de9e2776cf95fdad2'
PRIOR_SHA='a021c4cbb1f4d8348fb63d89fbf5c29b7c40a9e11eef201fad34215328fbc455'


def guarded_profile(profile,candidate,link):
    assert candidate['namespace_qualified'] is candidate['copied_worker_eof_qualified'] is True
    assert not {'total_candidate_hard_memory_bytes','placement_home_bytes','placement_prior_failure','placement_turnover'}&candidate.keys()
    assert candidate['replay_placement_pending'] is candidate['resource_envelope_pending'] is True
    assert profile['replay_placement_pending'] is profile['resource_envelope_pending'] is False
    assert profile['copy_qualified_candidate']==link==pin(KIT/'copy-qualified-candidate-profile.json',link['sha256'])
    assert profile['schema']=='foundation-epoch229-99001853-retained-disk-runtime-profile-v1'
    assert profile['parent_confirmation']==pin(SEL.CONFIRM,profile['parent_confirmation']['sha256'])
    assert profile['exact_disk_namespace_fixture']==pin(NEG/'verified-drain.json',profile['exact_disk_namespace_fixture']['sha256'])
    assert profile['copied_worker_eof_drain']==pin(KIT/'verified-drain.json',profile['copied_worker_eof_drain']['sha256'])
    assert profile['guard_timer']=='horizon-229-99001853-retained-disk-protective-v1.timer'
    assert profile['retained_checkpoints'][1]==profile['strict_overlap_required']['checkpoint']
    assert profile['worker']['sha256']==SEL.WORKER and profile['required_signed_repair_count']==21
    assert profile['slots']==[98978469,99001853] and profile['expected_positions']==23385
    assert profile['strict_overlap_required']['positions']==15636
    for key in ('launchable','production_admitted','replay_admitted','publication_authorized',
                'control_enrollment_qualified','causal_proof_complete','strict_overlap_verified'):
        assert profile[key] is candidate[key] is False,key
    placement={
        'cpu_selection','guard_cpu','terminal_cpu','exclusive_cpus','properties','producer_ram_bytes',
        'disk_bytes_whole_tree','runtime_maximum_seconds','replay_placement_pending','resource_envelope_pending',
        'resource_envelope_provenance','ext4_layout_helper'
    }
    for name,value in candidate.items():
        if name not in placement:
            assert profile[name]==value,name
    assert profile['ext4_layout_helper']==pin(STATE/'assets/disk_layout.py',LAYOUT_SHA)
    cores=profile['cpu_selection']['producer']
    assert cores and cores==sorted(set(cores))
    all_cores=cores+[profile['guard_cpu'],profile['terminal_cpu']]
    assert len(set(all_cores))==len(all_cores) and all(type(c) is int and 0<=c<64 for c in all_cores)
    assert profile['exclusive_cpus']==sorted(all_cores+[x+64 for x in all_cores])
    props=profile['properties']
    assert props['MemoryMax']==str(profile['producer_ram_bytes']) and props['MemorySwapMax']=='0'
    assert props['RuntimeMaxSec']==str(profile['runtime_maximum_seconds'])
    assert props['NoNewPrivileges']=='yes' and props['ProtectSystem']=='strict' and props['ProtectHome']=='read-only'
    assert digest((PRIOR/'disk_layout.py').read_bytes())==LAYOUT_SHA
    layout=load(PRIOR/'disk_layout.py')
    for name in ('AllowedCPUs','CPUAffinity'):
        assert layout.cpu_set(props[name])==set(cores)
    assert profile['tmpfs_bytes']==profile['swap_bytes']==0
    assert profile['placement_home_bytes']==sum(profile[k] for k in (
        'disk_bytes_whole_tree','filesystem_guard_sampling_allowance_bytes','disk_bytes_evidence'))
    assert profile['total_candidate_hard_memory_bytes']==sum(profile[k] for k in (
        'producer_ram_bytes','guard_ram_bytes','terminal_ram_bytes','startup_controller_ram_bytes'))
    for name in ('producer_ram_bytes','disk_bytes_whole_tree','runtime_maximum_seconds'):
        assert type(profile[name]) is int and profile[name]>0
    return True


def runner(profile,digest_value):
    assert re.fullmatch('[a-f0-9]{64}',digest_value) and int(digest_value,16)
    src=(PRIOR/'disk_startup.py').read_bytes()
    assert digest(src)==STARTUP_SHA and digest((PRIOR/'disk_layout.py').read_bytes())==LAYOUT_SHA
    code=src.decode().replace('229-98994104-bank98989675','229-99001853-retained')
    code=code.replace('retained-namespace-dec12-v1','retained-namespace-dec13-v1')
    code=code.replace('98978469, 98994104','98978469, 99001853').replace(PRIOR_SHA,digest_value)
    code=code.replace('HOME_CAP = 256 << 30','HOME_CAP = '+str(profile['disk_bytes_whole_tree']))
    code=code.replace('set(range(0, 6))','set('+repr(profile['cpu_selection']['producer'])+')')
    prefix='    assert profile["slots"] == [98978469, 99001853]'
    assert code.count(prefix)==1
    code=code.replace(prefix,prefix+'''
    assert profile["namespace_qualified"] is profile["copied_worker_eof_qualified"] is True
    assert profile["replay_placement_pending"] is profile["resource_envelope_pending"] is False
    assert profile["replay_admitted"] is profile["strict_overlap_verified"] is False
    assert profile["worker"]["sha256"] == "'''+SEL.WORKER+'''"
    assert profile["retained_checkpoints"][1] == profile["strict_overlap_required"]["checkpoint"]
    assert profile["required_signed_repair_count"] == 21
    assert profile["expected_positions"] == 23385 and profile["strict_overlap_required"]["positions"] == 15636
    assert profile["guard_timer"] == timer and profile["ext4_layout_helper"]["sha256"] == plan["disk_layout_sha256"]
    assert profile["parent_confirmation"] == '''+repr(profile['parent_confirmation'])+'''
    assert profile["exact_disk_namespace_fixture"] == '''+repr(profile['exact_disk_namespace_fixture'])+'''
    assert profile["copied_worker_eof_drain"] == '''+repr(profile['copied_worker_eof_drain']))
    code=code.replace('        and sample["workers"] == []','''        and sample["workers"] == []
        and sample["r2_mutations"] is sample["remote_mutations"] is sample["scratch_deleted"] is False
        and 0 <= time.time() - sample["recorded_unix_seconds"] < 18''')
    code=code.replace('        assert matches(sample, ready, plan)','''        assert matches(sample, ready, plan)
        assert ready["main_pid_start_ticks"] == int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19])
        assert ready["mount_namespace_inode"] == (proc / "ns/mnt").stat().st_ino''')
    assert '229-98994104-bank98989675' not in code and '98978469, 98994104' not in code
    assert 'set(range(0, 6))' not in code and 'HOME_CAP = '+str(profile['disk_bytes_whole_tree']) in code
    assert 'PROFILE_SHA = "'+digest_value+'"' in code and 'NODE = Path("'+str(Q.DENIED/'jetstreamer-node')+'")' in code
    assert code.count('sample["plan_sha256"] == guard_ref["sha256"]')==1
    ast.parse(code)
    return code.encode()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('parent','confirmation','accepted','denial','eof','candidate'):
        ap.add_argument('--'+name+'-sha',required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--placed-profile',nargs=2)
    opt=ap.parse_args()
    assert __debug__ and os.geteuid()==0
    candidate,link,parent,negative=real(opt.parent_sha,opt.confirmation_sha,opt.accepted_sha,
                                      opt.denial_sha,opt.eof_sha,opt.candidate_sha)
    receipt=dict(schema='foundation-229-99001853-startup-prerequisites-v1',parent=candidate['compiler_drain'],
        confirmation=candidate['parent_confirmation'],worker=candidate['worker_compiler_drain'],
        parent_image=parent['parent'],sealed_node=candidate['node'],source=candidate['finalized_source'],
        helper=pin(Q.COMPILER/'accepted-build.json',opt.accepted_sha),denial=candidate['exact_disk_namespace_fixture'],
        kernel_result=negative,eof=candidate['copied_worker_eof_drain'],candidate=link,
        closed=candidate['closed_predecessor'],checkpoints=candidate['retained_checkpoints'],
        guarded_copy_exit_verified=True,production_admitted=False,publication_authorized=False,
        strict_overlap_verified=False,control_enrollment_qualified=False)
    if opt.placed_profile is not None:
        profile_ref=pin(*opt.placed_profile)
        profile=bound(profile_ref)
        assert guarded_profile(profile,candidate,link)
        code=runner(profile,profile_ref['sha256'])
        receipt['startup_source']=pin(opt.out/'disk_startup.py',digest(code))
        receipt['placed_profile']=profile_ref
        receipt['layout_source']=pin(PRIOR/'disk_layout.py',LAYOUT_SHA)
        assets=SEL.V/'horizon229-98994104-bank98989675-disk-v1/assets'
        receipt['startup_dependencies']={
            'epoch227_split_startup.py':pin(assets/'epoch227_split_startup.py','c6e2738e244055bfb095a8cc2c710f1402009c7cf87524d90e53c7b2f126ccb5'),
            'epoch229_demotion_startup.py':pin(assets/'epoch229_demotion_startup.py','6a8ce44b084c2efdd3b6972b453bb63daac8333a30f4d26aa69610eed66c17bf')}
        for member in receipt['startup_dependencies'].values():
            SEL.checked(member['path'],member['sha256'])
    assert opt.out.is_absolute() and opt.out.is_relative_to(Q.PRIVATE)
    assert opt.out not in (Q.ROOT,Q.RUN) and all(not opt.out.is_relative_to(x) for x in (Q.ROOT,Q.RUN))
    assert opt.out.parent.resolve(strict=True)==opt.out.parent
    assert not os.path.lexists(opt.out)
    opt.out.mkdir(mode=0o700)
    if opt.placed_profile is not None:
        with (opt.out/'disk_startup.py').open('xb') as writer:
            os.fchmod(writer.fileno(),0o400)
            writer.write(code)
            writer.flush()
            os.fsync(writer.fileno())
    print(json.dumps(SEL.adapter()['M']['save'](opt.out/'startup-prerequisites.json',receipt)))


if __name__=='__main__':
    main()
