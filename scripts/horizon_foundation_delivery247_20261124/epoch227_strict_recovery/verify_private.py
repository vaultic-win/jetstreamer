"""Strict-only recovery of the timed-out E227 comparison.

This is a scoped derivative of the already qualified private verifier. It
rechecks its unchanged PoH and failed-attempt chain and invokes only the
original Rust comparator. All new receipts use a fresh no-clobber state.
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
PRODUCTION = V/'horizon227-checkpoint-98257605-retained-production-v1'
POH = V/'horizon227-98257605-private-verification-v1'
OLD = V/'horizon227-98257605-private-overlap-v1'
STRICT = V/'horizon227-98257605-strict-recovery-dec12-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98257605-v1')
ARCHIVE = ROOT/'output/epoch-227-through-98257605.jet'
MANIFEST = ARCHIVE.with_name(ARCHIVE.name+'.segment.json')
TERMINAL = PRODUCTION/'terminal.json'
COMPLETION = PRODUCTION/'verification-run-v1/completion.json'
PRODUCER = 'horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service'
CONTROLLER = 'qa-227-checkpoint-98257605-retained-controller-v1.service'
GUARD = 'horizon-227-checkpoint-98257605-retained-protective-v1.service'
TIMER = GUARD.removesuffix('.service')+'.timer'
INVOCATION = '36826db1a4e547b29b2c6cffdab1bd7d'
CONTROLLER_IID = 'c102915a19fd47a79971814822abf39c'
LAUNCH = {'path':str(PRODUCTION/'launch.json'),'sha256':'f2ecbdd5972c386337ff0849791ec8f7d7c382aef95efbafd220c12a7ac74f7b'}
PROFILE = {'path':str(PRODUCTION/'profile.json'),'sha256':'bd7d33df9b267eddee6a355687de15c9627fc7c0c7cc8023baef45a8063d4bc0'}
PRIOR = {'path':str(V/'horizon227-checkpoint-98249569-retained-production-v1/verification-run-v1/completion.json'),'sha256':'247b17d24d6d0c7549905798bc0455964cc6fcf313fa6596a0dc1a012daed8e6'}
PRIOR_DRAIN = {'path':str(V/'horizon227-98249569-private-verification-v1/verified-drain.json'),'sha256':'84ca266003d5913ade9bef90736e56b19868dd7514cc72aeaa1261ecd7899c4c'}
PRIOR_BOOT = '6d947943ee2d44eaa0b5bf86f46c9f1f'
PRIOR_IID = 'd5adf5a7ad5343d680a435057bb8096a'
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch227_strict_recovery/verify_private.py'
REPO = '/home/ubuntu/workspace/jetstreamer'
HELPER = {'path':str(V/'horizon212-91635541-private-verification-v1/dispatch.py'),'sha256':'dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4'}
FIT = {'path':str(V/'horizon212-264-266-corrective-fleet-build-dec12-v1/admit.py'),'sha256':'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'}
FIT_TOOLS = V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
READER_PROOF = {'path':str(V/'horizon212-91635541-post-exit-verification-preparation-v1/reader-source-equivalence.json'),'sha256':'252d8f02255ce36c968b4bd708ac2620b6c90569be6305d92b1d304bd0014e19'}
BOOTSTRAP, FIRST, LAST, POSITIONS, BLOCKS, SKIPS = 98217355, 98217356, 98257605, 40250, 37800, 2450
PRIOR_LAST, PRIOR_POSITIONS, PRIOR_BLOCKS, PRIOR_SKIPS = 98249569, 32214, 30300, 1914
RAW_FIRST, RAW_NEXT = 112109474228, 112208418753
ANCHOR = '94ZrM3DhWKJxH7wKcEKFLbNLmWi6sJbrtRuscD1DY24F'
LAST_HASH = 'AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW'
ACCOUNTS = 'F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs'
GENESIS = '5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d'
FIELDS = ('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version')
RAM, EVIDENCE, ADMIN_RAM, ADMIN_EVIDENCE = 16<<30, 128<<20, 1<<30, 4<<20
CPUS, ADMIN_CPU = {28,29}, 27
ARCHIVE_CAP = 16<<30
SUCCESS = '7ad2d189f7e94e70a38c781354912448'
OWNER_FIELDS = 'Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax'



FAILED_IID = 'a238f994f2574c51b482f4a0d2a85b1d'
POH_IID = '289cd7dce50f46ff893e279d781e5f6c'
OLD_UNIT = 'qa-foundation-227-98257605-private-overlap-v1.service'
FAILURE = dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-strict-98257605-timeout-v994-dec12-v1/failure.json',
               sha256='77e521c722f0b2a9d540905ac945b1eeb7fc337c982a408758867f94f0327724')
FULL = dict(completion=dict(path=str(COMPLETION),sha256='fdf3fa1f8f602898f9adb4118795774c5404b3eeaab6c0b356b5c768353611f5'),
            drain=dict(path=str(POH/'verified-drain.json'),sha256='f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65'))
FINAL = dict(path=str(TERMINAL),sha256='2362c26b6844161495018fcb61e32bfe420efdee700ad69c36cdc28ba9040578')
OLD_RELEASE = dict(path=str(POH/'verification-release.json'),sha256='2855b469b76c085e70865b07999d938c4dec3d77f1f0b83ecb174a8d8476229c')
COMPARATOR = dict(path='/var/lib/jetstreamer/horizon266-115155416-controls-union-v989-dec12-v1-collector/output/horizon266-overlap-compare',
                  sha256='a860c816af88c4223117b33bf247b27869f9455947346dc3fdc9df8dc7c61785')
OLD_PLAN_SHA = '4e51f753c90c2a4f1a73bd2b72d631077dc1f9523f4fb17078d6dddfd85521ff'
TIMEOUT = 4200
COMPARE = 'compare-227-98257605-retained-overlap'
NATIVE_TEST = 'native262::foundation_roster::verification_handoff::tests::retained227_98257605_strict_timeout_recovery_is_exact'


def phase(phase_name):
    assert phase_name in ('poh','strict')
    if phase_name=='poh':
        return dict(name='poh',state=POH,dispatch='foundation-227-98257605-private-verification-dispatch-v1.service',
                    unit='qa-foundation-227-98257605-private-verification-v1.service',
                    collect='foundation-227-98257605-private-verification-collect-v1.service')
    return dict(name='strict',state=STRICT,dispatch='foundation-227-98257605-strict-recovery-dispatch-v1.service',
                unit='qa-foundation-227-98257605-strict-recovery-v1.service',
                collect='foundation-227-98257605-strict-recovery-collect-v1.service',timeout=TIMEOUT)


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


def launch_inputs():
    launch=bound(LAUNCH);profile=bound(PROFILE)
    assert launch['unit']==PRODUCER and launch['invocation_id']==INVOCATION and launch['profile']==PROFILE
    assert launch['publication_authorized'] is profile['publication_authorized'] is False
    assert launch['argv']==profile['argv'] and launch['executable']==profile['node']
    assert f'--horizon-output={ARCHIVE}' in launch['argv'] and f'--qualification-end-slot={LAST}' in launch['argv']
    assert (profile['bootstrap_slot'],profile['first_archive_slot'],profile['terminal_slot'],profile['output_positions'],profile['finalized_blocks'],profile['skips'],profile['archive_output_cap_bytes'])==(BOOTSTRAP,FIRST,LAST,POSITIONS,BLOCKS,SKIPS,ARCHIVE_CAP)
    controller=bound(launch['controller_launch'])['owner']
    assert (controller['InvocationID'],controller['ControlGroup'],controller['AllowedCPUs'],controller['MemoryMax'])==(CONTROLLER_IID,'/system.slice/'+CONTROLLER,'27',str(512<<20))
    guard=bound(launch['guard_plan']);initial=bound(launch['active_guard'])
    assert (guard['unit'],guard['invocation_id'])==(PRODUCER,INVOCATION)
    assert initial['producer_invocation_id']==INVOCATION and initial['plan_sha256']==launch['guard_plan']['sha256']
    assert initial['guard_sha256']==profile['guard']['sha256'] and initial['trip_reason'] is None and initial['workers']
    assert profile['predecessor_verification']==PRIOR and profile['predecessor_poh_drain']==PRIOR_DRAIN
    previous=bound(PRIOR);drain=bound(PRIOR_DRAIN)
    assert previous['verified'] is previous['full_poh_verified'] is True and previous['publication_authorized'] is False
    assert (previous['positions'],previous['blocks'],previous['producer_invocation'])==(PRIOR_POSITIONS,PRIOR_BLOCKS,PRIOR_IID)
    assert drain['completion']==PRIOR and drain['verifier_invocation']==previous['verifier_invocation'] and drain['pid1_success_cursor']
    assert re.fullmatch('[0-9a-f]{32}',drain['verifier_invocation'])
    prior_manifest=bound(profile['predecessor_manifest'])
    assert previous['manifest']['sha256']==profile['predecessor_manifest']['sha256']
    checkpoints=profile['semantic_contract']['observed_retained_checkpoints']
    assert set(checkpoints)=={'98217355','98225281','98233224','98241655','98249569'}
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
    assert end['next_write_version']>=RAW_NEXT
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


def load_scope(p,expected=None):
    reference=ref(p['state']/'dispatch-scope.json')
    if expected is not None:assert reference['sha256']==expected
    scope=bound(reference);scope_fields(scope,p)
    assert scope['actor']==ref(__file__)
    release=bound(scope['verification_release'])
    assert release['schema']=='foundation-epoch227-98257605-strict-recovery-release-v1'
    assert scope['verification_release']==ref(STRICT/'verification-release.json')
    assert release['prior_release']==OLD_RELEASE and release['failure']==FAILURE
    assert release['full_poh']==FULL and release['terminal']==FINAL
    assert release['helper']==HELPER and release['normalization_authorized'] is release['replay_authorized'] is False
    assert release['publication_authorized'] is False and release['profile']==PROFILE and release['launch']==LAUNCH
    assert release['actor_sha256']==scope['actor']['sha256'] and release['fitter']==FIT
    assert scope['producer_boot_id']==release['producer_boot_id']
    tip=git('rev-parse','origin/account-updates').decode().strip()
    git('merge-base','--is-ancestor',release['source_revision'],tip)
    assert hashlib.sha256(git('show',tip+':'+SOURCE)).hexdigest()==scope['actor']['sha256']
    verify_sources(release,tip)
    native=bound(release['native_release'])
    assert native['build']==release['accepted_controls']['native'] and native['roster']==release['roster']
    assert bound(release['accepted_controls']['native'])['source_hashes'][SOURCE]==scope['actor']['sha256']
    binary=release['comparator'];assert binary==COMPARATOR
    assert scope['reader']==binary==ref(binary['path'])
    assert scope['verification_roster']==release['accepted_controls']['native']
    return reference,scope,release


def scope_fields(scope,p):
    assert p==phase('strict') and scope['phase']=='strict'
    assert scope['schema']=='foundation-epoch227-98257605-strict-recovery-scope-v1'
    assert scope['comparison_timeout_seconds']==TIMEOUT-90
    assert scope['reader']==COMPARATOR and scope['actor_source']==SOURCE
    assert scope['failure']==FAILURE and scope['failed_invocation']==FAILED_IID
    assert scope['full_poh']==FULL and scope['terminal']==FINAL and scope['replay_authorized'] is False
    assert scope['producer_launch']==LAUNCH and scope['guarded_replay_profile']==PROFILE
    assert scope['producer']==PRODUCER and scope['controller']==CONTROLLER and scope['controller_invocation']==CONTROLLER_IID
    assert scope['handback_unit']==p['dispatch'] and scope['collection_unit']==p['collect'] and scope['worker_unit']==p['unit']
    assert scope['actor']['path']==str(p['state']/'verify-private.py')
    assert scope['verifier_cpus']==[28,29] and scope['admin_cpu']==27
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
    return dict(schema='foundation-epoch227-98257605-retained-overlap-plan-v1',producer_invocation=INVOCATION,
        launch_sha256=LAUNCH['sha256'],terminal_sha256=closed['terminal']['sha256'],verification_sha256=proof['completion']['sha256'],
        verification_drain_sha256=proof['drain']['sha256'],producer_boot_id=closed['boot_id'],publication_authorized=False)


def validate_comparison(doc,closed,proof):
    assert doc['schema']=='foundation-epoch227-98257605-retained-overlap-v1'
    assert doc['epoch']==227 and doc['successor_invocation']==INVOCATION
    assert (doc['first_slot'],doc['last_slot'],doc['positions'])==(FIRST,PRIOR_LAST,PRIOR_POSITIONS)
    assert doc['successor_terminal']==closed['terminal'] and doc['successor_verification']==proof['completion']
    assert doc['predecessor_verification']==PRIOR
    assert doc['strict_overlap_accepted'] is True and doc['publication_authorized'] is False
    assert doc['normalization_authorized'] is False
    assert re.fullmatch('[0-9a-f]{64}',doc['normalized_sha256'])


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


def verify_sources(release,tip):
    # Previous native/fleet are historical evidence. Only current accepted
    # controls and the original comparator may execute in this generation.
    previous=bound(OLD_RELEASE)
    assert previous['comparator']==COMPARATOR
    current={};historical={}
    for kind in ('native','collector','fleet'):
        for row,old in ((previous,True),(release,False)):
            accepted=bound(row['accepted_controls'][kind])
            assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
            assert accepted['source_revision']==row['source_revision'] and accepted['pid1_success']
            assert ref(accepted['artifact']['path'])==accepted['artifact']
            git('merge-base','--is-ancestor',accepted['source_revision'],tip)
            for test in previous['required_tests'][kind]:test_passed(accepted,test)
            if not old and kind=='native':
                test_passed(accepted,NATIVE_TEST)
                assert accepted['artifact']==release['roster']
            if not old and kind=='fleet':assert accepted['artifact']==release['fleet']
            if not old and kind=='collector':assert accepted['artifact']==release['collector']
            if old and kind=='collector':assert accepted['artifact']==COMPARATOR
            if not old and kind in ('native','fleet'):
                assert accepted['source_hashes'][SOURCE]==release['actor_sha256']
            for name,digest in accepted['source_hashes'].items():
                if old:assert historical.setdefault(name,digest)==digest
                if not old or kind=='collector':assert current.setdefault(name,digest)==digest
    assert len(historical)==804
    exact_sources(previous['source_revision'],historical)
    exact_sources(release['source_revision'],current)
    if tip!=release['source_revision']:exact_sources(tip,current)
    return dict(historical_paths=len(historical),current_paths=len(current),tip=tip)


def failed_attempt(doc):
    a=doc['attempt']
    assert doc['schema']=='foundation-epoch227-98257605-strict-timeout-v1' and doc['epoch']==227
    assert doc['no_cgroup'] is True and doc['strict_verified'] is doc['publication_authorized'] is False
    assert doc['timed_out_seconds']==1710 and a['Id']==OLD_UNIT and a['InvocationID']==FAILED_IID
    assert a['ActiveState']=='failed' and a['Result']=='exit-code' and a['ExecMainStatus']=='1'
    assert a['MainPID']==a['ControlPID']=='0' and a['ControlGroup']==''
    assert doc['full_poh']['sha256']==FULL['completion']['sha256'] and doc['full_drain']==FULL['drain']
    assert doc['full_poh']['path']==str(POH/'completion.json')


def history():
    doc=bound(FAILURE);failed_attempt(doc)
    for k,path in [('actor','verify-private.py'),('launch','launch.json'),('admission','admission.json'),('plan','comparison-plan.json')]:
        assert doc[k]==ref(OLD/path)
    assert doc['journal']==ref(Path(FAILURE['path']).with_name('journal.jsonl'))
    assert doc['plan']['sha256']==OLD_PLAN_SHA
    attempt=bound(doc['launch']);admission=bound(doc['admission'])
    assert attempt['owner']['Id']==OLD_UNIT and attempt['owner']['InvocationID']==FAILED_IID
    assert attempt['admission']==doc['admission'] and attempt['publication_authorized'] is False
    assert admission['verifier']==COMPARATOR and admission['actor']==doc['actor']
    assert admission['terminal']==FINAL and admission['full_poh']==FULL and admission['publication_authorized'] is False
    assert admission['scope']==ref(OLD/'dispatch-scope.json')
    old_scope=bound(admission['scope'])
    assert old_scope['verification_release']==OLD_RELEASE and old_scope['timeout_seconds']==1800
    assert old_scope['worker_unit']==OLD_UNIT and old_scope['reader']==COMPARATOR
    assert bound(doc['plan'])==comparison_plan(admission['closure'],FULL)
    assert all(not (OLD/name).exists() for name in ('result.json','completion.json','verified-drain.json'))
    return admission['closure']


def failed_drained(owner):
    assert owner['MainPID']==owner['ControlPID']=='0' and owner['ControlGroup']==owner['Job']==''
    if owner['LoadState']=='not-found':
        assert owner['ActiveState']=='inactive' and not owner['InvocationID']
    else:
        assert owner['ActiveState']=='failed' and owner['InvocationID']==FAILED_IID and owner['Result']=='exit-code'


def retained(scope):
    h=helper()
    failed_drained(h['props'](OLD_UNIT,'LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,Result'))
    assert not (Path('/sys/fs/cgroup/system.slice')/OLD_UNIT).exists()
    for action in ('dispatch','collect'):h['drained']('foundation-227-98257605-private-overlap-'+action+'-v1.service')
    closed=history()
    assert closed_output(scope)==closed and closed['terminal']==FINAL
    assert full_poh_closed(scope,closed)==FULL
    complete=bound(FULL['completion'])
    assert complete['verifier_invocation']==POH_IID and complete['reader_proof']==READER_PROOF
    for suffix in ('stdout','stderr'):
        assert complete[suffix]==ref(POH/f'{POH_IID}.{suffix}')
    exact_poh(Path(complete['stdout']['path']).read_text())
    return closed


def strict_result(doc,closed,planned,checkpoints,terminal):
    validate_comparison(doc,closed,FULL)
    assert doc['plan']==planned and doc['predecessor_drain']==PRIOR_DRAIN and doc['successor_drain']==FULL['drain']
    assert (doc['blocks'],doc['skips'])==(PRIOR_BLOCKS,PRIOR_SKIPS)
    assert (doc['full_positions'],doc['full_blocks'],doc['full_skips'])==(POSITIONS,BLOCKS,SKIPS)
    assert doc['raw_write_versions']==dict(start=RAW_FIRST,end=RAW_NEXT)
    assert doc['terminal_overlap_blockhash']==checkpoints[str(PRIOR_LAST)]['last_blockhash']
    rows=doc['retained_checkpoints']
    assert set(checkpoints)=={'98217355','98225281','98233224','98241655','98249569'}
    assert rows==checkpoints|{str(LAST):terminal}
    for slot,row in rows.items():assert checkpoint(row)['slot']==int(slot)
    assert rows[str(PRIOR_LAST)]['next_write_version']==RAW_NEXT
    assert rows[str(BOOTSTRAP)]['next_write_version']==RAW_FIRST


def verify_result(doc,closed):
    plan=ref(STRICT/'comparison-plan.json')
    assert plan['sha256']==OLD_PLAN_SHA and bound(plan)==comparison_plan(closed,FULL)
    rows=bound(PROFILE)['semantic_contract']['observed_retained_checkpoints']
    terminal=bound(closed['manifest'],sealed=False)['terminal']
    strict_result(doc,closed,plan,rows,terminal)
    assert doc['successor_archive']==bound(FINAL)['private_output']
    assert doc['predecessor_archive']=={k:bound(PRIOR)['archive'][k] for k in ('path','sha256')}


@contextmanager
def admission_census(release):
    h=helper();folder=V/('horizon262-foundation-roster-227-strict-recovery-'+str(time.time_ns()))
    reference=json.loads(run(release['roster']['path'],str(folder),'--active-census-ready-226',timeout=100))
    assert reference==ref(folder/'roster.json');census=bound(reference)
    with h['cycle_lock']():yield reference,census


def dispatch(p,scope_sha):
    h=helper();scope_ref,scope,release=load_scope(p,scope_sha)
    owner=h['verify_owner'](p['dispatch'],'27',ADMIN_RAM)
    closed=retained(scope)
    assert not any((STRICT/name).exists() for name in ('admission.json','launch.json','comparison-plan.json','result.json','completion.json','verified-drain.json'))
    dispatch_ref=immutable(STRICT/f"dispatch-{owner['InvocationID']}.json",dict(owner=owner,closure=closed,
        actor=scope['actor'],scope=scope_ref,failure=FAILURE,publication_authorized=False))
    with admission_census(release) as (census_ref,census):
        assert census['verification_handoffs'][p['dispatch']]==dispatch_ref
        assert {PRODUCER,CONTROLLER,GUARD,OLD_UNIT,p['unit'],p['collect']}.isdisjoint(census['owners'])
        h['drained'](p['unit']);h['drained'](p['collect'])
        assert retained(scope)==closed and load_scope(p,scope_sha)[0]==scope_ref
        fit=fitter()['live'](census,p['state'],CPUS,RAM,EVIDENCE)
        fit.update(census=census_ref,memory_bytes=RAM,evidence_bytes=EVIDENCE,roster_release=release['native_release'])
        assert fit['cpus']==[28,29] and fit['siblings']==[92,93]
        admitted=immutable(STRICT/'admission.json',dict(scope=scope_ref,actor=scope['actor'],terminal=FINAL,
            verifier=COMPARATOR,closure=closed,full_poh=FULL,failure=FAILURE,dispatch=dispatch_ref,fit=fit,
            admitted_unix_ns=time.time_ns(),publication_authorized=False))
        opts=['AllowedCPUs=28-29','CPUAffinity=28-29',f'MemoryMax={RAM}','MemorySwapMax=0','TasksMax=64',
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
    assert admission['fit']['cpus']==[28,29] and admission['fit']['siblings']==[92,93]
    assert 0<=time.time_ns()-admission['admitted_unix_ns']<90_000_000_000
    owner=h['verify_owner'](p['unit'],'28-29',RAM);assert os.sched_getaffinity(0)==CPUS
    assert owner['InvocationID'] not in (FAILED_IID,POH_IID,INVOCATION)
    assert re.fullmatch('[0-9a-f]{32}',owner['InvocationID'])
    closed=retained(scope);assert closed==admission['closure'] and closed['terminal']==admission['terminal']
    assert admission['full_poh']==FULL
    launched=immutable(STRICT/'launch.json',dict(admission=admission_ref,owner=owner,failure=FAILURE,publication_authorized=False))
    planned=immutable(STRICT/'comparison-plan.json',comparison_plan(closed,FULL))
    assert planned['sha256']==OLD_PLAN_SHA
    doc=json.loads(run(COMPARATOR['path'],COMPARE,planned['path'],planned['sha256'],timeout=TIMEOUT-90))
    verify_result(doc,closed)
    assert load_scope(p)[0]==scope_ref and retained(scope)==closed
    result=immutable(STRICT/'result.json',doc)
    return immutable(STRICT/'completion.json',dict(schema='foundation-epoch227-98257605-strict-recovery-completion-v1',
        launch=launched,terminal=FINAL,verifier_invocation=owner['InvocationID'],producer_invocation=INVOCATION,
        full_poh=FULL,strict_overlap=result,full_poh_verified=True,strict_overlap_verified=True,verified=True,
        failure=FAILURE,failed_invocation=FAILED_IID,original_unit_succeeded=False,comparison_plan=planned,
        overlap_positions=PRIOR_POSITIONS,overlap_blocks=PRIOR_BLOCKS,overlap_skipped_slots=PRIOR_SKIPS,
        normalization_authorized=False,publication_authorized=False))


def collect(p):
    h=helper();scope_ref,scope,release=load_scope(p);h['verify_owner'](p['collect'],'27',ADMIN_RAM)
    complete_ref=ref(STRICT/'completion.json');doc=bound(complete_ref)
    launched=bound(doc['launch']);iid=launched['owner']['InvocationID']
    assert doc['launch']==ref(STRICT/'launch.json') and launched['owner']['Id']==p['unit']
    assert re.fullmatch('[0-9a-f]{32}',iid) and doc['verifier_invocation']==iid and iid not in (FAILED_IID,POH_IID,INVOCATION)
    assert launched['failure']==doc['failure']==FAILURE and doc['original_unit_succeeded'] is False
    assert doc['failed_invocation']==FAILED_IID and doc['producer_invocation']==INVOCATION
    assert doc['comparison_plan']==ref(STRICT/'comparison-plan.json') and doc['strict_overlap']==ref(STRICT/'result.json')
    assert launched['admission']==ref(STRICT/'admission.json') and bound(launched['admission'])['scope']==scope_ref
    assert doc['full_poh']==FULL and doc['strict_overlap_verified'] is doc['full_poh_verified'] is doc['verified'] is True
    assert doc['terminal']==FINAL and doc['publication_authorized'] is doc['normalization_authorized'] is False
    closed=retained(scope);verify_result(bound(doc['strict_overlap']),closed)
    for unit in (p['unit'],p['dispatch']):h['drained'](unit)
    success=pid1_success(p['unit'],iid,scope['producer_boot_id'])
    saved=immutable_bytes(STRICT/'pid1.jsonl',(json.dumps(success,sort_keys=True)+'\n').encode())
    assert retained(scope)==closed
    return immutable(STRICT/'verified-drain.json',dict(completion=complete_ref,launch=doc['launch'],
        verifier_invocation=iid,boot_id=scope['producer_boot_id'],pid1=saved,pid1_success_cursor=success['__CURSOR'],
        failure=FAILURE,original_unit_succeeded=False,full_poh=FULL,strict_overlap=doc['strict_overlap'],
        verifier_drained=True,guarded_producer_closed=True,normalization_authorized=False,publication_authorized=False))


def main():
    assert os.geteuid()==0 and __debug__;os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('dispatch').add_argument('sha256');sub.add_parser('verify').add_argument('sha256');sub.add_parser('collect')
    args=parser.parse_args();p=selected_phase()
    result=collect(p) if args.action=='collect' else (dispatch(p,args.sha256) if args.action=='dispatch' else verify(p,args.sha256))
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
