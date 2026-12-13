"""Exact immutable source, compiler and evidence contracts. No import-time host inspection."""
from hashlib import sha1, sha256
from pathlib import Path
import json
import os
import re
import stat
import subprocess
import tomllib

if not __debug__:
    raise RuntimeError("Assertions required")

V = Path('/var/lib/jetstreamer')
REPO = Path('/home/ubuntu/workspace/jetstreamer')
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
SERIES = '230-99695961-matrix-v1059-dec13-v1'
ROOT = V/('horizon'+SERIES)
CONTROL = ROOT/'controls'
LOCK = V/'horizon-seven-publication-controller-v222/cycle.lock'
BASE = 'ad88137b4b4b3e7700154a1fa7d769b46e44fbe5'
REVIEW = 'a58b6e326b78389ba0fe2e0d3027878ee40e1f77'
ORIGINAL = '46b4b4ad551b9f7866a8aa6fb8569dc9e9917908'
VENDORED = 'f5046001f7cb3edef23b2d27ba643a92702f1a9f'
ROLES = ('original', 'vendored-control', 'existing-rule-test')
REVS = dict(zip(ROLES, (ORIGINAL,VENDORED,VENDORED)))
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/'
OPS = SOURCE+'epoch230_99695961_matrix_v1059/'
EXPECTED_CATALOG='91dd8b5d8e21d5b9797b52b38a1a66ab227225e343c8c182736f803e3e65febd'
REVIEW_DIR = SOURCE+'epoch230_99695961_native_review/'
CARGO_DIR = 'historical-runtime/v1_6_20'
WANTED = ('.cargo/config.toml',CARGO_DIR,'historical-runtime/fixtures','historical-runtime/protocol-schema')
TEST = CARGO_DIR+'/worker/tests/epoch230_99695961.rs'
TEMPLATE = '0d7d3c3848e81a7f75bd6d2da8d0b07d43ba3375a379f8eac40fabd6183c54b2'
RECIPE = '5efccf385c0d8384c1e8e9f874afb7219f2f403d287c9429ed323dfbafe37065'
RUST = 'rustc 1.51.0 (2fd73fabe 2021-03-23)'
TC = Path('/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin')
SEALER = V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_HASH = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
CPUS = [12,13,14,15]
PHYSICAL = set(CPUS+[c+64 for c in CPUS])
MASK = '12-15'
RAM = 24<<30
WORK = 20<<30
DISK = 128<<20
LIMIT = 1200
CUSTODY = 180
POLICY = dict(publication_authorized=False, replay_admitted=False, repair_approved=False,
              historical_cause_proven=False, production_artifacts_retained=False,
              remote_mutations=False, r2_mutations=False)


def encode(o):
    return (json.dumps(o,sort_keys=True,indent=2)+'\n').encode()


def digest(data):
    return sha256(data).hexdigest()


def fixed(name,n=64):
    assert isinstance(name,str) and re.fullmatch('[0-9a-f]{'+str(n)+'}',name) and int(name,16)
    return name


def pin(p,sha):
    return dict(path=str(p),sha256=fixed(sha))


def unit(role):
    assert role in ROLES
    return 'qa-foundation-'+SERIES+'-'+role+'.service'


def state(role):
    assert role in ROLES
    return ROOT/role


def window(deadline, now):
    assert deadline-1800 <= now < deadline-LIMIT-CUSTODY, 'Require a fresh compatible cut and more than 1,380 s remaining'


def git(*args, raw=None, repo=REPO, env=None):
    return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects',
        '-c','safe.directory='+str(repo),'-C',str(repo),*args], input=raw, timeout=30, env=env)


def sources(revision, reader=git):
    """Hash only the four explicit worker source roots. Never inspect the working tree."""
    assert revision in (ORIGINAL,VENDORED)
    rows=[]
    for row in reader('ls-tree','-rz',revision,'--',*WANTED).rstrip(b'\0').split(b'\0'):
        header,p=row.decode().split('\t')
        mode,kind,oid=header.split()
        assert mode in ('100644','100755') and kind=='blob'
        assert not Path(p).is_absolute() and '..' not in Path(p).parts and p!=TEST
        assert any(p==base or p.startswith(base+'/') for base in WANTED)
        rows.append(dict(file=p,git=fixed(oid,40),mode=mode))
    assert len(rows)==len({x['file'] for x in rows})==(173 if revision==ORIGINAL else 291)
    for i in range(0,len(rows),16):
        group=rows[i:i+16]
        raw=reader('cat-file','--batch',raw=''.join(x['git']+'\n' for x in group).encode())
        pos=0
        for item in group:
            j=raw.index(b'\n',pos)
            oid,kind,size=raw[pos:j].split()
            assert oid.decode()==item['git'] and kind==b'blob' and size.isdigit()
            data=raw[j+1:j+1+int(size)]
            assert len(data)==int(size) and sha1(b'blob '+size+b'\0'+data,usedforsecurity=False).hexdigest()==item['git']
            pos=j+2+len(data)
            assert raw[pos-1:pos]==b'\n'
            item.update(bytes=len(data),sha256=digest(data))
        assert pos==len(raw)
    lock=reader('show',revision+':'+CARGO_DIR+'/Cargo.lock')
    urls={p['source'] for p in tomllib.loads(lock.decode())['package'] if p.get('source','').startswith('git+')}
    assert urls=={'git+https://github.com/solana-labs/solana.git?rev=77bdb45d4af61fc687161ec06cc0178ff79726d5#77bdb45d4af61fc687161ec06cc0178ff79726d5'}
    return rows


def scope(rows):
    return dict(files=len(rows),bytes=sum(r['bytes'] for r in rows),sha256=digest(encode(rows)))


def catalog(recipe, template, tests, manifests):
    assert digest(recipe)==RECIPE and digest(template)==TEMPLATE
    donor=json.loads(template)
    plan=json.loads(recipe)['plan']
    assert not plan['native_executed'] and not plan['repair_approved'] and not plan['publication_authorized']
    assert tuple(x['role'] for x in plan['native_tests'])==ROLES
    assert RUST=='rustc '+plan['rustc'] and set(manifests)=={ORIGINAL,VENDORED}
    roles={}
    for record in plan['native_tests']:
        role=record['role']
        assert REVS[role]==record['revision'] and record['overlay']=={TEST:digest(tests)}
        assert record['cwd']==CARGO_DIR+'/' and len(set(record['tests']))==len(record['tests'])==5
        features=['--features','epoch230-called-program-demotion'] if role==ROLES[2] else []
        assert record['argv']==[str(TC/'cargo'),'test','--locked','--offline','--release',
            '--no-default-features','--jobs','2','-p','jetstreamer-historical-worker-v1-6-20',
            '--test','epoch230_99695961',*features,'--','--test-threads=1','--show-output']
        assert record['expected_synthetic_writes']==(9 if features else 10)
        roles[role]=dict(record,unit=unit(role),source_manifest=scope(manifests[record['revision']]))
    return dict(schema='foundation-e230-native-matrix-v1',review=REVIEW,recipe_sha256=RECIPE,roles=roles,
                toolchain=donor['toolchain'],environment=donor['environment'],donor_template_sha256=TEMPLATE,
                cpus=CPUS,siblings=sorted(PHYSICAL-set(CPUS)),memory_max=RAM,swap=0,
                work_tmpfs_included=WORK,maximum_seconds=LIMIT,evidence=DISK,**POLICY)


def tools(catalogue):
    assert set(catalogue['toolchain'])=={'cargo','rustc','rustdoc'}
    for name, expected in catalogue['toolchain'].items():
        path=TC/name
        st=path.lstat()
        assert stat.S_ISREG(st.st_mode) and str(path)==expected['path'] and st.st_size==expected['bytes']
        with path.open('rb') as f:
            assert __import__('hashlib').file_digest(f,'sha256').hexdigest()==expected['sha256']
        assert st.st_ctime_ns==path.lstat().st_ctime_ns


def publication(revision, files, reader=git):
    tip=fixed(reader('rev-parse','origin/account-updates').decode().strip(),40)
    fixed(revision,40)
    for rev in (BASE,REVIEW,ORIGINAL,VENDORED):
        reader('merge-base','--is-ancestor',rev,revision)
    reader('merge-base','--is-ancestor',revision,tip)
    for path,sha in files.items():
        assert path.startswith(SOURCE) and '..' not in Path(path).parts
        for rev in (revision,tip):
            assert digest(reader('show',rev+':'+path))==sha,path
    assert reader('rev-parse','origin/account-updates').decode().strip()==tip
    return tip


def manifest(handle):
    doc=handle(CONTROL/'catalog.json')
    assert digest(encode(doc))==EXPECTED_CATALOG
    return doc


def envelope(control, io, binding_ref=None, *, owner=False):
    """Check Rust-sealed names, modes and hashes again at every boundary."""
    assert control==CONTROL
    seal_ref=io['ref'](CONTROL/'deployment-seal-receipt.json')
    seal=io['read'](seal_ref)
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert seal['sealer_sha256']==SEALER_HASH and seal['destination']==str(CONTROL)
    assert all(seal[k] is False for k in ('replay_launch_authorized','publication_authorized','remote_mutations','r2_mutations'))
    ref=io['ref'](CONTROL/'binding.json')
    if binding_ref is not None:
        assert ref==binding_ref
    binding=io['read'](ref)
    assert binding['schema']=='foundation-e230-matrix-binding-v1' and binding['catalog']==EXPECTED_CATALOG
    assert binding['policy']==POLICY
    members={row['name']:row for row in seal['members']}
    wanted=dict(binding['members'],**{'binding.json':ref['sha256']})
    assert len(members)==len(seal['members'])==len(wanted)
    assert {p.name for p in CONTROL.iterdir()}==set(members)|{'deployment-seal-receipt.json','SHA256SUMS'}
    for name,sha in wanted.items():
        item=members[name]
        assert item['name']==Path(name).name and item['sha256']==sha and item['mode']=='0444'
        s=io['identity'](CONTROL/name)
        assert (s['uid'],s['gid'],s['mode'],s['size'])==(0,0,0o444,item['bytes'])
        assert io['ref'](CONTROL/name)['sha256']==sha
    if owner:
        publication(binding['operator_revision'],binding['source_files'])
    return binding,ref,seal_ref
