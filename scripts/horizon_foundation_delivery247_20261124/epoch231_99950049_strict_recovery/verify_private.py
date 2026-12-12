"""Run only the retained 231 overlap through the already accepted Rust comparator.

The old verifier finished its independent PoH before its 800-second comparator
timeout. Its completion and failure records remain separate, immutable inputs.
The retry has a different unit, invocation, state and drained-success record.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import time

V = Path('/var/lib/jetstreamer')
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
REPO = '/home/ubuntu/workspace/jetstreamer'
PRODUCTION = V/'horizon231-99950049-retained-runtime-dec12-v1'
OLD = V/'horizon231-99950049-retained-private-verification-v1'
STRICT = V/'horizon231-99950049-strict-recovery-dec12-v1'
PRIOR_STATE = V/'horizon231-99941839-strict-overlap-recovery-dec11-v1'
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_strict_recovery/verify_private.py'
OLD_SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_retained/verify_private.py'
REGISTRY = 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
NATIVE_TEST = 'native262::foundation_roster::verification_handoff::tests::retained231_99950049_strict_timeout_recovery_is_exact'
COMPARE = 'compare-retained231-99950049-strict-overlap'
PRODUCER = 'horizon-qualify-checkpoint-continuation-231-99950049-retained-dec12-v1.service'
WATCHER = 'epoch231-99950049-retained-terminal-dec12-v1.service'
GUARD = 'horizon-231-99950049-retained-protective-dec12-v1.service'
OLD_UNIT = 'qa-foundation-231-99950049-retained-private-verification-v1.service'
OLD_DISPATCH = 'foundation-231-99950049-retained-verification-dispatch-v1.service'
OLD_COLLECT = 'foundation-231-99950049-retained-verification-collect-v1.service'
BOOT_ID = '6d947943ee2d44eaa0b5bf86f46c9f1f'
INVOCATION = '5670c9bfb7a4471da5d00afa034563bb'
FAILED_IID = 'ce2a5958bffe4d188f0219a43bf45cac'
SUCCESS = '7ad2d189f7e94e70a38c781354912448'
ORIGINAL_BUILD = '858a99b973d3084c4d18d2eef6c37423a328cae6'
CURRENT_BASE = '48e3ba8738abc5c39997f20d71fbb4e1d33263cf'
BASE = 'horizon229-98989414-controls-fifth-v995-dec12-v2'
TIMEOUT = 4200
RAM, EVIDENCE, ADMIN_RAM, ADMIN_EVIDENCE = 16<<30, 128<<20, 1<<30, 4<<20
CPUS, ADMIN_CPU = {38,39,40,41}, 44
FIRST,LAST,POSITIONS,BLOCKS,SKIPS = 99919375,99950049,30675,28000,2675
PRIOR_LAST,PRIOR_POSITIONS,PRIOR_BLOCKS,PRIOR_SKIPS = 99941839,22465,20700,1765
RAW_FIRST, RAW_NEXT = 118278697028, 118351150055
END_CURSOR = 118376056735
LAST_HASH = 'Dfy51bcWFqw24pLTDhB9fnTfgozphkX5fj5EypZrb1yF'
ACCOUNTS = 'DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz'
END_CHECKPOINT = dict(slot=LAST,bank_hash='Ci5coJWKwPJM5rZA8Xy5mCBELeZZN19HxVVtHsh4Dpww',
    accounts_hash=ACCOUNTS,last_blockhash=LAST_HASH,capitalization=505735577199918949,
    transaction_count=31446097689,tick_height=6396803200,slot_complete=True,write_count=1101,
    next_write_version=END_CURSOR)
FIELDS = ('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version')


def pin(path,sha256):
    return dict(path=str(path),sha256=sha256)


FIT_TOOLS = V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
FIT = pin(FIT_TOOLS/'fit.py','e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
PROJECTOR = pin(V/(BASE+'-native')/'account_controller.py','2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
HELPER = pin(V/'horizon212-91635541-private-verification-v1/dispatch.py','dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4')
PROFILE = pin(PRODUCTION/'profile.json','437b8fa0784b3b49204b9b4b68add43227cd4cac3759c73dd70370708cc48447')
SOURCE_PACKET = pin(V/'horizon231-99950049-retained-static-dec12-v1/source.json','4e8ba6d9002d41bfbada5395b140bff1901d339cf40007778f2b9c3a5dc5b77c')
LAUNCH = pin(PRODUCTION/'cadence-registration.json','af8b5510ab05aac04c5336f450b9dc75771160cf4b2de66c5c52b4fda6c6609e')
FINAL = pin(PRODUCTION/'terminal.json','cc4accae3b660047f10df512fe78affbfdf473d1c7c045aeab53f6afe25bd1c9')
ORIGINAL = pin(OLD/'launch.json','6d0d657ce3285dde43bfeb3f1da6fd468efcfd202f5a0176bf1514cf1825c4fb')
FULL = pin(OLD/'poh-completion.json','3269e8b25801efc418ca2567a32e4402253773d9b68aa72ca5f1bd09949f017d')
FAILURE = pin(AUDIT/'231-strict-99950049-timeout-v996-dec12-v1/failure.json','03b67822a3c486304eb0306b841d2a3d072bbd68369420328566985dc04568e1')
OLD_SCOPE = pin(OLD/'dispatch-scope.json','61a1bd313637df7fed250f6c262ff52c6d2c62c5b3141ffb94cb4226ff5c2c55')
OLD_INSTALL = pin(OLD/'installation.json','bd97a5060d8466edb8afcf16610283ff790f248d0b1d0c178bfdb1a557d8fd16')
OLD_ACTOR = pin(OLD/'verify-private.py','6962fa963e742b35995dfb46eb1bf9deccf147a1d5244e7f1256ed8273b71267')
OLD_SHA = '7253c47d6f56a4496856a7885ead0fc5ae524160aced8db75d58dcf8253258dd'
OLD_RELEASE = pin(PRODUCTION/f'dispatch-release-{OLD_SHA}.json',OLD_SHA)
COMPARATOR = pin(V/'horizon266-115155416-controls-union-v989-dec12-v1-collector/output/horizon266-overlap-compare','a860c816af88c4223117b33bf247b27869f9455947346dc3fdc9df8dc7c61785')
READER_BUILD = pin(V/'horizon296-current-reader-build-v1/output/build.json','54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff')
READER = pin(V/'horizon296-current-reader-build-v1/output/verify_archive','123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a')
READER_DRAIN = pin(V/'horizon296-current-reader-build-v1/verified-drain.json','964b502d0517399c8fcef9e3b95c2fd237c4f56750828d7399efe7a0ebb7f686')
READER_SOURCE = pin(V/'horizon212-91635541-post-exit-verification-preparation-v1/reader-source-equivalence.json','252d8f02255ce36c968b4bd708ac2620b6c90569be6305d92b1d304bd0014e19')
READER_SCOPE = pin(AUDIT/'296-reader-post-resume-comparison.json','94882ecf9c50b475b609983f9d8a529d9540fd931678ea6cd30cf983c6e28eb5')
PRIOR = pin(V/'horizon231-99941839-retained-runtime-dec11-v1/terminal.json','ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d')
PRIOR_FULL = pin(V/'horizon231-99941839-retained-private-verification-v1/poh-completion.json','35dcacf99bdbb22e78714cfee34c2b1e538fb4163458a03769719f264b7e2b48')
PRIOR_DRAIN = pin(PRIOR_STATE/'verified-drain.json','45dcd5fe7587930b73518246caa193b69299c721430ba9241b4e8c415021318b')
PRIOR_COMPOSITE = pin(PRIOR_STATE/'root-accepted-composite.json','bd7be2b78322cffba92fddc3328fda3c8cd043ed1bcdfbb57c80678f110e548d')
PRIOR_PROOF = pin(PRIOR_STATE/'completion.json','5c26efae45c6fbd3ac887cc22bc87b114bd14be7c1a88477761969e87ed05a79')
PRIOR_RESULT = pin(PRIOR_STATE/'strict-overlap.json','65070f7afde17095322913844b613380fac1ea3a99945507553f50d5fc9c7a69')
BASE_ACCEPTED = {
    'collector':pin(V/(BASE+'-collector')/'accepted-build.json','42a8ebfcded4b384e41d9458b25f6e62c41039f52b036a35e167b1179aafd26e'),
    'native':pin(V/(BASE+'-native')/'accepted-build.json','73e4512ba655f509cbb0c7f3b655a61c969be8cc410c10c05f2f9ea565e4a8db'),
    'fleet':pin(V/(BASE+'-fleet')/'accepted-build.json','ffa8b3fcc42cb0083c1d614155a1349e69f8311376504f8974d965776bc39770'),
}


def phase(name):
    assert name=='strict'
    return dict(name='strict',state=STRICT,dispatch='foundation-231-99950049-strict-recovery-dispatch-v1.service',
                unit='qa-foundation-231-99950049-strict-recovery-v1.service',
                collect='foundation-231-99950049-strict-recovery-collect-v1.service',timeout=TIMEOUT)


def protected_members(p):
    assert p==phase('strict')
    names=['verify-private.py','dispatch-scope.json','deployment-seal-receipt.json','SHA256SUMS',
           'verification-release.json',p['dispatch'],p['collect']]
    return [str(STRICT/name) for name in names]


def selected_phase():
    assert Path(__file__).resolve()==STRICT/'verify-private.py'
    return phase('strict')


def file_sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def ref(path,sealed=True):
    path=Path(path);before=path.lstat()
    assert path.is_absolute() and path.resolve()==path and stat.S_ISREG(before.st_mode) and before.st_nlink==1
    if sealed:assert before.st_uid==0 and not before.st_mode&0o222
    digest=file_sha(path);assert identity(path.lstat())==identity(before)
    return dict(path=str(path),sha256=digest)


def bound(reference,sealed=True):
    assert set(reference)=={'path','sha256'} and re.fullmatch('[0-9a-f]{64}',reference['sha256'])
    path=Path(reference['path']);before=path.lstat()
    assert path.is_absolute() and path.resolve()==path and stat.S_ISREG(before.st_mode) and before.st_nlink==1
    if sealed:assert before.st_uid==0 and not before.st_mode&0o222
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),'rb') as stream:
        assert identity(os.fstat(stream.fileno()))==identity(before)
        assert before.st_size<=16<<20
        raw=stream.read()
        assert hashlib.sha256(raw).hexdigest()==reference['sha256']
        assert identity(os.fstat(stream.fileno()))==identity(before)==identity(path.lstat())
    return json.loads(raw)


def identity(info):
    return dict(device=info.st_dev,inode=info.st_ino,bytes=info.st_size,ctime_ns=info.st_ctime_ns,mtime_ns=info.st_mtime_ns)


def same_identity(actual,expected):
    assert set(expected)=={'device','inode','bytes','ctime_ns','mtime_ns'}
    assert actual==expected


def run(*args,timeout=100):
    return subprocess.check_output(args,text=True,timeout=timeout).strip()


def git(*args):
    return subprocess.check_output(['git','-c','safe.directory='+REPO,'-C',REPO,*args],timeout=90)


def helper():
    assert ref(HELPER['path'])==HELPER
    return runpy.run_path(HELPER['path'])


def fitter():
    assert ref(FIT['path'])==FIT
    result=runpy.run_path(FIT['path'])
    result['live'].__globals__['KIT']=FIT_TOOLS
    return result


def immutable(path,obj):
    return immutable_bytes(path,(json.dumps(obj,sort_keys=True,indent=2)+'\n').encode())


def immutable_bytes(path,raw):
    path=Path(path);pending=path.with_name(path.name+'.pending')
    with pending.open('xb') as out:
        os.fchmod(out.fileno(),0o400);out.write(raw);out.flush();os.fsync(out.fileno())
    os.link(pending,path);pending.unlink()
    fd=os.open(path.parent,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
    return ref(path)


def pid1_fields(event,unit,iid,boot,message=SUCCESS):
    assert re.fullmatch('[0-9a-f]{32}',iid) and re.fullmatch('[0-9a-f]{32}',boot)
    assert (event['_PID'],event['_UID'],event['UNIT'],event['INVOCATION_ID'],event['_BOOT_ID'],event['MESSAGE_ID'])==('1','0',unit,iid,boot,message)
    assert isinstance(event['__CURSOR'],str) and event['__CURSOR']


def pid1_success(unit,iid,boot):
    # Exact recorded boot, never journalctl -b/current boot for retained proofs.
    rows=run('/usr/bin/journalctl','--no-pager','-o','json',f'_BOOT_ID={boot}','_PID=1','_UID=0',
        f'UNIT={unit}',f'INVOCATION_ID={iid}',f'MESSAGE_ID={SUCCESS}').splitlines()
    assert len(rows)==1
    event=json.loads(rows[0]);pid1_fields(event,unit,iid,boot)
    return event


def checkpoint(row):
    assert set(row)==set(FIELDS)
    assert all(isinstance(row[k],int) and not isinstance(row[k],bool) and row[k]>=0 for k in
               ('slot','capitalization','transaction_count','tick_height','write_count','next_write_version'))
    assert row['slot_complete'] is True
    assert all(isinstance(row[k],str) and re.fullmatch('[1-9A-HJ-NP-Za-km-z]{32,44}',row[k]) for k in ('bank_hash','accounts_hash','last_blockhash'))
    return row


def test_passed(accepted,selector):
    lines=accepted['additional_exact_tests'][selector].splitlines()
    assert 'running 1 test' in lines and f'test {selector} ... ok' in lines
    assert any('1 passed; 0 failed; 0 ignored;' in line for line in lines)


def exact_sources(revision,expected):
    """Compare every stored digest to the relevant Git blob in bounded batches."""
    assert re.fullmatch('[a-f0-9]{40}',revision)
    paths=sorted(expected)
    assert paths and all(not Path(n).is_absolute() and '..' not in Path(n).parts and '\n' not in n for n in paths)
    for pos in range(0,len(paths),32):
        batch=paths[pos:pos+32]
        raw=subprocess.check_output(['/usr/bin/git','-c','safe.directory='+REPO,'-C',REPO,'cat-file','--batch'],
            input=''.join(revision+':'+path+'\n' for path in batch).encode(),timeout=60)
        offset=0
        for path in batch:
            end=raw.index(b'\n',offset);header=raw[offset:end].split()
            assert len(header)==3 and header[1]==b'blob',path
            size=int(header[2]);offset=end+1
            assert hashlib.sha256(raw[offset:offset+size]).hexdigest()==expected[path],path
            offset+=size;assert raw[offset:offset+1]==b'\n';offset+=1
        assert offset==len(raw)


def no_controller(census, adapter):
    # The completed checkpoint controller cannot be projected into a current fit.
    # All genuine remaining actors, including subsequent verifiers, stay charged.
    assert census['capacity']['checkpoint_227_controller_memory_bytes']==0
    assert census['checkpoint_227_controllers']==[] and adapter['CONTROLLER'] not in census['owners']
    snapshot,witness=adapter['projected'](census)
    assert snapshot is census and witness is None
    return snapshot


def fresh_fit(census,cpus,ram,disk):
    assert ref(PROJECTOR['path'])==PROJECTOR
    adapter=runpy.run_path(PROJECTOR['path'])
    snapshot=no_controller(census,adapter)
    fit=fitter()['live'](snapshot,STRICT,cpus,ram,disk)
    assert no_controller(census,adapter) is snapshot
    assert fit['owners']==sorted(census['owners'])
    assert fit['cpus']==sorted(cpus) and fit['siblings']==sorted(cpu+64 for cpu in cpus)
    assert (fit['ram_bytes'],fit['persistent_bytes'])==(ram,disk)
    assert min(fit['margins'].values())>=0
    return fit|dict(registered_controller_227=None,controller_projector=PROJECTOR)


def failed_attempt(doc):
    a=doc['attempt']
    assert doc['schema']=='foundation-epoch231-99950049-strict-timeout-v1' and doc['epoch']==231
    assert doc['no_cgroup'] is True and doc['strict_verified'] is doc['publication_authorized'] is False
    assert doc['timed_out_seconds']==800 and a['Id']==OLD_UNIT and a['InvocationID']==FAILED_IID
    assert a['ActiveState']==a['SubState']=='failed' and a['Result']=='exit-code'
    assert a['ExecMainCode']==a['ExecMainStatus']=='1'
    assert a['MainPID']==a['ControlPID']=='0' and a['ControlGroup']==a['Job']==''
    assert a['AllowedCPUs']=='38-41' and a['MemoryMax']==str(RAM) and a['MemorySwapMax']==a['MemorySwapPeak']=='0'
    assert 0<int(a['MemoryPeak'])<=RAM
    assert int(a['ExecMainExitTimestampMonotonic'])-int(a['ExecMainStartTimestampMonotonic'])>800_000_000
    assert doc['full_poh']==FULL and doc['launch']==ORIGINAL and doc['terminal']==FINAL
    assert doc['scope']==OLD_SCOPE and doc['actor']==OLD_ACTOR


def failure_journals(doc,launched,journal,pid1):
    cmd=(COMPARATOR['path'],COMPARE,FINAL['sha256'],FULL['sha256'])
    [event]=[row for row in journal if row.get('MESSAGE','').startswith('subprocess.TimeoutExpired:')]
    assert event['MESSAGE']==f"subprocess.TimeoutExpired: Command '{cmd}' timed out after 800 seconds"
    assert event['_SYSTEMD_INVOCATION_ID']==FAILED_IID and event['_SYSTEMD_UNIT']==OLD_UNIT
    assert event['_BOOT_ID']==BOOT_ID and event['_UID']=='0' and event['_PID']==launched['owner']['MainPID']
    assert event['_CMDLINE']==f"/usr/bin/python3 -IB {OLD_ACTOR['path']} verify {doc['admission']['sha256']}"
    attempt=doc['attempt']
    assert int(attempt['ExecMainStartTimestampMonotonic'])<int(event['__MONOTONIC_TIMESTAMP'])<=int(attempt['ExecMainExitTimestampMonotonic'])
    ids=['7d4958e842da4a758f6c1cdc7b36dcc5','39f53479d3a045ac8e11786248231fbf','98e322203f7a4ed290d09fe03c09fe15',
         'd9b373ed55a64feb8242e02dbe79a49c','ae8f7b866b0347b9af31fe1c80b127c0']
    for row,message in zip(pid1,ids,strict=True):
        pid1_fields(row,OLD_UNIT,FAILED_IID,BOOT_ID,message)
    assert 'status=1/FAILURE' in pid1[2]['MESSAGE'] and "result 'exit-code'" in pid1[3]['MESSAGE']
    assert pid1[-1]['MEMORY_PEAK']==attempt['MemoryPeak'] and pid1[-1]['MEMORY_SWAP_PEAK']=='0'


def validate_terminal(terminal):
    assert terminal['schema']=='foundation-epoch231-hourly-terminal-v1' and terminal['epoch']==231
    assert terminal['launch']==LAUNCH and terminal['unit']==PRODUCER and terminal['invocation_id']==INVOCATION
    assert terminal['boot_id']==BOOT_ID and terminal['state']=='checkpoint-verified' and terminal['failure'] is None
    assert terminal['producer_drained'] is terminal['guard_drained'] is True and terminal['publication_authorized'] is False
    assert (terminal['bootstrap_slot'],terminal['first_recorded_slot'],terminal['last_slot'],terminal['recorded_positions'])==(FIRST-1,FIRST,LAST,POSITIONS)
    producer=terminal['producer']
    assert producer['Id']==PRODUCER and producer['InvocationID']==INVOCATION and producer['Result']=='success'
    assert producer['ExecMainStatus']=='0' and int(producer['ExecMainPID'])==terminal['producer_pid']
    guard=terminal['guard']
    assert guard['Id']==GUARD and guard['InvocationID']=='f48c54dd53e841d880d74c5b8a4cc0cd'
    assert guard['ActiveState']=='failed' and guard['MainPID']==guard['ControlPID']=='0'
    assert guard['ControlGroup']==guard['Job']=='' and guard['ExecMainStatus']=='1' and guard['Result']=='exit-code'
    assert int(guard['ExecMainStartTimestampMonotonic'])>int(producer['ExecMainExitTimestampMonotonic'])
    assert terminal['timer']['ActiveState']=='inactive' and terminal['timer']['Id']==GUARD[:-8]+'.timer'
    end=checkpoint(terminal['private_output']['terminal_checkpoint'])
    assert end==END_CHECKPOINT


def validate_full_completion(full,terminal):
    assert full['schema']=='foundation-epoch231-99950049-independent-private-poh-v1'
    assert full['full_poh_verified'] is True and full['publication_authorized'] is False
    assert full['terminal']==FINAL and full['launch']==ORIGINAL and full['reader']==READER
    assert full['producer_invocation']==INVOCATION and full['verifier_invocation']==FAILED_IID
    assert (full['positions'],full['blocks'],full['skipped_slots'])==(POSITIONS,BLOCKS,SKIPS)
    for k in ('archive','manifest'):
        assert full[k]==terminal['private_output'][k]
        same_identity(full[k]['identity'],terminal['private_output'][k]['identity'])
    assert re.fullmatch('[0-9a-f]{40}',full['tip'])
    for suffix in ('stdout','stderr'):
        assert full[suffix]['path']==str(OLD/f'{FAILED_IID}.{suffix}')


def retained_checkpoints(terminal,prior,source):
    # The Rust comparator independently checks both complete bootstrap structs
    # and reconstructs the whole raw prefix. These records bind the three seams.
    segment=source['strict_overlap']
    assert segment['all_record_fields_required'] is segment['all_ten_checkpoint_fields_required'] is True
    assert segment['cursor_normalization_authorized'] is False
    assert (segment['positions'],segment['blocks'],segment['skips'])==(PRIOR_POSITIONS,PRIOR_BLOCKS,PRIOR_SKIPS)
    assert (segment['raw_write_start'],segment['raw_write_end_exclusive'])==(RAW_FIRST,RAW_NEXT)
    now=terminal['private_output'];old=prior['private_output']
    seams=[row['checkpoint'] for row in old['intermediate_checkpoints']]+[old['terminal_checkpoint']]
    assert seams==segment['intermediate_checkpoints']+[segment['checkpoint']]
    assert seams==[row['checkpoint'] for row in now['intermediate_checkpoints']]
    for i,(slot,cursor) in enumerate(((99926737,118302776383),(99934488,118327765463),(PRIOR_LAST,RAW_NEXT))):
        expected=checkpoint(seams[i]);assert expected['slot']==slot and expected['next_write_version']==cursor
        row=now['intermediate_checkpoints'][i]
        assert checkpoint(row['checkpoint'])==expected
        if i<2:assert row['predecessor_terminal']==old['intermediate_checkpoints'][i]['predecessor_terminal']
        else:assert row['predecessor_terminal']==PRIOR
        event=row['native_event']
        assert (event['_SYSTEMD_INVOCATION_ID'],event['_SYSTEMD_UNIT'],event['_BOOT_ID'])==(INVOCATION,PRODUCER,BOOT_ID)
        assert event['_PID']==str(terminal['producer_pid']) and event['_UID']=='1000'
    return seams+[checkpoint(now['terminal_checkpoint'])]


def prior_chain(terminal):
    prior=bound(PRIOR);full=bound(PRIOR_FULL);drain=bound(PRIOR_DRAIN)
    composite=bound(PRIOR_COMPOSITE);recovered=bound(PRIOR_PROOF)
    assert composite['original_unit_succeeded'] is False and composite['publication_authorized'] is False
    assert composite['recovery_drain']==PRIOR_DRAIN and composite['completion']==drain['completion']==PRIOR_PROOF
    assert composite['full_poh']==recovered['full_poh']==PRIOR_FULL
    assert composite['strict_overlap']==recovered['strict_overlap']==PRIOR_RESULT
    assert composite['full_poh_verified'] is composite['strict_overlap_verified'] is True
    assert composite['full_poh_invocation']==full['verifier_invocation']==drain['full_poh_invocation']
    assert composite['overlap_invocation']==drain['overlap_invocation']==recovered['overlap_invocation']
    assert drain['overlap_unit_succeeded'] is drain['recovery_cgroup_gone'] is True
    assert drain['original_unit_succeeded'] is drain['publication_authorized'] is False
    assert full['terminal']==recovered['terminal']==PRIOR and full['producer_invocation']==prior['invocation_id']
    assert full['full_poh_verified'] is True and full['publication_authorized'] is False
    assert (full['positions'],full['blocks'],full['skipped_slots'])==(PRIOR_POSITIONS,PRIOR_BLOCKS,PRIOR_SKIPS)
    assert composite['positions']==PRIOR_POSITIONS and composite['overlap_positions']==15114
    previous=bound(PRIOR_RESULT)
    assert previous['strict_overlap_accepted'] is True and previous['successor']==PRIOR and previous['successor_full_poh']==PRIOR_FULL
    assert previous['successor_invocation']==prior['invocation_id'] and previous['successor_archive']==full['archive']
    for k in ('archive','manifest'):assert full[k]==recovered[k]==prior['private_output'][k]
    profile=bound(PROFILE);source=bound(SOURCE_PACKET)
    assert profile['source']==SOURCE_PACKET and profile['predecessor_verification']==source['predecessor_composite']==PRIOR_COMPOSITE
    assert profile['publication_authorized'] is source['publication_authorized'] is False
    return retained_checkpoints(terminal,prior,source)


def history():
    """Authenticate closed receipts and transcripts. Never open either archive here."""
    doc=bound(FAILURE);failed_attempt(doc)
    launched=bound(ORIGINAL);owner=launched['owner']
    assert owner['Id']==OLD_UNIT and owner['InvocationID']==FAILED_IID and owner['AllowedCPUs']=='38-41'
    assert owner['MemoryMax']==str(RAM) and owner['MemorySwapMax']=='0' and owner['ControlGroup']=='/system.slice/'+OLD_UNIT
    assert launched['terminal']==FINAL and launched['admission']==doc['admission']==ref(OLD/'admission.json')
    logs={}
    for key in ('journal','pid1'):
        path=Path(FAILURE['path']).with_name(key+'.jsonl')
        assert ref(path)==doc[key]
        logs[key]=[json.loads(line) for line in path.read_bytes().splitlines()]
        assert ref(path)==doc[key]
    failure_journals(doc,launched,**logs)
    admission=bound(doc['admission']);scope=bound(OLD_SCOPE);dispatch=bound(admission['dispatch'])
    assert admission['terminal']==FINAL and admission['verifier']==READER and admission['publication_authorized'] is False
    assert admission['actor']==scope['actor']==dispatch['actor']==OLD_ACTOR==ref(OLD/'verify-private.py')
    assert admission['scope']==dispatch['scope']==OLD_SCOPE and scope['actor_source']==OLD_SOURCE
    assert scope['roster_release']==admission['fit']['roster_release']==OLD_RELEASE and scope['reader']==READER
    assert scope['guarded_replay_profile']==PROFILE and scope['producer']==PRODUCER
    assert dispatch['owner']['Id']==scope['handback_unit']==OLD_DISPATCH and scope['collection_unit']==OLD_COLLECT
    installed=bound(OLD_INSTALL)
    assert installed['actor']==OLD_ACTOR and installed['scope']==OLD_SCOPE and installed['donor_transition'] is True
    closed=admission['closure']
    assert dispatch['closure']==closed and closed['terminal']==FINAL and closed['registration']==LAUNCH
    assert closed['watcher']==ref(PRODUCTION/'terminal-watcher.json')
    watcher=bound(closed['watcher'])
    # The watcher binds the pre-transition installation. It deliberately has
    # the same logical path as the later generation and a different digest.
    assert watcher['private_verification_installed']==installed['prior_installation']
    assert watcher['registration']==LAUNCH and watcher['unit']==WATCHER and watcher['publication_authorized'] is False
    assert set(closed['pid1_success'])=={PRODUCER,WATCHER}
    assert all(';b='+BOOT_ID+';' in x for x in closed['pid1_success'].values())
    registration=bound(LAUNCH);terminal=bound(FINAL);full=bound(FULL)
    assert registration['profile']==PROFILE and registration['unit']==PRODUCER
    assert registration['invocation_id']==INVOCATION and registration['main_pid']==terminal['producer_pid']
    captured=bound(terminal['pid1_exit'])
    assert captured['launch']==LAUNCH and captured['boot_id']==BOOT_ID and captured['properties']==terminal['producer']
    assert captured['producer_invocation']==INVOCATION and captured['producer_pid']==terminal['producer_pid']
    validate_terminal(terminal);validate_full_completion(full,terminal)
    for key in ('stdout','stderr'):assert full[key]==ref(full[key]['path'])
    prior_chain(terminal)
    return closed


def add_files(target,source):
    for path,digest in source.items():
        assert target.setdefault(path,digest)==digest,path


def reader_provenance(reader,drain,owner,equivalence,paths):
    assert drain['schema']=='foundation-epoch296-current-reader-build-drain-v1'
    assert drain['publication_authorized'] is reader['publication_authorized'] is False
    assert drain['synthetic_full_and_plugin_verification_passed'] is True
    assert ';b=3b17d0055c3a4a0e8841da097e0957b5;' in drain['pid1_success_cursor']
    assert owner['Id']=='qa-foundation-296-current-reader-build-v1.service'
    assert owner['InvocationID']==reader['invocation_id']=='293b11c6b80f48d194e15cfa4ea99426'
    assert equivalence['schema']=='foundation-epoch212-post-exit-reader-source-equivalence-v1'
    assert equivalence['hash_and_resolution_match'] is True and equivalence['publication_authorized'] is False
    assert equivalence['build_drain']==READER_DRAIN and equivalence['build']==drain['build']==READER_BUILD
    assert reader['artifacts']['verify_archive']==equivalence['reader']==READER
    assert reader['revision']==paths['reader']==equivalence['compiled_revision']
    assert reader['compiled_sources']==equivalence['compiled_paths'] and len(reader['compiled_sources'])==77
    assert reader['fixture_evidence']==equivalence['fixture_evidence'] and len(reader['fixture_evidence'])==3
    assert equivalence['root_stack_bytes']==64<<20 and paths['changed_paths']==[]
    assert set(equivalence['resolution_scope'])=={'Cargo.toml','Cargo.lock','jetstreamer-horizon/Cargo.toml',
                                                'jetstreamer-firehose/Cargo.toml','jetstreamer-plugin/Cargo.toml'}


def retained_sources(revision):
    """Bind original and current Git inputs without opening any built artifact."""
    old=bound(OLD_RELEASE)
    assert old['schema']=='foundation-231-99950049-retained-dispatch-release-v1'
    assert old['boot_id'].replace('-','')==BOOT_ID and old['publication_authorized'] is False
    assert old['retained231_99950049']['collector']==COMPARATOR and old['retained231_99950049']['profile']==PROFILE
    assert old['native_builds']['roster']==bound(OLD_SCOPE)['verification_roster']
    assert set(old['native_builds'])=={'roster','fleet','collector'}
    original={};base={};keep={};required={}
    for kind,binding in old['native_builds'].items():
        record=bound(binding)
        assert record['source_revision']==ORIGINAL_BUILD and record['pid1_success']
        assert record['tests_passed'] is True and record['publication_authorized'] is False
        assert record['artifact']==(COMPARATOR if kind=='collector' else old[kind])
        tests=[k for k in record['additional_exact_tests'] if '99950049' in k]
        assert len(tests)==dict(roster=4,fleet=1,collector=8)[kind]
        for selector in tests:test_passed(record,selector)
        add_files(original,record['source_hashes'])
        if kind=='collector':
            assert len(record['source_hashes'])==112
            add_files(keep,record['source_hashes'])
            required['collector']=sorted(tests)
    assert len(original)==804 and original[OLD_SOURCE]==OLD_ACTOR['sha256']
    for kind,binding in BASE_ACCEPTED.items():
        record=bound(binding)
        assert record['source_revision']==CURRENT_BASE and record['tests_passed'] is True
        assert record['publication_authorized'] is False and record['pid1_success']
        add_files(base,record['source_hashes'])
        if kind in ('native','fleet'):
            required[kind]=sorted(record['additional_exact_tests'])
            assert len(required[kind])==dict(native=111,fleet=49)[kind]
            for selector in required[kind]:test_passed(record,selector)
        else:
            assert kind=='collector' and len(record['source_hashes'])==119
            add_files(keep,record['source_hashes'])
    assert len(base|keep)==819
    reader=bound(READER_BUILD);paths=bound(READER_SCOPE,sealed=False)
    equiv=bound(READER_SOURCE);drain=bound(READER_DRAIN)
    reader_provenance(reader,drain,bound(drain['launch'])['owner'],equiv,paths)
    assert not git('diff','--name-only',reader['revision'],revision,'--',*equiv['resolution_scope'])
    assert not git('diff','--name-only',reader['revision'],revision,'--',*paths['compared_paths'])
    add_files(keep,reader['compiled_sources'])
    assert len(base|keep)==873 and REGISTRY not in keep
    assert base[OLD_SOURCE]==OLD_ACTOR['sha256']
    add_files(keep,{path:digest for path,digest in base.items() if path!=REGISTRY})
    for rev,files in ((ORIGINAL_BUILD,original),(CURRENT_BASE,base),(revision,keep)):
        git('merge-base','--is-ancestor',rev,revision)
        exact_sources(rev,files)
    for rev in (bound(FULL)['tip'],old['operator_revision']):
        git('merge-base','--is-ancestor',rev,revision)
        exact_sources(rev,reader['compiled_sources'])
    assert len(keep)==872 and len(set(base)-set(keep))==1
    return keep,required


def verify_sources(release,tip):
    keep,required=retained_sources(tip)
    build=release['source_revision']
    current={}
    required['native'].append(NATIVE_TEST)
    for kind in ('native','fleet'):
        accepted=bound(release['accepted_controls'][kind])
        assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
        assert accepted['source_revision']==build and accepted['pid1_success']
        assert accepted['artifact']==release['roster' if kind=='native' else kind]==ref(accepted['artifact']['path'])
        for test in required[kind]:test_passed(accepted,test)
        assert accepted['source_hashes'][SOURCE]==release['actor_sha256']
        assert accepted['source_hashes'][OLD_SOURCE]==OLD_ACTOR['sha256']
        assert accepted['source_hashes'][REGISTRY]!=bound(BASE_ACCEPTED[kind])['source_hashes'][REGISTRY]
        assert set(bound(BASE_ACCEPTED[kind])['source_hashes'])<=set(accepted['source_hashes'])
        add_files(current,accepted['source_hashes'])
    assert release['comparator_acceptance']==bound(OLD_RELEASE)['native_builds']['collector']
    assert release['comparator']==COMPARATOR==ref(COMPARATOR['path'])
    assert release['reader_build']==READER_BUILD and release['reader']==READER
    assert release['reader_build_drain']==READER_DRAIN and release['reader_source_equivalence']==READER_SOURCE
    # The completed reader is never executed here. Re-use the original actor's
    # regular-file and exact-hash contract for its historical artifact.
    assert ref(READER['path'],sealed=False)==READER
    assert release['registry_sha256']==current[REGISTRY]
    git('merge-base','--is-ancestor',CURRENT_BASE,build)
    git('merge-base','--is-ancestor',build,tip)
    add_files(current,keep)
    exact_sources(build,current)
    if tip!=build:exact_sources(tip,current)
    return dict(historical_paths=804,preserved_base_paths=len(keep),current_paths=len(current),tip=tip,
                required_tests=required,updated_registry=REGISTRY)


def scope_fields(scope,p):
    assert p==phase('strict') and scope['phase']=='strict'
    assert scope['schema']=='foundation-epoch231-99950049-strict-recovery-scope-v1'
    assert scope['comparison_timeout_seconds']==TIMEOUT-90
    assert scope['reader']==COMPARATOR and scope['actor_source']==SOURCE
    assert scope['failure']==FAILURE and scope['failed_invocation']==scope['full_poh_invocation']==FAILED_IID
    assert scope['original_launch']==ORIGINAL and scope['original_unit_succeeded'] is scope['repeat_full_poh'] is False
    assert scope['full_poh']==FULL and scope['terminal']==FINAL and scope['replay_authorized'] is False
    assert scope['producer_launch']==LAUNCH and scope['guarded_replay_profile']==PROFILE
    assert scope['producer']==PRODUCER and scope['watcher']==WATCHER
    assert scope['handback_unit']==p['dispatch'] and scope['collection_unit']==p['collect'] and scope['worker_unit']==p['unit']
    assert scope['actor']['path']==str(p['state']/'verify-private.py')
    assert scope['verifier_cpus']==sorted(CPUS) and scope['admin_cpu']==ADMIN_CPU
    assert scope['memory_bytes']==RAM and scope['evidence_bytes']==EVIDENCE and scope['timeout_seconds']==p['timeout']
    assert scope['producer_boot_id']==BOOT_ID and scope['publication_authorized'] is scope['normalization_authorized'] is False


def load_scope(p,expected=None):
    reference=ref(p['state']/'dispatch-scope.json')
    if expected is not None:assert reference['sha256']==expected
    scope=bound(reference);scope_fields(scope,p)
    assert scope['actor']==ref(__file__)
    assert scope['verification_release']==ref(STRICT/'verification-release.json')
    release=bound(scope['verification_release'])
    assert release['schema']=='foundation-epoch231-99950049-strict-recovery-release-v1'
    assert release['prior_release']==OLD_RELEASE and release['failure']==FAILURE
    assert release['full_poh']==FULL and release['terminal']==FINAL and release['original_launch']==ORIGINAL
    assert release['helper']==HELPER and release['normalization_authorized'] is release['replay_authorized'] is False
    assert release['publication_authorized'] is release['repeat_full_poh'] is False
    assert release['profile']==PROFILE and release['launch']==LAUNCH and release['projector']==PROJECTOR
    assert release['actor_sha256']==scope['actor']['sha256'] and release['fitter']==FIT
    assert scope['producer_boot_id']==release['producer_boot_id']
    tip=git('rev-parse','origin/account-updates').decode().strip()
    git('merge-base','--is-ancestor',release['source_revision'],release['operator_revision'])
    git('merge-base','--is-ancestor',release['operator_revision'],tip)
    assert hashlib.sha256(git('show',tip+':'+SOURCE)).hexdigest()==scope['actor']['sha256']
    checked=verify_sources(release,tip)
    assert release['source_equivalence']==checked|dict(tip=release['source_equivalence']['tip'])
    native=bound(release['native_release'])
    assert native['build']==release['accepted_controls']['native']==scope['verification_roster']
    assert native['roster']==release['roster'] and native['source_revision']==release['source_revision']
    return reference,scope,release


def failed_drained(owner):
    assert owner['MainPID']==owner['ControlPID']=='0' and owner['ControlGroup']==owner['Job']==''
    assert owner['LoadState']=='loaded' and owner['ActiveState']=='failed'
    assert owner['InvocationID']==FAILED_IID and owner['Result']=='exit-code' and owner['ExecMainStatus']=='1'


def retained(scope):
    # Run only the old actor's read-only closure/transcript gates. They call
    # the original Rust terminal, source, and transcript validators, including
    # PID 1 producer/watcher evidence and the post-exit guard failure check.
    assert scope['producer_boot_id']==BOOT_ID
    h=helper()
    failed_drained(h['props'](OLD_UNIT,'LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,Result,ExecMainStatus'))
    assert not (Path('/sys/fs/cgroup/system.slice')/OLD_UNIT).exists()
    for unit in (OLD_DISPATCH,OLD_COLLECT):h['drained'](unit)
    assert all(not (OLD/name).exists() and not (OLD/name).is_symlink() for name in ('strict-overlap.json','completion.json','verified-drain.json'))
    closed=history()
    original=runpy.run_path(OLD_ACTOR['path'])
    assert original['drained_inputs']()==closed
    full=bound(FULL)
    assert original['transcript'](Path(full['stdout']['path']))==dict(
        positions=POSITIONS,blocks=BLOCKS,skipped_slots=SKIPS,transcript_verified=True,publication_authorized=False)
    for terminal in (bound(PRIOR),bound(FINAL)):
        for key in ('archive','manifest'):
            item=terminal['private_output'][key];path=Path(item['path']);info=path.lstat()
            assert path.resolve()==path and stat.S_ISREG(info.st_mode) and info.st_uid==1000 and info.st_nlink==1
            same_identity(identity(info),item['identity'])
    return closed


def comparison_command():
    # Same executable and arguments as the retained TimeoutExpired journal.
    return [COMPARATOR['path'],COMPARE,FINAL['sha256'],FULL['sha256']]


def strict_result(doc,prior,terminal):
    assert doc['schema']=='foundation-epoch231-99950049-strict-retained-overlap-v1'
    assert doc['epoch']==231 and doc['successor_invocation']==INVOCATION
    assert doc['predecessor']==PRIOR and doc['predecessor_full_poh']==PRIOR_FULL
    assert doc['predecessor_verified_drain']==PRIOR_DRAIN and doc['successor']==FINAL and doc['successor_full_poh']==FULL
    assert doc['predecessor_archive']==prior['private_output']['archive']
    assert doc['successor_archive']==terminal['private_output']['archive']
    assert (doc['first_slot'],doc['last_slot'],doc['positions'])==(FIRST,PRIOR_LAST,PRIOR_POSITIONS)
    assert (doc['blocks'],doc['skipped_slots'])==(PRIOR_BLOCKS,PRIOR_SKIPS)
    assert (doc['raw_write_start'],doc['raw_write_end_exclusive'])==(RAW_FIRST,RAW_NEXT)
    assert doc['strict_overlap_accepted'] is True and doc['publication_authorized'] is False
    assert re.fullmatch('[0-9a-f]{64}',doc['normalized_sha256'])
    assert set(doc)=={'schema','epoch','successor_invocation','predecessor','predecessor_full_poh',
        'predecessor_verified_drain','successor','successor_full_poh','predecessor_archive','successor_archive',
        'first_slot','last_slot','positions','blocks','skipped_slots','raw_write_start','raw_write_end_exclusive',
        'normalized_sha256','strict_overlap_accepted','publication_authorized'}


@contextmanager
def admission_census(release):
    h=helper();folder=V/('horizon262-foundation-roster-231-strict-recovery-'+str(time.time_ns()))
    reference=json.loads(run(release['roster']['path'],str(folder),'--active-census-ready-226',timeout=100))
    assert reference==ref(folder/'roster.json');census=bound(reference)
    with h['cycle_lock']():yield reference,census


def dispatch(p,scope_sha):
    h=helper();scope_ref,scope,release=load_scope(p,scope_sha)
    owner=h['verify_owner'](p['dispatch'],'44',ADMIN_RAM)
    installed=bound(ref(STRICT/'installation.json'))
    assert installed['original_failure']==FAILURE and installed['scope']==scope_ref
    assert installed['verification_release']==scope['verification_release']
    assert installed['worker_admitted'] is installed['full_poh_repeated'] is installed['publication_authorized'] is False
    closed=retained(scope)
    assert not any((STRICT/name).exists() for name in ('admission.json','launch.json','comparison-plan.json','strict-overlap.json','completion.json','verified-drain.json'))
    dispatch_ref=immutable(STRICT/f"dispatch-{owner['InvocationID']}.json",dict(owner=owner,closure=closed,
        actor=scope['actor'],scope=scope_ref,failure=FAILURE,full_poh=FULL,publication_authorized=False))
    with admission_census(release) as (census_ref,census):
        assert census['verification_handoffs'][p['dispatch']]==dispatch_ref
        assert {PRODUCER,WATCHER,GUARD,OLD_UNIT,p['unit'],p['collect']}.isdisjoint(census['owners'])
        h['drained'](p['unit']);h['drained'](p['collect'])
        assert retained(scope)==closed and load_scope(p,scope_sha)[0]==scope_ref
        fit=fresh_fit(census,CPUS,RAM,EVIDENCE)
        fit.update(census=census_ref,memory_bytes=RAM,evidence_bytes=EVIDENCE,roster_release=release['native_release'])
        assert fit['cpus']==[38,39,40,41] and fit['siblings']==[102,103,104,105]
        admitted=immutable(STRICT/'admission.json',dict(scope=scope_ref,actor=scope['actor'],terminal=FINAL,
            verifier=COMPARATOR,closure=closed,full_poh=FULL,failure=FAILURE,dispatch=dispatch_ref,fit=fit,
            original_launch=ORIGINAL,repeat_full_poh=False,admitted_unix_ns=time.time_ns(),publication_authorized=False))
        opts=['AllowedCPUs=38-41','CPUAffinity=38-41',f'MemoryMax={RAM}','MemorySwapMax=0','TasksMax=64',
            f'RuntimeMaxSec={TIMEOUT}','KillMode=control-group','OOMPolicy=kill','ProtectSystem=strict',
            'ProtectHome=read-only','PrivateNetwork=yes','NoNewPrivileges=yes','UMask=0077','LimitFSIZE=64M','Restart=no',
            f"OnSuccess={p['collect']}",f'ReadWritePaths={STRICT}','ReadOnlyPaths='+' '.join(protected_members(p)),
            'CapabilityBoundingSet=CAP_DAC_OVERRIDE','AmbientCapabilities=CAP_DAC_OVERRIDE']
        run('/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+p['unit'],*('--property='+v for v in opts),
            '--','/usr/bin/python3','-IB',scope['actor']['path'],'verify',admitted['sha256'],timeout=30)
    return dict(admission=admitted,collection=p['collect'],publication_authorized=False)


def verify(p,admission_sha):
    h=helper();scope_ref,scope,release=load_scope(p)
    admission_ref={'path':str(STRICT/'admission.json'),'sha256':admission_sha};admission=bound(admission_ref)
    assert admission['scope']==scope_ref and admission['actor']==scope['actor'] and admission['verifier']==COMPARATOR
    assert admission['publication_authorized'] is False and min(admission['fit']['margins'].values())>=0
    assert admission['fit']['memory_bytes']==RAM and admission['fit']['evidence_bytes']==EVIDENCE
    assert admission['fit']['roster_release']==release['native_release'] and admission['failure']==FAILURE
    assert admission['fit']['cpus']==[38,39,40,41] and admission['fit']['siblings']==[102,103,104,105]
    assert 0<=time.time_ns()-admission['admitted_unix_ns']<90_000_000_000
    owner=h['verify_owner'](p['unit'],'38-41',RAM);assert os.sched_getaffinity(0)==CPUS
    assert owner['InvocationID'] not in (FAILED_IID,INVOCATION)
    assert re.fullmatch('[0-9a-f]{32}',owner['InvocationID'])
    closed=retained(scope);assert closed==admission['closure'] and closed['terminal']==admission['terminal']
    assert admission['full_poh']==FULL and admission['original_launch']==ORIGINAL and admission['repeat_full_poh'] is False
    assert admission['fit']['controller_projector']==PROJECTOR and admission['fit']['registered_controller_227'] is None
    dispatcher=bound(admission['dispatch'])
    assert dispatcher['owner']['Id']==p['dispatch'] and dispatcher['scope']==scope_ref and dispatcher['closure']==closed
    launched=immutable(STRICT/'launch.json',dict(admission=admission_ref,owner=owner,failure=FAILURE,publication_authorized=False))
    planned=immutable(STRICT/'comparison-plan.json',comparison_plan(launched))
    stdout=subprocess.check_output(comparison_command(),timeout=TIMEOUT-90)
    assert 0<len(stdout)<=1<<20
    result=json.loads(stdout)
    strict_result(result,bound(PRIOR),bound(FINAL))
    assert load_scope(p)[0]==scope_ref and retained(scope)==closed
    overlap=immutable_bytes(STRICT/'strict-overlap.json',stdout)
    complete=completion(launched,owner['InvocationID'],planned,overlap,bound(FULL),bound(FINAL))
    return immutable(STRICT/'completion.json',complete)


def comparison_plan(launch):
    return dict(schema='foundation-epoch231-99950049-strict-only-comparison-plan-v1',
        comparator=COMPARATOR,argv=comparison_command(),timeout_seconds=TIMEOUT-90,launch=launch,
        predecessor=PRIOR,predecessor_verified_drain=PRIOR_DRAIN,predecessor_composite=PRIOR_COMPOSITE,
        predecessor_full_poh=PRIOR_FULL,successor=FINAL,successor_full_poh=FULL,original_failure=FAILURE,
        raw_write_start=RAW_FIRST,raw_write_end_exclusive=RAW_NEXT,normalization_authorized=False,
        full_poh_repeated=False,publication_authorized=False)


def completion(launch,iid,plan,overlap,full,terminal):
    validate_terminal(terminal);validate_full_completion(full,terminal)
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16) and iid not in (FAILED_IID,INVOCATION)
    return dict(schema='foundation-epoch231-99950049-recovered-full-and-overlap-v1',
        producer_invocation=INVOCATION,terminal=FINAL,launch=launch,recovery_launch=launch,
        verifier_invocation=iid,overlap_invocation=iid,comparison_plan=plan,strict_overlap=overlap,
        archive=full['archive'],manifest=full['manifest'],predecessor_verified_drain=PRIOR_DRAIN,
        positions=POSITIONS,blocks=BLOCKS,skipped_slots=SKIPS,original_launch=ORIGINAL,
        full_poh=FULL,full_poh_invocation=FAILED_IID,full_poh_verified=True,full_poh_repeated=False,
        comparator=COMPARATOR,comparator_acceptance=bound(OLD_RELEASE)['native_builds']['collector'],
        strict_overlap_verified=True,verified=True,failure=FAILURE,failed_invocation=FAILED_IID,
        original_unit_succeeded=False,overlap_positions=PRIOR_POSITIONS,overlap_blocks=PRIOR_BLOCKS,
        overlap_skipped_slots=PRIOR_SKIPS,raw_write_start=RAW_FIRST,raw_write_end_exclusive=RAW_NEXT,
        checkpoints=prior_chain(terminal),normalization_authorized=False,publication_authorized=False)


def verified_result(p,scope_ref):
    launched=ref(STRICT/'launch.json');launch=bound(launched);owner=launch['owner']
    iid=owner['InvocationID']
    assert owner['Id']==p['unit'] and owner['ControlGroup']=='/system.slice/'+p['unit']
    assert owner['AllowedCPUs']=='38-41' and owner['MemoryMax']==str(RAM) and owner['MemorySwapMax']=='0'
    assert launch['admission']==ref(STRICT/'admission.json') and launch['failure']==FAILURE
    admission=bound(launch['admission'])
    assert admission['scope']==scope_ref and admission['failure']==FAILURE and admission['verifier']==COMPARATOR
    assert admission['full_poh']==FULL and admission['original_launch']==ORIGINAL
    assert launch['publication_authorized'] is admission['publication_authorized'] is admission['repeat_full_poh'] is False
    plan=ref(STRICT/'comparison-plan.json');overlap=ref(STRICT/'strict-overlap.json')
    assert bound(plan)==comparison_plan(launched)
    terminal=bound(FINAL)
    strict_result(bound(overlap),bound(PRIOR),terminal)
    complete=ref(STRICT/'completion.json')
    assert bound(complete)==completion(launched,iid,plan,overlap,bound(FULL),terminal)
    return complete,launched,iid,overlap


def collect(p):
    h=helper();scope_ref,scope,release=load_scope(p)
    owner=h['verify_owner'](p['collect'],'44',ADMIN_RAM)
    complete,launched,iid,overlap=verified_result(p,scope_ref)
    assert owner['InvocationID'] not in (FAILED_IID,INVOCATION,iid)
    closed=retained(scope)
    for unit in (p['unit'],p['dispatch']):h['drained'](unit)
    success=pid1_success(p['unit'],iid,BOOT_ID)
    saved=immutable_bytes(STRICT/'pid1.jsonl',(json.dumps(success,sort_keys=True)+'\n').encode())
    assert retained(scope)==closed and verified_result(p,scope_ref)==(complete,launched,iid,overlap)
    return immutable(STRICT/'verified-drain.json',dict(schema='foundation-epoch231-99950049-recovered-verification-drain-v1',
        completion=complete,launch=launched,recovery_launch=launched,verifier_invocation=iid,overlap_invocation=iid,
        boot_id=BOOT_ID,pid1=saved,pid1_success_cursor=success['__CURSOR'],collector_owner=owner,
        failure=FAILURE,original_unit_succeeded=False,full_poh=FULL,full_poh_invocation=FAILED_IID,strict_overlap=overlap,
        recovery_unit=p['unit'],recovery_cgroup_gone=True,overlap_unit_succeeded=True,
        verifier_drained=True,guarded_producer_closed=True,normalization_authorized=False,publication_authorized=False))


def main():
    assert os.geteuid()==0 and __debug__;os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('dispatch').add_argument('sha256');sub.add_parser('verify').add_argument('sha256');sub.add_parser('collect')
    args=parser.parse_args();p=selected_phase()
    result=collect(p) if args.action=='collect' else (dispatch(p,args.sha256) if args.action=='dispatch' else verify(p,args.sha256))
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
