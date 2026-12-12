"""Metadata joins for the accepted Foundation report. No dispatch or R2 operations."""
from datetime import datetime, UTC
from pathlib import Path
import hashlib
import re
import subprocess

if not __debug__:
    raise RuntimeError('report controls require Python assertions')

V = Path('/var/lib/jetstreamer')
STATE = V / 'horizon256-current-reader-delivery-v1'
KIT = 'horizon256-delivery-controls-v1002-dec12-v1-'
OLD = 'horizon212-91677935-controls-retained-v998-dec12-v1-'
PRIOR = {
    'native': 'b20f4ee2258afbd0db0e921892209a3f3399117a78b112a9e5e6b1c67a4ccd6f',
    'fleet': '0c653b674e8d7b8c2f54e1b8482087207cb264dee101092f3ea50f675cd25d0d',
}
BUILD = '942e723942b96ee09881835a1b1b261c1e42f555'
PUBLISHED = 'b5fd56094b681c47890fe541ced0861fbdd6b151'
MODULE = 'tools/singleton211-launch/src/native262/foundation_roster.rs'
COPY = MODULE[:-3] + '_delivery256.rs'
ADDED = MODULE[:-3] + '/publication256.rs'
ORIGINAL = 'a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead'
PRIVATE = '830eff05362ad6b0e8e598769981ee6af40af777c01ea296ca043df84dbc3865'
SOURCE = '8a54a92abcba72e0e8a7205221c589e0c53c6d4257b92108adec84371657d1c9'
NEW_TESTS = {'native262::foundation_roster::publication256::tests::' + x for x in (
    'exact_sync', 'exact_reader', 'committed_only', 'correct_sample', 'publisher_only',
    'missing_only', 'exact_capacity', 'matched_playback', 'whole_readback', 'current_build')}
UNIT = 'horizon-upload-256-current-reader-v1.service'
REPLAY = 'horizon-qualify-256-singleton-v1.service'
REPLAY_IID = 'fe06200f82074fc38ef370999d6024dd'
HANDOFF = V / 'horizon256-local-delivery-handoff-v1/completion.json'
PLAN = V / 'horizon256-current-reader-preparation-v1/epoch-256-plan.json'
PLAN_SHA = '584b901da483aa591cbd6b150c0d1729b65203cf36712ca78a0b1a5762442ddf'
IMAGE = V / 'horizon296-publication-linked-build-v3/output/jetstreamer-r2'
IMAGE_SHA = 'b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254'
READER = '0b621998bc359a3c3264c3e321c7efafd0741675'
OUTPUT = '/home/ubuntu/.jetstreamer-private/qualification-256-singleton-v1/output'
ARGV = [str(IMAGE), 'sync', OUTPUT, '--epochs', '256-256', '--current-reader-plan', str(PLAN),
        '--current-reader-plan-sha256', PLAN_SHA, '--receipt-directory', str(STATE / 'receipts'),
        '--concurrency', '1']
KEY = 'epoch-256.epoch-status.json'
PAIR_KEY = 'epoch-256.jet'


def digest(value, n=64):
    assert isinstance(value, str) and re.fullmatch('[0-9a-f]{%d}' % n, value) and int(value, 16)
    return value


def pin(path, sha):
    return {'path': str(path), 'sha256': digest(sha)}


def check_pair(cfg, bound):
    """Both private maps preserve all donor inputs except the one proven relocation."""
    for role in PRIOR:
        old = bound(pin(V / (OLD + role) / 'accepted-build.json', PRIOR[role]))
        r = cfg[role + '_acceptance']
        assert r['path'] == str(V / (KIT + role) / 'accepted-build.json')
        new = bound(r)
        assert new['source_revision'] == BUILD
        for doc in old, new:
            assert doc['tests_passed'] is True and doc['pid1_success'] and doc['publication_authorized'] is False
        assert old['source_hashes'][MODULE] == ORIGINAL and ADDED not in old['source_hashes']
        assert new['source_hashes'] == {**old['source_hashes'], MODULE: PRIVATE, ADDED: SOURCE}
        before, after = old['per_depfile_source_hashes'], new['per_depfile_source_hashes']
        assert before.keys() == after.keys()
        for key, items in before.items():
            assert after[key] == ({**items, MODULE: PRIVATE, ADDED: SOURCE} if MODULE in items else items)
        tests = new['additional_exact_tests']
        required = set(old['additional_exact_tests']) | (NEW_TESTS if role == 'native' else set())
        assert set(tests) == required
        for selector in required:
            assert 'test '+selector+' ... ok' in tests[selector].splitlines()
            assert '1 passed; 0 failed' in tests[selector]


def prove_relocation(git, tip, builds):
    """The caller still checks all current blobs, mapping this single name only."""
    digest(tip, 40)
    def blob(rev, name):
        return hashlib.sha256(subprocess.check_output([*git, 'show', rev+':'+name])).hexdigest()
    subprocess.run([*git, 'merge-base', '--is-ancestor', PUBLISHED, tip], check=True)
    subprocess.run([*git, 'merge-base', '--is-ancestor', BUILD, PUBLISHED], check=True)
    for doc in builds:
        assert doc['source_revision'] == BUILD
        assert doc['source_hashes'][MODULE] == PRIVATE and doc['source_hashes'][ADDED] == SOURCE
        assert COPY not in doc['source_hashes']
    assert blob(BUILD, MODULE) == blob(BUILD, COPY) == blob(tip, COPY) == PRIVATE
    assert blob(tip, MODULE) == ORIGINAL and blob(BUILD, ADDED) == blob(tip, ADDED) == SOURCE
    return dict(build_revision=BUILD, published_ancestor=PUBLISHED, build_module=MODULE,
                exact_published_copy=COPY, compiled_sha256=PRIVATE, restored_sha256=ORIGINAL,
                added_source=ADDED, added_sha256=SOURCE)


def checked(cfg, bound):
    """Use the actual immutable Rust claim. Never discover a replacement uploader."""
    packet = cfg['delivery256']
    assert set(packet) in ({'claim'}, {'claim', 'completion'}, {'claim', 'completion', 'deletion'})
    assert packet['claim']['path'] == str(STATE/'pipeline-claim.json')
    claim = bound(packet['claim'])
    assert set(claim) == {'epoch','phase','unit','invocation_id','expected_exec_start','evidence'}
    assert (claim['epoch'], claim['phase'], claim['unit']) == (256, 'upload-readback', UNIT)
    iid = digest(claim['invocation_id'], 32)
    a, l = claim['evidence']
    assert a['path'] == str(STATE/'admission.json') and l['path'] == str(STATE/'launch.json')
    admission, launch = bound(a), bound(l)
    assert launch['schema'] == 'foundation-epoch256-delivery-launch-v1'
    assert launch['admission'] == a and launch['argv'] == admission['argv'] == ARGV
    assert launch['process_start_ticks'] > 0 and launch['started_seconds'] > 0
    owner = launch['owner']
    exact = dict(Id=UNIT, InvocationID=iid, NRestarts='0', ActiveState='active', SubState='running',
                 LoadState='loaded', Result='success', ControlGroup='/system.slice/'+UNIT,
                 AllowedCPUs='48-51', MemoryMax=str(32<<30), MemorySwapMax='0', RuntimeMaxUSec='1d',
                 ExecStart=claim['expected_exec_start'])
    assert all(owner[k] == v for k,v in exact.items()) and int(owner['MainPID']) > 1
    assert 'argv[]='+' '.join(ARGV)+' ;' in owner['ExecStart']
    assert admission['schema'] == 'foundation-epoch256-delivery-admission-v1'
    assert (admission['epoch'],admission['unit'],admission['cpus']) == (256,UNIT,'48-51')
    assert (admission['runtime'],admission['memory'],admission['evidence']) == (86400,32<<30,1<<30)
    assert admission['ordinary_sync_admitted'] is True and admission['retirement_authorized'] is False
    assert admission['archive_copy_bytes'] == 0
    q = admission['qualification']
    assert q['build_revision'] == BUILD and q['overlay'] == COPY and q['overlay_sha256'] == PRIVATE
    assert q['publication_authorized'] is False and q['uploader'] == pin(IMAGE,IMAGE_SHA)
    assert {k:q[k] for k in PRIOR}=={'native': {'path': '/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-native/accepted-build.json', 'sha256': 'c23e57028e8d4d24a57baf703de121d5c36d0ae17a9067fdacc95ef8bb7e9acf'}, 'fleet': {'path': '/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-fleet/accepted-build.json', 'sha256': '08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a'}}
    assert {k:cfg[k+'_acceptance'] for k in PRIOR}=={'native': {'path': '/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-native/accepted-build.json', 'sha256': '97c6e60b674ea9de8db8637caaa9c914d41696a6a992192a18ed0227ff770e18'}, 'fleet': {'path': '/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-fleet/accepted-build.json', 'sha256': '6fd64753846f00f42331ddfbebc27e3d4243bc26d6f3b9e76d59f4549db58cee'}}
    assert packet['claim']['sha256']=='711b96fe7998b9be70618f8256fed5705e40f268142c0422994fd4f7286d1908' and iid=='aa101df9e40c4467a671fe4e113de5f6'
    check_pair({k+'_acceptance':q[k] for k in PRIOR},bound)
    assert q['reader_plan'] == admission['reader_plan'] == pin(PLAN, PLAN_SHA)
    assert q['release']['path'] == str(V/(KIT+'native')/'native-roster-release.json')
    release = bound(q['release'])
    assert release['source_revision'] == BUILD and release['build'] == q['native']
    assert release['roster'] == q['dispatcher'] == bound(q['native'])['artifact']
    assert admission['handoff']['path'] == str(HANDOFF)
    h = bound(admission['handoff'])
    assert h['schema'] == 'foundation-epoch256-committed-guard-drain-v1'
    assert h['producer'] == REPLAY and h['capacity_released'] is True
    for item in h, h['terminal']:
        assert item['epoch'] == 256 and item['invocation_id'] == REPLAY_IID
        assert item['main_pid'] == 122089 and item['publication_authorized'] is False
    assert h['terminal']['state'] == 'local-cohort-committed'
    assert h['terminal']['archive'] == admission['archive'] and h['terminal']['sidecar'] == admission['sidecar']
    assert admission['archive']['path'] == OUTPUT + '/' + PAIR_KEY
    digest(admission['archive']['sha256'])
    assert 0 < admission['archive']['identity']['length'] <= 256 << 30
    proofs = [packet['claim'], a, l, admission['handoff'], q['release'], q['native'], q['fleet'], q['reader_plan']]
    out = dict(claim=claim, launch=launch, admission=admission, proofs=proofs, completion=None)
    retry_checked(out,bound)
    if 'completion' in packet:
        assert packet['completion']['path'] == str(STATE/'completion.json')
        done = bound(packet['completion'])
        assert done['schema'] == 'foundation-epoch256-delivery-completion-v1'
        assert done['epoch'] == 256 and done['launch'] == l and done['invocation_id'] == iid
        assert done['physically_drained'] is True and done['pid1_success']
        assert done['local_retirement_authorized'] is False and done['publication_authorized'] is False
        rb = done['readback']
        assert rb['whole_sha256_readback'] is True and rb['full_epoch_positions'] == 432000
        assert rb['archive_sha256'] == admission['archive']['sha256']
        assert rb['archive_length'] == admission['archive']['identity']['length']
        assert rb['archive_etag'] and rb['reader_commit'] == READER
        digest(rb['branch_before_sidecar'],40)
        assert rb['verified_seconds'] >= launch['started_seconds']
        assert rb['receipt']['path'] == str(STATE/'receipts/epoch-256.r2.json')
        for name in ('receipt','local','playback','inventory'):
            digest(rb[name]['sha256'])
        # The archive receipt is root 0600. Only the Rust collector consumes it.
        proofs.append(packet['completion'])
        out['completion'] = done
    if 'deletion' in packet:
        deletion = bound(packet['deletion'])
        p=Path(packet['deletion']['path'])
        assert p.name == 'epoch-256.fallback-ready-status-deletion.json'
        assert p.is_relative_to('/home/ubuntu/.jetstreamer-private')
        verify_deletion(deletion, rb, p, bound)
        proofs.append(deletion['intent'])
        proofs.append(packet['deletion'])
    return out


def verify_deletion(d, rb, p, bound):
    assert d['schema'] == 'jetstreamer-r2-fallback-ready-status-deletion-v1'
    b = d['binding']
    assert b['schema'] == 'jetstreamer-r2-fallback-ready-status-delete-intent-v1'
    assert b['epoch'] == b['status']['epoch'] == 256 and b['key'] == KEY
    assert d['intent']['path']==str(p.with_name('epoch-256.fallback-ready-status-delete-intent.json'))
    assert bound(d['intent']) == b
    sent=d['conditional_delete_request_sent_in_this_invocation']
    recovered=d['recovered_absence_from_matching_durable_intent']
    assert type(sent) is bool and type(recovered) is bool and sent != recovered
    for k in ('fallback_completion','raw_status','operator_intent','operator_before','plan'):
        assert Path(b[k]['path']).is_absolute()
        digest(b[k]['sha256'])
    assert re.fullmatch('[a-f0-9]{32}',b['object_etag'])
    assert b['bucket'] == 'solana-archive-with-accounts-data'
    assert b['archive_receipt'] == rb['receipt'] and b['archive_sha256'] == rb['archive_sha256']
    assert b['archive_etag'] == rb['archive_etag'] and b['status']['jet_size_bytes'] == rb['archive_length']
    for k in ('authenticated_ready_pair_before','authenticated_ready_pair_after','authenticated_status_absent_after'):
        assert d[k] is True
    assert d['verified_unix_seconds'] >= rb['verified_seconds']


def observer_config(config):
    old = [r for r in config['replays'] if r['range'] == '256-256']
    assert len(old) <= 1
    if old:
        r = old[0]
        assert r['producer_unit'] == REPLAY and r['expected_producer_invocation_id'] == REPLAY_IID
        config['replays'].remove(r)
    for r in config['replays'] + config['diagnostic_replays']:
        first, last = map(int, r['range'].split('-'))
        assert not first <= 256 <= last and UNIT not in (r['controller_unit'],r['producer_unit'])


def fleet_plan(plan, docs):
    claim = docs['claim']
    assert not any(r['epoch'] == 256 or r['unit'] == UNIT for r in plan['diagnostics'])
    rows = plan.setdefault('pipeline_claims', [])
    retry_plan(plan,docs)
    matches = [r for r in rows if r['unit'] == UNIT]
    assert not matches or matches == [claim]
    if not matches:
        rows.append(claim)
    for unit in (UNIT, REPLAY, 'horizon-256-singleton-protective-v1.service'):
        if unit not in plan['tracked_units']:
            plan['tracked_units'].append(unit)
    gate = plan['gates']['256']
    gate['state'] = 'post-replay-pipeline'
    gate['next_action'] = ('Preserve verified delivery and reconcile the canonical status against the ready pair.'
                           if docs['completion'] else
                           'Observe the exact uploader. Require full readback, public playback, checksum commit and verified drain.')
    gate['evidence'].extend(docs['proofs'])


def inventory256(inventory):
    assert (inventory['first_epoch'],inventory['last_epoch'],inventory['requested_epochs'],inventory['anomalies']) == (201,300,100,0)
    rows = inventory['entries']
    assert sorted(r['epoch'] for r in rows) == list(range(201,301))
    return next(r for r in rows if r['epoch']==256)


def inactive(unit, name):
    assert unit['Id']==name and unit['ActiveState'] in ('inactive','failed')
    if unit.get('LoadState')=='not-found':
        assert unit['ActiveState']=='inactive' and unit['SubState']=='dead'
        assert unit.get('MainPID','0')=='0' and not unit.get('ControlGroup')
    else:
        assert unit['MainPID']=='0' and not unit['ControlGroup']


def reconcile(fleet, docs):
    sample = fleet['sampled_at_utc']
    claim = docs['claim']
    rows = [r for r in fleet['pipelines'] if r['unit']['Id'] == UNIT]
    assert len(rows) == 1
    r = rows[0]
    assert r['epoch'] == 256 and r['phase'] == 'upload-readback' and r['ordinary_replay_claim'] is False
    assert r['grants_launch_or_publication_authority'] is False and r['sampled_at_utc'] == sample
    assert r['expected_invocation_id'] == claim['invocation_id'] and r['evidence'] == claim['evidence']
    assert r['unit'] == fleet['unit_census'][UNIT]
    assert [x for x in fleet['active'] if x['epoch']==256] == ([r] if r['live'] else [])
    for name in (REPLAY,'horizon-256-singleton-protective-v1.service'):
        prior = fleet['unit_census'][name]
        inactive(prior,name)
    remote = inventory256(fleet['inventory'])
    owner = docs['launch']['owner']
    if r['live']:
        assert not docs['completion']
        for k in ('Id','InvocationID','MainPID','LoadState','NRestarts','ActiveState','SubState','Result','ControlGroup'):
            assert r['unit'][k] == owner[k]
        # Fleet already compared the exact command with display-only resets normalized.
    else:
        inactive(r['unit'], UNIT)
        assert r['unit'].get('InvocationID','') in ('',claim['invocation_id'])
    if docs['completion']:
        assert r['unit']['ActiveState']=='inactive'
        rb = docs['completion']['readback']
        assert remote['state'] == 'ready-pair'
        assert remote['archive_length'] == rb['archive_length'] and remote['archive_etag'] == rb['archive_etag']
        assert remote['sidecar_sha256'] == rb['archive_sha256']
        assert remote['archive_metadata_sha256'] in (None, rb['archive_sha256'])
        assert rb['verified_seconds'] <= int(datetime.fromisoformat(sample).timestamp())
    return r


def last_valid(fleet, previous, bound):
    """A display-only denominator. Never reprice missing RSS or imply new capacity."""
    tip = fleet
    assert tip['previous_fleet'] == previous
    seen = set()
    while not tip['memory_target']['valid']:
        link = tip['previous_fleet']
        assert link['sha256'] not in seen and len(seen) < 128
        seen.add(link['sha256'])
        older = bound(link)
        assert older['sampled_at_utc'] < tip['sampled_at_utc']
        assert older['first_epoch'] == 201 and older['last_epoch'] == 300
        assert older['inventory']['anomalies'] == 0
        tip = older
    target = tip['memory_target']
    assert target['sampled_at_utc'] == tip['sampled_at_utc']
    return target


# The v8 publisher already supplies owner, start-tick, cgroup, counter and
# status helpers. These functions adapt only the metadata for this invocation.
import json
import os
import stat
from datetime import timedelta

SCRATCH = V/'horizon256-reader-scratch-dec12-v1'
READER_BIN = V/'horizon296-current-reader-build-v1/output'
FULL = READER_BIN/'verify_archive'
PLUGIN = READER_BIN/'horizon_pipeline'
PUBLIC = 'https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/'
FULL_ARGS = [str(FULL),OUTPUT+'/'+PAIR_KEY,'--full','--threads','4','--anchor','110591999',
             'C5JbQaJUgp8eEJayZ7eEDTgU6SWfqYcWxuvryhrCQWtM','--expected-terminal','111023999',
             '5Uc2CPBVr6UDC8YTswQED5qB8PPbwghuXutxJ7LRdsrp']
STEPS = {
    'Local archive verification': ('verification','local_archive_sha256'),
    'Local PoH verification': ('verification','independent_full_poh'),
    'Local archive playback': ('verification','local_current_plugin'),
    'R2 upload': ('upload','upload'),
    'R2 readback': ('readback','authenticated_readback'),
    'Public playback': ('verification','public_playback'),
    'Retained archive revalidation': ('verification','sidecar_commit'),
}


def reader_kind(argv, parent):
    if argv == FULL_ARGS:
        return 'Local PoH verification'
    if len(argv) not in (8,10) or argv[0] != str(PLUGIN):
        return None
    root = Path(argv[7]).parent
    if root.parent != SCRATCH or not re.fullmatch('epoch-256-'+str(int(parent))+'-[0-9]+',root.name):
        return None
    for label, source, name in [('local',OUTPUT,'Local archive playback'),('remote',PUBLIC,'Public playback')]:
        expected = [str(PLUGIN),'256',source,'--verify-only','--threads','4','--verification-report',
                    str(root/(label+'-plugin.json'))]
        if label == 'remote':
            expected += ['--archive-inventory',str(root/'public-archive-inventory.json')]
        if argv == expected:
            return name


def reader(mod, owner):
    group = Path('/sys/fs/cgroup') / owner['ControlGroup'].lstrip('/')
    matches = []
    for pid in (group/'cgroup.procs').read_text().split():
        p = Path('/proc')/pid
        try:
            target = os.readlink(p/'exe')
            if target not in (str(FULL),str(PLUGIN)):
                continue
            born = mod['proc_ticks'](p)[0]
            argv = (p/'cmdline').read_bytes().rstrip(b'\x00').decode().split('\x00')
            kind = reader_kind(argv,owner['MainPID'])
            assert kind and argv[0] == target and (p/'exe').samefile(target)
            assert (p/'stat').read_text().rsplit(')',1)[1].split()[1] == owner['MainPID']
            assert mod['proc_ticks'](p)[0] == born
            matches.append(dict(stage=kind,pid=int(pid),start_ticks=born,argv=argv))
        except (FileNotFoundError,ProcessLookupError):
            continue
    assert len(matches) <= 1
    return matches[0] if matches else None


def counter_pair(counters, child):
    a,b = counters.get('first_counter'), counters.get('last_counter')
    if not a or not b:
        return 0
    for k in ('pid','start_ticks','stage'):
        if a[k] != b[k] or a[k] != child[k]:
            return 0
    if not 0 < b['monotonic'] - a['monotonic'] <= 10:
        return 0
    return max(0,b['cpu_ticks']-a['cpu_ticks'])


def pulses(raw, size, sha, mtime_ns, observed_ns, started, *, clipped=False):
    """Only a complete, last JSON line can have the log's mtime attributed to it."""
    if clipped:
        raw = raw.partition(b'\n')[2]
    parts = raw.split(b'\n')
    points = []
    for i,line in enumerate(parts[:-1]):
        if not line.startswith(b'{') or b'"event"' not in line:
            continue
        try:
            event = json.loads(line)
        except (ValueError,UnicodeError):
            continue
        if not isinstance(event,dict) or event.get('key') != PAIR_KEY:
            continue
        tag = event.get('event','')
        if tag not in ('r2-upload-start','r2-upload-progress','r2-upload-committed',
                       'r2-readback-start','r2-readback-progress','r2-readback-verified'):
            continue
        assert event['total_bytes'] == size
        upload = tag.startswith('r2-upload-')
        if upload:
            assert event['epoch'] == 256
        if tag=='r2-readback-start':
            assert event['expected_sha256'] == sha
        value = event['acknowledged_bytes' if upload else 'hashed_bytes']
        elapsed = event['elapsed_millis']
        assert type(value) is int and 0 <= value <= size and type(elapsed) is int and elapsed >= 0
        assert event['whole_file_sha256_verified'] is (tag=='r2-readback-verified')
        if tag.endswith('-start'):
            assert value == elapsed == 0
        if tag in ('r2-upload-committed','r2-readback-verified'):
            assert value == size
        if points:
            prev = points[-1]
            assert not (upload and prev[0].startswith('r2-readback-'))
            if prev[0].startswith('r2-upload-') == upload:
                assert value >= prev[1] and elapsed >= prev[2] and not tag.endswith('-start')
        points.append((tag,value,elapsed,i))
    if not points:
        return {}
    last,value,elapsed,i = points[-1]
    upload = last.startswith('r2-upload-')
    out = dict(last_event=last,completed_bytes=value,total_bytes=size,elapsed_millis=elapsed)
    if last not in ('r2-upload-progress','r2-readback-progress') or i != len(parts)-2 or parts[-1]:
        return out
    # This service logs elapsed time only. Anchor the final event at its
    # attributable append time, then subtract the actual elapsed-time span.
    if not 0 <= observed_ns - mtime_ns <= 300_000_000_000:
        return out
    lower = max(started*10**9,observed_ns-300_000_000_000)
    for tag,n,ms,_ in points[:-1]:
        span = elapsed-ms
        if tag == last and 10000 <= span and n < value and mtime_ns-span*10**6 >= lower:
            out.update(delta=value-n,bytes_per_second=(value-n)*1000/span,first_bytes=n,
                       first_elapsed_millis=ms,final_append_ns=mtime_ns,
                       basis='Same owned log, final append time and phase elapsed milliseconds')
            break
    return out


def observed_tail(docs,proc):
    p = STATE/'operation.log'
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as stream:
        st = os.fstat(stream.fileno())
        assert stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1
        assert p.resolve() == p and not st.st_mode & 0o022
        assert all((proc/'fd'/fd).samefile(p) for fd in ('1','2'))
        begin = max(0,st.st_size-(2<<20))
        stream.seek(begin)
        raw = stream.read(st.st_size-begin)
        if len(raw) != st.st_size-begin:
            return {'stable':False}
        for current in (os.fstat(stream.fileno()),p.lstat()):
            if any(getattr(current,k)!=getattr(st,k) for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns')):
                return {'stable':False}
    import time
    epoch_ns = time.time_ns()
    archive = docs['admission']['archive']
    proof = pulses(raw,archive['identity']['length'],archive['sha256'],st.st_mtime_ns,
                   epoch_ns,docs['launch']['started_seconds'],clipped=bool(begin))
    return dict(stable=True,observed_ns=epoch_ns,device=st.st_dev,inode=st.st_ino,offset=begin,
                end=st.st_size,tail_sha256=hashlib.sha256(raw).hexdigest(),mtime_ns=st.st_mtime_ns,
                pulse=proof)


def classify(child, counters, trace, size, remote_state, started, stamp, stages):
    pulse = trace.get('pulse',{})
    event = pulse.get('last_event','')
    status = 'Stalled'
    if child:
        work = child['stage']
    elif event == 'r2-readback-verified':
        work = 'Retained archive revalidation'
    elif event.startswith('r2-readback-') or remote_state=='archive-only':
        work = 'R2 readback'
    elif event.startswith('r2-upload-'):
        work = 'R2 upload'
    else:
        work = 'Local archive verification'
    phase, key = STEPS[work]
    required = [k for _,k in STEPS.values()]
    allowances = {k:stages[k] for k in required[required.index(key):]}
    lane = dict(epoch=256,slot=111023999,state=status,work=work,executing_replay=False,
                started_at=started.isoformat(),phase_observed_at=stamp.isoformat(),
                epoch_progress={'replay':{'completed':432000,'total':432000}},
                attention='Waiting for fresh, comparable evidence from this delivery phase.')
    if child:
        ticks = counter_pair(counters,child)
        if ticks:
            lane.update(state='Progressing',verification_delta=ticks,
                        attention=f'The reader used {ticks:,} CPU ticks in this sample. Decoded coverage is pending.')
    elif work in ('R2 upload','R2 readback') and event.startswith('r2-'+phase+'-'):
        lane.update(completed_bytes=pulse['completed_bytes'],total_bytes=size)
        if pulse.get('delta',0)>0 and pulse['completed_bytes'] < size:
            lane['delivery_delta' if phase=='upload' else 'verification_delta'] = pulse['delta']
            rate = pulse['bytes_per_second']
            allowances[key] = max(60,(size-pulse['completed_bytes'])/rate)
            lane.update(state='Progressing',attention=f'{pulse["delta"]:,} new bytes at {rate/1e6:.2f} MB/s.')
    if work == 'Retained archive revalidation':
        # The upload process emits no standalone public success pulse. Do not
        # imply playback finished between hash verification and sidecar commit.
        allowances['public_playback'] = stages['public_playback']
        lane.update(work='Verification',attention='Whole-object SHA-256 passed. Public playback and checksum commit still require receipts.')
    lane.update(eta=(stamp+timedelta(seconds=sum(allowances.values()))).isoformat(),
                eta_basis='Current delivery counters where available, then remaining verification and delivery allowances.')
    return phase, lane, allowances


def live_state(mod, docs, remote, cut, rebind):
    launch = docs['launch']
    owner = mod['live_owner'](launch['owner'])
    proc = Path('/proc')/owner['MainPID']
    def unchanged():
        current = mod['live_owner'](owner)
        assert mod['proc_ticks'](proc)[0] == launch['process_start_ticks']
        assert (proc/'exe').samefile(IMAGE)
        assert (proc/'cmdline').read_bytes() == ('\0'.join(ARGV)+'\0').encode()
        assert mod['proc_ticks'](proc)[0] == launch['process_start_ticks']
        return current
    unchanged()
    child = reader(mod,owner)
    counters = {}
    if child:
        counters = mod['checkpoint_counters'](owner,launch,{'path':child['argv'][0]},child['stage'])
    trace = observed_tail(docs,proc)
    assert reader(mod,owner) == child
    unchanged()
    stamp = datetime.now(UTC).replace(microsecond=0)
    assert 0 <= (stamp-cut).total_seconds() <= 300
    started = datetime.fromtimestamp(launch['started_seconds'],UTC)
    assert started <= cut
    size = docs['admission']['archive']['identity']['length']
    phase,lane,allowances = classify(child,counters,trace,size,remote['state'],started,stamp,mod['STAGES'])
    if child:
        import time
        elapsed = max(0,time.clock_gettime(time.CLOCK_BOOTTIME)-child['start_ticks']/os.sysconf('SC_CLK_TCK'))
        lane.update(phase_started_at=(stamp-timedelta(seconds=elapsed)).isoformat(),
                    phase_expected_seconds=mod['STAGES'][STEPS[child['stage']][1]])
    evidence = dict(owner=mod['progress_at'](owner,stamp),launch=docs['claim']['evidence'][1],
                    admission=docs['claim']['evidence'][0],pipeline_claim=docs['proofs'][0],
                    archive_bytes=size,phase=lane['work'],accepted_cut=cut.isoformat(),
                    reader=child,reader_counters=counters,operation_log=trace)
    def recheck():
        assert rebind() == docs
        unchanged()
        assert reader(mod,owner) == child, 'E256 reader phase changed'
        if not child:
            new = observed_tail(docs,proc)
            assert new['stable'] and trace['stable'], 'E256 append raced phase capture'
            assert (new['device'],new['inode'])==(trace['device'],trace['inode'])
            assert classify(None,{},new,size,remote['state'],started,stamp,mod['STAGES'])[1]['work'] == lane['work']
        return unchanged()
    return dict(lane=lane,phase=phase,started=started,stamp=stamp,size=size,allowances=allowances,
                evidence=evidence,recheck=recheck)


def join_dashboard(data, lanes, closed, measurements, fleet, cfg, plan, mod, bound, stamp):
    def rebind():
        return checked(cfg,bound)
    docs = rebind()
    row = reconcile(fleet,docs)
    inv = inventory256(fleet['inventory'])
    gate = plan['gates']['256']
    assert gate['state']=='post-replay-pipeline' and all(p in gate['evidence'] for p in docs['proofs'])
    assert docs['claim'] in plan['pipeline_claims']
    assert 256 not in closed
    ready = inv['state']=='ready-pair'
    m = dict(accepted_gate=gate,delivery=cfg['delivery256'],delivery_live=row['live'],
             ready_pair=ready,verified_drain=docs['completion'] is not None,
             status_deletion_receipt=cfg['delivery256'].get('deletion'))
    measurements[256]=m
    if ready:
        # Existing ready-pair inventory alone cannot stand in for the Rust
        # completion. If this races PID 1, collect and bind it before this cut.
        assert docs['completion'], 'E256 ready pair awaits the verified Rust drain'
        if not any(r['epoch']==256 for r in data['r2_pairs']):
            at = datetime.fromtimestamp(docs['completion']['readback']['verified_seconds'],UTC)
            data['r2_pairs'].append({'epoch':256,'landed_at':at.isoformat()})
        data['lanes'] = [r for r in data['lanes'] if r['epoch']!=256]
        data['forecast_epochs'] = [r for r in data['forecast_epochs'] if r['epoch']!=256]
        lanes.pop(256,None)
        return
    assert not any(r['epoch']==256 for r in data['r2_pairs'])
    if row['live']:
        state = live_state(mod, docs, inv, stamp, rebind)
        closed[256] = state
        lane = state['lane']
        m['phase_evidence'] = state['evidence']
    else:
        lane = dict(epoch=256,slot=111023999,state='Stalled',work='Delivery handoff',
                    executing_replay=False,phase_observed_at=stamp.isoformat(),
                    attention='The uploader is inactive without verified closure. Inspect its exit and receipt.')
        m['inactive_owner']=row['unit']
    # Carry recorded age/occupancy only. A new phase inherits no live replay,
    # previous counter, estimated speed, or prior start time.
    keep = ('lane_occupied_seconds','lane_occupied_partial','epoch_age_seconds')
    lane.update({k:v for k,v in lanes.get(256,{}).items() if k in keep})
    data['lanes'] = [r for r in data['lanes'] if r['epoch']!=256]+[lane]
    lanes[256]=lane
    data['forecast_epochs'] = [r for r in data['forecast_epochs'] if r['epoch']!=256]+[{'epoch':256}]


def root_claim(options,cfg):
    assert options.controls and options.pipeline256
    refs = dict(claim=pin(STATE/'pipeline-claim.json',options.pipeline256))
    if options.completed256:
        refs['completion'] = pin(STATE/'completion.json',options.completed256)
    if options.deleted256:
        assert options.completed256
        refs['deletion'] = pin(*options.deleted256)
    nr,ns,fr,fs = options.controls
    cfg.update(native_acceptance=pin(nr,ns),fleet_acceptance=pin(fr,fs),delivery256=refs)


"""Append to the pinned E256 report adapter. Only the caller supplies metadata."""
FAILED_IID = '65956c0ba37e47dfa167a0e83d3ebc34'
BOOT256 = '6d947943ee2d44eaa0b5bf86f46c9f1f'
RETRY_BUILD = '236aa4f287185563a5aa6edabde2c2b2ae2070d1'
RETRY_ROOT = V/'horizon256-git-identity-controls-v1004-dec12-v1-native'
RETRY_BIN = RETRY_ROOT/'output/horizon-native262-foundation-roster'
LEDGER = V/'horizon256-git-failure-retention-dec12-v1'
ARCHIVED = STATE.with_name(STATE.name+'-retained-failed-65956c0b')
FAILURE = pin('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/'
              '256-delivery-git-failure-65956c0b-v1003-dec12-v1/failed-drain.json',
              '5614e0c5e276daec210336cb9d0aa4c4f4511cba55822561900ad8dfa7b902b8')
PRIOR_CUT = pin('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1004/completion.json',
                '25805be2526f45136a919f22abdb7e4e2dc5997fdc2f257643698d27530c919c')
DONOR = pin(V/'horizon266-115161723-controls-production-v1003-dec12-v1-native/accepted-build.json',
            '44687f430f26ad402393cfde8f470d89a29fbf0ed332bb9b5c2f859c53b83c63')
RETRY_FILES = {
    ADDED:'8f96b858ce68bd96204ad036862914b487197b2a7512c5a4a5b2a45ae2a47468',
    'scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair/main.rs':
        '1ebba837e5f1c2a406290ff7767060c2325b58012b194fde9d722443c3b57870',
    'scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair/paths.rs':
        '51ccfbd63a5a135a308f9f8f15eadb964a928b7add0ac266778e68cfcbd66767',
}
RETRY_TESTS = {'native262::foundation_roster::publication256::retry::tests::'+n for n in (
    'allows_only_new_service_identity','requires_working_reader_login','rejects_bad_socket_spellings',
    'binds_original_failure','rejects_partial_retry_proof','only_exact_retry_sources','rejects_lost_test_or_wrong_map')}
OLD_MEMBERS = {
    'admission.json':('ac9e03b5c4d64d80ab8fff97072e80604f3045a3b6ad996379c14458344d8612',73544655),
    'launch.json':('6bbed7cd1bf501775af0997fab52a865f3aa65b65e3bf5927e7570f8bbf9f365',73544663),
    'pipeline-claim.json':('39d84542f9bde0acd9fec1d0a616c9a674922be23c26a2640554025ace5311ab',73544664),
    'operation.log':('66134144b68debd9bde3e19e82bf32a71cdabc9df98787715a8b756e8375bde4',73544658),
}
OLD_REFS = {name:pin(STATE/name,h) for name,(h,_) in OLD_MEMBERS.items() if name.endswith('.json')}
OLD_CLAIM = OLD_REFS['pipeline-claim.json']
MOVED_REFS = {name:pin(ARCHIVED/name,r['sha256']) for name,r in OLD_REFS.items()}


def handoff_packet(previous, requested, bound):
    """A completed delivery can only advance. Replacement needs the exact old failure."""
    if previous['claim'] == requested['claim']:
        assert all(requested[k] == v for k,v in previous.items())
        return
    assert previous == {'claim':OLD_CLAIM}
    assert requested['claim'] == pin(STATE/'pipeline-claim.json',requested['claim']['sha256'])
    failed = bound(FAILURE)
    assert failed['pipeline_claim'] == OLD_CLAIM and failed['invocation_id'] == FAILED_IID
    assert failed['physically_drained'] is True and failed['delivery_completed'] is False
    assert digest(bound(requested['claim'])['invocation_id'],32) != FAILED_IID
    # The normal configuration loader runs checked() on every merged configuration.


def retry_build(auth, bound):
    assert auth['schema'] == 'foundation-epoch256-delivery-git-qualification-v1'
    assert auth['publication_authorized'] is False and auth['original_failure'] == FAILURE
    assert auth['roster_donor'] == DONOR and auth['private_revision'] == RETRY_BUILD
    assert auth['release']['path'] == str(RETRY_ROOT/'native-roster-release.json')
    assert auth['build']['path'] == str(RETRY_ROOT/'accepted-build.json')
    assert auth['actor'] == pin(RETRY_BIN,auth['actor']['sha256'])
    rel, build, donor = map(bound,(auth['release'],auth['build'],DONOR))
    assert rel['schema'] == 'foundation-private-verification-roster-release-v1'
    assert rel['producer_admitted'] is False and rel['publication_authorized'] is False
    assert rel['build'] == auth['build'] and rel['roster'] == build['artifact'] == auth['actor']
    assert rel['source_revision'] == build['source_revision'] == RETRY_BUILD
    assert build['pid1_success'] and build['tests_passed'] is True and build['publication_authorized'] is False
    assert donor['source_hashes'][ADDED] == SOURCE
    assert build['source_hashes'] == donor['source_hashes'] | RETRY_FILES
    assert build['per_depfile_source_hashes'] == {
        k:(v | RETRY_FILES if ADDED in v else v) for k,v in donor['per_depfile_source_hashes'].items()}
    tests = build['additional_exact_tests']
    assert set(tests) == set(donor['additional_exact_tests']) | RETRY_TESTS
    for name,text in tests.items():
        assert 'test '+name+' ... ok' in text.splitlines() and '1 passed; 0 failed' in text


def retry_history(auth, bound):
    retained = auth['retained']
    assert retained['path'] == str(LEDGER/'retained.json')
    r, failed = bound(retained), bound(FAILURE)
    assert r['schema'] == 'foundation-epoch256-git-failure-retention-v1'
    assert r['launch_issued'] is False and r['publication_authorized'] is False
    assert r['intent']['path'] == str(LEDGER/'intent.json')
    intent = bound(r['intent'])
    assert intent['prior_observation'] == PRIOR_CUT
    assert r['failure'] == intent['failure'] == FAILURE
    for k in ('actor','release'):
        assert r[k] == auth[k] == intent['qualification'][k]
    assert intent['owner'] == r['owner']
    assert intent['state'] == r['state'] and r['state']['device'] == 66305
    assert failed['pipeline_claim'] == OLD_CLAIM and failed['invocation_id'] == FAILED_IID
    assert failed['boot_id'] == BOOT256 and failed['physically_drained'] is True
    assert failed['delivery_completed'] is False and failed['delivery_receipts'] == []
    assert failed['identities_unchanged'] is True and failed['remote_pair'] == 'missing'
    assert failed['publication_authorized'] is False and failed['retirement_authorized'] is False
    owner = r['owner']
    assert all(failed['owner'][k] == v for k,v in owner.items())
    assert owner['ExecMainExitTimestampMonotonic'] == failed['owner']['ExecMainExitTimestampMonotonic']
    expect = dict(Id=UNIT,InvocationID=FAILED_IID,ExecMainPID='3195117',ExecMainStatus='1',
                  ActiveState='failed',SubState='failed',Result='exit-code',NRestarts='0',
                  MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert all(owner[k]==v for k,v in expect.items())
    members = r['state']['members']
    assert members.keys() == OLD_MEMBERS.keys()
    for name,(h,ino) in OLD_MEMBERS.items():
        row = members[name]
        assert row['prior'] == pin(STATE/name,h) and row['retained'] == pin(ARCHIVED/name,h)
        identity = row['identity']
        mode = 0o600 if name=='operation.log' else 0o400
        assert len(identity)==10 and identity[:2]==[66305,ino] and identity[3:6]==[0,stat.S_IFREG|mode,1]
    # The original operational log stays private. Retention attests its hash and inode.
    original = {k:bound(ref) for k,ref in MOVED_REFS.items()}
    old = original['pipeline-claim.json']
    assert old['epoch']==256 and old['unit']==UNIT and old['invocation_id']==FAILED_IID
    assert old['evidence']==[OLD_REFS['admission.json'],OLD_REFS['launch.json']]
    assert original['launch.json']['admission']==old['evidence'][0]
    assert original['admission.json']['handoff']==failed['handoff']
    return old, [FAILURE,retained,r['intent'],*MOVED_REFS.values()]


def retry_checked(docs, bound):
    claim, launch, admission = (docs[k] for k in ('claim','launch','admission'))
    if claim['invocation_id']==FAILED_IID:
        assert docs['proofs'][0]==OLD_CLAIM and claim['evidence']==[OLD_REFS['admission.json'],OLD_REFS['launch.json']]
        return
    assert docs['proofs'][0]!=OLD_CLAIM
    assert all(ref not in OLD_REFS.values() for ref in claim['evidence'])
    q, auth = admission['qualification'], admission['reader_identity']
    assert q['release']['sha256']=='c0e732ddf5974c647971e51495a3a5c08973fb8bd8d1f3387e42a1ab96ec0634'
    assert q['native']['sha256']=='c23e57028e8d4d24a57baf703de121d5c36d0ae17a9067fdacc95ef8bb7e9acf'
    assert q['fleet']['sha256']=='08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a'
    assert q['dispatcher']['sha256']=='abdd80a091dc2efc7f3b788d54f3e9e40d8aab0c2d3f5993bbdd19ffbce50efd'
    assert digest(q['published_head'],40) == auth['published_head']
    original = auth['original_qualification']
    assert re.fullmatch(str(V)+'/horizon262-foundation-roster-256-delivery256-check-[0-9]+-[0-9]+/qualification.json',original['path'])
    assert bound(original)==q
    retry_build(auth,bound)
    old, history = retry_history(auth,bound)
    preflight = launch['reader_preflight']
    assert preflight['path']==str(STATE/'identity/proof.json')
    trial = bound(preflight)
    assert trial['schema']=='foundation-epoch256-git-prestart-v1'
    assert trial['invocation_id']==claim['invocation_id'] and trial['service']==UNIT
    assert trial['admission']==claim['evidence'][0] and trial['boot_id']==BOOT256
    assert trial['actor']==auth['actor'] and trial['original_prestart']==q['dispatcher']
    assert trial['published_head']==q['published_head'] and trial['reader']==READER
    assert trial['reader_plan']==pin(PLAN,PLAN_SHA) and trial['scopes']==28
    assert trial['actual_fetch'] is True and trial['archive_bytes_read_by_probe']==0
    assert trial['git_uid']==trial['git_gid']==1000 and trial['publication_authorized'] is False
    agent = trial['agent']
    assert agent==auth['agent'] and agent['uid']==1000 and stat.S_ISSOCK(agent['mode']) and not agent['mode']&0o022
    assert all(type(agent[k]) is int and agent[k]>0 for k in ('device','inode','parent_inode','parent_device'))
    digest(agent['path_digest'])
    assert 0<=trial['measured_seconds']-admission['inventory_seconds']<=45
    assert 0<=launch['started_seconds']-trial['measured_seconds']<=30
    docs['failed_claim'] = old
    docs['proofs'].extend([*history,preflight,original,auth['release'],auth['build'],DONOR])


def retry_plan(plan, docs):
    """Modify only the new plan. All original documents remain immutable."""
    if 'failed_claim' not in docs:
        return
    rows = plan['pipeline_claims']
    old, new = docs['failed_claim'], docs['claim']
    idx, = [i for i,r in enumerate(rows) if r['unit']==UNIT or r['epoch']==256]
    evidence = plan['gates']['256']['evidence']
    if rows[idx]==new:
        assert all(p in evidence for p in [*MOVED_REFS.values(),*docs['proofs'][:3]])
        assert not any(p in evidence for p in OLD_REFS.values())
        return
    assert rows[idx]==old and old['invocation_id']==FAILED_IID
    for name,ref in OLD_REFS.items():
        assert [p for p in evidence if p['path']==ref['path']]==[ref]
        assert MOVED_REFS[name] not in evidence
    remap = {r['path']:MOVED_REFS[name] for name,r in OLD_REFS.items()}
    plan['gates']['256']['evidence'] = [remap.get(r['path'],r) for r in evidence]
    rows[idx] = new


def original_packet(err, requested_sha, bound, ref):
    """The wrapper checks historical references without replacing their original bytes."""
    current = pin(STATE/'pipeline-claim.json', requested_sha)
    assert ref(current['path']) == current
    assert err['pipeline_claim']==OLD_CLAIM
    assert err['admission']==OLD_REFS['admission.json'] and err['launch']==OLD_REFS['launch.json']
    old_refs = OLD_REFS if current==OLD_CLAIM else MOVED_REFS
    for r in old_refs.values():
        assert ref(r['path'])==r
    old = bound(old_refs['pipeline-claim.json'])
    assert old['invocation_id']==FAILED_IID and old['evidence']==[err['admission'],err['launch']]
    if current!=OLD_CLAIM:
        handoff_packet({'claim':OLD_CLAIM}, {'claim':current}, bound)
    return old_refs

# Appended to the authenticated reporting helper by cpu266.py.
CPU_BUILD='89edde9223b8ed44ae03bbde8abeebc907d99fcf'
CPU_HEAD='b47db3371b050db77234799b50048669f68208fb'
CPU_STATE=V/'horizon266-115161723-retained-disk-dec12-v1'
CPU_VERIFY=V/'horizon266-115161723-retained-private-verification-v1'
CPU_PROFILE=pin(CPU_STATE/'profile.json','e67d673d1c7ad2025b4879115788f62a7313ad7f5172ba781ec3dcc786de17b8')
CPU_PREFLIGHT=pin(CPU_STATE/'preflight.json','7cd5a378dba80ce825cc9f6d92760170e93f4f8ba1211d466e142314c7144e08')
CPU_PRIOR='017761da077d55ad8932f78577e0092a41079ea19be4fe238794d125a30bb169'
CPU_PREFIX='tools/singleton211-launch/src/native262/foundation_roster'
CPU_DELTA={CPU_PREFIX+'.rs':'20476dae3a1e58f7a6db5498c931e2f1642ad8848c431da57f7d46367162a9bb',
           CPU_PREFIX+'/disk230.rs':'334ce44f105142cec11de45ef3b22e14108510796884a96a09a43286e03531b5'}
CPU_TESTS={'native262::foundation_roster::roster_tests::retained_266_115161723_production_cpu_quote_and_guard_route_are_exact',
           'native262::foundation_roster::disk230::tests::retained_266_115161723_active_service_affinity_preserves_the_exact_six_cores'}


def cpu_relocation(previous):
    copies=dict(previous['exact_copies'])
    assert len(copies)==5 and CPU_DELTA.keys()<=copies.keys()
    for path,h in CPU_DELTA.items():
        copies[path]=dict(copies[path],compiled=h,published=path[:-3]+'_cpuquote266_115161723_v2.rs')
    return dict(previous_source_map=previous,exact_copies=copies,build_revision=CPU_BUILD,restoration_revision=CPU_HEAD)


def cpu_checks(old,new,drain,kind):
    assert new['source_revision']==CPU_BUILD and new['tests_passed'] is True
    assert new['publication_authorized'] is drain['publication_authorized'] is False
    assert drain['physically_drained'] is True and new['pid1_success']
    digest(new['invocation_id'],32)
    assert all(drain[k]==new[k] for k in ('invocation_id','launch','pid1_success'))
    assert drain['build']==new['native_build']
    assert CPU_DELTA.keys()<=old['source_hashes'].keys()
    def adjusted(row):return {k:CPU_DELTA.get(k,h) for k,h in row.items()}
    assert new['source_hashes']==adjusted(old['source_hashes'])
    assert new['per_depfile_source_hashes']=={k:adjusted(row) for k,row in old['per_depfile_source_hashes'].items()}
    tests=new['additional_exact_tests']
    assert set(tests)==set(old['additional_exact_tests'])|(CPU_TESTS if kind=='native' else set())
    for k,t in tests.items():
        assert t.splitlines().count('test '+k+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in t


def cpu_pair(bound,ref):
    evidence=[]
    old={};new={}
    for k,item in CPU_PAIR.items():
        old[k]=bound(CPU_OLD[k]);new[k]=bound(item)
        dr=ref(Path(item['path']).with_name('verified-drain.json'))
        cpu_checks(old[k],new[k],bound(dr),k)
        evidence.extend([CPU_OLD[k],item,dr])
    rr=ref(Path(CPU_PAIR['native']['path']).with_name('native-roster-release.json'))
    n=new['native'];r=bound(rr)
    assert r['source_revision']==CPU_BUILD and r['build']==CPU_PAIR['native'] and r['roster']==n['artifact']
    assert r['publication_authorized'] is r['producer_admitted'] is False
    before=old['fleet']['native_registry_test_prerequisite'];after=new['fleet']['native_registry_test_prerequisite']
    assert after['path']==str(Path(CPU_PAIR['fleet']['path']).with_name('native-registry-tests.json'))
    prior=bound(before)
    assert bound(after)==dict(prior,native_release=rr,native_acceptance=r['build'],native_launch=n['launch'],
                              native_source_revision=CPU_BUILD,source_revision=CPU_BUILD,compiled_input_count=len(n['source_hashes']),
                              selectors=sorted(set(prior['selectors'])|CPU_TESTS),fleet_test_execution_claimed=False)
    return evidence+[rr,before,after]


def cpu_claim(c):
    assert c['profile']==CPU_PROFILE and c['epoch']==266 and c['launched'] is True
    assert (c['bootstrap_slot'],c['first_replay_slot'],c['target_slot'],c['terminal_slot'])==(115133733,115133734,115161723,115161723)
    assert c['unit']=='horizon-qualify-266-115161723-retained-disk-v1.service'
    assert c['run_root']=='/home/ubuntu/.jetstreamer-private/qualification-266-115161723-retained-v2'
    assert digest(c['invocation_id'],32)!='029ab32f15624c3ebaf9ef61d508ee45'
    assert c['main_pid']>1 and c['process_start_ticks']>0
    assert c['entry_replay_requested'] is True and c['canonical_epoch_publication_authorized'] is False
    u,=c['evidence']['units']
    assert all(u[k]==c[k] for k in ('unit','main_pid','invocation_id'))


def cpu_evidence(bound,ref):
    items=cpu_pair(bound,ref)
    if CPU_REG is None:return items
    c=bound(CPU_REG);cpu_claim(c)
    assert ref(CPU_STATE/'profile.json')==CPU_PROFILE and ref(CPU_STATE/'preflight.json')==CPU_PREFLIGHT
    assert c['admission']==ref(CPU_STATE/'admission.json')
    a=bound(c['admission']);wr=ref(CPU_STATE/'terminal-watcher.json');w=bound(wr)
    assert a['admitted'] is True and a['profile']==CPU_PROFILE and a['preflight']==CPU_PREFLIGHT
    assert w['registration']==CPU_REG and w['unit']=='epoch266-115161723-retained-disk-terminal-v1.service'
    assert w['private_verification_installed']==ref(CPU_VERIFY/'dispatch-scope.json')
    assert w['watcher']['OnSuccess']=='foundation-266-115161723-retained-verification-dispatch-v1.service'
    assert w['publication_authorized'] is a['publication_authorized'] is False
    refs=[c[k] for k in ('admission','active_guard','guard_release_fit')]
    for item in refs:assert ref(Path(item['path']))==item
    return items+[CPU_PROFILE,CPU_PREFLIGHT,CPU_REG,wr,w['private_verification_installed'],*refs]


def cpu_options(x,bound,ref):
    assert {k:x[k+'_acceptance'] for k in CPU_OLD}==CPU_OLD
    assert x['registrations']['266']['sha256']==CPU_PRIOR
    x['evidence_additions']['266'].extend(cpu_evidence(bound,ref))
    x.update({k+'_acceptance':v for k,v in CPU_PAIR.items()})
    if CPU_REG:
        x['registrations']['266']=CPU_REG
        x['verification_states']['266']=str(CPU_VERIFY)
        for k in ('phase_notes','closed_progress'):x.get(k,{}).pop('266',None)


def controls266(cfg,bound,ref):
    assert {k:cfg[k+'_acceptance'] for k in CPU_OLD}==CPU_PAIR
    assert all(r in cfg['evidence_additions']['266'] for r in cpu_evidence(bound,ref))
    if CPU_REG:
        assert cfg['live_diagnostics']['266']==CPU_REG and cfg['verification_states']['266']==str(CPU_VERIFY)
        assert '266' not in cfg['phase_notes'] and '266' not in cfg.get('closed_progress',{})
    else:assert cfg['live_diagnostics']['266']['sha256']==CPU_PRIOR

CPU_PAIR={'native': {'path': '/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native/accepted-build.json', 'sha256': '445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5'}, 'fleet': {'path': '/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-fleet/accepted-build.json', 'sha256': 'd5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f'}}
CPU_OLD={'native': {'path': '/var/lib/jetstreamer/horizon266-115161723-controls-production-v1003-dec12-v1-native/accepted-build.json', 'sha256': '44687f430f26ad402393cfde8f470d89a29fbf0ed332bb9b5c2f859c53b83c63'}, 'fleet': {'path': '/var/lib/jetstreamer/horizon266-115161723-controls-production-v1003-dec12-v1-fleet/accepted-build.json', 'sha256': 'cbfc65550b283fad14902bfe4f9eac53c4e71f9fb7f88637d608f18ffe89e99c'}}
CPU_REG={'path': '/var/lib/jetstreamer/horizon266-115161723-retained-disk-dec12-v1/cadence-registration.json', 'sha256': '1dc92be5f33265239b44b82cdcb34685a6cb77aa33f3ed5dda9616969cf054dc'}
