"""Stage an epoch 143 third-interval registration from the live V80 writer."""

import ast
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / 'scripts/horizon_epoch170_checkpoint_suffix'))
from closed_successor import persist
from following_prepare import ROOT, git, need, read, reference, save, seal
from stage_next_hourly170_cadence import lift, once, read_package


WRITERS = ROOT / 'survivor172-cadence-20261122-v1'
OLD = WRITERS / 'tools-cold168-retry5-failed166-v80-entry146'
NEW = WRITERS / 'tools-cold168-retry5-failed166-v81-entry146'
BASE = ROOT / 'epoch143-third-hourly-20261128-v1'
CONTRACT = {'path': str(BASE / 'contract-v2/LAUNCH_PROFILE.json'),
            'sha256': '3fa9a2627b30442c69cec0c7741bc4bc9a7b57a02dee33927eec2832418b0d0e'}
V80_OWNER_SHA = '14776f9c694d441f3fcee40f342865b886159d9eae5654559d6cbbbddcf599a9'
V80_PACKAGE_SHA = 'f62c98131305eacd2a338402edc563fd123604126c26b0eed2cc8ca13c3d3324'


def cycle(text):
    body = lift(text, 80, 81)
    body = once(body, 'import transition_v81\n', 'import transition_v81\n' +
                re.search(r'^( +)import transition_v81$', body, re.M)[1] + 'import third_hourly143\n')
    body = once(body, 'modules.append(transition_v81)', 'modules.extend([transition_v81, third_hourly143])')
    anchor = '        c.status143 = status143.baseline('
    body = once(body, anchor, '        if FAILED166_VERSION >= 81:\n            status143 = third_hourly143\n' + anchor)
    anchor = '                after,extra = forecaster.forecast(c, row, old)'
    body = once(body, anchor, '                if FAILED166_VERSION >= 81:\n                    forecaster = third_hourly143\n' + anchor)
    anchor = '            hourly143_status.install(fleet, successor or fleet[hourly143_status.PROFILE.field])'
    body = once(body, anchor, '            third = fleet.get(third_hourly143.PROFILE.field) if FAILED166_VERSION >= 81 else None\n'
                '            successor = third or successor\n' + anchor)
    return once(body, "entry['current_status_scope'] = 'Private second-hourly interval and canonical delivery planning.'",
                "entry['current_status_scope'] = ('Private third-hourly interval and canonical delivery planning.'\n"
                "                                                 if third else 'Private second-hourly interval and canonical delivery planning.')")


def population(text):
    text = once(text, 'import ram_retry143 as ram\n', 'import ram_retry143 as ram\nimport third_hourly143 as third\n')
    anchor = '    rows.append((ram.PROFILE, current))\n'
    return once(text, anchor, anchor + '    rows.append((third.PROFILE, third.census(context, current)))\n')


def build(files, owner, inherited, ready):
    source = (HERE / 'transition_v81.py').read_text()
    for key, val in (('V80_OWNER', owner), ('V80_PACKAGE', inherited['package']), ('V80_READY', ready['sha256'])):
        source = once(source, key + ' = None', key + ' = ' + repr(val))
    parent = read(read(inherited['old_owner'])['ready'])['package']
    cut = re.sub(r'(cutover|[vV])(79|80)', lambda m: m[1] + str(int(m[2]) + 1), files['cutover80.py'][0].decode())
    cut = once(cut, parent['sha256'], V80_PACKAGE_SHA)
    cut = once(cut, inherited['old_owner']['sha256'], V80_OWNER_SHA)
    updates = {'status_cycle.py': cycle(files['status_cycle.py'][0].decode()),
               'hourly_population.py': population(files['hourly_population.py'][0].decode()),
               'cutover81.py': cut, 'transition_v81.py': source,
               'third_hourly143.py': (HERE / 'third_hourly143.py').read_text()}
    for name in ('full170_status.py', 'cold170_status.py', 'joint168_status.py'):
        text = files[name][0].decode()
        anchor = repr(OLD.name) + ')'
        need(anchor in text, 'missing V80 program allowlist ' + name)
        updates[name] = text.replace(anchor, repr(OLD.name) + ', ' + repr(NEW.name) + ')')
    for name, body in updates.items():
        ast.parse(body, filename=name)
    return updates


def stage():
    files = read_package(OLD, V80_PACKAGE_SHA)
    owner = dict(path=str(WRITERS / 'FAILED166_CADENCE_V80_ACTIVE.json'), sha256=V80_OWNER_SHA)
    active = read(owner)
    ready = active['ready']
    inherited = read(ready)
    contract = read(CONTRACT)
    need(active['new']['program'] == str(OLD / 'status_cycle.py')
         and inherited['package'] == reference(OLD / 'deployment-seal-receipt.json')
         and contract['last_slot'] == 61801662 and contract['bootstrap_slot'] == 61794627
         and not contract['archive_publication_authorized'], 'different epoch 143 route or V80 writer')
    revision = git(REPO, 'rev-parse', 'HEAD').decode().strip()
    git(REPO, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    tracked = [Path(__file__).resolve(), HERE / 'third_hourly143.py', HERE / 'transition_v81.py']
    for src in tracked:
        need(git(REPO, 'show', revision + ':' + str(src.relative_to(REPO))) == src.read_bytes(),
             'unpublished ' + src.name)
    updates = build(files, owner, inherited, ready)
    directory = BASE / 'writer-v81-source'
    directory.mkdir(mode=0o700, exist_ok=True)
    need(directory.resolve() == directory and directory.stat().st_uid == 0 and not directory.stat().st_mode & 0o077,
         'unsafe V81 staging')
    members = {name: (OLD / name, mode) for name, (_, mode) in files.items() if name != 'SHA256SUMS'}
    for name, text in updates.items():
        persist(directory / name, text.encode())
        members[name] = directory / name, files.get(name, (None, 0o444))[1]
    proof = save(directory / 'SOURCE.json', dict(source_commit=revision, previous=inherited['package'], owner=owner,
        contract=CONTRACT, sources={str(src.relative_to(REPO)): reference(src)['sha256'] for src in tracked},
        updated=sorted(updates)))
    members['SOURCE.json'] = Path(proof['path']), 0o444
    return seal(NEW, members, directory / 'SEAL_PLAN.json')


if __name__ == '__main__':
    need(os.geteuid() == 0 and __debug__, 'use the root sealer with validation')
    print(json.dumps(stage()))
