"""Validate accepted Rust source and real closure for the retained namespace.

All functions are metadata-only except the caller-controlled identity opens. Importing
this file does not inspect resources, invoke programs, create paths or start work.
"""
from pathlib import Path
import hashlib, json, re, stat

V = Path('/var/lib/jetstreamer')
COMPILER = V/'horizon266-115155416-retained-source-build-dec12-v1'
SOURCE_REV = '4cac80288c4577fe5dd362f9b67a058dc326c7cc'
SOURCE_PATH = 'tools/horizon257-source-profile/src/bin/epoch266_115155416_retained_source.rs'
SOURCE_SHA = 'e79dcfa3e17be181010ad75d7e56decdca9fda9158c8afb85ada4c24bc897429'
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115155416')
PLAN = dict(path=str(AUDIT/'retained-source-dec12-v1/source-prospect.json'), sha256='d48ff17c9ef3a4de5b10761ffdf978412dca470292c3537e8a2da66deeb2ce1c')
PRODUCER = 'd94a38175527494da9d1b778b4ed5f74'
REGISTRATION = dict(path=str(V/'horizon266-115150480-retained-disk-dec12-v1/cadence-registration.json'),sha256='99eac1fb3115c87fab48bf5648e9a2e944fc76572db8065b0d4145f845ad8007')
RUNTIME = V/'horizon266-115150480-retained-disk-dec12-v1'
VERIFY = V/'horizon266-115150480-retained-private-verification-v1'
FIELDS = ('device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')
CHECKPOINT = ('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','next_write_version','write_count')
TESTS = ('real_source_and_disjoint_intervals','altered_scope_or_counts_rejected','held_inode_or_owner_drift_rejected','raw_extent_overflow_and_skipped_offsets_rejected','verifier_digest_and_iid_require_lower_hex','real_closure_and_mutations')
REQUIRED_FLAGS = {'ro','nosuid','nodev','noexec'}

def digest_ok(s):
    return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) is not None

def iid_ok(s):
    return isinstance(s,str) and re.fullmatch('[0-9a-f]{32}',s) is not None and s!='0'*32

def reference(path, immutable=True):
    p=Path(path); before=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(before.st_mode) and before.st_nlink==1
    assert before.st_size<=32<<20 and not before.st_mode&0o022,p
    if immutable:assert before.st_uid==0 and not before.st_mode&0o222,p
    data=p.read_bytes();after=p.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_ctime_ns,before.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_ctime_ns,after.st_mtime_ns)
    return dict(path=str(p),sha256=hashlib.sha256(data).hexdigest()),data

def bound(ref):
    assert set(ref)=={'path','sha256'} and digest_ok(ref['sha256'])
    actual,data=reference(ref['path']);assert actual==ref
    return json.loads(data)

def checkpoint(value, slot):
    assert set(value)==set(CHECKPOINT) and value['slot']==slot
    assert value['slot_complete'] is True
    for k in ('slot','capitalization','transaction_count','tick_height','next_write_version','write_count'):
        assert type(value[k]) is int and 0<=value[k]<1<<64,k
    for k in ('bank_hash','accounts_hash','last_blockhash'):
        assert isinstance(value[k],str) and value[k],k

def metadata(path):
    p=Path(path);s=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,p
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,ctime_ns=s.st_ctime_ns,mtime_ns=s.st_mtime_ns,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))

def validate_identity(expected, actual):
    assert all(type(expected[k]) is int and expected[k]==actual[k] for k in FIELDS)
    assert actual['uid']==0 and actual['mode']&0o222==0

def validate_mount(expected, actual, flags):
    validate_identity(expected,actual)
    assert REQUIRED_FLAGS<=set(flags),set(flags)

def validate_acceptance(a,b,launch):
    assert a['schema']=='foundation-266-115155416-retained-source-build-v1'
    assert a['build_checkout_revision']==SOURCE_REV and a['source_hashes']=={SOURCE_PATH:SOURCE_SHA}
    assert a['cgroup_drained'] is True and a['pid1_success'].startswith('s=')
    assert a['actual_source_validation_succeeded'] is True and a['tests_passed'] is True
    assert type(a['normal_test_count']) is int and a['normal_test_count']==6 and a['publication_authorized'] is False
    assert all(a[k]==v for k,v in b.items())
    assert iid_ok(b['invocation_id']) and launch['owner']['InvocationID']==b['invocation_id']
    assert '6 passed; 0 failed; 0 ignored;' in a['test_output']
    assert all('test tests::'+name+' ... ok' in a['test_output'] for name in TESTS)
    assert [r['phase'] for r in b['command_results']]==['test-compile','tests','source-compile','actual-source-validation']
    assert all(type(r['exit_code']) is int and r['exit_code']==0 for r in b['command_results'])
    proposal=b['proposal'];assert proposal['path']==str(COMPILER/'output/source-candidate.json') and digest_ok(proposal['sha256'])
    assert a['actual_source_validation_output']==proposal['sha256']+' '+proposal['path']+'\n'
    assert b['command_results'][-1]['stdout']==a['actual_source_validation_output']

def check_acceptance(binding):
    assert binding['schema']=='foundation-266-115155416-fixture-source-binding-v1'
    a=bound(binding['acceptance'])
    assert binding['acceptance']['path']==str(COMPILER/'accepted-build.json')
    assert a['build']['path']==str(COMPILER/'output/build.json') and a['launch']['path']==str(COMPILER/'launch.json')
    b=bound(a['build']);launch=bound(a['launch']);validate_acceptance(a,b,launch)
    assert binding['proposal']==a['proposal']==b['proposal']
    return bound(binding['proposal'])

def source_binding(sha):
    assert digest_ok(sha)
    acceptance=dict(path=str(COMPILER/'accepted-build.json'),sha256=sha)
    a=bound(acceptance)
    binding=dict(schema='foundation-266-115155416-fixture-source-binding-v1',acceptance=acceptance,proposal=a['proposal'])
    check_acceptance(binding)
    return binding

def validate_candidate(c):
    assert c['schema']=='foundation-266-115155416-retained-source-candidate-v1'
    assert (c['bootstrap_slot'],c['first_slot'],c['recorded_first_slot'],c['last_slot'],c['positions'],c['blocks'],c['skips'])==(115133733,115133734,115133734,115155416,21683,17200,4483)
    o=c['overlap'];assert (o['first'],o['last'],o['positions'],o['blocks'],o['skips'])==(115133734,115150480,16747,13200,3547)
    assert o['all_ten_checkpoint_fields_required'] is True and o['strict_comparison_required'] is True
    assert o['comparison_scope']=='all 16747 overlap positions and every archive record field'
    policy=c['cursor_policy'];assert policy['normalize'] is False and policy['historical_delta_may_be_applied'] is False
    for name,slot in [('cold',115133733),('older_intermediate',115139016),('intermediate',115143762),('seam',115150480)]:checkpoint(policy[name],slot)
    assert policy['cold']['next_write_version']==188195934302 and policy['cold']['write_count']==0
    assert policy['older_intermediate']==o['older_intermediate_checkpoint'] and policy['intermediate']==o['intermediate_checkpoint'] and policy['seam']==o['checkpoint']
    assert c['source_inputs']==PLAN and c['new_segment_first_slot']==115150481
    assert (c['new_segment']['first'],c['new_segment']['last'],c['new_segment']['positions'],c['new_segment']['blocks'],c['new_segment']['skips'])==(115150481,115155416,4936,4000,936)
    assert c['new_snapshot_payload_bytes']==0 and c['archive_payload_read'] is False and c['snapshot_payload_read'] is False
    assert all(c[k] is False for k in ('current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized'))
    held=c['held_identities'];assert len(held)==6 and len({r['path'] for r in held})==6
    assert [r['kind'] for r in held]==['bootstrap','index','index','index','genesis','worker']

def validate_closure(c,docs):
    closed=c['closed_predecessor'];o=c['overlap']
    t,f,s,complete,d=[docs[k] for k in ('terminal','full_poh','strict_overlap','completion','drain')]
    assert t['schema']=='foundation-epoch266-115150480-retained-disk-terminal-v1'
    assert t['unit']=='horizon-qualify-266-115150480-retained-disk-v1.service' and t['launch']==REGISTRATION
    assert t['state']=='checkpoint-verified' and t['failure'] is None and t['producer_drained'] is True and t['guard_drained'] is True
    assert t['producer']['Result']=='success' and t['producer']['ExecMainStatus']=='0'
    assert (t['bootstrap_slot'],t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(115133733,115133734,115150480,16747)
    assert t['invocation_id']==f['producer_invocation']==s['successor_invocation']==complete['producer_invocation']==PRODUCER
    assert f['schema']=='foundation-epoch266-115150480-independent-private-poh-v1' and f['full_poh_verified'] is True
    assert (f['positions'],f['blocks'],f['skipped_slots'])==(16747,13200,3547)
    assert iid_ok(f['verifier_invocation']) and d['verifier_invocation']==complete['verifier_invocation']==f['verifier_invocation']
    assert complete['schema']=='foundation-epoch266-115150480-independent-private-full-and-overlap-v1'
    assert all(complete[k]==v for k,v in f.items() if k!='schema')
    assert d['completion']==closed['completion'] and d['launch']==complete['launch']==f['launch']
    assert d['guarded_producer_closed'] is True and d['pid1_success_cursor'].startswith('s=')
    assert complete['full_poh']==s['successor_full_poh']==closed['full_poh']
    assert complete['strict_overlap']==closed['strict_overlap'] and complete['strict_overlap_verified'] is True and complete['overlap_positions']==10029
    assert s['schema']=='foundation-epoch266-115150480-strict-retained-overlap-v1' and s['strict_overlap_accepted'] is True
    assert (s['first_slot'],s['last_slot'],s['positions'],s['blocks'],s['skipped_slots'])==(115133734,115143762,10029,7400,2629)
    assert (s['raw_write_start'],s['raw_write_end_exclusive'])==(188195934302,188224526877) and digest_ok(s['normalized_sha256'])
    assert f['terminal']==complete['terminal']==s['successor']==closed['terminal']
    assert f['archive']==s['successor_archive']==t['private_output']['archive']==closed['archive']
    assert f['manifest']==t['private_output']['manifest']==closed['manifest']
    assert t['private_output']['bootstrap_checkpoint']==c['cursor_policy']['cold']
    assert t['private_output']['terminal_checkpoint']==o['checkpoint']==c['cursor_policy']['seam']
    assert all(v['publication_authorized'] is False for v in (t,f,s,complete,d))

def read_closure(c):
    paths=dict(terminal=RUNTIME/'terminal.json',full_poh=VERIFY/'poh-completion.json',strict_overlap=VERIFY/'strict-overlap.json',completion=VERIFY/'completion.json',drain=VERIFY/'verified-drain.json')
    closed=c['closed_predecessor'];docs={}
    for k,p in paths.items():
        assert closed[k]['path']==str(p);docs[k]=bound(closed[k])
    validate_closure(c,docs)
    binding=bound(c['closure_binding'])
    assert c['closure_binding']['path']==str(AUDIT/'retained-source-dec12-v1/predecessor-closure-binding.json')
    assert binding['schema']=='foundation-266-115155416-predecessor-closure-binding-v1' and binding['plan']==PLAN
    assert all(binding['receipts'][k]==closed[k] for k in paths)
    assert binding['actual_predecessor_checkpoint']==c['overlap']['checkpoint'] and binding['producer_invocation']==PRODUCER
    assert binding['verifier_invocation']==docs['drain']['verifier_invocation'] and binding['publication_authorized'] is False and binding['successor_replay_admitted'] is False
    launch=bound(binding['receipts']['launch']);assert binding['receipts']['launch']==docs['drain']['launch'] and launch['owner']['InvocationID']==binding['verifier_invocation']
    for k in ('archive','manifest'):
        row=closed[k];expected=RUNTIME.name.replace('horizon266-','qualification-266-').replace('-retained-disk-dec12-v1','-retained-v1')
        root=Path('/home/ubuntu/.jetstreamer-private')/expected
        path=root/'output/epoch-266-slots-115133734-115150480.jet'
        if k=='manifest':path=Path(str(path)+'.segment.json')
        assert row['path']==str(path)
        actual=metadata(path);want=dict(row['identity']);want['size']=want.pop('bytes')
        assert all(actual[k]==v for k,v in want.items()) and actual['uid']==actual['gid']==1000 and actual['mode']==0o600
    return docs

FAILED_KIT=V/'horizon266-115155416-retained-workerless-dec12-v1'
FAILED_SCOPE=dict(path=str(FAILED_KIT/'scope.json'),sha256='0113dadefef67068ea93bd6cbfe8fb9992093cae4efe7096487b40b6724c394b')
FAILED_STDERR=dict(path=str(FAILED_KIT/'stderr'),sha256='1ab986c5745744c76ff3a207455afe945d0379bcd3b3fbfc4263048ac995cccc')
FAILED_BINDING=dict(path=str(FAILED_KIT/'source-binding.json'),sha256='d56c12c263d45ed3ddeb8483a6b34f8b8e056253936b335d17294764ba064578')
FAILED_CAPTURE=dict(path=str(AUDIT.parent/'v986-266-v1-namespace-failure.json'),sha256='279cc1d8eb4c4656acb7c33788071906d0661430bad7132f8ad1f8c90b6e1a43')
ACCEPTED_SOURCE='81f05e10150b87e54b8b9b87ad2eea2cf34ca1fc788c40a15c1cb1d9ee18c4fc'
ACTUAL_CANDIDATE='f19c36ad4b9da942284dc7cf7d5efa66fc5e3d7e97168022e75916ec57f3eb5b'


def failure_binding():
    return dict(schema='foundation-266-115155416-namespace-repair-binding-v2',failed_scope=FAILED_SCOPE,
                failed_stderr=FAILED_STDERR,source_binding=FAILED_BINDING,failure_capture=FAILED_CAPTURE,
                failed_invocation='ea85e4bf60864f0ebb01bf7e1ffb6150',
                reason='six read-only file bindings require actual kernel nodev in the private namespace',
                old_kit_preserved=True,old_run_root_preserved=True,source_recompiled=False,namespace_qualified=False)


def validate_failure_binding(value):
    assert value==failure_binding()
    for key in ('failed_scope','failed_stderr','source_binding'):
        expected=value[key];actual,data=reference(expected['path'],immutable=key!='failed_stderr')
        assert actual==expected and Path(expected['path']).stat().st_uid==0
    validate_failure_capture(bound(value['failure_capture']))
    old=bound(value['source_binding'])
    assert old['acceptance']['sha256']==ACCEPTED_SOURCE and old['proposal']['sha256']==ACTUAL_CANDIDATE
    check_acceptance(old)
    scope=bound(value['failed_scope'])
    assert scope['schema']=='foundation-266-recorder-workerless-namespace-v1'
    assert scope['profile']['run_root']=='/home/ubuntu/.jetstreamer-private/qualification-266-115155416-retained-v1'
    assert scope['profile']['source_acceptance']==old['acceptance'] and scope['profile']['source']==old['proposal']
    return value


def validate_failure_capture(capture):
    unit='horizon-qualify-266-115155416-retained-namespace-dec12-v1.service'
    iid='ea85e4bf60864f0ebb01bf7e1ffb6150'
    assert capture['iid']==iid and capture['unit']==unit and capture['scope']==FAILED_SCOPE['sha256']
    assert capture['original_stderr_path']==FAILED_STDERR['path'] and capture['original_stderr_sha256']==FAILED_STDERR['sha256']
    assert hashlib.sha256(capture['stderr'].encode()).hexdigest()==FAILED_STDERR['sha256']
    rows=capture['pid1']
    assert len(rows)>=3 and all(r['_PID']=='1' and r['UNIT']==unit and r['INVOCATION_ID']==iid and r['__CURSOR'].startswith('s=') for r in rows)
    assert len({r['_BOOT_ID'] for r in rows})==1
    assert any(r.get('EXIT_CODE')=='exited' and r.get('EXIT_STATUS')=='1' for r in rows)
    assert any(r.get('UNIT_RESULT')=='exit-code' for r in rows)
