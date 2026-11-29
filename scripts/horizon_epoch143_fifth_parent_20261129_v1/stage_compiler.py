"""Prepare the same fifth node build with a whole-roster 169-aware admission quote."""

import ast
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASE = Path('/var/lib/jetstreamer/horizon_runtime_data/epoch143-fifth-hourly-20261129-v1')
OLD = BASE / 'parent-operator-v1'
DEST = BASE / 'parent-operator-v2'
OLD_SHA = '5354fd4cbf4fb054b1b76b26dc7bd222ba97444474fa5b085c6b837403a9a537'


def main():
    raw = (OLD / 'deployment-seal-receipt.json').read_bytes()
    if sha256(raw).hexdigest() != OLD_SHA:
        raise ValueError('unexpected previous compiler seal')
    package = json.loads(raw)
    files = {}
    for member in package['members']:
        path = OLD / member['name']
        payload = path.read_bytes()
        if sha256(payload).hexdigest() != member['sha256']:
            raise ValueError('changed parent compiler ' + str(path))
        files[member['name']] = payload, int(member['mode'], 8)
    before, mode = files['book.py']
    text = before.decode().replace("OP = SCOPE / 'parent-operator-v1'", "OP = SCOPE / 'parent-operator-v2'")
    first, last = text.index('def funding(api, disk_new):'), text.index('def runtime(api, price):')
    text = text[:first] + '''def funding(api, disk_new):
    helper = runpy.run_path(str(Path(__file__).with_name('compiler_funding.py')))
    roster, room = helper['current'](api, disk_new)
    caps = dict(home=0, already_reserved_home=disk_new + RETAINED, ram=RAM, cpu=CPU)
    margins = dict(home=room['available_for_input'], ram=room['ram_after_other_bookings'] - RAM,
                   cpu=room['cpu_after_other_bookings'] - CPU)
    return dict(roster=roster, room=room, caps=caps, margins=margins,
                fits=roster['fits'] and min(margins.values()) >= 0)


''' + text[last:]
    ast.parse(text)
    files['book.py'] = text.encode(), mode
    helper = (HERE / 'compiler_funding.py').read_bytes()
    ast.parse(helper)
    files['compiler_funding.py'] = helper, 0o444
    folder = HERE / 'private-compiler-v2-source'
    folder.mkdir(mode=0o700)
    members = []
    for name, (value, mode) in files.items():
        path = folder / name
        path.write_bytes(value)
        members.append(dict(name=name, source=str(path), sha256=sha256(value).hexdigest(), mode=mode))
    print(json.dumps(dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(DEST), members=members), indent=2))


if __name__ == '__main__':
    main()
