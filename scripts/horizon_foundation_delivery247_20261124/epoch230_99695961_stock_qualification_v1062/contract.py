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
SERIES = '230-99695961-stock-worker-v1062-dec13-v1'
ROOT = V/('horizon'+SERIES)
CONTROL = ROOT/'controls'
LOCK = V/'horizon-seven-publication-controller-v222/cycle.lock'
BASE = 'ad88137b4b4b3e7700154a1fa7d769b46e44fbe5'
REVIEW = 'a58b6e326b78389ba0fe2e0d3027878ee40e1f77'
ORIGINAL = '46b4b4ad551b9f7866a8aa6fb8569dc9e9917908'
VENDORED = 'f5046001f7cb3edef23b2d27ba643a92702f1a9f'
CANONICAL='448a0bf658bc45f62d23f44936e4e01842f0cab3'
BUILD='36073ba2491a2c64700d593f46730076afcd2b68'
RESTORED='8a51b6abcd6c0a8ebee1e4671294ca813803f445'
BACKEND='solana-v1.6.20-e230-99695961-observe-stock-v1'
WORKER='jetstreamer-historical-worker-v1-6-20'
OLD_WORKER='f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c'
ROLES=('worker',)
REVS={'worker':BUILD}
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/'
OPS = SOURCE+'epoch230_99695961_stock_qualification_v1062/'
EXPECTED_CATALOG='43dcc4972b6ad745dcb5dab3bc6baa361fed4420c24d76d16a38541ad373eb17'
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
RAM = (24<<30)+(256<<20)
SERVICE_RAM = 24<<30
MAX_WORKER = 32<<20
WORK = 20<<30
DISK = 128<<20
LIMIT = 1440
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
    assert deadline-1800 <= now < deadline-LIMIT-CUSTODY, 'Require a fresh compatible cut and more than 1,620 s remaining'


def git(*args, raw=None, repo=REPO, env=None):
    return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects',
        '-c','safe.directory='+str(repo),'-C',str(repo),*args], input=raw, timeout=30, env=env)


def sources(revision, reader=git):
    """Hash only the four explicit worker source roots. Never inspect the working tree."""
    assert revision==BUILD
    rows=[]
    for row in reader('ls-tree','-rz',revision,'--',*WANTED).rstrip(b'\0').split(b'\0'):
        header,p=row.decode().split('\t')
        mode,kind,oid=header.split()
        assert mode in ('100644','100755') and kind=='blob'
        assert not Path(p).is_absolute() and '..' not in Path(p).parts and p!=TEST
        assert any(p==base or p.startswith(base+'/') for base in WANTED)
        rows.append(dict(file=p,git=fixed(oid,40),mode=mode))
    assert len(rows)==len({x['file'] for x in rows})==175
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
    for rev in (BASE,REVIEW,ORIGINAL,VENDORED,CANONICAL,BUILD,RESTORED):
        reader('merge-base','--is-ancestor',rev,revision)
    reader('merge-base','--is-ancestor',revision,tip)
    bridge(tip,reader)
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
    assert binding['schema']=='foundation-e230-stock-worker-binding-v1' and binding['catalog']==EXPECTED_CATALOG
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


def bridge(tip,reader):
    """BUILD is the stock parent with exactly nine edits. RESTORED adds literal copies only."""
    fixed(tip,40)
    assert reader('rev-list','--parents','-n','1',BUILD).decode().split()==[BUILD,ORIGINAL]
    assert reader('rev-list','--parents','-n','1',RESTORED).decode().split()==[RESTORED,CANONICAL,BUILD]
    reader('merge-base','--is-ancestor',RESTORED,tip)
    recipe=reader('show',REVIEW+':'+REVIEW_DIR+'recipe.json')
    assert digest(recipe)==RECIPE
    expected=json.loads(recipe)['plan']['stock_observation']['changes']
    def diff(a,b):
        return set(reader('diff','--no-renames','--name-only','-z',a,b,'--').decode().strip('\0').split('\0'))
    assert len(expected)==9 and diff(ORIGINAL,BUILD)==expected.keys()
    aliases={k:OPS+'compiled/'+k for k in expected}
    assert diff(CANONICAL,RESTORED)==set(aliases.values())
    for path,alias in aliases.items():
        data=reader('show',BUILD+':'+path)
        assert digest(data)==expected[path]
        assert data==reader('show',RESTORED+':'+alias)==reader('show',tip+':'+alias)
    assert not reader('diff','--name-only','--no-renames',CANONICAL,tip,'--',*aliases)
    return expected


UNIT_TESTS=['tests::handshake_is_explicitly_unqualified_candidate',
            'tests::stateful_requests_require_matching_hello',
            'tests::snapshot_export_fails_closed_as_unsupported',
            'runtime::tests::candidate_range_is_closed_at_both_ends',
            'runtime::tests::v1_6_status_changes_normalize_without_changing_existing_wire_values',
            'runtime::tests::write_read_conflict_ends_the_current_execution_wave',
            'runtime::tests::duplicate_writable_key_inside_one_transaction_is_not_an_attribution_conflict',
            'runtime::tests::entry_with_shared_writable_payer_emits_ordered_attributed_writes',
            'runtime::tests::independent_transactions_share_one_attributed_execution_wave',
            'runtime::tests::late_batch_validation_failure_leaves_bank_entirely_unmodified',
            'runtime::tests::valid_batch_commits_and_reports_entries_in_wire_order',
            'runtime::tests::incomplete_checkpoint_does_not_freeze_or_poison_replay',
            'runtime::tests::completed_slots_are_squashed_without_losing_state_or_writes']
STDIO='worker_remains_alive_across_framed_requests'
PROBE=CARGO_DIR+'/worker/tests/observation_stdio.rs'


def stdio(source):
    """Keep the complete stock protocol test. Its executable and identity must be the retained diagnostic."""
    before=source.index(b'    let mut executable = std::env::current_exe()?;')
    after=source.index(b'    let mut child = Command::new(&executable)')
    assert source.count(b'"solana-v1.6.20"')==1
    named=b'    let executable = std::path::Path::new("/work/retained/'+WORKER.encode()+b'");\n'
    return (source[:before]+named+source[after:]).replace(b'"solana-v1.6.20"',b'"'+BACKEND.encode()+b'"')


def catalog(recipe,template,tests,probe,files):
    assert digest(recipe)==RECIPE and digest(template)==TEMPLATE
    donor=json.loads(template)
    plan=json.loads(recipe)['plan']
    baseline=plan['native_tests'][0]
    assert RUST=='rustc '+plan['rustc'] and baseline['role']=='original'
    assert baseline['overlay']=={TEST:digest(tests)}
    assert len(files)==175 and len(UNIT_TESTS)==len(set(UNIT_TESTS))==13
    base=['--locked','--offline','--release','--no-default-features','--jobs','2','-p',WORKER]
    binary=['--bin',WORKER]
    cargo=str(TC/'cargo')
    commands=[[cargo,'build',*base,*binary]]
    commands.extend([cargo,'test',*base,*binary,n,'--','--exact','--test-threads=1'] for n in UNIT_TESTS)
    commands.append(baseline['argv'])
    commands.append([cargo,'test',*base,'--test','observation_stdio',STDIO,'--','--exact','--test-threads=1'])
    record=dict(revision=BUILD,stock=ORIGINAL,restored=RESTORED,backend=BACKEND,features=[],
        unit=unit('worker'),argv=commands,cwd=CARGO_DIR,source_manifest=scope(files),
        tests=[*UNIT_TESTS,*baseline['tests'],STDIO],test_only={TEST:digest(tests),PROBE:digest(probe)})
    assert len(record['tests'])==len(set(record['tests']))==19 and len(commands)==16
    return dict(schema='foundation-e230-stock-worker-catalog-v1',review=REVIEW,recipe_sha256=RECIPE,
        roles={'worker':record},toolchain=donor['toolchain'],environment=donor['environment'],
        donor_template_sha256=TEMPLATE,cpus=CPUS,siblings=sorted(PHYSICAL-set(CPUS)),
        memory_max=SERVICE_RAM,additional_controller=RAM-SERVICE_RAM,swap=0,
        work_tmpfs_included=WORK,maximum_seconds=LIMIT,evidence=DISK,**POLICY)
