"""Compare local candidate Git bytes with five recorded incumbent verifier handoffs."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
BASE = Path('/var/lib/jetstreamer')
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
BASELINE = '1a77dc4fe8e8cf9d1e69c05ca74739a4952b9d65'
PROOFS = {
    212: (AUDIT/'unused-212-91671049-verifier-to266-dec12-v1/266/installed.json',
          '5c9300fa84e8fff4db021ecfee200faf2c81c61d86dffec2de99fd543c800e11'),
    227: (BASE/'horizon227-98257605-private-verification-v1/installation.json',
          'efc206b361352e9f680a3e1762d8e9d52953d48ec9b19e1f22dd637fdfe13864'),
    230: (BASE/'horizon230-99689371-retained-private-verification-v2/installation.json',
          '5bd799adbbfc9a6c0755e9f53903705a2db2bfd2a4b071730d80c3775910a66a'),
    231: (AUDIT/'unused-231-99950049-verifier-transition-dec12-v1/266/installed.json',
          '87ddb431e69d78f55f5977652a58c352bac3d6116b226366921edd29104b6291'),
    266: (BASE/'horizon266-115155416-retained-private-verification-v1/installation.json',
          '0fbaf8cf28a1afa0f39b65a33caab4bd07ac9f2227f1b9348f2ae8b75e3731b6'),
}


def git(*args, data=None):
    return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],input=data)


def read(ref, raw=False):
    p = Path(ref['path'])
    assert p.resolve(strict=True) == p and (p.is_relative_to(BASE) or p.is_relative_to(AUDIT))
    assert p.stat().st_size < 16 << 20 and p.suffix == ('.py' if raw else '.json')
    data = p.read_bytes()
    assert hashlib.sha256(data).hexdigest() == ref['sha256'],p
    return data if raw else json.loads(data)


def hashes(revision,names):
    names = sorted(names)
    query = ''.join(revision+':'+name+'\n' for name in names).encode()
    raw = git('cat-file','--batch',data=query)
    offset,result = 0,{}
    for name in names:
        end = raw.index(b'\n',offset)
        header = raw[offset:end].split()
        assert len(header)==3 and header[1]==b'blob',name
        stop = end+1+int(header[2])
        assert raw[stop:stop+1]==b'\n'
        result[name] = hashlib.sha256(raw[end+1:stop]).hexdigest()
        offset = stop+1
    assert offset==len(raw)
    return result


def review(revision):
    assert re.fullmatch('[0-9a-f]{40}',revision)
    git('merge-base','--is-ancestor',BASELINE,revision)
    result,expected = {},{}
    for epoch,(path,digest) in PROOFS.items():
        recorded = dict(path=str(path),sha256=digest)
        proof = read(recorded)
        installation = proof['installation'] if epoch in (212,231) else recorded
        inst = read(installation)
        refs = inst['scopes'] if epoch==227 else {'full_and_strict':inst['scope']}
        scopes = {k:read(v) for k,v in refs.items()}
        scope = next(iter(scopes.values()))
        actor_source = scope['actor_source']
        actor_data = read(scope['actor'],raw=True)
        for other in scopes.values():
            assert other['actor']['sha256']==scope['actor']['sha256'] and other['actor_source']==actor_source
            assert read(other['actor'],raw=True)==actor_data
        release = scope['verification_release' if epoch==227 else 'roster_release']
        builds = read(release)['accepted_controls' if epoch==227 else 'native_builds']
        by_kind = {('native' if k=='roster' else k):read(v) for k,v in builds.items()}
        for artifact in by_kind.values():
            assert artifact['tests_passed'] and artifact['publication_authorized'] is False
            assert artifact['source_revision']=='858a99b973d3084c4d18d2eef6c37423a328cae6'
            for name,sha in artifact['source_hashes'].items():
                assert expected.setdefault(name,sha)==sha
        if epoch == 230:
            runtime = BASE/'horizon230-99689371-retained-disk-dec12-v2'
            watcher = read(dict(path=str(runtime/'terminal-watcher.json'),
                           sha256='ec298410dbd7e44c22e4febc38f64f5d68b43ebc57beba00db624531f2d81c9d'))
            assert watcher['private_verification_installed'] == recorded
            assert watcher['artifact'] == by_kind['collector']['artifact']
            assert watcher['registration'] == dict(path=str(runtime/'cadence-registration.json'),
                sha256='7ed870e02a21cdd347cdb44da9422f9d09f0d6676aad7e2a561cebcb3120a6b3')
            reg = read(watcher['registration'])
            assert reg['invocation_id']=='721f54b9866d4322bd4a0555b10ba887'
            assert reg['unit']==scope['producer'] and reg['profile']==scope['guarded_replay_profile']
            assert scope['verification_roster']==builds['roster']
        selected = {actor_source}
        if epoch==227:
            for b in by_kind.values(): selected.update(b['source_hashes'])
        elif epoch==231:
            selected.update(by_kind['collector']['source_hashes'])
        else:
            semantic = next(n for n in ast.parse(actor_data).body if isinstance(n,ast.FunctionDef) and n.name=='semantic')
            loop = next(n for n in semantic.body if isinstance(n,ast.For))
            selected.update(ast.literal_eval(loop.iter))
        assert selected <= expected.keys()
        assert expected[actor_source] == scope['actor']['sha256']
        result[epoch]=dict(evidence=recorded,installation=installation,scopes=refs,donor_release=release,
                           actor=scope['actor'],source=actor_source,accepted_controls=builds,
                           phases=sorted(scopes),selected=sorted(selected))
    assert len(expected)==804
    assert hashes(BASELINE,expected)==expected
    candidate = hashes(revision,expected)
    changes = {name for name,sha in candidate.items() if expected[name]!=sha}
    for row in result.values():
        selected = set(row.pop('selected'))
        row['control_tip_checks']=len(selected)
        row['incompatible']=sorted(changes & selected)
    reader_pin=dict(path=str(BASE/'horizon296-current-reader-build-v1/output/build.json'),
                    sha256='54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff')
    reader=read(reader_pin)
    scope=read(dict(path=str(AUDIT/'296-reader-post-resume-comparison.json'),
                    sha256='94882ecf9c50b475b609983f9d8a529d9540fd931678ea6cd30cf983c6e28eb5'))
    assert reader['revision']==scope['reader']
    changed_reader_paths=git('diff','--name-only',reader['revision'],revision,'--',*scope['compared_paths']).decode().splitlines()
    src=reader['compiled_sources']
    blob_changes=[n for n,h in hashes(revision,src).items() if h!=src[n]]
    return dict(baseline=BASELINE,revision=revision,donor_compiled_sources=len(expected),
                changed_donor_sources=sorted(changes),incumbents=result,reader_build=reader_pin,
                reader_source_count=len(src),changed_reader_blobs=blob_changes,
                changed_reader_scope_paths=changed_reader_paths,current_lifecycle_observed=False,
                host_admission_issued=False,publication_authorized=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revision')
    print(json.dumps(review(parser.parse_args().revision),sort_keys=True,indent=2))
