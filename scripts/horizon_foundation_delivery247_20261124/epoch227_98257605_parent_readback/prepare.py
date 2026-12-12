"""Materialize a read-only acceptance checker for the completed parent compilation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

KIT = Path('/var/lib/jetstreamer/horizon227-98257605-parent-build-dec12-v1')
CONTROL = KIT / 'controls'
DEST = KIT / 'postexit-v2'
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained_source/checkpoint-names.txt'
ALIAS = 'jetstreamer-node/src/../../' + SOURCE
REV = 'd06ef4e717097a04cbe5f5d5d07ae8510510b52a'
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def original(name, expected):
    path = CONTROL / name
    assert digest(path) == expected
    return path.read_text()


def replace(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def render():
    checker = original('verify-drain.py', '54e6e78a4a7d77e7cf0184a5061f3b34e59d8a2b8865e4cab12caaf48b89ccf1')
    launcher = original('launch.py', '29eba53f80c03e269b5211fbfe8f93093222e0fcabcb255cac25c589852b782f')
    watches = original('source_watches.py', '39c70fef9a995cc0c791298f7acdd4a449d811a90a8428a134b1e3fa5831be08')
    watches = replace(watches, 'INCLUDE_ALIASES={', f'INCLUDE_ALIASES={{\n    {ALIAS!r}: {SOURCE!r},')
    launcher = launcher.split('\ndef main():')[0] + '\n'
    launcher = launcher.replace('Path(__file__).resolve().parent/', f'Path({str(CONTROL)!r})/')
    launcher = replace(launcher, "Path(__file__).resolve()==CONTROL/'launch.py'", f"Path(__file__).resolve()==Path({str(DEST/'admission_check.py')!r})")
    # An admission binds the native roster that was used at launch. Its code can
    # subsequently advance while Cargo is running. Revalidate every roster input
    # at the admitted revision, and every compiled parent input at the current tip.
    line = "    for name,digest in (native['source_hashes']|b['operator_sources']).items():assert hashlib.sha256(subprocess.check_output([*git,'show','origin/account-updates:'+name])).hexdigest()==digest,name"
    launcher = replace(launcher, line, """    assert REV == b['remote_tip_verified'] == ADMITTED_REV
    for revision, rows in [(REV, native['source_hashes']), ('origin/account-updates', b['operator_sources'])]:
        for name, digest in rows.items():
            assert hashlib.sha256(subprocess.check_output([*git, 'show', revision + ':' + name])).hexdigest() == digest, name
    parent = read(CONTROL / 'parent-sources.json')['parent_sources']
    assert M['C']['git_rows'](REPO, 'origin/account-updates', [r['file'] for r in parent]) == parent""").replace("def check():", f"ADMITTED_REV = {REV!r}\n\ndef check():")
    checker = replace(checker, 'HERE=Path(__file__).resolve().parent', f'HERE=Path({str(CONTROL)!r})\nPOSTEXIT=Path({str(DEST)!r})')
    checker = replace(checker, 'and HERE==CONTROL', 'and HERE==CONTROL and Path(__file__).resolve()==POSTEXIT/"verify-drain.py"')
    checker = replace(checker, "str(CONTROL/'launch.py')", "str(POSTEXIT/'admission_check.py')")
    checker = replace(checker, "str(CONTROL/'source_watches.py')", "str(POSTEXIT/'source_watches.py')")
    checker = replace(checker, '    result.update(watches)', """    result.update(watches)
    result['postexit_controls'] = {p.name: ref(p) for p in sorted(POSTEXIT.iterdir()) if p.is_file()}
    result['admitted_native_source_revision'] = REV""")
    return {'source_watches.py': watches, 'admission_check.py': launcher, 'verify-drain.py': checker}


def main(stage):
    assert os.geteuid()==0 and __debug__ and not DEST.exists()
    checkout = Path(json.loads((CONTROL/'runtime-settings.json').read_bytes())['checkout'])
    leaf = checkout/SOURCE
    source_text = (checkout/'jetstreamer-node/src/epoch227_checkpoint.rs').read_text()
    assert 'include_str!("../../' + SOURCE + '")' in source_text
    assert (checkout/ALIAS).resolve() == leaf == leaf.resolve()
    assert digest(KIT/'output/build.json') == '652b1db5a42fc31dc1992e1b54aa5f66de7c5e30fb71ecc11ca24b7fac5e39a5'
    files = render()
    stage.mkdir(mode=0o700)
    members = []
    for name, content in files.items():
        compile(content, name, 'exec')
        path = stage/name
        path.write_text(content)
        path.chmod(0o400)
        members.append(dict(name=name,source=str(path),sha256=digest(path),mode=0o444))
    plan = stage/'deployment-plan.json'
    plan.write_text(json.dumps(dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(DEST),members=members),sort_keys=True)+'\n')
    plan.chmod(0o400)
    assert digest(SEALER)==SEALER_SHA
    subprocess.run([SEALER,plan,'--plan-sha256',digest(plan),'--self-sha256',SEALER_SHA],check=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
