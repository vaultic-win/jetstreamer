"""Repeat the sealed E227 post-exit checks with only the two original Rust path spellings."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

KIT = Path('/var/lib/jetstreamer/horizon227-98265248-parent-build-dec12-v1')
CONTROL = KIT / 'controls'
DEST = KIT / 'postexit-v2'
REFUSAL = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-parent-source-refusal-v1025-dec13-v1.json')
REFUSAL_SHA = '928b40ac7c16d24202d49cbdc6e5edfb1fd5110c6e4673aa604643214aaa270d'
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
BASE = 'scripts/horizon_foundation_delivery247_20261124/'
NAMES = {BASE + 'epoch227_98257605_retained_source/checkpoint-names.txt':
         'a2388200be8291338e3444f3a9aab3bfb20d74c5ca133b0597fad85a6d7834d8',
         BASE + 'epoch227_98265248_source/checkpoint-names-retained.txt':
         'c6f10d1e536a1b91ac71c29de2077037fa3a769a0ce190ca134cd681ca90a3e8'}
ALIASES = {'jetstreamer-node/src/../../' + name: name for name in NAMES}
DEPFILE = '0fe8b4c60b831007dc78b3cddc9b5857e1f0f51a8f029fbc5762b74aad9a6e6f'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def original(name, expected):
    path = CONTROL / name
    assert path.resolve() == path and path.stat().st_uid == 0 and not path.stat().st_mode & 0o222
    assert digest(path) == expected
    return path.read_text()


def replace(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def evidence():
    assert digest(REFUSAL) == REFUSAL_SHA
    e = json.loads(REFUSAL.read_bytes())
    assert e['invocation_id'] == 'd140ac42ec314e6aa6f29bece376fea4'
    assert e['depfile_sha256'] == DEPFILE and e['verified_drain_issued'] is False
    for field in ('original_check', 'original_source_watches', 'build', 'launch', 'admission', 'manifest'):
        r = e[field]
        assert digest(Path(r['path'])) == r['sha256']
    checkout = Path(json.loads((CONTROL/'runtime-settings.json').read_bytes())['checkout'])
    rows = {r['file']: r['sha256'] for r in json.loads((CONTROL/'parent-sources.json').read_bytes())['parent_sources']}
    assert e['undeclared_spellings'] == [[str(checkout / a), n, NAMES[n]] for a,n in ALIASES.items()]
    source = checkout / 'jetstreamer-node/src/epoch227_checkpoint.rs'
    assert digest(source) == rows[str(source.relative_to(checkout))]
    for a, n in ALIASES.items():
        leaf = checkout / n
        assert source.read_text().count('include_str!("../../' + n + '")') == 1
        assert (checkout/a).resolve(strict=True) == leaf == leaf.resolve(strict=True)
        assert (checkout/a).samefile(leaf) and digest(leaf) == NAMES[n] == rows[n]
        raw = subprocess.check_output(['git','-c','safe.directory='+str(checkout),'-C',str(checkout),
                                       'show',e['source_revision']+':'+n])
        assert raw == leaf.read_bytes()
    return e


def render():
    checker = original('verify-drain.py', '6ae6160437237e0c70426185813204a5398b15824db6be5530fe766d0e3bbb07')
    watches = original('source_watches.py', '5f158188687b3b03efa8806bc9ccda700b75c7dc4cee8ca577e258b7e9c942d0')
    watches = replace(watches, 'INCLUDE_ALIASES={', 'INCLUDE_ALIASES={\n    **' + repr(ALIASES) + ',')
    checker = replace(checker,'HERE=Path(__file__).resolve().parent',
                      f'HERE=Path({str(CONTROL)!r})\nPOSTEXIT=Path({str(DEST)!r})')
    checker = replace(checker, 'and HERE==CONTROL', 'and HERE==CONTROL and Path(__file__).resolve()==POSTEXIT/"verify-drain.py"')
    checker = replace(checker, "str(CONTROL/'source_watches.py')", "str(POSTEXIT/'source_watches.py')")
    checker = replace(checker, '        observed=watches', f"""        refusal_ref=ref(Path({str(REFUSAL)!r}))
        assert refusal_ref['sha256']=={REFUSAL_SHA!r}
        failed=bound(refusal_ref)
        assert failed['invocation_id']==iid and failed['boot']==boot and failed['extent']==before
        assert failed['pid1_success']==success[0]['__CURSOR'] and failed['source_revision']==REV
        assert failed['launch']==launch_ref and failed['build']==build_ref and failed['admission']==a_ref
        assert failed['original_check']==ref(CONTROL/'verify-drain.py')
        assert failed['original_source_watches']==ref(CONTROL/'source_watches.py')
        assert failed['manifest']==a['source_manifest']
        assert hashlib.sha256(depfile).hexdigest()==failed['depfile_sha256']=={DEPFILE!r}
        aliases={ALIASES!r}
        spellings=shlex.split(depfile.decode().split(': ',1)[1])
        for alias,canonical in aliases.items():
            assert spellings.count(str(TREE/alias))==1 and str(TREE/canonical) not in spellings
            assert (TREE/alias).resolve(strict=True)==TREE/canonical and (TREE/alias).samefile(TREE/canonical)
            assert watches['native_registered_checkout_inputs'][canonical]=={NAMES!r}[canonical]
        seal=ref(POSTEXIT/'deployment-seal-receipt.json')
        body=bound(seal)
        assert body['destination']==str(POSTEXIT) and body['sealer_sha256']=={SEALER_SHA!r}
        assert len(body['members'])==2 and {{m['name'] for m in body['members']}}=={{'source_watches.py','verify-drain.py'}}
        for m in body['members']:assert ref(POSTEXIT/m['name'])['sha256']==m['sha256']
        observed=watches""")
    checker = replace(checker, "    result.update(watches)", """    result.update(watches)
    result['depfile_spelling_reconciliation']=dict(refusal=refusal_ref,seal=seal,aliases=aliases)""")
    return {'source_watches.py': watches, 'verify-drain.py': checker}


def save(path, content):
    with path.open('xb') as out:
        os.fchmod(out.fileno(), 0o400)
        out.write(content)
        out.flush()
        os.fsync(out.fileno())


def main(stage):
    assert os.geteuid() == 0 and __debug__ and not DEST.exists()
    assert stage.is_absolute() and stage.resolve() == stage and not (KIT/'verified-drain.json').exists()
    evidence()
    files = render()
    stage.mkdir(mode=0o700)
    members = []
    for name, content in files.items():
        compile(content, name, 'exec')
        path = stage / name
        save(path,content.encode())
        members.append(dict(name=name,source=str(path),sha256=digest(path),mode=0o444))
    plan = stage/'deployment-plan.json'
    save(plan,(json.dumps(dict(schema='jetstreamer-sealed-deployment-plan-v1',
                              destination=str(DEST),members=members), sort_keys=True)+'\n').encode())
    assert digest(SEALER)==SEALER_SHA
    print(json.dumps(dict(plan=str(plan),sha256=digest(plan),members=members)))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
