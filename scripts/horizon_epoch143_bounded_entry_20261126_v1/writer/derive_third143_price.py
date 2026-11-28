"""Derive an exact third-interval 143 admission from the complete V44 roster."""

import argparse
import ast
from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / 'scripts/horizon_epoch170_checkpoint_suffix'))
from closed_successor import persist
from following_prepare import ROOT, git, need, read, reference, save, seal
from stage_next_hourly170_cadence import once, read_package


PRICES = ROOT / 'epoch162-first-hourly-completion-20261127-v2'
OLD, NEW = PRICES / 'issued-price-v44', PRICES / 'issued-price-v45'
LOCK = Path('/run/horizon-epoch171-to136-g1.operation.lock')


def derive(files, prior, revision):
    history = json.loads(files['SOURCE.json'][0])
    need(history['prior_shared_price']['path'] == str(PRICES / 'issued-price-v43/deployment-seal-receipt.json')
         and history['private_scan_167'] and history['successor169_interface']
         and history['fourth162_interface'] and history['next_hourly170_interface'], 'V44 lost a required peer')
    result = {name: (body.replace(bytes(OLD), bytes(NEW)) if name.endswith('.py') else body, mode)
              for name, (body, mode) in files.items() if name not in ('SHA256SUMS', 'SOURCE.json')}

    def edit(name, anchor, replacement):
        raw, mode = result[name]
        result[name] = once(raw.decode(), anchor, replacement).encode(), mode

    module = "runpy.run_path(str(Path(__file__).with_name('third143_account.py')))"
    edit('capacity.py', "'successor169_price.py'", "'successor169_price.py','third143_account.py'")
    edit('capacity.py', 'def whole_roster():\n    return complete_roster(False)',
         'def whole_roster():\n    return complete_roster(False)\n\n\ndef third143_roster():\n'
         '    return complete_roster(False, third143=True)')
    edit('capacity.py', 'next169=False, successor169=False):', 'next169=False, successor169=False, third143=False):')
    anchor = "    return scan167['allocate'](returned,scan167['claimant'](returned['package']))"
    edit('capacity.py', anchor, f'    third = {module}\n'
         "    final = scan167['allocate'](returned,scan167['claimant'](returned['package']))\n"
         "    owner = base['native']['raw']['third_hourly_143_owner']\n"
         "    fresh = third['native']()\n"
         "    if fresh and owner:\n"
         "        need((fresh['iid'],fresh['phase'],fresh['actor']) == (owner['iid'],owner['phase'],owner['actor']),"
         " 'third 143 owner changed during the full quote')\n"
         "    else:\n"
         "        need(fresh is owner, 'third 143 entered or exited during the full quote')\n"
         "    return third['reserve'](final,fresh,prospective=third143)")

    anchor = '    joint = prior.price("held" if held else "start",'
    edit('continuation_price.py', anchor, f'    third = {module}\n    hourly143 = third["native"]()\n' + anchor)
    edit('continuation_price.py', 'hourly_replacement=replacement["iid"] if replacement else None, gap170=',
         'hourly_replacement=replacement["iid"] if replacement else None, third143=hourly143, gap170=')
    edit('continuation_price.py', 'replacement143=replacement,closed143=closed143,auxiliary=aux,closed143_compute_return=compute_return,',
         'replacement143=replacement,closed143=closed143,auxiliary=aux,closed143_compute_return=compute_return,\n'
         '                third_hourly_143_owner=hourly143,')
    edit('successor_price.py', 'hourly_replacement=None, native169=None', 'hourly_replacement=None, third143=None, native169=None')
    anchor = '        expected.add(hourly_unit)'
    edit('successor_price.py', anchor, anchor + '\n'
         "    if third143 and third143['phase'] in ('held','released'):\n"
         "        need(successor and hourly_replacement is None and profile141['unit'] not in units, 'overlapping hourly replay')\n"
         "        current143 = state(third143['unit'])\n"
         "        need(current143['InvocationID'] == third143['iid'] and current143['ActiveState'] == 'active'\n"
         "             and current143['MemoryMax'] == str(40*G) and current143['CPUQuotaPerSecUSec'] == '2s'\n"
         "             and current143['MemorySwapMax'] == '0' and not current143['Job'], 'different third 143 producer')\n"
         "        expected.add(third143['unit'])")
    anchor = "    if first['row162'] and first['row162']['phase'] != 'terminal':"
    edit('after_stop.py', anchor, "    owner143 = raw['third_hourly_143_owner']\n"
         "    if owner143 and owner143['phase'] in ('held','released'):\n"
         "        core.need(143 not in native, 'two epoch 143 native owners')\n"
         "        native[143] = dict(Id=owner143['unit'],InvocationID=owner143['iid'])\n" + anchor)
    anchor = '    for observed in native["observed_actors"]:'
    edit('price143_floor_retry.py', anchor, "    third143 = raw['third_hourly_143_owner']\n" + anchor)
    anchor = '        if epoch == 143:'
    edit('price143_floor_retry.py', anchor, anchor + '\n'
         "            if third143 and third143['phase'] in ('held','released'):\n"
         "                core.need(not candidate and (unit,invocation) == (third143['unit'],third143['iid']),\n"
         "                          'unbound third 143 price')\n"
         "                continue")

    name = 'idle143_compute_return.py'
    edit(name, 'import re\n', 'import re\nimport runpy\n')
    anchor = "    for key in ('actual_executing_replays','actual_active_bootstraps','actual_active_private_diagnostics'):"
    edit(name, anchor, f'    third = {module}\n    current = third["native"]()\n'
         '    active = third["live"](current)\n' + anchor)
    anchor = "        need(not any(item['epoch'] == 143 for item in fleet[key]), 'active epoch 143 fleet claim')"
    edit(name, anchor, "        for item in (row for row in fleet[key] if row['epoch'] == 143):\n"
         "            need(current and item['unit']['Id'] == current['unit']\n"
         "                 and item['actor']['producer_invocation_id'] == current['iid'], 'foreign epoch 143 fleet claim')")
    anchor = "        need(numbers and not min(numbers) <= 143 <= max(numbers)\n             and not re.search(r'(?:^|-)143(?:-|\\.)', item['producer_unit']), 'scheduled epoch 143 successor')"
    edit(name, anchor, "        if numbers and min(numbers) <= 143 <= max(numbers):\n"
         "            need(current and item['producer_unit'] == current['unit']\n"
         "                 and item['expected_producer_invocation_id'] == current['iid'], 'foreign scheduled 143 owner')\n"
         "        else:\n"
         "            need(numbers and not re.search(r'(?:^|-)143(?:-|\\.)', item['producer_unit']), 'foreign scheduled 143 unit')")
    edit(name, "    need(not live and not pending, 'a native epoch 143 job still owns compute')",
         "    allowed = third['UNITS'] if active else set()\n"
         "    need(set(live) <= allowed and set(pending) <= allowed, 'a foreign native 143 job owns compute')")

    source = HERE / 'third143_account.py'
    result[source.name] = source.read_bytes(), 0o444
    history.update(prior_shared_price=prior, revision=revision, third143_contract_sha256=
                   '3fa9a2627b30442c69cec0c7741bc4bc9a7b57a02dee33927eec2832418b0d0e')
    result['SOURCE.json'] = (json.dumps(history, indent=2, sort_keys=True) + '\n').encode(), 0o444
    for name, (body, _) in result.items():
        if name.endswith('.py'):
            ast.parse(body, filename=name)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['preview', 'prepare', 'issue'])
    parser.add_argument('stage', type=Path)
    parser.add_argument('prior_sha256')
    arguments = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, 'use the root sealer with validation')
    revision = git(REPO, 'rev-parse', 'HEAD').decode().strip()
    git(REPO, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    for src in (Path(__file__).resolve(), HERE / 'third143_account.py'):
        need(git(REPO, 'show', revision + ':' + str(src.relative_to(REPO))) == src.read_bytes(), 'unpublished 143 source')
    prior = dict(path=str(OLD / 'deployment-seal-receipt.json'), sha256=arguments.prior_sha256)
    arguments.stage.mkdir(mode=0o700, exist_ok=True)
    if arguments.mode == 'preview':
        fixture = REPO / 'scripts/horizon_epoch168_private_verify/publication/qualify_v39.py'
        isolate = runpy.run_path(str(fixture))['isolate']
        isolate(Path(tempfile.mkdtemp(dir=arguments.stage, prefix='overlay.')))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        need(reference(Path(prior['path'])) == prior and not NEW.exists(), 'different active full roster package')
        plan = arguments.stage / 'PLAN.json'
        if arguments.mode in ('prepare', 'preview'):
            members = arguments.stage / 'members'
            members.mkdir(mode=0o700)
            files = derive(read_package(OLD, prior['sha256']), prior, revision)
            entries = []
            for name, (body, mode) in files.items():
                path = members / name
                persist(path, body)
                entries.append(dict(name=name, source=str(path), sha256=reference(path)['sha256'], mode=mode))
            result = save(plan, dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(NEW), members=entries))
            if arguments.mode == 'prepare':
                print(json.dumps(dict(plan=result, prior=prior, revision=revision)))
                return
        doc = read(reference(plan))
        provenance = next(row for row in doc['members'] if row['name'] == 'SOURCE.json')
        source = read(dict(path=provenance['source'], sha256=provenance['sha256']))
        need(source['prior_shared_price'] == prior and source['revision'] == revision, 'different V45 prepared package')
        if arguments.mode == 'issue':
            qualification = read(reference(arguments.stage/'PREVIEW.json'))
            need(qualification['plan'] == reference(plan) and qualification['negative_ram_refused']
                 and qualification['revision'] == revision, 'missing exact isolated V45 qualification')
        installed = seal(NEW, {row['name']: (Path(row['source']), row['mode']) for row in doc['members']},
                         arguments.stage / (arguments.mode.upper() + '_SEAL_PLAN.json'))
        if arguments.mode == 'issue':
            print(json.dumps(dict(installed=installed, prior=prior, revision=revision)))
            return
        current = runpy.run_path(str(NEW/'capacity.py'))['whole_roster']()
        route = runpy.run_path(str(NEW/'third143_account.py'))
        need(current['package'] == installed and current['private_verification167']
             and current['successor_169_accounting'] and current['fourth_162_accounting']['charged']
             and current['third_hourly_143_accounting']['phase'] == 'prepared', 'missing a preserved peer or idle 143')
        measured = route['tree_bytes']()
        proposed = route['reserve'](deepcopy(current), None, prospective=True, measured=measured)
        negative = deepcopy(current)
        negative['available_ram'] = negative['required_ram'] + route['REBOOK_RAM'] - 1
        negative['ram_margin'] = route['REBOOK_RAM'] - 1
        refusal = route['reserve'](negative, None, prospective=True, measured=measured)
        need(not refusal['fits'] and refusal['ram_margin'] == -1
             and proposed['required_ram'] - current['required_ram'] == route['REBOOK_RAM']
             and max(proposed['required_home'], proposed['epoch143_protected_runway_required_home'])
                 >= current['required_home'], 'third 143 debit did not preserve the native roster')
        result = save(arguments.stage/'PREVIEW.json', dict(plan=reference(plan), prior=prior, revision=revision,
                      native=proposed, base=current, negative_ram_refused=True, replay_launch_authorized=False))
        print(json.dumps(dict(preview=result, fits=proposed['fits'], ram_margin=proposed['ram_margin'],
                              home_margin=proposed['home_margin'], native_writer=proposed['writer'])))


if __name__ == '__main__':
    main()
