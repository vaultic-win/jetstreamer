"""Current-generation and E212-turnover gates; no observations occur on import."""
import datetime
import json
from pathlib import Path
import re
import runpy

COMPILER = Path('/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1')
COMPILER_UNIT = 'qa-foundation-212-91677935-parent-build-dec12-v1.service'
COMPILER_SCHEMA = 'foundation-212-91677935-parent-verified-drain-v1'
COMPILER_DRAIN_SHA = 'fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784'
IDLE = dict(ActiveState='inactive', MainPID='0', ControlPID='0', ControlGroup='', Job='')


def success(C, unit, iid, cursor, boot):
    assert re.fullmatch('[0-9a-f]{32}', iid) and int(iid, 16)
    assert C['props'](unit, list(IDLE)) == IDLE
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    event = json.loads(C['call']('journalctl', '-b', '--cursor', cursor, '-n', '1', '-o', 'json', '--no-pager'))
    assert event['__CURSOR'] == cursor and event['_PID'] == '1'
    assert event['UNIT'] == unit and event['INVOCATION_ID'] == iid
    assert event['_BOOT_ID'] == boot.replace('-', '')
    assert event['MESSAGE'] == unit+': Deactivated successfully.'
    return event


def compiler_fields(reference, row, launch, admission, boot):
    assert set(reference) == {'path', 'sha256'}
    assert reference['path'] == str(COMPILER/'verified-drain.json')
    assert reference['sha256'] == COMPILER_DRAIN_SHA
    assert row['schema'] == COMPILER_SCHEMA and row['unit'] == COMPILER_UNIT
    assert row['boot_id'] == admission['boot_id'] == boot
    assert row['tests_passed'] is row['cgroup_drained'] is row['mount_drained'] is True
    assert row['publication_authorized'] is row['replay_admitted'] is False
    assert row['launch']['path'] == str(COMPILER/'launch.json')
    assert row['admission']['path'] == str(COMPILER/'admission.json')
    assert row['build']['path'] == str(COMPILER/'output/build.json')
    assert launch['admission'] == row['admission']
    assert admission['unit'] == COMPILER_UNIT and admission['cpus'] == [20, 21]
    assert admission['schema'] == 'foundation-212-91677935-parent-compiler-admission-v1'
    assert admission['replay_admitted'] is admission['publication_authorized'] is False
    owner = launch['owner']; iid = row['invocation']
    assert re.fullmatch('[0-9a-f]{32}', iid) and int(iid, 16)
    assert owner['InvocationID'] == iid and owner['AllowedCPUs'] == '20-21'
    assert owner['ControlGroup'] == '/system.slice/'+COMPILER_UNIT
    assert owner['MemoryMax'] == str(28 << 30) and owner['MemorySwapMax'] == '0'
    assert row['pid1_success_cursor'] and row['clean_ext4_check']
    assert row['cargo_artifact_readback']['all_declared_files_verified'] is True
    assert len(row['tests']) == len(row['test_transcripts']) == 19
    assert row['source_revision'] == admission['revision']
    return iid


def turnover(C, reference):
    row = C['bound'](reference)
    launch = C['bound'](row['launch']); admission = C['bound'](row['admission'])
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    iid = compiler_fields(reference, row, launch, admission, boot)
    success(C, COMPILER_UNIT, iid, row['pid1_success_cursor'], boot)
    return reference


def selections(C, release_ref, report_ref):
    Q = runpy.run_path(str(C['KIT']/'qualified_release.py'))
    match = re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion\.json', report_ref['path'])
    assert match
    if Q['REVISION'] == '48e3ba8738abc5c39997f20d71fbb4e1d33263cf':
        assert int(match[1]) == 997
    else:
        assert Q['REVISION'] == '34c471534839083b35c1d3f97d33b0af18bd6371' and int(match[1]) >= 998
    check = lambda unit, iid, cursor, boot: success(C, unit, iid, cursor, boot)
    release = Q['native'](release_ref, C['bound'], C['ref'], check)
    revision = C['tip']()
    checked = {}

    def current(build):
        C['git'](C['PUBLISHED'], 'merge-base', '--is-ancestor', build['source_revision'], revision)
        assert build['source_hashes']
        for name, digest in build['source_hashes'].items():
            observed = C['hashlib'].sha256(C['git'](C['PUBLISHED'], 'show', revision+':'+name)).hexdigest()
            assert observed == digest, name
            assert name not in checked or checked[name] == digest
            checked[name] = digest

    current(C['bound'](release['build']))
    deadline = Q['report'](report_ref, release_ref, C['bound'], C['ref'], check, current)
    return dict(release=release_ref, artifact=release['roster'], build=release['build'],
                drain=C['ref'](Path(release_ref['path']).parent/'verified-drain.json'), report=report_ref,
                deadline=datetime.datetime.fromisoformat(deadline.replace('Z', '+00:00')).timestamp(),
                shared_revision=revision, fleet_acceptance=C['bound'](report_ref)['controls']['fleet'],
                compiled_source_count=len(checked))
