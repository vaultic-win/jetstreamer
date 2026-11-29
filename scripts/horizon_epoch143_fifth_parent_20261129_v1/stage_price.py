"""Derive a private whole-roster price from the exact current P73 package."""

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy


FAMILY = Path('/var/lib/jetstreamer/horizon_runtime_data/epoch162-first-hourly-completion-20261127-v2')
PARENT = FAMILY / 'issued-price-v73'
PARENT_SHA = '9f8cbf847ba028fe2c50c968e57ed20f07f3f015caa02eecd638050161068161'
HERE = Path(__file__).resolve().parent


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def derive(files, target):
    output = {name: (body.replace(str(PARENT).encode(), str(target).encode()) if name.endswith('.py') else body, mode)
              for name, (body, mode) in files.items()}

    def edit(name, old, new):
        body, mode = output[name]
        text = body.decode()
        need(text.count(old) == 1, 'ambiguous anchor in ' + name)
        output[name] = text.replace(old, new).encode(), mode

    output['fifth143_preparation.py'] = ((HERE / 'fifth143_preparation.py').read_bytes(), 0o444)
    edit('capacity.py', "'fifth162_capture_account.py','recorder143_replacement.py'",
         "'fifth162_capture_account.py','fifth143_preparation.py','recorder143_replacement.py'")
    # The original 64 GiB allowance entered the 170 base here, upstream of all of
    # the compositional 162/169/170 and publication accounting.
    edit('continuation_price.py', '    tail = bound(joint["charged_167"])', '''    closed_fourth_preparation = None
    if following143 and following143['phase'] == 'drained':
        prepare = runpy.run_path(str(Path(__file__).with_name('fifth143_preparation.py')))
        closed_fourth_preparation = prepare['measure'](following143)
        need(not replacement and hourly is None and hourly_growth == 64*G,
             'a live epoch 143 reservation overlaps the closed fourth preparation')
        hourly_growth = closed_fourth_preparation['future_home_bytes']
    tail = bound(joint["charged_167"])''')
    edit('continuation_price.py', '                replacement143=replacement,closed143=closed143,auxiliary=aux,closed143_compute_return=compute_return,',
         '                replacement143=replacement,closed143=closed143,auxiliary=aux,closed143_compute_return=compute_return,\n'
         '                closed_fourth_preparation=closed_fourth_preparation,')

    edit('price143_floor_retry.py', '    core.need(0 <= remaining <= booked and (candidate or remaining == booked)', '''    prepared = raw.get('closed_fourth_preparation')
    core.need(0 <= remaining <= booked and (candidate or remaining == booked or prepared and remaining == prepared['future_home_bytes'])''')
    edit('price143_floor_retry.py', '        remaining -= dormant["physical_bytes"]', '''        if not prepared:
            remaining -= dormant["physical_bytes"]''')
    edit('price143_floor_retry.py', '    if initial143:\n', '''    if initial143:
        core.need(not prepared, 'live third 143 cannot replace closed fourth custody')
''')

    edit('third143_account.py', "    need(prior_runway == 64 * GIB - dormant, 'different retained second 143 tree allocation')", '''    prepared = whole['base_169']['native']['raw'].get('closed_fourth_preparation')
    if prepared:
        need(owner and phase == 'drained' and not prospective and not evidence
             and prior_runway == prepared['future_home_bytes'], 'terminal third and fourth custody differ')
        occupied = tree_bytes() if measured is None else measured
        need(0 < occupied < TREE, 'third 143 retained tree exceeds its original cap')
        # Closed files are already reflected in free space. Retain the existing
        # RAM accounting, and keep the fifth compiler debit upstream.
        floor = whole['epoch143_protected_sibling_floor']
        whole['held_guard_floor_comparisons']['ordinary_third'] = max(0, whole['required_home'] - prior_runway)
        whole['required_ram'] += REBOOK_RAM
        whole['ram_margin'] = whole['available_ram'] - whole['required_ram']
        whole['fits'] = whole['fits'] and whole['ram_margin'] > 0
        whole['third_hourly_143_accounting'] = dict(phase=phase, charged=True, owner=owner,
            prior_tree=64 * GIB, retained_prior_tree=dormant, current_tree=occupied,
            remaining_runway=prior_runway, additional_home=0, additional_ram=REBOOK_RAM,
            additional_cpu=0, minimum_sibling_floor=floor, resource_credit_bytes=0)
        return whole
    need(prior_runway == 64 * GIB - dormant, 'different retained second 143 tree allocation')''')

    edit('fifth162_runways.py', "    need(0 <= prior <= 64*G and prior+dormant == raw['guarded_hourly_remaining'], 'changed original 143 reservation')", '''    prepared = raw.get('closed_fourth_preparation')
    effective = prior if prepared else prior+dormant
    need(0 <= prior <= 64*G and effective == raw['guarded_hourly_remaining'], 'changed original 143 reservation')''')
    edit('fifth162_runways.py', "        need(0 <= runway143 <= 60*G and third['current_tree']+runway143 == 60*G", '''        need(0 <= runway143 <= 60*G and (runway143 == prepared['future_home_bytes'] if prepared else third['current_tree']+runway143 == 60*G)''')

    edit('fourth162_price.py', '    need(0 <= runway143 <= 64*G and runway143 == raw["guarded_hourly_remaining"] - (whole.get("epoch143_dormant_tree") or {}).get("physical_bytes",0)',
         '    dormant143 = 0 if raw.get("closed_fourth_preparation") else (whole.get("epoch143_dormant_tree") or {}).get("physical_bytes",0)\n'
         '    need(0 <= runway143 <= 64*G and runway143 == raw["guarded_hourly_remaining"] - dormant143')

    edit('fourth143_account.py', "    joint=dict(whole['fifth162_simultaneous_runways'])", '''    joint=dict(whole['fifth162_simultaneous_runways'])
    prepared = whole['base_169']['native']['raw'].get('closed_fourth_preparation')
    if prepared:
        prepare = runpy.run_path(str(Path(__file__).with_name('fifth143_preparation.py')))
        need(later and later['phase'] == 'drained' and not prospective
             and prepare['measure'](later) == prepared
             and joint['epoch143'] == third['remaining_runway'] == prepared['future_home_bytes'],
             'closed fourth custody or fifth preparation changed during pricing')
        required = max(whole['required_home'], whole['epoch143_protected_runway_required_home'],
                       joint['minimum_floor'] + joint['total'])
        whole['required_home'] = required
        whole['epoch143_protected_runway_required_home'] = required
        whole['home_margin'] = min(whole['home_margin'], whole['available_home'] - required)
        whole['fits'] = whole['fits'] and whole['home_margin'] >= 0
        whole['fourth143_joint_guard_requirement'] = required
        whole['fourth_hourly_143_accounting'] = dict(phase='drained', charged=True, owner=later,
            current_tree=prepared['closed_fourth_tree_bytes'], remaining_runway=0, additional_home=0,
            future_fifth_preparation=prepared['future_home_bytes'], additional_ram=0, combined_ram=41*GIB,
            additional_cpu=0, minimum_sibling_floor=joint['minimum_floor'], contract=CONTRACT,
            preceding=prior, custody=prepare['read'](prepared['acceptance'])['archive'], resource_credit_bytes=0)
        whole['fifth143_preparation'] = prepared
        return whole''')

    ledger = json.loads(output['SOURCE.json'][0])
    ledger['prior_shared_price'] = dict(path=str(PARENT / 'deployment-seal-receipt.json'), sha256=PARENT_SHA)
    pins = runpy.run_path(str(HERE / 'fifth143_preparation.py'))['PINS']
    ledger['closed_fourth_preparation'] = {name: dict(path=str(path), sha256=digest) for name, (path, digest) in pins.items()}
    output['SOURCE.json'] = ((json.dumps(ledger, indent=2, sort_keys=True) + '\n').encode(), 0o444)
    for name, (body, mode) in output.items():
        if name.endswith('.py'):
            ast.parse(body, filename=name)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version', type=int)
    parser.add_argument('output', type=Path)
    opts = parser.parse_args()
    need(opts.version > 73 and opts.output.parent == HERE and not opts.output.exists(), 'invalid private staging path')
    target = FAMILY / f'issued-price-v{opts.version}'
    body = (PARENT / 'deployment-seal-receipt.json').read_bytes()
    need(sha256(body).hexdigest() == PARENT_SHA, 'different P73 package')
    seal = json.loads(body)
    files = {}
    for row in seal['members']:
        path = PARENT / row['name']
        contents = path.read_bytes()
        need(path.parent == PARENT and len(contents) == row['bytes'] and sha256(contents).hexdigest() == row['sha256'],
             'changed P73 member ' + row['name'])
        files[row['name']] = contents, int(row['mode'], 8)
    result = derive(files, target)
    opts.output.mkdir(mode=0o700)
    rows = []
    for name, (contents, mode) in result.items():
        path = opts.output / name
        path.write_bytes(contents)
        rows.append(dict(name=name, source=str(path), sha256=sha256(contents).hexdigest(), mode=mode))
    print(json.dumps(dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(target), members=rows), indent=2))


if __name__ == '__main__':
    main()
