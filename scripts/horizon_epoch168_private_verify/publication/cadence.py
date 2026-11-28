"""Read the original 168 publisher for the shared status clock."""
import json
import subprocess
from pathlib import Path

from evidence import BASE, bound, checked, need, utc

ROOT = BASE / 'epoch168-exact-publication-v1'
UNIT = 'horizon-retained-publish-168-20261128-v1.service'
IID = 'abeb44dc1274427a8446949eae06facb'
LENGTH = 121_787_223_572
ARCHIVE_SHA = '311d78ee8e4ae91ed2e868e1b9de98f5edd6433b45796b2744374fbf47dfc994'
RECEIPTS = (ROOT / 'publication-receipts', LENGTH, ARCHIVE_SHA)
ACTOR = dict(path=str(ROOT / 'admission/ACTOR-1795875363492220900.json'),
             sha256='8ad6a8dea47fa2a5fd459439fe5e597985991b90732614b95b0f68bc9115d127')
EVENT = dict(path=str(Path('/home/sol/.jetstreamer-private/r2-status-receipts') /
                      f'event-168-publication-{IID}/RECEIPT.json'),
             sha256='50b789119bac1c8a32e815fb77254200f2601702d028364729b8981b4bbee05a')
OPERATOR = ROOT / 'admission-tools-v3/publication'
PUBLICATION = 'epoch168_publication'
STATUS_TOOL = ROOT / 'fallback-ready-tools-v1/jetstreamer-r2'
STATUS_SEAL = dict(path=str(STATUS_TOOL.with_name('deployment-seal-receipt.json')),
                   sha256='65c15606b63c2a3c12e40630eb260b41b6f5289e3e991f696d5cd6bd88929080')
STATUS_QUALIFICATION = dict(path=str(STATUS_TOOL.with_name('QUALIFICATION.json')),
                            sha256='df90509ec2ff4d703c5e94f4ec71d0482051c7313bbcb33f4f7c308448426128')


def status_tool():
    import ready_delivery
    seal = checked(STATUS_SEAL)
    need(seal['destination'] == str(STATUS_TOOL.parent), 'different status-only tool package')
    return STATUS_TOOL, ready_delivery.selected_tool(seal, STATUS_TOOL)


def registration():
    actor = checked(ACTOR)
    event = checked(EVENT)
    pair = checked(event['private_pair'])
    need(actor['unit'] == UNIT and actor['invocation'] == IID
         and event['publisher_actor'] == ACTOR and event['publisher_invocation_id'] == IID
         and event['admission'] == actor['attempt'] and event['authenticated_readback']
         and pair['archive_sha256'] == ARCHIVE_SHA and pair['unchanged_archive_identity']['len'] == LENGTH
         and event['after_status']['jet_size_bytes'] == LENGTH and event['current_repair_owner'] == '/root',
         'different epoch 168 publisher or measured forecast')
    operator_seal = checked(actor['attempt'])['operator']
    need(operator_seal['path'] == str(OPERATOR.with_name('deployment-seal-receipt.json'))
         and operator_seal['sha256'] == '93558ae93485439d45eabe3c032f525efd318fd7fcada69db6a23ff7be2a5246',
         'different epoch 168 close operator')
    qualification = checked(STATUS_QUALIFICATION)
    need(qualification['epoch'] == 168 and qualification['native_binary']['sha256'] ==
         'a26296e464adb0b89f6a55f1d96d29d6d5e0fc8f3292948ae137bea4c102763a'
         and not qualification['status_mutations'] and not qualification['archive_mutations']
         and not qualification['publication_authorized'], 'different native status-only qualification')
    return dict(actor=ACTOR, forecast=EVENT, private_pair=event['private_pair'], operator=operator_seal,
                status_tool=STATUS_SEAL, status_qualification=STATUS_QUALIFICATION)


def transfer_events(actor, now):
    """The journal cutoff is the observer timestamp even if a sample is recovered later."""
    out = subprocess.run([
        '/usr/bin/journalctl', '-q', '--no-pager', '-o', 'json', '--until=@%.6f' % now.timestamp(),
        '--grep=r2-(upload|readback)-(start|progress|committed|verified)',
        f'_SYSTEMD_UNIT={UNIT}', f'_SYSTEMD_INVOCATION_ID={IID}', f'_BOOT_ID={actor["boot"]}',
        '_UID=0', f'_PID={actor["pid"]}',
    ], capture_output=True, text=True, timeout=15)
    need(out.returncode == 0 or out.returncode == 1 and not out.stdout and not out.stderr,
         'cannot read the native epoch 168 phase journal')
    result = []
    for line in out.stdout.splitlines():
        row = json.loads(line)
        event = json.loads(row['MESSAGE'])
        need(row['_SYSTEMD_UNIT'] == UNIT and row['_SYSTEMD_INVOCATION_ID'] == IID
             and row['_BOOT_ID'] == actor['boot'] and row['_PID'] == str(actor['pid'])
             and row['_UID'] == '0' and event['key'] == 'epoch-168.jet'
             and event['total_bytes'] == LENGTH, 'foreign epoch 168 transfer event')
        result.append((int(row['__REALTIME_TIMESTAMP']), row['__CURSOR'], event))
    return result


def estimate(now_ms, rows, event):
    budgets = event['phase_milliseconds']
    upload = budgets['sequential_multipart_upload']
    readback = budgets['authenticated_whole_object_readback_sha256']
    playback = budgets['pinned_public_plugin']
    sidecar = budgets['final_source_branch_check_and_conditional_sidecar']
    initial = event['after_status']
    initial_eta = round(utc(initial['sampled_at_utc']).timestamp() * 1000) + initial['estimated_remaining_millis']
    remaining = max(upload + readback + playback + sidecar, initial_eta - now_ms)
    phase, stage = 'verification', 'local-verification'
    witness = event['native_start']
    count = 0
    last_time = 0
    for micros, cursor, row in rows:
        when = micros // 1000
        need(last_time <= when <= now_ms, 'epoch 168 event outside the observer clock')
        last_time = when
        kind = row['event']
        if kind.startswith('r2-upload-'):
            need(row['epoch'] == 168 and stage in ('local-verification', 'upload'), 'foreign or late upload')
            field, budget, downstream = 'acknowledged_bytes', upload, readback + playback + sidecar
            next_stage = 'upload'
        else:
            field, budget, downstream = 'hashed_bytes', readback, playback + sidecar
            next_stage = 'readback'
        if kind.endswith('-start'):
            need((next_stage == 'upload' and stage == 'local-verification') or
                 (next_stage == 'readback' and stage in ('local-verification', 'upload')),
                 'duplicate native transfer start')
            if next_stage == 'readback':
                need(row['expected_sha256'] == ARCHIVE_SHA and row['expected_etag'].strip('"'),
                     'different native readback target')
            count = 0
        else:
            need(stage == next_stage, 'epoch 168 transfer progress without its start')
        current, elapsed = row[field], row['elapsed_millis']
        need(type(current) is int and count <= current <= LENGTH
             and type(elapsed) is int and elapsed >= 0, 'invalid epoch 168 byte or time counter')
        if kind.endswith('-start'):
            need(current == elapsed == 0, 'nonzero start counters')
        elif kind.endswith(('-committed', '-verified')):
            need(current == LENGTH, 'partial epoch 168 completion event')
        else:
            need(current > 0 and elapsed > 0, 'empty epoch 168 progress')
        stage = phase = next_stage
        transfer_left = max(0, budget - elapsed)
        if current and elapsed:
            transfer_left = ((LENGTH - current) * elapsed + current - 1) // current
        remaining = max(downstream, downstream + transfer_left - (now_ms - when))
        if kind == 'r2-readback-verified':
            need(row['whole_file_sha256_verified'] is True, 'unverified epoch 168 readback')
            stage, phase = 'public-playback', 'verification'
            remaining = max(sidecar, playback + sidecar - (now_ms - when))
        count = current
        witness = dict(cursor=cursor, timestamp_usec=str(micros), native=kind, bytes=current)
    return phase, stage, remaining, witness


def forecast(c, previous):
    status = previous['after_status']
    event = checked(EVENT)
    need(previous['current_repair_owner'] == '/root' and status['epoch'] == 168
         and status['jet_size_bytes'] == LENGTH and previous['authenticated_readback'],
         'unexpected epoch 168 status owner, length or receipt')
    age = round((c.now - utc(status['sampled_at_utc'])).total_seconds() * 1000)
    need(age >= 0, 'epoch 168 status is newer than this sample')
    phase, stage, remaining, witness = estimate(
        round(c.now.timestamp() * 1000), transfer_events(checked(ACTOR), c.now), event)
    after = dict(status, sampled_at_utc=c.stamp, phase=phase, estimated_remaining_millis=remaining,
                 elapsed_execution_millis=status['elapsed_execution_millis'] + age)
    extra = dict(publisher_actor=ACTOR, publisher_invocation_id=IID, publication_stage=stage,
                 publication_progress=witness, measured_forecast=EVENT, current_repair_owner='/root',
                 producer_invocation_id=None, measured_canonical_progress=False)
    return after, extra


def check_staged(message):
    return message.get('expected_sha256') == ARCHIVE_SHA and message.get('total_bytes') == LENGTH


def terminal(unit, invocation):
    if unit != UNIT:
        import ready_delivery
        return ready_delivery.terminal(unit, invocation)
    need((unit, invocation) == (UNIT, IID), 'different epoch 168 publication invocation')
    state = subprocess.check_output(['/usr/bin/systemctl', 'show', UNIT, '-p', 'ActiveState', '--value'],
                                    text=True, timeout=10).strip()
    if state in ('active', 'activating', 'deactivating'):
        return None
    need(state == 'inactive', 'epoch 168 publisher did not exit cleanly')
    closure = ROOT / 'admission/CLOSED.json'
    # finish authenticates PID 1's clean exit, the original archive, both plugin reports and readback.
    seal = checked(registration()['operator'])
    member, = (row for row in seal['members'] if row['name'] == OPERATOR.name)
    need(bound(OPERATOR)['sha256'] == member['sha256'] and member['mode'] == '0555', 'different finish executable')
    result = json.loads(subprocess.check_output([str(OPERATOR), 'finish'], text=True, timeout=30))
    ref = bound(closure)
    need(result == ref or result == dict(phase='closed', closure=ref, credit=0),
         'unexpected epoch 168 terminal receipt')
    done = checked(ref)
    need(done['unit'] == UNIT and done['actor'] == ACTOR and done['event']['invocation'] == IID
         and done['archive_sha256'] == ARCHIVE_SHA and done['verified_native_ready_pair']
         and done['native_receipt'] == bound(RECEIPTS[0] / 'epoch-168.r2.json'),
         'epoch 168 terminal evidence changed')
    return dict(unit=UNIT, invocation_id=IID, native_closure=ref)


def install(fleet, refs):
    entry, = (row for row in fleet['epochs'] if row['epoch'] == 168)
    if entry['inventory_state'] == 'ready-pair':
        entry[PUBLICATION] = dict(actor=ACTOR, stage='ready', completion=entry['publication_completion'])
        entry.update(current_status_scope='Authenticated R2 archive, public playback and readiness sidecar.')
        return
    report = checked(refs['168'])
    if report.get('publisher_actor') == ACTOR:
        entry[PUBLICATION] = dict(actor=ACTOR, stage=report['publication_stage'], status=refs['168'])
        entry.update(current_status_scope='Native archive publication: ' + report['publication_stage'] + '.',
                     state=report['after_status']['phase'], current_repair_owner='/root',
                     no_live_producer_claimed=True)
