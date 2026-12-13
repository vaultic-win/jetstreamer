"""Exact retained227 full PoH, then a separately admitted strict-prefix comparison.

Import is inert. Both workers and their handlers must be enrolled in the accepted
native roster. A scope binds actual accepted builds and the admitted replay;
no runtime identity or future receipt is manufactured by this source.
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
PRODUCTION = V/'horizon227-checkpoint-98265248-retained-production-v7'
POH = V/'horizon227-98265248-private-verification-v7'
STRICT = V/'horizon227-98265248-private-overlap-v7'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7')
ARCHIVE = ROOT/'output/epoch-227-through-98265248.jet'
MANIFEST = ARCHIVE.with_name(ARCHIVE.name+'.segment.json')
TERMINAL = PRODUCTION/'terminal.json'
COMPLETION = PRODUCTION/'verification-run-v1/completion.json'
PRODUCER = 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
CONTROLLER = 'qa-227-checkpoint-98265248-retained-controller-v7.service'
GUARD = 'horizon-227-checkpoint-98265248-retained-protective-v7.service'
TIMER = GUARD.removesuffix('.service')+'.timer'
LAUNCH = INVOCATION = CONTROLLER_IID = None
TOOLS = V/'horizon227-checkpoint-98265248-retained-launch-tools-v7'
PROFILE = None
PRIOR = {'path':str(V/'horizon227-checkpoint-98257605-retained-production-v1/verification-run-v1/completion.json'),'sha256':'fdf3fa1f8f602898f9adb4118795774c5404b3eeaab6c0b356b5c768353611f5'}
PRIOR_DRAIN = {'path':str(V/'horizon227-98257605-private-verification-v1/verified-drain.json'),'sha256':'f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65'}
PRIOR_BOOT = '6d947943ee2d44eaa0b5bf86f46c9f1f'
PRIOR_IID = '36826db1a4e547b29b2c6cffdab1bd7d'
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/verify_private.py'
REPO = '/home/ubuntu/workspace/jetstreamer'
HELPER = {'path':str(V/'horizon212-91635541-private-verification-v1/dispatch.py'),'sha256':'dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4'}
FIT = {'path':str(V/'horizon212-264-266-corrective-fleet-build-dec12-v1/admit.py'),'sha256':'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'}
FIT_TOOLS = V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
READER_PROOF = {'path':str(V/'horizon212-91635541-post-exit-verification-preparation-v1/reader-source-equivalence.json'),'sha256':'252d8f02255ce36c968b4bd708ac2620b6c90569be6305d92b1d304bd0014e19'}
BOOTSTRAP, FIRST, LAST, POSITIONS, BLOCKS, SKIPS = 98217355, 98217356, 98265248, 47893, 44900, 2993
PRIOR_LAST, PRIOR_POSITIONS, PRIOR_BLOCKS, PRIOR_SKIPS = 98257605, 40250, 37800, 2450
RAW_FIRST, RAW_NEXT = 112109474228, 112232703399
ANCHOR = '94ZrM3DhWKJxH7wKcEKFLbNLmWi6sJbrtRuscD1DY24F'
LAST_HASH = 'Dbjf3DebiWT17uTxAQ9qt83a1QSeVaVmPrpd4YmDb4aH'
ACCOUNTS = 'DvghQiGPuwA2Z9vaxgY298VVLyjq7JJhcUu4tW4Tp4YV'
GENESIS = '5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d'
FIELDS = ('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version')
RAM, EVIDENCE, ADMIN_RAM, ADMIN_EVIDENCE = 16<<30, 128<<20, 1<<30, 4<<20
CPUS, ADMIN_CPU = {38,39}, 45
ARCHIVE_CAP = 20<<30
SUCCESS = '7ad2d189f7e94e70a38c781354912448'
OWNER_FIELDS = 'Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax'


def phase(phase_name):
    assert phase_name in ('poh','strict')
    state = POH if phase_name=='poh' else STRICT
    stem = 'verification' if phase_name=='poh' else 'overlap'
    return dict(name=phase_name,state=state,
        dispatch=f'foundation-227-98265248-private-{stem}-dispatch-v7.service',
        unit=f'qa-foundation-227-98265248-private-{stem}-v7.service',
        collect=f'foundation-227-98265248-private-{stem}-collect-v7.service',
        timeout=3600 if phase_name=='poh' else 7200)


def protected_members(p):
    names=['verify-private.py','dispatch-scope.json','deployment-seal-receipt.json','SHA256SUMS',p['dispatch'],p['collect']]
    if p['name']=='poh':names+=['verification-release.json','producer-start.jsonl','install_verification.py','controller-handoff.conf']
    return [str(p['state']/name) for name in names]


def selected_phase():
    here=Path(__file__).resolve()
    for name in ('poh','strict'):
        row=phase(name)
        if here==row['state']/'verify-private.py':return row
    raise AssertionError('actor is not in either sealed verification package')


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


def controls(plan_ref):
    path=TOOLS/'source_proof.py'
    plan=bound(plan_ref)
    assert plan_ref['path']==str(TOOLS/'launch-plan.json')
    assert plan['source_gate']==ref(path)
    tip=git('rev-parse','origin/account-updates').decode().strip()
    assert hashlib.sha256(git('show',tip+':'+SOURCE.rsplit('/',1)[0]+'/source_proof.py')).hexdigest()==plan['source_gate']['sha256']
    return runpy.run_path(str(path))['controls'](plan_ref,bound,ref)


def live_identity(launch,controller):
    assert (launch['unit'],launch['profile'],launch['publication_authorized'])==(PRODUCER,PROFILE,False)
    assert launch['schema']=='foundation-epoch227-checkpoint-98265248-launch-v7'
    assert controller['plan']==launch['launch_plan'] and controller['unit']==CONTROLLER
    assert controller['publication_authorized'] is False
    producer=launch['invocation_id'];admin=controller['owner']['InvocationID']
    for iid in (producer,admin):
        assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert producer!=admin and PRIOR_IID not in (producer,admin)
    return producer,admin


def bind_launch(digest):
    global INVOCATION,CONTROLLER_IID,LAUNCH,PROFILE
    actual=ref(PRODUCTION/'launch.json')
    assert actual['sha256']==digest
    launch=bound(actual)
    assert launch['controller_launch']==ref(PRODUCTION/'controller-launch.json')
    plan=controls(launch['launch_plan'])
    assert PROFILE is None or PROFILE==plan['profile']
    PROFILE=plan['profile']
    ids=live_identity(launch,bound(launch['controller_launch']))
    assert LAUNCH is None or (LAUNCH,INVOCATION,CONTROLLER_IID)==(actual,*ids)
    LAUNCH=actual
    INVOCATION,CONTROLLER_IID=ids
    return dict(LAUNCH=actual,INVOCATION=INVOCATION,CONTROLLER_IID=CONTROLLER_IID,PROFILE=PROFILE)


def recovered(profile):
    prior=bound(profile['previous_recovery']['predecessor'])
    assert prior['original_unit_succeeded'] is False and prior['terminal_raw_next_write_version']==RAW_NEXT
    for key,label in [('full','verification'),('full_drain','poh_drain'),('original_failure','strict_original_failure'),
                      ('strict','strict_recovery'),('strict_result','strict_overlap'),('strict_drain','strict_drain'),
                      ('collector_closure','strict_collector')]:
        assert profile['predecessor_'+label]==prior[key]
        bound(prior[key])
    assert bound(prior['strict_drain'])['completion']==prior['strict']
    assert bound(prior['strict'])['original_unit_succeeded'] is False


def launch_inputs():
    launch=bound(LAUNCH);profile=bound(PROFILE)
    assert launch['unit']==PRODUCER and launch['invocation_id']==INVOCATION and launch['profile']==PROFILE
    assert launch['publication_authorized'] is profile['publication_authorized'] is False
    assert launch['argv']==profile['argv'] and launch['executable']==profile['node']
    visible=Path(profile['visible_root'])
    assert visible==Path(str(ROOT).removesuffix('-v7')+'-v1')
    assert f'--horizon-output={visible}/output/epoch-227-through-98265248.jet' in launch['argv'] and f'--qualification-end-slot={LAST}' in launch['argv']
    assert (profile['bootstrap_slot'],profile['first_archive_slot'],profile['terminal_slot'],profile['output_positions'],profile['finalized_blocks'],profile['skips'],profile['archive_output_cap_bytes'])==(BOOTSTRAP,FIRST,LAST,POSITIONS,BLOCKS,SKIPS,ARCHIVE_CAP)
    controller=bound(launch['controller_launch'])['owner']
    assert (controller['InvocationID'],controller['ControlGroup'],controller['AllowedCPUs'],controller['MemoryMax'])==(CONTROLLER_IID,'/system.slice/'+CONTROLLER,'45',str(512<<20))
    guard=bound(launch['guard_plan']);initial=bound(launch['active_guard'])
    assert (guard['unit'],guard['invocation_id'])==(PRODUCER,INVOCATION)
    assert initial['producer_invocation_id']==INVOCATION and initial['plan_sha256']==launch['guard_plan']['sha256']
    assert initial['guard_sha256']==profile['guard']['sha256'] and initial['trip_reason'] is None and initial['workers']
    assert profile['predecessor_verification']==PRIOR and profile['predecessor_poh_drain']==PRIOR_DRAIN
    recovered(profile)
    previous=bound(PRIOR);drain=bound(PRIOR_DRAIN)
    assert previous['verified'] is previous['full_poh_verified'] is True and previous['publication_authorized'] is False
    assert (previous['positions'],previous['blocks'],previous['producer_invocation'])==(PRIOR_POSITIONS,PRIOR_BLOCKS,PRIOR_IID)
    assert drain['completion']==PRIOR and drain['verifier_invocation']==previous['verifier_invocation'] and drain['pid1_success_cursor']
    assert re.fullmatch('[0-9a-f]{32}',drain['verifier_invocation'])
    prior_manifest=bound(profile['predecessor_manifest'])
    assert previous['manifest']['sha256']==profile['predecessor_manifest']['sha256']
    checkpoints=profile['semantic_contract']['observed_retained_checkpoints']
    assert set(checkpoints)=={'98217355','98225281','98233224','98241655','98249569','98257605'}
    for row in checkpoints.values():checkpoint(row)
    assert prior_manifest['bootstrap']==checkpoints[str(BOOTSTRAP)] and prior_manifest['terminal']==checkpoints[str(PRIOR_LAST)]
    assert prior_manifest['emitted_raw_write_versions']=={'start':RAW_FIRST,'end':RAW_NEXT}
    overlap=profile['semantic_contract']['required_strict_overlap']
    assert (overlap['positions'],overlap['blocks'],overlap['skips'])==(PRIOR_POSITIONS,PRIOR_BLOCKS,PRIOR_SKIPS)
    assert overlap['raw_write_versions']==dict(start=RAW_FIRST,end=RAW_NEXT)
    assert overlap['normalization_authorized'] is False and profile['semantic_contract']['cursor_lineage']['difference_is_normalization_authority'] is False
    capability=bound(profile['capability'])
    assert capability['overlap_checkpoint']==checkpoints[str(PRIOR_LAST)]
    assert (capability['terminal_slot'],capability['terminal_blockhash'],capability['terminal_accounts_hash'])==(LAST,LAST_HASH,ACCOUNTS)
    return launch,profile,prior_manifest


def validate_terminal(terminal):
    assert terminal['schema']==f'foundation-epoch227-checkpoint-{LAST}-terminal-v1'
    assert (terminal['epoch'],terminal['unit'],terminal['invocation_id'],terminal['launch'],terminal['exit_status'])==(227,PRODUCER,INVOCATION,LAUNCH,0)
    assert terminal['producer_drained'] is terminal['guard_drained'] is terminal['terminal_checkpoint_verified'] is True
    assert terminal['protective_stop'] is None and terminal['publication_authorized'] is False
    assert (terminal['terminal_accounts_hash'],terminal['terminal_blockhash'])==(ACCOUNTS,LAST_HASH)
    assert terminal['private_output']['path']==str(ARCHIVE) and re.fullmatch('[0-9a-f]{64}',terminal['private_output']['sha256'])


def validate_manifest(manifest,terminal,profile,prior_manifest):
    assert (manifest['epoch'],manifest['output_slot_start'],manifest['output_slot_count'])==(227,FIRST,POSITIONS)
    assert manifest['archive_sha256']==terminal['private_output']['sha256']
    assert manifest['worker_executable_sha256']==profile['worker']['sha256']
    assert manifest['bootstrap_archive_sha256'] is None
    runtime=manifest['runtime']
    assert (runtime['runtime_profile'],runtime['runtime_admission'],runtime['genesis_hash'])==('solana-v1.6.25','candidate',GENESIS)
    assert checkpoint(manifest['bootstrap'])==checkpoint(prior_manifest['bootstrap'])
    assert manifest['bootstrap']['next_write_version']==RAW_FIRST and manifest['bootstrap']['write_count']==0
    end=checkpoint(manifest['terminal'])
    assert (end['slot'],end['accounts_hash'],end['last_blockhash'])==(LAST,ACCOUNTS,LAST_HASH)
    assert end['next_write_version']>RAW_NEXT
    assert manifest['emitted_raw_write_versions']==dict(start=RAW_FIRST,end=end['next_write_version'])


def output_custody(directory,a,m):
    assert stat.S_ISDIR(directory.st_mode) and directory.st_uid==0 and not directory.st_mode&0o222
    assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==0 and not a.st_mode&0o222 and 0<a.st_size<=ARCHIVE_CAP
    assert stat.S_ISREG(m.st_mode) and (m.st_uid,m.st_gid,stat.S_IMODE(m.st_mode),m.st_nlink)==(1000,1000,0o600,1)


def closed_output(scope):
    h=helper();launch,profile,prior_manifest=launch_inputs()
    terminal_ref=ref(TERMINAL);terminal=bound(terminal_ref);validate_terminal(terminal)
    for name in (PRODUCER,CONTROLLER):h['drained'](name)
    fields='ActiveState,MainPID,ControlGroup,Job'
    guard=h['props'](GUARD,fields)
    assert guard==terminal['guard_drain']==dict(ActiveState='inactive',MainPID='0',ControlGroup='',Job='')
    assert h['props'](TIMER,'ActiveState,Job')==dict(ActiveState='inactive',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/GUARD).exists()
    assert not (PRODUCTION/'guard-receipts/stop-completion.json').exists()
    boot=scope['producer_boot_id'];assert re.fullmatch('[0-9a-f]{32}',boot)
    successes={name:pid1_success(name,iid,boot) for name,iid in ((PRODUCER,INVOCATION),(CONTROLLER,CONTROLLER_IID))}
    assert terminal['pid1']['path']==str(PRODUCTION/'pid1.jsonl') and ref(PRODUCTION/'pid1.jsonl')==terminal['pid1']
    saved=[json.loads(line) for line in (PRODUCTION/'pid1.jsonl').read_text().splitlines()]
    assert any(row.get('__CURSOR')==successes[PRODUCER]['__CURSOR'] and row==successes[PRODUCER] for row in saved)
    log=Path(terminal['replay_log']['path']);assert log==PRODUCTION/'replay.log' and ref(log)==terminal['replay_log']
    assert (log.stat().st_dev,log.stat().st_ino)==(launch['append_log']['device'],launch['append_log']['inode'])
    directory=ARCHIVE.parent.lstat();a=ARCHIVE.lstat();m=MANIFEST.lstat()
    assert ARCHIVE.parent.resolve()==ARCHIVE.parent and ARCHIVE.resolve()==ARCHIVE and MANIFEST.resolve()==MANIFEST
    output_custody(directory,a,m)
    manifest_ref=ref(MANIFEST,sealed=False);manifest=bound(manifest_ref,sealed=False)
    same_identity(identity(MANIFEST.lstat()),identity(m));validate_manifest(manifest,terminal,profile,prior_manifest)
    assert ref(TERMINAL)==terminal_ref
    return dict(terminal=terminal_ref,manifest=manifest_ref,manifest_identity=identity(m),archive=terminal['private_output']|{'identity':identity(a)},
        boot_id=boot,pid1_success={name:row['__CURSOR'] for name,row in successes.items()},producer_launch=LAUNCH,prior_full_poh=PRIOR,prior_poh_drain=PRIOR_DRAIN)


def exact_poh(text):
    terminal = f"slot={LAST} blockhash={LAST_HASH}, actual=Some(ChainPoint {{ slot: {LAST}, blockhash: {LAST_HASH} }})"
    expected = {
        "slots (blk+skipped):": f"{POSITIONS:,}",
        "slot frames visited:": f"{POSITIONS:,}",
        "blocks:": f"{BLOCKS:,}",
        "skipped slots:": f"{SKIPS:,}",
        "PoH recompute:": f"{BLOCKS:,} OK, 0 mismatched",
        "blockhash chain intact across all ": f"{BLOCKS:,} blocks",
        "chain anchor:": f"slot={BOOTSTRAP} blockhash={ANCHOR}",
        "RESULT:": "OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.",
        "CANONICAL TERMINAL ": f"OK: expected {terminal}",
    }
    lines = [line.strip() for line in text.splitlines()]
    headers = [line for line in lines if line.startswith("full PoH verify:")]
    assert len(headers) == 1 and re.fullmatch(
        rf"full PoH verify: epoch=227 slot_start={FIRST} slot_count={POSITIONS} buckets=[1-9][0-9]* threads=2",
        headers[0],
    )
    for label, value in expected.items():
        found = [line[len(label):].strip() for line in lines if line.startswith(label)]
        assert found == [value], label


def reader_plan():
    h=helper();proof=bound(READER_PROOF)
    checked=h['qualify_reader'](dict(qualified_reader=READER_PROOF,argv=[proof['reader']['path']]))
    return checked|dict(proof=READER_PROOF,argv=[checked['reader']['path'],str(ARCHIVE),'--full','--threads','2',
        '--anchor',str(BOOTSTRAP),ANCHOR,'--expected-terminal',str(LAST),LAST_HASH])


def load_scope(p,expected=None):
    reference=ref(p['state']/'dispatch-scope.json')
    if expected is not None:assert reference['sha256']==expected
    scope=bound(reference);bind_launch(scope['producer_launch']['sha256']);scope_fields(scope,p)
    assert scope['actor']==ref(__file__)
    release=bound(scope['verification_release'])
    assert release['schema']=='foundation-epoch227-98265248-verification-release-v7'
    assert release['publication_authorized'] is False and release['profile']==PROFILE and release['launch']==LAUNCH
    assert release['actor_sha256']==scope['actor']['sha256'] and release['fitter']==FIT
    assert scope['producer_boot_id']==release['producer_boot_id']
    tip=git('rev-parse','origin/account-updates').decode().strip()
    git('merge-base','--is-ancestor',release['source_revision'],tip)
    assert hashlib.sha256(git('show',tip+':'+SOURCE)).hexdigest()==scope['actor']['sha256']
    plan=controls(bound(LAUNCH)['launch_plan'])
    assert release['source_revision']==plan['source_revision']
    assert release['accepted_controls']==plan['accepted_controls'] and release['actual_compiler_drains']==plan['control_drains']
    assert release['native_release']==plan['native_release'] and release['roster']==plan['roster']
    assert release['comparator']==plan['collector'] and release['fleet']==plan['fleet']
    native=bound(release['native_release'])
    assert native['build']==release['accepted_controls']['native'] and native['roster']==release['roster']
    assert bound(release['accepted_controls']['native'])['source_hashes'][SOURCE]==scope['actor']['sha256']
    binary=release['reader'] if p['name']=='poh' else release['comparator']
    assert scope['reader']==binary==ref(binary['path'])
    assert scope['verification_roster']==release['accepted_controls']['native']
    return reference,scope,release


def scope_fields(scope,p):
    assert scope['schema']=='foundation-epoch227-98265248-verification-scope-v7' and scope['phase']==p['name']
    assert scope['producer_launch']==LAUNCH and scope['guarded_replay_profile']==PROFILE
    assert scope['producer']==PRODUCER and scope['controller']==CONTROLLER and scope['controller_invocation']==CONTROLLER_IID
    assert scope['handback_unit']==p['dispatch'] and scope['collection_unit']==p['collect'] and scope['worker_unit']==p['unit']
    assert scope['actor']['path']==str(p['state']/'verify-private.py')
    assert scope['verifier_cpus']==[38,39] and scope['admin_cpu']==45
    assert scope['memory_bytes']==RAM and scope['evidence_bytes']==EVIDENCE and scope['timeout_seconds']==p['timeout']
    assert re.fullmatch('[0-9a-f]{32}',scope['producer_boot_id']) and scope['publication_authorized'] is False
    assert scope['normalization_authorized'] is False


def validate_full_completion(doc,closed):
    assert doc['schema']=='foundation-epoch227-adjacent-private-verification-completion-v1'
    assert (doc['epoch'],doc['producer_invocation'],doc['positions'],doc['blocks'],doc['skipped_slots'],doc['terminal_blockhash'])==(227,INVOCATION,POSITIONS,BLOCKS,SKIPS,LAST_HASH)
    assert doc['terminal']==closed['terminal'] and doc['archive']==closed['archive'] and doc['manifest']==closed['manifest']
    assert doc['verified'] is doc['full_poh_verified'] is True and doc['publication_authorized'] is False
    assert re.fullmatch('[0-9a-f]{32}',doc['verifier_invocation'])


def full_poh_closed(scope,closed):
    h=helper();complete_ref=ref(COMPLETION);doc=bound(complete_ref);validate_full_completion(doc,closed)
    assert ref(POH/'completion.json')['sha256']==complete_ref['sha256']
    drain_ref=ref(POH/'verified-drain.json');drain=bound(drain_ref);launched=bound(doc['launch'])
    assert doc['launch']==ref(POH/'launch.json') and launched['owner']['Id']==phase('poh')['unit']
    assert drain['completion']==complete_ref and drain['launch']==doc['launch']
    assert drain['verifier_invocation']==doc['verifier_invocation']==launched['owner']['InvocationID']
    assert drain['boot_id']==scope['producer_boot_id'] and drain['verifier_drained'] is True
    assert drain['publication_authorized'] is False and drain['pid1']['path']==str(POH/'pid1.jsonl')
    assert ref(drain['pid1']['path'])==drain['pid1']
    rows=[json.loads(line) for line in Path(drain['pid1']['path']).read_text().splitlines()]
    assert len(rows)==1;pid1_fields(rows[0],phase('poh')['unit'],doc['verifier_invocation'],drain['boot_id'])
    assert rows[0]['__CURSOR']==drain['pid1_success_cursor']
    for name in (phase('poh')['unit'],phase('poh')['dispatch'],phase('poh')['collect']):h['drained'](name)
    return dict(completion=complete_ref,drain=drain_ref)


def comparison_plan(closed,proof):
    return dict(schema='foundation-epoch227-98265248-retained-overlap-plan-v7',producer_invocation=INVOCATION,
        launch_sha256=LAUNCH['sha256'],terminal_sha256=closed['terminal']['sha256'],verification_sha256=proof['completion']['sha256'],
        verification_drain_sha256=proof['drain']['sha256'],producer_boot_id=closed['boot_id'],publication_authorized=False)


def validate_comparison(doc,closed,proof):
    assert doc['schema']=='foundation-epoch227-98265248-retained-overlap-v7'
    assert doc['epoch']==227 and doc['successor_invocation']==INVOCATION
    assert (doc['first_slot'],doc['last_slot'],doc['positions'])==(FIRST,PRIOR_LAST,PRIOR_POSITIONS)
    assert (doc['blocks'],doc['skips'])==(PRIOR_BLOCKS,PRIOR_SKIPS)
    assert (doc['full_positions'],doc['full_blocks'],doc['full_skips'])==(POSITIONS,BLOCKS,SKIPS)
    assert doc['raw_write_versions']==dict(start=RAW_FIRST,end=RAW_NEXT)
    assert doc['predecessor_drain']==PRIOR_DRAIN and doc['successor_drain']==proof['drain']
    assert doc['successor_terminal']==closed['terminal'] and doc['successor_verification']==proof['completion']
    assert doc['predecessor_verification']==PRIOR
    assert doc['strict_overlap_accepted'] is True and doc['publication_authorized'] is False
    assert doc['normalization_authorized'] is False
    assert re.fullmatch('[0-9a-f]{64}',doc['normalized_sha256'])


@contextmanager
def admission_census(release):
    h=helper();folder=V/('horizon262-foundation-roster-227-verification-'+str(time.time_ns()))
    reference=json.loads(run(release['roster']['path'],str(folder),'--active-census-ready-226',timeout=100))
    assert reference==ref(folder/'roster.json');census=bound(reference)
    with h['cycle_lock']():yield reference,census


def dispatch(p,scope_sha):
    h=helper();scope_ref,scope,release=load_scope(p,scope_sha)
    owner=h['verify_owner'](p['dispatch'],'45',ADMIN_RAM)
    closed=closed_output(scope)
    prior=full_poh_closed(scope,closed) if p['name']=='strict' else None
    assert not any((p['state']/name).exists() for name in ('admission.json','launch.json','completion.json','verified-drain.json')),'existing attempt requires exact reconciliation'
    dispatch_ref=immutable(p['state']/f"dispatch-{owner['InvocationID']}.json",dict(owner=owner,closure=closed,
        actor=scope['actor'],scope=scope_ref,publication_authorized=False))
    with admission_census(release) as (census_ref,census):
        assert census['verification_handoffs'][p['dispatch']]==dispatch_ref
        assert {PRODUCER,CONTROLLER,GUARD,p['unit']}.isdisjoint(census['owners'])
        if p['name']=='strict':assert full_poh_closed(scope,closed)==prior
        h['drained'](p['unit'])
        assert not census['checkpoint_227_controllers'] and census['capacity']['checkpoint_227_controller_memory_bytes']==0
        fit=fitter()['live'](census,p['state'],CPUS,RAM,EVIDENCE)
        fit.update(census=census_ref,memory_bytes=RAM,evidence_bytes=EVIDENCE)
        assert closed_output(scope)==closed and load_scope(p,scope_sha)[0]==scope_ref
        assert 0<=time.time()-census['recorded_unix_seconds']<90
        admitted=immutable(p['state']/'admission.json',dict(scope=scope_ref,actor=scope['actor'],terminal=closed['terminal'],
            verifier=scope['reader'],closure=closed,full_poh=prior,dispatch=dispatch_ref,fit=fit,publication_authorized=False))
        opts=['AllowedCPUs=38-39','CPUAffinity=38-39',f'MemoryMax={RAM}','MemorySwapMax=0','TasksMax=64',
            f"RuntimeMaxSec={p['timeout']}",'KillMode=control-group','OOMPolicy=kill','ProtectSystem=strict',
            'ProtectHome=read-only','PrivateNetwork=yes','NoNewPrivileges=yes','UMask=0077','LimitFSIZE=64M','Restart=no',
            f"OnSuccess={p['collect']}",f"ReadWritePaths={p['state']}"+(f' {COMPLETION.parent}' if p['name']=='poh' else ''),
            'ReadOnlyPaths='+' '.join(protected_members(p)),
            'CapabilityBoundingSet=CAP_DAC_OVERRIDE','AmbientCapabilities=CAP_DAC_OVERRIDE']
        run('/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+p['unit'],*('--property='+v for v in opts),
            '--','/usr/bin/python3','-IB',scope['actor']['path'],'verify',admitted['sha256'],timeout=30)
    return dict(admission=admitted,collection=p['collect'],publication_authorized=False)


def verify(p,admission_sha):
    h=helper();scope_ref,scope,release=load_scope(p)
    admission_ref={'path':str(p['state']/'admission.json'),'sha256':admission_sha};admission=bound(admission_ref)
    assert admission['scope']==scope_ref and admission['actor']==scope['actor'] and admission['verifier']==scope['reader']
    assert admission['publication_authorized'] is False and min(admission['fit']['margins'].values())>=0
    assert admission['fit']['memory_bytes']==RAM and admission['fit']['evidence_bytes']==EVIDENCE
    owner=h['verify_owner'](p['unit'],'38-39',RAM);assert os.sched_getaffinity(0)==CPUS
    closed=closed_output(scope);assert closed==admission['closure'] and closed['terminal']==admission['terminal']
    launched=immutable(p['state']/'launch.json',dict(admission=admission_ref,owner=owner,publication_authorized=False))
    if p['name']=='strict':
        proof=full_poh_closed(scope,closed);assert proof==admission['full_poh']
        planned=immutable(p['state']/'comparison-plan.json',comparison_plan(closed,proof))
        doc=json.loads(run(scope['reader']['path'],'compare-227-98265248-retained-overlap-v7',planned['path'],planned['sha256'],timeout=p['timeout']-90))
        validate_comparison(doc,closed,proof)
        assert closed_output(scope)==closed and full_poh_closed(scope,closed)==proof
        result=immutable(p['state']/'result.json',doc)
        return immutable(p['state']/'completion.json',dict(schema='foundation-epoch227-98265248-full-and-strict-completion-v1',
            launch=launched,terminal=closed['terminal'],verifier_invocation=owner['InvocationID'],producer_invocation=INVOCATION,
            full_poh=proof,strict_overlap=result,full_poh_verified=True,strict_overlap_verified=True,verified=True,
            overlap_positions=PRIOR_POSITIONS,overlap_blocks=PRIOR_BLOCKS,overlap_skipped_slots=PRIOR_SKIPS,
            normalization_authorized=False,publication_authorized=False))
    reader=reader_plan();assert reader['reader']==scope['reader'];tag=owner['InvocationID']
    out_path=p['state']/f'{tag}.stdout';err_path=p['state']/f'{tag}.stderr'
    with os.fdopen(os.open(ARCHIVE,os.O_RDONLY|os.O_NOFOLLOW),'rb') as body:
        stamp=identity(os.fstat(body.fileno()));same_identity(stamp,closed['archive']['identity'])
        same_identity(identity(ARCHIVE.lstat()),stamp)
        assert hashlib.file_digest(body,'sha256').hexdigest()==closed['archive']['sha256']
        body.seek(0)
        argv=list(reader['argv']);argv[1]=f'/proc/self/fd/{body.fileno()}'
        with out_path.open('xb') as out,err_path.open('xb') as err:
            subprocess.run(argv,check=True,pass_fds=(body.fileno(),),timeout=p['timeout']-90,stdout=out,stderr=err,
                env=dict(PATH='/usr/bin:/bin',RUST_MIN_STACK='67108864',RAYON_NUM_THREADS='2',MALLOC_ARENA_MAX='2'))
            for stream in (out,err):stream.flush();os.fsync(stream.fileno());os.fchmod(stream.fileno(),0o400)
        same_identity(identity(os.fstat(body.fileno())),stamp);same_identity(identity(ARCHIVE.lstat()),stamp)
    exact_poh(out_path.read_text());assert closed_output(scope)==closed
    result=dict(schema='foundation-epoch227-adjacent-private-verification-completion-v1',epoch=227,producer_invocation=INVOCATION,
        verifier_invocation=tag,launch=launched,terminal=closed['terminal'],manifest=closed['manifest'],archive=closed['archive'],
        verifier=scope['reader'],qualified_reader_revision=reader['tip'],reader_proof=reader['proof'],stdout=ref(out_path),stderr=ref(err_path),
        positions=POSITIONS,blocks=BLOCKS,skipped_slots=SKIPS,terminal_blockhash=LAST_HASH,full_poh_verified=True,verified=True,publication_authorized=False)
    validate_full_completion(result,closed)
    immutable(COMPLETION,result)
    return immutable(p['state']/'completion.json',result)


def collect(p):
    h=helper();scope_ref,scope,release=load_scope(p);h['verify_owner'](p['collect'],'45',ADMIN_RAM)
    complete_ref=ref(p['state']/'completion.json');doc=bound(complete_ref)
    launched=bound(doc['launch']);iid=launched['owner']['InvocationID']
    assert doc['launch']==ref(p['state']/'launch.json') and launched['owner']['Id']==p['unit']
    assert re.fullmatch('[0-9a-f]{32}',iid) and doc['verifier_invocation']==iid
    closed=closed_output(scope)
    if p['name']=='poh':
        validate_full_completion(doc,closed);assert ref(COMPLETION)['sha256']==complete_ref['sha256'];complete_ref=ref(COMPLETION)
    else:
        proof=full_poh_closed(scope,closed);validate_comparison(bound(doc['strict_overlap']),closed,proof)
        assert doc['full_poh']==proof and doc['strict_overlap_verified'] is doc['full_poh_verified'] is True
        assert doc['terminal']==closed['terminal'] and doc['publication_authorized'] is False
    for unit in (p['unit'],p['dispatch']):h['drained'](unit)
    success=pid1_success(p['unit'],iid,scope['producer_boot_id'])
    saved=immutable_bytes(p['state']/'pid1.jsonl',(json.dumps(success,sort_keys=True)+'\n').encode())
    assert closed_output(scope)==closed
    return immutable(p['state']/'verified-drain.json',dict(completion=complete_ref,launch=doc['launch'],
        verifier_invocation=iid,boot_id=scope['producer_boot_id'],pid1=saved,pid1_success_cursor=success['__CURSOR'],
        verifier_drained=True,guarded_producer_closed=True,publication_authorized=False))


def main():
    assert os.geteuid()==0 and __debug__;os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('dispatch').add_argument('sha256');sub.add_parser('verify').add_argument('sha256');sub.add_parser('collect')
    args=parser.parse_args();p=selected_phase()
    result=collect(p) if args.action=='collect' else (dispatch(p,args.sha256) if args.action=='dispatch' else verify(p,args.sha256))
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
