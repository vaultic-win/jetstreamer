"""Bind root's explicit intake timing release; no census, transfer, or unit start."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import subprocess
import sys

KIT = Path('/var/lib/jetstreamer/horizon264-114128536-intake-controls-dec10-v1')
STATE = Path('/var/lib/jetstreamer/horizon264-114128536-direct-bootstrap-intake-dec10-v1')
REPO = '/home/ubuntu/workspace/jetstreamer'
SOURCE_PREFIX = 'scripts/horizon_foundation_delivery247_20261124/epoch264_114135306_intake/'

def main():
    assert os.geteuid() == 0 and __debug__ and len(sys.argv) == 3 and sys.argv[1] == 'release'
    expected = sys.argv[2]
    assert re.fullmatch('[0-9a-f]{64}', expected)
    h = runpy.run_path('/var/lib/jetstreamer/horizon264-114121424-standalone-disk-v1/launch.py')['common']()
    ref, bound, publish = h['reference'], h['bound'], h['publish']
    plan_ref = ref(KIT / 'execution-template.json')
    assert plan_ref['sha256'] == expected
    plan = bound(plan_ref)
    assert plan['schema'] == 'foundation-264-114128536-receiver-execution-binding-v1'
    assert plan['root_timing_released'] is False and plan['exclusive_unregistered_admission'] is True
    assert plan['adapter'] == ref(KIT / 'direct-receiver.py')
    assert plan['timing_releaser'] == ref(Path(__file__).resolve())
    assert plan['source'] == ref('/var/lib/jetstreamer/horizon264-114135306-next-source-dec10-v1/source-proposal.json')
    assert plan['state'] == str(STATE)
    assert not (STATE / 'launch.json').exists() and not Path(plan['payload_directory']).exists()
    release = bound(plan['native_release']); native = bound(release['build'])
    assert release['roster'] == native['artifact'] == ref(native['artifact']['path'])
    assert native['tests_passed'] and native['publication_authorized'] is False
    def git(*args):
        return subprocess.check_output(['git', '-c', 'safe.directory='+REPO, '-C', REPO, *args], timeout=90)
    tip = git('rev-parse', 'origin/account-updates').decode().strip()
    published = plan['source_revision']
    git('merge-base', '--is-ancestor', published, tip)
    for name, installed in [('direct_receiver.py', KIT/'direct-receiver.py'), ('release_timing.py', Path(__file__).resolve())]:
        for revision in (published, tip):
            assert hashlib.sha256(git('show', revision+':'+SOURCE_PREFIX+name)).hexdigest() == ref(installed)['sha256']
    for proof in plan['accepted_builds'].values():
        b = bound(proof)
        assert b['tests_passed'] and b['publication_authorized'] is False
        assert b['artifact'] == ref(b['artifact']['path'])
        launch = bound(b['launch']); admission = bound(launch['admission'])
        h['drained'](admission['unit'])
        assert b['pid1_success'] == h['clean_success'](admission['unit'], launch['owner']['InvocationID'], Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-', ''))
        for name, sha in b['source_hashes'].items():
            assert hashlib.sha256(git('show', tip+':'+name)).hexdigest() == sha, name
    for unit in (plan['intake_unit'], plan['readback_unit']):
        p = h['props'](unit, 'ActiveState,MainPID,ControlPID,ControlGroup,Job')
        assert p == dict(ActiveState='inactive', MainPID='0', ControlPID='0', ControlGroup='', Job='')
    actual = dict(plan, root_timing_released=True, template=plan_ref, released_source_tip=tip)
    with h['cycle_lock']():
        assert not (STATE/'launch.json').exists() and not Path(plan['payload_directory']).exists()
        binding = publish(STATE/'execution-binding.json', actual)
    commands = {mode:['sudo','-n','/usr/bin/python3','-IB',str(KIT/'direct-receiver.py'),mode,binding['path'],binding['sha256']] for mode in ('launch','readback','custody')}
    print(json.dumps(dict(binding=binding,commands=commands,census_executed=False,transfer_executed=False,unit_started=False)))

if __name__ == '__main__':
    main()
