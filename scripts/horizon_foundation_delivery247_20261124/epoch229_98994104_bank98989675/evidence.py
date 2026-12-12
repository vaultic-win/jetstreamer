"""Revalidate both guarded fixtures and their parent before selecting production inputs."""
import hashlib
import json
import re
import runpy
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
PRIOR=HERE.parent/'epoch229_98994104_bank98989414'
NS=HERE.parent/'epoch229_98989675_namespace'
CANDIDATE=HERE.parent/'epoch229_98989676_candidate'
load=lambda p:SimpleNamespace(**runpy.run_path(str(p)))
SEL=load(NS/'selection.py')
Q=load(NS/'qualification.py')
EOF=load(NS/'fixture_eof.py')
MNT=load(NS/'mount_namespace.py')
PROBE=runpy.run_path(str(NS/'worker_exec_probe.py'))
RES=load(HERE/'resources.py')
P=load(CANDIDATE/'prepare.py')
STATE=Path(P.STATE)
PARENT_DRAIN='a173a20b01efc85c61ea95850c21fdbd8fc782b8c521fd0c6190d8885a1ba79e'
CONFIRMATION='85968538cba025c979a5706f3949a092766734e1ef29ca9268a6bb78a3c2f4d7'
ACCEPTED='f7797872584bb4399809f73b55f0657d80077980e374e7314518c3ffc2669ec7'
PARENT_SHA='e14fca500f99ab8b238aed3268c846f845b597313d30259c46b1309391497c27'
PARENT_IID='b658b0b49d884a6285baabaec5b52130'
DENIAL='97eb048b3a65e9a67b3fefcb6f404e3fba834b846635c511c7997ae99fb9c1ea'
NEGATIVE='fb8549bf3895318669ae2f02ff80f25db15954f82b7c7a05b3069b4bf6b9acae'
EOF_DRAIN='82358c3a2d38ad7a39389e88dbccff2df58476fb9f34799cf03f276d8d67f6ff'
COPY='aff006ad8bbd4b61b6ef6d72a85ed120df71349f3979009f9d3c8d69b2751ea9'
PROFILE='a021c4cbb1f4d8348fb63d89fbf5c29b7c40a9e11eef201fad34215328fbc455'
PREFLIGHT='4c25f69f6504efada3ea42e97e851f96aab9af22ee5ec491824a53913e26a0f1'
HOURLY='a888bea07022a72d446fb22a54cdb45898331d1dc983b6e8f36bb452914fa17a'
NEG=Q.REC
KIT=EOF.KIT
pin=SEL.pin
digest=lambda data:hashlib.sha256(data).hexdigest()
render=lambda data:json.dumps(data,sort_keys=True,indent=2)+'\n'
read=lambda path:json.loads(path.read_bytes())


def bound(row,path=None):
    if path is not None:
        assert row['path']==str(path)
    assert row==pin(row['path'],row['sha256'])
    return json.loads(SEL.checked(row['path'],row['sha256']))


def copy_check(d,expected,drain,owner,scope,observed):
    assert d['schema']=='foundation-229-98989675-eof-namespace-drain-v1'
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
    assert d['source']==P.SOURCE and d['parent']==expected['parent_source']
    assert d['parent_drain']==d['source_acceptance']==expected['source_acceptance']
    assert d['negative_fixture']==d['source_candidate']==expected['source']==d['evidence']['denial']
    assert d['worker']==expected['worker'] and expected['worker']['sha256']==SEL.WORKER
    assert scope['schema']=='foundation-229-98989675-eof-namespace-v1'
    assert scope['negative_fixture']==d['evidence'] and scope['profile']==expected
    assert observed['scope']==d['fixture_scope']['sha256'] and observed['invocation']==owner['InvocationID']
    assert observed['exit']==0 and observed['producer_pid']==int(owner['MainPID'])
    assert observed['copied_worker_eof_qualified'] is observed['worker_started'] is observed['privileges_dropped'] is True
    assert observed['publication_authorized'] is False and observed['remount_proof']==d['remount_proof']
    proof=observed['worker_exec_proof']
    assert proof['guard_release']==d['guard_sample']
    PROBE['validate_receipt'](proof,expected,observed['scope'],owner['InvocationID'],observed['producer_pid'])
    assert drain==pin(KIT/'verified-drain.json',drain['sha256'])


def real(parent,confirmation,denial,eof,candidate):
    """Use only immutable receipts. No PID1 lookups, compilation, or resource census."""
    assert __debug__ and (parent,confirmation)==(PARENT_DRAIN,CONFIRMATION)
    assert (denial,eof,candidate)==(DENIAL,EOF_DRAIN,COPY)
    dref,cref=pin(SEL.DRAIN,parent),pin(SEL.CONFIRM,confirmation)
    nref,eref=pin(NEG/'verified-drain.json',denial),pin(KIT/'verified-drain.json',eof)
    pref=pin(KIT/'copy-qualified-candidate-profile.json',candidate)
    result=bound(pref)
    d,c=bound(dref),bound(cref)
    a=SEL.adapter()
    SEL.parent_fields(a,dref,cref,d,c,bound(d['postexit_admission']),bound(d['build'],SEL.PARENT/'output/build.json'))
    assert d['parent']['sha256']==PARENT_SHA and d['invocation']==PARENT_IID
    doc=bound(eref)
    assert doc['parent_drain']==dref and doc['confirmation']==cref
    evidence=doc['evidence']
    assert evidence['denial']==nref and result['namespace_candidate']==evidence['candidate']
    assert evidence['candidate']==pin(Q.PRIVATE/'denial-229-sixth-final-v1008/fixture-qualified-candidate-profile.json',NEGATIVE)
    negative=bound(evidence['candidate'])
    assert result==dict(negative,copied_worker_eof_qualified=True,copied_worker_eof_drain=eref,
                        namespace_candidate=evidence['candidate'])
    assert result['compiler_drain']==dref and result['parent_confirmation']==cref
    assert result['worker_compiler_drain']==a['DRAIN'] and result['worker']==d['worker']
    assert evidence['accepted']==pin(Q.COMPILER/'accepted-build.json',ACCEPTED)
    accepted=bound(evidence['accepted'])
    assert accepted['tests_passed']==14 and accepted['physical_drain']['MainPID']=='0'
    assert accepted['pid1_success']['INVOCATION_ID']==accepted['invocation_id']
    assert accepted['publication_authorized'] is False
    scope=bound(doc['fixture_scope'],KIT/'scope.json')
    selected=bound(scope['selection'])
    assert selected['parent']==d['parent'] and selected['worker']==d['worker']
    load(NS/'fixture.py').verify_build(accepted,selected)
    assert selected['release']==a['REFS']['release'] and selected['accepted']==a['ACCEPTED']
    assert SEL.version(selected['report'])>=1008
    assert a['report'](selected['report'])
    plan_ref=evidence['fixture_plan']
    plan=bound(plan_ref,Q.DENIED/'fixture-plan.json')
    original=bound(pin(Q.DENIED/'runtime-proposal.json',bound(evidence['prepared'])['candidate_profile']['sha256']))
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
    observed=bound(doc['stdout'],KIT/'stdout')
    copy_check(doc,expected,eref,doc['producer'],scope,observed)
    assert SEL.checked(KIT/'stderr',doc['stderr']['sha256'])==b''
    assert doc['stderr']['path']==str(KIT/'stderr')
    MNT.validate_proof(bound(doc['remount_proof'],KIT/'bootstrap-proof/remount.json'),scope,
                       doc['fixture_scope']['sha256'],doc['producer']['InvocationID'],
                       observed['producer_pid'],observed['worker_exec_proof']['producer_mount_namespace'])
    release=bound(doc['guard_release'],KIT/'release.json')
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
    assert result['parent_source_revision']==P.SOURCE==result['source_revision']
    assert RES.review()==read(HERE/'projection.json')
    return result,pref,d,output


def production(candidate,link,parent,output,layout):
    old=read(PRIOR/'prepared/profile.json')
    prior=read(PRIOR/'prepared/preflight.json')
    assert candidate['failed_retained_attempt']==RES.FAILED and candidate['worker']==parent['worker']
    assert candidate['copied_worker_eof_required'] is candidate['copied_worker_eof_qualified'] is True
    assert candidate['namespace_qualified'] is candidate['replay_placement_pending'] is True
    for name in ('control_enrollment_qualified','production_admitted','causal_proof_complete',
                 'launchable','publication_authorized','strict_overlap_verified'):
        assert candidate[name] is False
    assert candidate['worker']['sha256']==SEL.WORKER and candidate['node']['sha256']==parent['parent']['sha256']
    assert candidate['parent_source_revision']==P.SOURCE==parent['source_revision']
    for key in ('startup_controller_ram_bytes','guard_ram_bytes','terminal_ram_bytes','disk_bytes_whole_tree',
                'placement_home_bytes','runtime_maximum_seconds','filesystem_guard_sampling_allowance_bytes',
                'strict_overlap_required','closed_predecessor','strict_overlap_verified','new_segment',
                'finalized_census_segments','finalized_source','continuity','standalone_source_profile',
                'bootstrap_bank_witness','bootstrap_custody','guard','fifth_causal_discriminator',
                'fifth_causal_wire','fifth_causal_vote_wire'):
        assert candidate[key]==old[key],key
    assert candidate['prior_replay_placement']=={k:old[k] for k in
        ('cpu_selection','exclusive_cpus','guard_cpu','terminal_cpu','properties')}
    assert candidate['prior_runtime_profile']==prior['profile']
    assert candidate['state_root']==str(STATE) and candidate['run_root']==P.ROOT
    assert candidate['trace_backing']==P.ROOT+'/trace' and candidate['trace_bytes_included_in_whole_tree'] is True
    assert candidate['placement_home_bytes']==RES.HOME and candidate['disk_bytes_whole_tree']==RES.TREE
    assert candidate['runtime_maximum_seconds']==RES.SECONDS
    assert candidate['causal_checks'][:-1]==old['causal_checks']
    assert 'all six causal checks and 21 signed repairs' in candidate['causal_checks'][-1]
    assert tuple(candidate[key]['sha256'] for key in ('sixth_causal_discriminator','sixth_causal_wire',
                                                       'sixth_causal_vote_wire'))==Q.PROOFS
    properties=dict(old['properties'],AllowedCPUs='0-5',CPUAffinity='0-5',MemoryMax=str(RES.RAM))
    profile=dict(candidate,replay_placement_pending=False,cpu_selection=dict(producer=list(range(6))),
                 guard_cpu=6,terminal_cpu=7,exclusive_cpus=RES.EXCLUSIVE,producer_ram_bytes=RES.RAM,
                 properties=properties,placement_turnover=old['placement_turnover'],
                 placement_prior_failure=RES.FAILED,copy_qualified_candidate=link,
                 ext4_layout_helper=pin(STATE/'assets/disk_layout.py',digest(layout.encode())))
    assert sum(profile[k] for k in ('producer_ram_bytes','guard_ram_bytes','terminal_ram_bytes',
                                    'startup_controller_ram_bytes'))==RES.HARD
    preflight=dict(prior,profile=pin(STATE/'profile.json',digest(render(profile).encode())),
                   schema=prior['schema'].replace('bank98989414','bank98989675'),
                   fixture_output=output,copy_qualified_candidate=link,
                   **{key:profile[key] for key in ('exact_disk_namespace_fixture','failed_retained_attempt',
                                                  'namespace_candidate','copied_worker_eof_drain','parent_confirmation')})
    return profile,preflight
