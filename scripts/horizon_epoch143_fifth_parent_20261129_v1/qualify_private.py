"""Exercise the staged P74 price without installing or activating it on the host."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
LOCK = Path('/run/horizon-epoch171-to136-g1.operation.lock')
PLAN = HERE / 'PRIVATE_PRICE74_PLAN.json'
SEALER = '/usr/local/lib/jetstreamer/horizon-deployment-sealer-umask-20261021-v1/jetstreamer-seal-deployment'
SEALER_SHA = 'e0d565f4450b25b527ffd4455a52e1861568548b826e86a6894a1ae127e811f3'


def digest(path):
    with open(path, 'rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def quote(directory, **selection):
    module = runpy.run_path(str(directory / 'capacity.py'))
    return module['complete_roster'](False, active143_for_retry=True, **selection)


def main():
    if os.path.samefile('/proc/self/ns/mnt', '/proc/1/ns/mnt') or os.geteuid() != 0:
        raise ValueError('requires a private root mount namespace')
    target = Path(json.loads(PLAN.read_bytes())['destination'])
    family = target.parent
    parent = family / 'issued-price-v73'
    if target.exists():
        raise ValueError('another price generation already owns this version')
    with LOCK.open('rb') as lock, tempfile.TemporaryDirectory(dir=HERE, prefix='price-mount-') as mount:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        merged_before = quote(parent, checkpoint169_73286733=True)
        upper, fs_work = Path(mount) / 'upper', Path(mount) / 'work'
        upper.mkdir(); fs_work.mkdir()
        subprocess.run(['/usr/bin/mount', '-t', 'overlay', 'overlay', '-o',
                        f'lowerdir={family},upperdir={upper},workdir={fs_work}', str(family)], check=True)
        try:
            subprocess.run([SEALER, str(PLAN), '--plan-sha256', digest(PLAN), '--self-sha256', SEALER_SHA],
                           check=True, capture_output=True, text=True)
            planned169 = quote(target, checkpoint169_73286733=True)
            planned162 = quote(target, eighth162=True)
            ordinary = quote(target)
        finally:
            subprocess.run(['/usr/bin/umount', str(family)], check=True)
        for outcome, prospective in ((planned169, '169'), (planned162, '162'), (ordinary, 'none')):
            accepted = outcome['fifth143_preparation']
            if not (outcome['fleet'] == merged_before['fleet'] and outcome['writer'] == merged_before['writer']
                    and outcome['publication167_allocation'] == merged_before['publication167_allocation']
                    and outcome['original_172_accounting'] == merged_before['original_172_accounting']
                    and outcome['fifth162_simultaneous_runways']['epoch143'] == accepted['future_home_bytes']
                    and outcome['fourth_hourly_143_accounting']['remaining_runway'] == 0
                    and outcome['resource_credit_bytes'] == 0):
                raise ValueError('changed protected peer or closed custody in ' + prospective)
        print(json.dumps(dict(before=merged_before, prospective169=planned169, prospective162=planned162,
                              ordinary=ordinary), sort_keys=True))


if __name__ == '__main__':
    main()
