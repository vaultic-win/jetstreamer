"""Pure binding gate for genuine future V7 EOF and V7 startup compiler inputs.

The caller supplies authenticated readers. This module never probes a host,
creates a receipt, performs qualification or substitutes synthetic evidence.
"""
from pathlib import Path
import re,runpy
HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/'startup_proof.py'))
G=runpy.run_path(str(HERE/'guard_binding.py'))
D=runpy.run_path(str(HERE/'guard_deployment.py'))

V=Path('/var/lib/jetstreamer')
H=Path('/home/ubuntu/.jetstreamer-private')
EOF=V/'horizon227-98265248-retained-worker-eof-dec13-v5'
CODE=V/'horizon227-98265248-retained-worker-eof-tools-dec13-v5-after212v2'
INERT=V/'horizon227-checkpoint-98265248-retained-startup-fixture-v7'
STATE=V/'horizon227-checkpoint-98265248-retained-production-v7'
TOOLS=V/'horizon227-checkpoint-98265248-retained-fixture-tools-v7-eof5-postguardfailure'
PREREQ=H/'227-retained-98265248-receipts-v4-eof5-after212v2/startup-prerequisites.json'
GUARD=V/'horizon227-checkpoint-98265248-retained-guard-build-dec13-v7'
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
HOST=H/'qualification-227-v1625-retained-98265248-v7'
VISIBLE=H/'qualification-227-v1625-retained-98265248-v1'
NEGATIVE=dict(path=str(V/'horizon227-98265248-retained-workerless-dec13-v4/verified-drain.json'),
              sha256='7955755c6542feb0d2810c8ccc2e368af16351de426824f963c676b8dcd050e0')
FAILURE_REF=dict(path=str(H/'queue-audit-20261210.vrXfEf6g/227-v4-eof-transport-failure-dec13-v1/failure.json'),
                 sha256='3283ea1c0fcd565f71bc9933d8b25e8be5a98d6d7445d5cb81bbd348fd777956')
FAILURE=dict(receipt=FAILURE_REF,invocation='1ff955b46b7f48b9b0a133b6f11c8e82',
             checkpoint_credit=False,retirement_authorized=False)
PATHS=dict(eof=EOF/'verified-drain.json',prerequisites=PREREQ,
           inert=INERT/'startup-fixture.json',profile=STATE/'profile.json')


def pin(row,path):
    assert set(row)=={'path','sha256'} and row['path']==str(path)
    assert isinstance(row['sha256'],str) and re.fullmatch('[0-9a-f]{64}',row['sha256']) and int(row['sha256'],16)
    return row


def iid(value):
    assert isinstance(value,str) and re.fullmatch('[0-9a-f]{32}',value) and int(value,16)
    return value


def validate(references,read):
    """Validate supplied authenticated documents; return compile-time pins only."""
    assert __debug__ and set(references)==set(PATHS)
    docs={name:read(pin(references[name],path)) for name,path in PATHS.items()}
    eof,p,inert,profile=(docs[k] for k in ('eof','prerequisites','inert','profile'))
    assert eof['schema']=='foundation-227-98265248-eof-namespace-drain-v2'
    assert eof['negative_fixture']==NEGATIVE and eof['eof_retry']['negative']==NEGATIVE
    assert eof['eof_retry']['failure']==FAILURE
    pin(eof['eof_retry']['source'],CODE/'source.json')
    assert eof['producer']['ControlGroup']=='/system.slice/horizon-qualify-227-98265248-retained-worker-eof-dec13-v5.service'
    assert iid(eof['producer']['InvocationID'])!=iid(eof['guard_invocation'])
    assert all(eof[k] is True for k in ('fixture_drained','producer_drained','guard_drained','worker_started',
                'copied_worker_eof_qualified','privileges_dropped','namespace_preflight_passed'))
    assert all(eof[k] is False for k in ('publication_authorized','production_admitted','replay_requested',
                 'initialize_request_sent','bank_witness'))
    assert eof['stdin_bytes_sent']==0 and eof['pid1_success_cursor'] and eof['guard_pid1_success_cursor']
    assert p['schema']=='foundation-epoch227-98265248-guarded-startup-inputs-v4'
    assert p['copied_worker_eof_drain']==references['eof'] and p['eof_retry']==eof['eof_retry']
    assert p['namespace_preflight']==NEGATIVE and p['retained_eof_failure']==FAILURE
    assert p['worker_copy_proof']==eof['stdout'] and p['copied_worker_eof_qualified'] is True
    S['generation'](profile,p)
    assert p['visible_root']==profile['visible_root']==str(VISIBLE)
    assert profile['schema']=='foundation-epoch227-checkpoint-98265248-prepared-profile-v7'
    assert profile['prerequisites']==references['prerequisites'] and profile['startup_fixture']==references['inert']
    assert profile['copied_worker_eof_drain']==references['eof']
    assert all(profile[k]==p[k] for k in ('namespace_preflight','namespace_scope','worker_copy_proof','node','worker',
                'inputs','argv','environment','eof_retry','retained_eof_failure','guard_qualification'))
    qualified=G['validate'](profile['guard_acceptance'],read)
    assert profile['guard']==qualified['guard'] and profile['guard_acceptance']==qualified['acceptance']
    assert profile['runtime_guard_qualification']==qualified and profile['guard_qualification']==p['guard_qualification']
    assert profile['guard_deployment']==D['validate'](profile['guard_deployment']['seal'],profile['guard_acceptance'],read)
    assert inert['schema']=='foundation-epoch227-checkpoint-98265248-retained-startup-fixture-v7'
    assert inert['fixture_drained'] is inert['original_run_root_reusable'] is True
    assert inert['actual_historical_worker_started'] is False and inert['readonly_input_count']==7
    assert iid(inert['invocation']) not in (eof['producer']['InvocationID'],eof['guard_invocation'])
    assert inert['producer_pid1_success_cursor']
    pin(inert['fixture_fit'],INERT/'fixture-fit.json')
    assert all(profile[k] is False for k in ('production_authorized','publication_authorized','launch_admitted',
                'translation_authorized','strict_overlap_verified','bank_witness'))
    S['fixture'](profile,inert,read)
    return dict(JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256=references['profile']['sha256'],
                JETSTREAMER_EPOCH227_98265248_V7_GUARD_SHA256=profile['guard']['sha256'],
                JETSTREAMER_EPOCH227_98265248_V7_GUARD_ACCEPTANCE_SHA256=profile['guard_acceptance']['sha256'])
