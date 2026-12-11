"""Admit one bounded Rust source build using the unchanged qualified live fitter."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time

def main():
    assert sys.argv[1:] in (['check'], ['run'])
    c = runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
    kit, unit, ref, run = (c[k] for k in ('KIT', 'UNIT', 'ref', 'run'))
    assert Path(__file__).resolve() == kit/'admit.py'
    b, release, recipe = c['check']()
    if sys.argv[1] == 'check':
        print(json.dumps(dict(binding=ref(kit/'sources.json'), metadata_checks_passed=True, compiler_started=False)))
        return
    c['check_window'](b, time.time())
    fitter = runpy.run_path(str(kit/'fit.py')); props = fitter['props']
    folder = c['V']/('horizon262-foundation-roster-231-retained-source-'+str(time.time_ns()))
    census_ref = json.loads(run(release['roster']['path'], str(folder), '--active-census-ready-226'))
    census = c['bound'](census_ref)
    with c['LOCK'].open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fit = fitter['live'](census, kit, {30, 31}, 1 << 30, 128 << 20)
        c['check_window'](b, time.time())
        assert props(unit, ['LoadState', 'ActiveState', 'Job']) == dict(LoadState='not-found', ActiveState='inactive', Job='')
        assert not (kit/'admission.json').exists() and not list((kit/'output').iterdir())
        admission = c['save'](kit/'admission.json', dict(unit=unit, actor=ref(kit/'build.py'),
            source=ref(kit/'sources.json'), roster_release=c['RELEASE'], census=census_ref, fit=fit,
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), duration_seconds=120,
            private_tmpfs_bytes=1 << 30, publication_authorized=False))
        options = ['AllowedCPUs=30-31', 'CPUAffinity=30-31', 'MemoryMax=1G', 'MemorySwapMax=0', 'TasksMax=96',
            'RuntimeMaxSec=120', 'PrivateNetwork=yes', 'PrivateDevices=yes', 'NoNewPrivileges=yes',
            'ProtectSystem=strict', 'ProtectHome=read-only', 'CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE',
            'Restart=no', 'KillMode=control-group', 'OOMPolicy=kill', 'UMask=0077',
            'TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777', 'ReadWritePaths='+str(kit/'output'),
            'LimitFSIZE=536870912', 'StandardOutput=journal', 'StandardError=journal']
        run('systemd-run', '--quiet', '--service-type=exec', '--unit='+unit,
            *['--property='+o for o in options], '--', '/usr/bin/python3', '-IB', str(kit/'build.py'))
        owner = props(unit, ['InvocationID', 'AllowedCPUs', 'MainPID', 'MemoryMax', 'MemorySwapMax', 'ControlGroup'])
        assert len(owner['InvocationID']) == 32 and owner['AllowedCPUs'] == '30-31'
        assert owner['MemoryMax'] == str(1 << 30) and owner['MemorySwapMax'] == '0'
        print(json.dumps(c['save'](kit/'launch.json', dict(admission=admission, owner=owner))))

if __name__ == '__main__': main()
