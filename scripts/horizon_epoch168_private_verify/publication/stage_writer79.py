"""Seal the current shared writer with an additional native epoch 168 publication."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SUFFIX = REPO / 'scripts/horizon_epoch170_checkpoint_suffix'
sys.path[:0] = [str(SUFFIX), str(REPO / 'scripts/horizon_epoch143_bounded_entry_20261126_v1/writer')]
from closed_successor import persist
from derive_ram170_writer import once
from following_prepare import ROOT, git, need, read, reference, save, seal
from stage_next_hourly170_cadence import lift, read_package

WRITERS = ROOT / 'survivor172-cadence-20261122-v1'
OLD = WRITERS / 'tools-cold168-retry5-failed166-v78-entry146'
NEW = WRITERS / 'tools-cold168-retry5-failed166-v79-entry146'
PREVIOUS = '943df6a853da0092d1cb421680712a730671f7fc633ef136fdf0e2530496d140'
OWNER = '2913e5b37d8fd11f5cda48ea27b88e33789dc3a11987a06357f2f00c1ea863c1'
PRIOR_READY = REPO / 'scripts/horizon_epoch172_half_core_20261120_v1/survivor/ready_delivery.py'


def cycle(source):
    body = lift(source, 78, 79)
    body = once(body, 'import finalizing172\n', '''import finalizing172
import publication168
PUBLICATION_INVOCATIONS[168] = (publication168.UNIT, publication168.IID)
''')
    body = once(body, '        elif epoch in (168, 170) and commit:', '''        elif epoch == 168:
            after,extra=publication168.forecast(c,old)
        elif epoch in (168, 170) and commit:''')
    body = once(body, 'ready_delivery.selected_tool(checked(entry())), external_event)',
        '''ready_delivery.selected_tool(checked(entry())), external_event,
            receipt_specs={**ready_delivery.RECEIPTS, 168: publication168.RECEIPTS},
            terminal_owner=publication168.terminal)''')
    body = once(body, "and message['total_bytes'] == size and message['expected_etag'].strip",
        "and (epoch != 168 or publication168.check_staged(message))\n                    and message['total_bytes'] == size and message['expected_etag'].strip")
    body = once(body, "        assembly_cadence.install(fleet,a['receipts'].get('167'))\n    return fleet",
                      "        assembly_cadence.install(fleet,a['receipts'].get('167'))\n    publication168.install(fleet,a['receipts'])\n    return fleet")
    body = once(body, "if epoch == 168 and commit and plan.get('cold168_local_commit') != commit['terminal']:",
        "if epoch == 168 and commit and plan.get('publisher_actor') != publication168.ACTOR and plan.get('cold168_local_commit') != commit['terminal']:")
    return body


def stage(tool, tool_sha):
    previous = read_package(OLD, PREVIOUS)
    active = read(dict(path=str(WRITERS / 'FAILED166_CADENCE_V78_ACTIVE.json'), sha256=OWNER))
    inherited = read(active['ready'])
    need(inherited['package'] == reference(OLD / 'deployment-seal-receipt.json')
         and active['new']['program'] == str(OLD / 'status_cycle.py'), 'different V78 owner')
    revision = git(REPO, 'rev-parse', 'HEAD').decode().strip()
    git(REPO, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    tracked = [Path(__file__).resolve(), HERE / 'cadence.py', HERE / 'transition_v79.py', PRIOR_READY]
    for path in tracked:
        need(git(REPO, 'show', revision + ':' + str(path.relative_to(REPO))) == path.read_bytes(),
             'unpublished writer source ' + path.name)
    need(tool.is_absolute() and tool.resolve(strict=True) == tool and tool.stat().st_uid == 0
         and not tool.stat().st_mode & 0o222 and reference(tool)['sha256'] == tool_sha,
         'different qualified native status tool')
    previous_active = read(inherited['old_owner'])
    grandparent = read(previous_active['ready'])['package']
    cut = re.sub(r'(cutover|[vV])(77|78)', lambda m: m[1] + str(int(m[2]) + 1),
                 previous['cutover78.py'][0].decode())
    cut = once(cut, grandparent['sha256'], PREVIOUS)
    cut = once(cut, inherited['old_owner']['sha256'], OWNER)
    updates = {'status_cycle.py': cycle(previous['status_cycle.py'][0].decode()),
               'cutover79.py': cut,
               'publication168.py': (HERE / 'cadence.py').read_text(),
               'transition_v79.py': (HERE / 'transition_v79.py').read_text(),
               'ready_delivery.py': PRIOR_READY.read_text()}
    # These predecessors reopen the signed head. Apply both verified 169
    # projections in the same order as V70 before comparing its older view.
    for name in ('transition_v64.py', 'transition_v65.py', 'transition_v67.py'):
        src = previous[name][0].decode()
        src = once(src, '    from adjacent169_route import legacy_fleet',
                   '    from adjacent169_route import legacy_fleet\n    import next169_route')
        updates[name] = once(src, 'legacy_fleet(confirmed) == fleet',
                             'legacy_fleet(next169_route.legacy_fleet(confirmed)) == fleet')
    for name in ('full170_status.py', 'cold170_status.py', 'joint168_status.py'):
        src = previous[name][0].decode()
        anchor = repr(OLD.name) + ')'
        need(anchor in src, 'missing predecessor registration in ' + name)
        updates[name] = src.replace(anchor, repr(OLD.name) + ', ' + repr(NEW.name) + ')')
    directory = ROOT / 'epoch168-exact-publication-v1/writer-v79-source'
    directory.mkdir(mode=0o700, exist_ok=True)
    need(directory.resolve() == directory and directory.stat().st_uid == 0 and
         not directory.stat().st_mode & 0o077, 'unsafe status writer staging')
    members = {name: (OLD / name, mode) for name, (_, mode) in previous.items() if name != 'SHA256SUMS'}
    for name, text in updates.items():
        ast.parse(text, filename=name)
        persist(directory / name, text.encode())
        members[name] = directory / name, previous.get(name, (None, 0o444))[1]
    members['jetstreamer-r2-ready-status'] = tool, 0o555
    proof = save(directory / 'SOURCE.json', dict(source_commit=revision, previous=reference(OLD / 'deployment-seal-receipt.json'),
        owner=OWNER, sources={str(p.relative_to(REPO)): reference(p)['sha256'] for p in tracked},
        native_status_tool=reference(tool), updated=sorted(updates)))
    members['SOURCE.json'] = Path(proof['path']), 0o444
    return seal(NEW, members, directory / 'SEAL_PLAN.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tool', type=Path)
    parser.add_argument('tool_sha')
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, 'run the root sealer with normal validation')
    print(json.dumps(stage(args.tool, args.tool_sha)))
