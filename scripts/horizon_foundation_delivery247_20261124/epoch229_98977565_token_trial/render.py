"""Render versioned epoch 229 tools from the qualified Bank trace controls."""

import argparse
import hashlib
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / 'epoch229_98977566_trace'
BASE = Path('/var/lib/jetstreamer')
CONTROL = BASE / 'horizon-seven-publication-controller-v222'
BINDING = CONTROL / 'foundation_229_98977565_token_trial_cadence.py'
KIT = BASE / 'horizon229-98977565-token-trial-fleet-v1'
RUNTIME = BASE / 'horizon229-98977565-token-trial-runtime-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977565-v1')
FIXTURE = BASE / 'horizon229-98977565-token-trial-disk-fixture-v2'
DONOR_FIXTURE = '660f951995e3a961550c86fb149e77db1a7972e086e25ba02b002582d1cf2626'
DONORS = {
    'dispatch-trace.py': '311cbf5cc290bf2a18c45a27b68e9b9944fbc9676034db8acf9ce3a9fc52c57c',
    'launch-trace.py': '569ffc997d920c78851ad13e96a1de054e57399b3ba63afcb27db1e3f3135ca0',
    'trace-disk-startup.py': '20ad1f551a04c4a148495daab914a72a76d717c72c7e54e794d89f0d7c6b8fa8',
    'trace-disk-fixture-control.py': '5bf511490a00013dddf6f185c13eeab8534c74c361911b2dcb6e6582b61beb09',
    'epoch229_98977566_registration.py': 'e76b7d17ea53ddce531f136e25da7cde4a0bef01a6f9552e4aac892affdd6a96',
    'epoch227_split_startup.py': 'c6e2738e244055bfb095a8cc2c710f1402009c7cf87524d90e53c7b2f126ccb5',
    'epoch229_demotion_startup.py': '6a8ce44b084c2efdd3b6972b453bb63daac8333a30f4d26aa69610eed66c17bf',
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f'expected exactly one occurrence of {before!r}')
    return text.replace(before, after, 1)


def version(text):
    return (text
        .replace('qualification-229-hourly-98978468-bank98977566-trace-v1', ROOT.name)
        .replace('98977566-trace', '98977565-token-trial')
        .replace('horizon229-98977565-token-trial-compiler-v1/controls/compiler-control.py',
                 'horizon229-98977566-trace-compiler-v1/controls/compiler-control.py')
        .replace('98977566-disk-trace-controller', '98977565-token-trial-controller')
        .replace('foundation-epoch229-hourly-demotion-roster-v25', 'foundation-epoch229-hourly-demotion-roster-v26')
        .replace('foundation-epoch229-98977566-disk-startup-fixture-acceptance-v1',
                 'foundation-epoch229-98977565-token-trial-startup-fixture-v1')
        .replace('foundation-epoch229-98977566-inert-fixture-admission-v1',
                 'foundation-epoch229-98977565-token-trial-inert-fixture-admission-v1'))


def source_code(name):
    raw = (SOURCE / name).read_bytes()
    if sha(raw) != DONORS[name]:
        raise ValueError(f'donor changed: {name}')
    return raw.decode()


def write(path, content):
    with path.open('x', encoding='utf-8') as dest:
        dest.write(content)
    return sha(path.read_bytes())


def prepare(donor_path, output):
    fixture_bytes = donor_path.read_bytes()
    if sha(fixture_bytes) != DONOR_FIXTURE:
        raise ValueError('fixture definition changed')
    definition = json.loads(version(fixture_bytes.decode()))
    donor_inert = Path(definition['inert']['source'])
    inert = donor_inert.read_bytes()
    if sha(inert) != definition['inert']['sha256']:
        raise ValueError('fixture executable changed')
    output.mkdir(mode=0o700)
    tools = output / 'tools'
    tools.mkdir(mode=0o700)
    for name in ('epoch227_split_startup.py', 'epoch229_demotion_startup.py', 'trace-disk-startup.py'):
        text = source_code(name)
        if name == 'trace-disk-startup.py':
            text = version(text)
        digest = write(tools / name, text)
        definition['installed_tools'][name].update(source=str(KIT / 'tools' / name), sha256=digest)
    inert_sha = write(output / 'fixture-inert.sh', version(inert.decode()))
    definition['inert'].update(source=str(KIT / 'fixture-inert.sh'), sha256=inert_sha)
    definition['runner_plan']['node_sha256'] = inert_sha
    fixture_sha = write(output / 'trace-disk-fixture-draft.json', json.dumps(definition, indent=2, sort_keys=True) + '\n')
    fixture_control = version(source_code('trace-disk-fixture-control.py'))
    fixture_control = replace_once(fixture_control, DONOR_FIXTURE, fixture_sha)
    fixture_control = replace_once(fixture_control,
        "OPS['checked_observer_release'](release)", "OWNERS['checked_release'](OPS, release)")
    fixture_control = replace_once(fixture_control,
        "OPS['current_owners'](roster,include_trace_compiler=True)", "OWNERS['current_owners'](OPS, roster)")
    fixture_control = replace_once(fixture_control,
        "len(sys.argv) >= 3 and sys.argv[3:] in ([], ['--parallel-preparation'])", "len(sys.argv) == 3")
    fixture_control = replace_once(fixture_control, "FIXTURE_SHA = ",
        "OWNERS = runpy.run_path(str(KIT/'owners.py'))\nFIXTURE_SHA = ")
    write(output / 'fixture-control.py', fixture_control)
    launcher = version(source_code('launch-trace.py'))
    launcher = replace_once(launcher,
        "SCOPE_PATH = BASE/'horizon229-98977565-token-trial-compiler-v1/disk-trace-runtime-preparation-v2.json'",
        "SCOPE_PATH = KIT/'scope.json'")
    launcher = launcher.replace('foundation-epoch229-98977566-first-protected-progress-v1',
                                'foundation-epoch229-98977565-token-trial-first-protected-progress-v1')
    launcher = launcher.replace(
        "next_action='Compare the frozen parent Bank and child SlotHashes with the signed votes at the private trace boundary.'",
        "next_action='Compare the trial Bank at 98,977,565 and child SlotHashes with the signed evidence, then verify the private output on success.'")
    launcher = replace_once(launcher, "OPS['current_owners'](safe_roster)", "OWNERS['current_owners'](OPS, safe_roster)")
    launcher = replace_once(launcher, 'RUN, SHOW, REF, BOUND, SEAL = ',
        "OWNERS = runpy.run_path(str(KIT/'owners.py'))\nRUN, SHOW, REF, BOUND, SEAL = ")
    launcher = replace_once(launcher, '        assert min(margins.values())>=0,margins',
        "        turnover = OWNERS['protect_296_turnover'](margins, peers | {k:v['owner'] for k,v in support.items()})\n"
        '        assert min(turnover.values())>=0,turnover')
    launcher = replace_once(launcher, 'supplemental=support,margins=margins))',
        'supplemental=support,margins=margins,protected_296_turnover_margins=turnover))')
    source_filter = ("    trace=RUN('journalctl','-b','--no-pager','-o','short-iso-precise','-n','512',f'_SYSTEMD_INVOCATION_ID={invocation}',\n"
                     "              '--grep='+TRACE_FILTER,timeout=25)")
    launcher = replace_once(launcher, source_filter,
        '    try:\n' + '\n'.join('    ' + line for line in source_filter.splitlines()) + '\n'
        '    except subprocess.CalledProcessError as error:\n'
        '        if error.returncode != 1 or error.output:\n'
        '            raise\n'
        '        trace = ""')
    write(output / 'launch-trial.py', launcher)
    dispatch = version(source_code('dispatch-trace.py'))
    dispatch = replace_once(dispatch, "KIT/'launch-trace.py'", "KIT/'launch-trial.py'")
    dispatch = replace_once(dispatch, "OPS['current_owners'](doc)", "OWNERS['current_owners'](OPS, doc)")
    dispatch = replace_once(dispatch, 'REF,BOUND,RUN,SHOW,SEAL=',
        "OWNERS = runpy.run_path(str(KIT/'owners.py'))\nREF,BOUND,RUN,SHOW,SEAL=")
    dispatch = replace_once(dispatch, '        assert min(fit.values())>=0,fit',
        "        turnover = OWNERS['protect_296_turnover'](fit, owners | {k:v['owner'] for k,v in support.items()})\n"
        '        assert min(turnover.values())>=0,turnover')
    dispatch = replace_once(dispatch, 'margins=fit,controller_cpu=9,',
        'margins=fit,protected_296_turnover_margins=turnover,controller_cpu=9,')
    write(output / 'dispatch-trial.py', dispatch)
    write(output / 'owners.py', Path(__file__).with_name('owners.py').read_text())
    registry = version(source_code('epoch229_98977566_registration.py')).replace(
        'Trace the frozen Bank and child SlotHashes around slot 98,977,566 under the protected private replay.',
        'Run the protected private Token trial and compare the frozen Bank at slot 98,977,565 with the signed evidence.')
    write(output / 'epoch229_98977565_registration.py', registry)


def render_cycle(raw, predecessor_sha, predecessor_entry):
    if sha(raw) != predecessor_sha:
        raise ValueError('installed predecessor cycle digest changed')
    text = raw.decode()
    pairs = (
        ('import epoch229_98977566_registration as trace229_98977566\n',
         'import epoch229_98977565_registration as token229_98977565\n'
         'import foundation_229_98977565_token_trial_cadence as token229_binding\n'),
        ("cfg['diagnostic_replays'] += trace229_98977566.configuration()\n",
         "cfg['diagnostic_replays'] += token229_98977565.configuration()\n"),
        ('and not trace229_98977566.owns(r)', ' and not token229_98977565.owns(r)'),
        ('            trace229_before = trace229_98977566.closed_reference()\n',
         '            token229_before = token229_98977565.closed_reference()\n'),
        ('                    or (trace229_before is None and trace229_98977566.await_closed_reference())\n',
         '                    or (token229_before is None and token229_98977565.await_closed_reference())\n'),
    )
    for before, added in pairs:
        text = replace_once(text, before, before + added)
    fleet_switch = (
        '    token_release = token229_binding.cycle_release()\n'
        '    assert publication_handoff.checked_image(token_release["previous_fleet"]) == str(fleet_image)\n'
        '    fleet_image = Path(publication_handoff.checked_image(token_release["fleet"]))\n'
        '    token_closed = token229_98977565.register(plan)\n'
        '    token_launch, _ = token229_98977565.registration()\n'
        '    if token_launch is not None:\n'
        '        cohort += "-epoch229-98977565-" + (token_closed or token_launch)["sha256"]\n'
    )
    marker = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    text = replace_once(text, marker, fleet_switch + marker)
    text = replace_once(text, repr(str(predecessor_entry)) + ',\n           "--run-native-binding"',
                        repr(str(BINDING)) + ',\n           "--run-native-binding"')
    compile(text, 'epoch229-token-trial-cadence', 'exec')
    return text


def main():
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(dest='action', required=True)
    tools = actions.add_parser('tools')
    tools.add_argument('donor_fixture', type=Path)
    tools.add_argument('output', type=Path)
    cycle = actions.add_parser('cycle')
    cycle.add_argument('predecessor', type=Path)
    cycle.add_argument('predecessor_sha256')
    cycle.add_argument('predecessor_entry', type=Path)
    cycle.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.action == 'tools':
        prepare(args.donor_fixture, args.output)
    else:
        write(args.output, render_cycle(args.predecessor.read_bytes(), args.predecessor_sha256, args.predecessor_entry))


if __name__ == '__main__':
    main()
