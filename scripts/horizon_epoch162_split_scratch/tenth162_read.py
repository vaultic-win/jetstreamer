"""Read one generation-pinned tenth-interval input inside its funded transient service."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess


PACKET = Path('/home/sol/.jetstreamer-private/epoch162-tenth-input-20261130-v1')
ROUTE = Path('/home/sol/.jetstreamer-private/epoch162-second-hourly-20261128-v1/BOOTSTRAP_CUSTODY.json')
RESTORE = Path('/usr/local/lib/jetstreamer/restore-bound-gcs-snapshot-20261011-v2.py')
BUNDLE = Path('/run/horizon-162-tenth-input-v1')
MIB = 1 << 20


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path, expected):
    require(digest(path) == expected, 'changed input ' + str(path))
    return json.loads(path.read_bytes())


def input_service(action, *, interval="tenth"):
    group = Path('/proc/self/cgroup').read_text().strip()
    pattern = rf'0::/system.slice/horizon-162-{re.escape(interval)}-{action}-[0-9]+\.service'
    require(re.fullmatch(pattern, group) and re.fullmatch('[0-9a-f]{32}', os.environ['INVOCATION_ID']),
            'wrong input unit or invocation')
    cgroup = Path('/sys/fs/cgroup' + group[3:])
    memory = (512 if action == 'terminal' else 768) * MIB
    require((cgroup/'memory.max').read_text().strip() == str(memory) and
            (cgroup/'memory.swap.max').read_text().strip() == '0' and
            (cgroup/'cpu.max').read_text().split() == ['50000', '100000'], 'different input cgroup caps')


def terminal(pin, route, *, slot=70_054_025,
             receipt=PACKET/"bank/TERMINAL_BANK_WITNESS.json",
             schema="horizon-162-tenth-independent-v156-bank-v1",
             bundle=BUNDLE):
    reader = bundle/"terminal-bank-witness.py"
    require(digest(reader) == '84092de43e8d19b4a461f655e137382300a8cf11a02da2b4811e695578ddb72d',
            'different v1.5.6 native Bank decoder')
    api = runpy.run_path(str(reader))
    command = [route['gcloud_bin'], '--quiet', '--account=' + route['gcloud_account'],
               '--billing-project=' + route['billing_project'], 'storage', 'cat', pin['storage_url']]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as cloud:
        try:
            with cloud.stdout as stream:
                bank, version, raw = api['archive_witness'](stream, slot, pin['size'])
            require(cloud.wait() == 0, 'generation-pinned read did not complete')
        finally:
            if cloud.poll() is None:
                cloud.kill()
    require(raw['bytes'] == pin['size'] and all(raw[k] == pin[k] for k in ('md5_hash', 'crc32c_hash')),
            'terminal snapshot identity differs')
    require(bank['slot'] == slot and bank['epoch'] == 162 and bank['slot_complete'] and version == '1.2.0',
            'wrong terminal Bank')
    api['persist'](receipt, dict(
        schema=schema, observed_at_utc=datetime.now(timezone.utc).isoformat(),
        source=pin, bank=bank, version=version, raw_archive_readback=raw,
        accounts_hash=Path(pin['name']).name.split('-')[-1].split('.')[0],
        reader_sha256=digest(reader), boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        invocation_id=os.environ['INVOCATION_ID'], payload_stored=False))


def bootstrap(source, route, floor):
    pin = source['bootstrap']
    require(digest(RESTORE) == '38a2b4bf9d3e854694e114caaf04ca92599dc131ce2db4d407962c190d7c325a',
            'different read-only versioned restore')
    folder = PACKET/'incoming'
    command = ['/usr/bin/python3', '-IB', str(RESTORE), '--gcloud-bin', route['gcloud_bin'],
               '--gcloud-account', route['gcloud_account'], '--billing-project', route['billing_project'],
               '--versioned-uri', pin['storage_url'], '--destination', str(folder/Path(pin['name']).name),
               '--expected-size', str(pin['size']), '--expected-crc32c', pin['crc32c_hash'],
               '--expected-md5', pin['md5_hash'], '--expected-sha256', source['bootstrap_sha256'],
               '--receipt', str(folder/'BOOTSTRAP_CUSTODY.json'), '--filesystem', '/home/sol',
               '--minimum-free-bytes', str(floor)]
    os.execv(command[0], command)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('terminal', 'bootstrap'))
    cli.add_argument('--minimum-free-bytes', type=int)
    args = cli.parse_args()
    require((args.action == 'terminal' and args.minimum_free_bytes is None) or
            (args.action == 'bootstrap' and args.minimum_free_bytes and args.minimum_free_bytes > 0),
            'bootstrap requires its booked floor')
    input_service(args.action)
    source = load(BUNDLE/'TENTH_INPUT_SOURCE.json', 'f8d06ec7ae65b97d7343af7add8db4eda828cfd097579277912841a820fa084b')
    route = load(ROUTE, 'd4b8475ba06485a5123df5b88f37e00ad76fb106a0b23be484a127aa58f97b16')
    require(digest(Path(route['gcloud_bin'])) == route['gcloud_bin_sha256'], 'different GCS client')
    if args.action == 'terminal':
        terminal(source['terminal'], route)
    else:
        bootstrap(source, route, args.minimum_free_bytes)


if __name__ == '__main__':
    main()
