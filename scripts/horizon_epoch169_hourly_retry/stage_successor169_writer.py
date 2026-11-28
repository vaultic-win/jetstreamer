"""Register the private 73,259,078–73,265,924 interval on the existing Anza writer."""
import ast
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(REPO / 'scripts/horizon_epoch170_checkpoint_suffix'),
                str(REPO / 'scripts/horizon_epoch143_bounded_entry_20261126_v1/writer')]
from closed_successor import persist
from following_prepare import ROOT, git, need, read, reference, save, seal
from stage_next_hourly170_cadence import lift, once, read_package

WRITERS = ROOT / 'survivor172-cadence-20261122-v1'
OLD = WRITERS / 'tools-cold168-retry5-failed166-v79-entry146'
NEW = WRITERS / 'tools-cold168-retry5-failed166-v80-entry146'
OWNER = '522a701c5f1c36347d88803daf9ca1291cfaf381573af645136900ff39d7600e'
PACKAGE = '272a492201defd7d19d976d20af372c5f08fa5937ba4c9ab96dc88345d9facf5'
BASE = ROOT / 'epoch169-from-73259077-20261128-v1'
INTERFACE = dict(path=str(BASE / 'INTERFACE_48.json'),
                 sha256='6e0f373ff218e09660f615f00ae3711c1de6620d64d6af5762a90862ed473486')
PREVIOUS_IID = '02db717f7c2c4d3b804a5e40aa1160f4'


def replace_all(source, old, new):
    need(old in source, 'missing predecessor binding ' + old)
    return source.replace(old, new)


def cycle(source):
    body = lift(source, 79, 80)
    anchor = '                            import next169_route as retry169_status'
    body = once(body, anchor, anchor + '''
                            next169_prior = retry169_status
                            if FAILED166_VERSION >= 80:
                                import successor169_route as retry169_status''')
    anchor = '                                        modules += [adjacent169_prior,adjacent169_prior.live,adjacent169_prior.progress,adjacent169_prior.refs]'
    return once(body, anchor, anchor + '''
                                        if FAILED166_VERSION >= 80:
                                            modules += [next169_prior,next169_prior.live,next169_prior.progress,next169_prior.refs]''')


def build(files, owner, inherited):
    info = read(INTERFACE)
    old_info = read(info['previous_interface'])
    pid1 = read(info['previous'])
    old_held = read(info['previous_held'])
    need(info['previous_interface'] == inherited['next169_interface'] and
         (old_info['last_slot'], info['first_slot'], info['last_slot']) == (73259077, 73259078, 73265924) and
         old_info['guard'] == read(old_info['guard_validation'])['guard'] and
         pid1['held'] == info['previous_held'] and pid1['grant'] == info['previous_grant'] and
         pid1['private_checkpoint_matched'] and pid1['archive']['typed_manifest']['terminal']['slot'] == 73259077 and
         old_held['producer_invocation_id'] == PREVIOUS_IID and info['previous_lease'] == reference(
             Path(info['previous_held']['path']).with_name('LEASE.json')), 'different compact predecessor or successor')
    names = dict(INTERFACE=INTERFACE, SCOPE=info['scope'], OPERATOR=info['provider'], READER=info['reader'],
                 PREVIOUS=info['previous'], PREVIOUS_HELD=info['previous_held'],
                 PREVIOUS_GRANT=info['previous_grant'], DONOR=info['previous_lease'])
    need(read(info['provider'])['destination'] == str(BASE / 'operator-48-v1') and
         info['reader'] == reference(BASE / 'operator-48-v1/status169.py'), 'different successor reader')

    # The sealed compact reader already implements custody, forecast and historical row handling.
    # Bind its successor instance to the new range, preserving the old receiver as its predecessor.
    route = files['next169_route.py'][0].decode()
    for old, new in (
        ('73252243', '73259077'),
        ('next169_', 'successor169_'),
        ('import adjacent169_route as prior', 'import next169_route as prior'),
        ('2daf0b7662df43f883288b9a8d684c51', PREVIOUS_IID),
        ('73_252_244,73_259_077', '73_259_078,73_265_924'),
        ('73_252_243', '73_259_077'),
        ('private169_adjacent_', 'private169_from_73252243_'),
        ('73,252,243', '73,259,077'),
    ):
        route = replace_all(route, old, new)
    progress = files['next169_progress.py'][0].decode()
    for old, new in (('from-73252243', 'from-73259077'), ('73_252_244 <= slot <= 73_259_077', '73_259_078 <= slot <= 73_265_924'),
                     (old_info['guard']['sha256'], info['guard']['sha256'])):
        progress = replace_all(progress, old, new)
    progress = progress.replace('162 record outside', '169 record outside')

    transition = (HERE / 'transition_v80.py').read_text()
    for token, value in (('V79_OWNER', owner), ('V79_PACKAGE', inherited['package']), ('V79_READY', read(owner)['ready']['sha256'])):
        transition = once(transition, token + ' = None', token + ' = ' + repr(value))
    grandparent = read(read(inherited['old_owner'])['ready'])['package']
    cut = re.sub(r'(cutover|[vV])(78|79)', lambda m: m[1] + str(int(m[2]) + 1), files['cutover79.py'][0].decode())
    cut = once(cut, grandparent['sha256'], PACKAGE)
    cut = once(cut, inherited['old_owner']['sha256'], OWNER)
    updates = {'status_cycle.py': cycle(files['status_cycle.py'][0].decode()),
               'cutover80.py': cut, 'transition_v80.py': transition, 'successor169_route.py': route,
               'successor169_progress.py': progress, 'successor169_status.py': Path(info['reader']['path']).read_text(),
               'successor169_provider.json': json.dumps(info['provider'], sort_keys=True) + '\n',
               'successor169_bindings.py': ''.join(f'{key} = {value!r}\n' for key, value in names.items())}
    # Older transitions compare a projected view with the original signed fleet.
    historic = files['transition_v70.py'][0].decode()
    point = '    fleet = next169_route.legacy_fleet(fleet)'
    updates['transition_v70.py'] = once(historic, point, '    import successor169_route\n    fleet = successor169_route.legacy_fleet(fleet)\n' + point)
    for name in ('transition_v64.py', 'transition_v65.py', 'transition_v67.py'):
        src = once(files[name][0].decode(), '    import next169_route', '    import next169_route\n    import successor169_route')
        updates[name] = once(src, 'next169_route.legacy_fleet(confirmed)', 'next169_route.legacy_fleet(successor169_route.legacy_fleet(confirmed))')
    for name in ('full170_status.py', 'cold170_status.py', 'joint168_status.py'):
        updates[name] = replace_all(files[name][0].decode(), repr(OLD.name) + ')', repr(OLD.name) + ', ' + repr(NEW.name) + ')')
    updates['split_wire.py'] = once(files['split_wire.py'][0].decode(), repr(old_info['unit']) + '):',
                                    repr(old_info['unit']) + ', ' + repr(info['unit']) + '):')
    return updates


def stage():
    files = read_package(OLD, PACKAGE)
    owner = dict(path=str(WRITERS / 'FAILED166_CADENCE_V79_ACTIVE.json'), sha256=OWNER)
    active = read(owner)
    prior = read(active['ready'])
    need(active['new']['program'] == str(OLD / 'status_cycle.py') and
         prior['package'] == reference(OLD / 'deployment-seal-receipt.json') and
         prior['publication168_reader'] == reference(OLD / 'publication168.py'), 'different V79 owner or publication')
    revision = git(REPO, 'rev-parse', 'HEAD').decode().strip()
    git(REPO, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    sources = [Path(__file__).resolve(), HERE / 'transition_v80.py']
    for path in sources:
        need(git(REPO, 'show', revision + ':' + str(path.relative_to(REPO))) == path.read_bytes(), 'unpublished ' + path.name)
    updates = build(files, owner, prior)
    directory = BASE / 'writer-v80-source'
    directory.mkdir(mode=0o700, exist_ok=True)
    need(directory.resolve() == directory and directory.stat().st_uid == 0 and not directory.stat().st_mode & 0o077, 'unsafe staging')
    members = {name: (OLD / name, mode) for name, (_, mode) in files.items() if name != 'SHA256SUMS'}
    for name, source in updates.items():
        if name.endswith('.py'):
            ast.parse(source, filename=name)
        persist(directory / name, source.encode())
        members[name] = directory / name, files.get(name, (None, 0o444))[1]
    proof = save(directory / 'SOURCE.json', dict(source_commit=revision, previous=prior['package'], owner=owner,
        interface=INTERFACE, sources={str(path.relative_to(REPO)): reference(path)['sha256'] for path in sources}, updated=sorted(updates)))
    members['SOURCE.json'] = Path(proof['path']), 0o444
    return seal(NEW, members, directory / 'SEAL_PLAN.json')


if __name__ == '__main__':
    need(os.geteuid() == 0 and __debug__, 'use the root sealer with validation')
    print(json.dumps(stage()))
