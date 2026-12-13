"""The stock diagnostic pair. No cache, registry, or process is opened on import."""
from pathlib import Path
import hashlib,json,os,re,runpy,tomllib

if not __debug__:
    raise RuntimeError("Assertions required")
HERE=Path(__file__).resolve().parent
SOURCE='scripts/horizon_foundation_delivery247_20261124/'
PREFIX=SOURCE+'epoch230_99695961_stock_parent_v1062/'
SIBLING='epoch230_99695961_stock_qualification_v1062'
WORKER_REV='6ef77c02ff404827f2d0388f4559da5c75be5e0e'
SERIES='230-99695961-stock-parent-v1062-dec13-v1'
V=Path('/var/lib/jetstreamer')
ROOT=V/('horizon'+SERIES)
CONTROL=ROOT/'controls'
B=Path('/home/ubuntu/.jetstreamer-private')
Y=B/'foundation230-stock-build-v1062-dec13'
OLD=HERE if HERE==CONTROL else HERE.with_name(SIBLING)
W=runpy.run_path(str(OLD/('worker_contract.py' if OLD==HERE else 'contract.py')))
for name in ('digest','encode','scope','fixed','pin','git','bridge','publication','BASE','REVIEW','CANONICAL',
             'BUILD','ORIGINAL','BACKEND','POLICY','SEALER','SEALER_HASH','LOCK','PHYSICAL','CPUS','MASK','AUDIT'):
    globals()[name]=W[name]
WORKER_CONTROL=W['CONTROL']
ACCEPTANCE=W['state']('worker')/'accepted.json'
TREE='eff2aa710498b77a2675b7970292ae9aa4211f46'
CARGO='4729894ba631c6e5f63b0a1d27be06de0f9a80b9db79b735754c1d313870ac67'
REGISTRY='7b617e7e1e45cf6bafdc84edbd0f303cae694a94cbf2bf95f8fda0ed95d0f20b'
CHECKPOINTS='93d4bcc6e50cdde18e8d8c480ea5348f8e0dc929f69b013b1de416c254f46efd'
E212='89305db4e623f59ff10c3357381b0e8b92cb9af6a01d1e3cc4818f2d055f3cd8'
E231=SOURCE+'epoch231_retained99958116_parent_retry_v2/'
TC=Path('/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin')
PACKAGE='path+'+(Y/'jetstreamer-node').as_uri()+'#0.8.1'
OLD_CUSTODY=pin(V/'horizon231-99958116-parent-cargo-clone-dec13-v2/custody.json',
    'f65b3bfc04a174affd7a3a10a5c9be46836f86a9088206b33776b1b41881039e')
SEED=V/'horizon231-99958116-parent-cargo-clone-dec12-v1/target.raw'
SEED_SHA='8e4d8e191f8f07dbc4c42251f706b08cccca8c5812f6e25808e00a07cba7150e'
SEED_UUID='78c3d779-e1af-4344-90be-2b63bcb359a9'
PRODUCTS='e4876ff3d8d04a898f7d8e5e67a3eda87e5afb5cf831dd4a6ad738d675e6c789'
IMAGE=ROOT/'clone'/'volume'/'target.raw'
IMAGE_UUID='618cbfc4-06e4-4250-8e76-6fbc501c2d1d'
G=1<<30
M=1<<20
SEED_FIELDS=dict(path=str(SEED),device=66305,inode=75578728,mode=0o100600,uid=0,gid=0,links=1,
    bytes=12*G,allocated_bytes=5784829952,mtime_ns=1797098995606404793,ctime_ns=1797098995606404793)
ROLES=('clone','compiler','readback')
LIMITS={'clone':(1*G,12*G+256*M,360,90),'compiler':(28*G,12*G+256*M,1200,180),
        'readback':(1*G,256*M,180,90)}
TESTS=[
 'compatibility::tests::bounded_historical_envelopes_route_to_checkpoint_gated_exact_candidates',
 'compatibility::tests::descriptor_owns_bootstrap_and_worker_compatibility',
 *['early_snapshot_tests::'+s for s in (
    'focused_qualification_uses_only_the_post_bootstrap_span',
    'focused_qualification_rejects_a_tail_beyond_the_immediate_successor',
    'focused_qualification_requires_explicit_safe_inputs',
    'focused_qualification_filters_and_requires_canonical_checkpoints',
    'candidate_checkpoint_gate_excludes_the_bootstrap_slot',
    'snapshot_verifier_retains_the_checkpoint_mismatch_diagnostic',
    'stale_worker_digest_is_not_compatible_with_archive_provenance')],
 *['historical::tests::'+s for s in (
    'entry_batches_are_enabled_only_for_implemented_workers','entry_batch_response_is_validated_and_preserves_wire_order',
    'executable_digest_is_content_bound_and_detects_replacement','exact_worker_identity_is_accepted',
    'worker_profiles_are_not_interchangeable','any_worker_identity_mismatch_is_rejected')],
 *['historical_replay::tests::'+s for s in (
    'checkpoint_summary_records_write_count_without_retaining_writes',
    'entry_batches_stop_at_checkpoint_before_advancing_worker','entry_batches_bound_slot_span_and_payload_bytes',
    'carried_worker_requires_a_complete_nonregressing_checkpoint','evidence_without_live_writes_uses_terminal_cursor_for_empty_range',
    'evidence_requires_current_terminal_checkpoint_and_matching_cursor')]]
ERA='solana-v1.6.20-epochs-216-232-checkpoint-candidate'
EXPECTED='3e5d82fb1ec8f0a5d8010628b163b71d1e87cb9651ba96f396600178fc122b8e'


def unit(role):
    assert role in ROLES
    return 'qa-foundation-'+SERIES+'-'+role+'.service'


def state(role):
    assert role in ROLES
    return ROOT/role


def budget(role,allocated=0):
    ram,disk,seconds,extra=LIMITS[role]
    assert type(allocated) is int and (0<allocated<=12*G if role=='compiler' else allocated==0)
    def gate(deadline,now):
        assert deadline-1800<=now<deadline-seconds-extra,"inadequate room before the next observation"
    return dict(RAM=ram+256*M,SERVICE_RAM=ram,DISK=disk-allocated,LIMIT=seconds,CUSTODY=extra,window=gate)


def git_manifest(reader):
    assert reader('rev-parse',BUILD+'^{tree}').decode().strip()==TREE
    files=[]
    for line in reader('ls-tree','-rz',BUILD).decode().strip('\0').split('\0'):
        header,name=line.split('\t')
        mode,kind,oid=header.split()
        assert mode in ('100644','100755') and kind=='blob' and '..' not in Path(name).parts
        assert not name.startswith('/') and Path(name).as_posix()==name
        files.append(dict(file=name,mode=mode,git=fixed(oid,40)))
    assert len(files)==len({r['file'] for r in files})==2731
    for i in range(0,len(files),64):
        group=files[i:i+64]
        raw=reader('cat-file','--batch',raw=b''.join((r['git']+'\n').encode() for r in group))
        offset=0
        for row in group:
            stop=raw.index(b'\n',offset)
            oid,kind,count=raw[offset:stop].split()
            assert oid.decode()==row['git'] and kind==b'blob' and count.isdigit()
            payload=raw[stop+1:stop+1+int(count)]
            assert hashlib.sha1(b'blob '+count+b'\0'+payload,usedforsecurity=False).hexdigest()==row['git']
            offset=stop+2+int(count)
            assert raw[offset-1:offset]==b'\n' and len(payload)==int(count)
            row.update(bytes=len(payload),sha256=digest(payload))
        assert offset==len(raw)
    assert sum(x['bytes'] for x in files)==79505453
    return files


def packages(data):
    assert digest(data)==CARGO
    table={}
    for p in tomllib.loads(data.decode())['package']:
        if not p.get('source'):continue
        assert p['source']=='registry+https://github.com/rust-lang/crates.io-index'
        name=p['name']+'-'+p['version']+'.crate'
        assert name not in table
        table[name]=fixed(p['checksum'])
    assert len(table)==1171 and digest(encode(table))==REGISTRY
    return table


def catalogue(raw,files,names):
    assert digest(raw)==E212 and digest(names)==CHECKPOINTS
    t=json.loads(raw)
    assert t['resolved_features']==[]
    hashes=names.decode().splitlines()
    assert [int(s.split('-')[1]) for s in hashes]==[99665644,99673304,99681184,99689371,99698428]
    wrapper=t['link_wrapper']|dict(path=str(CONTROL/'parent-link.py'))
    env=t['environment']|dict(RUSTC_WRAPPER=wrapper['path'],GIT_CONFIG_COUNT='1',
        GIT_CONFIG_KEY_0='safe.directory',GIT_CONFIG_VALUE_0=str(Y),GIT_NO_REPLACE_OBJECTS='1')
    assert not any(k.startswith('JETSTREAMER_') for k in env)
    flags=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node',
           '--no-default-features','--message-format=json-render-diagnostics']
    build,test=(t['argv'][k] for k in ('release','test'))
    assert build==[str(TC/'cargo'),'build',*flags] and test==[str(TC/'cargo'),'test','--no-run',*flags]
    assert len(TESTS)==len(set(TESTS))==21
    return dict(schema='foundation-e230-stock-parent-v1',build=BUILD,tree=TREE,cwd=str(Y),package=PACKAGE,
        lock=CARGO,registry=REGISTRY,features=[],rust=t['toolchain'],static=t['static_rocksdb'],wrapper=wrapper,
        environment=env,argv=[build,test],tests=TESTS,backend=BACKEND,era=ERA,checkpoints=hashes,
        released_worker=str(ACCEPTANCE),original_parent=ORIGINAL,source=scope(files),reuse=OLD_CUSTODY,
        original_image=SEED_FIELDS,original_uuid=SEED_UUID,original_sha256=SEED_SHA,products=PRODUCTS,
        image=str(IMAGE),uuid=IMAGE_UUID,limits={k:list(v) for k,v in LIMITS.items()},extra_controller=256*M,
        units={r:unit(r) for r in ROLES},cpus=CPUS,siblings=[v+64 for v in CPUS],policy=POLICY)


def probes(recipe):
    root=Path('/tmp/e230-private/run')
    missing=root/recipe['checkpoints'][0]
    start=['230','/tmp']
    return [('help',['--help'],0,['--qualification-end-slot runs a focused qualification']),
        ('invalid-end',start+['--verify','--qualification-end-slot=bad'],2,['invalid --qualification-end-slot']),
        ('no-verify',start+['--qualification-end-slot=99698428'],2,['requires an explicit --verify']),
        ('bounded',['230',str(root),'--verify','--qualification-end-slot=99698428','--snapshot-archive='+str(missing),
            '--epoch-hashes='+str(CONTROL/'epoch-hashes.txt'),'--horizon-output='+str(root/'archive.jet'),
            '--replay-scratch='+str(root/'scratch')],1,
            ['focused qualification requested: epoch 230, bootstrap 99665644, replay 99665645..=99698428',ERA,'is candidate-only'])]


def proof(row,cmd,code,markers):
    assert row['argv']==cmd and type(row['exit_code']) is int and row['exit_code']==code
    body=row['stdout']+row['stderr']
    assert 0<len(body.encode())<=65536 and all(mark in body for mark in markers)
    return body


def results(catalog,runs,probes_run,harness,node):
    assert catalog['tests']==TESTS==list(dict.fromkeys(TESTS))
    assert set(runs)==set(TESTS)
    for test,record in runs.items():
        text=proof(record,[harness,test,'--exact','--test-threads=1'],0,['test '+test+' ... ok'])
        lines=text.splitlines()
        assert lines.count('running 1 test')==1
        assert [x for x in lines if x.startswith('test ') and not x.startswith('test result:')]==['test '+test+' ... ok']
        summary,=[x for x in lines if x.startswith('test result:')]
        assert summary.startswith('test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; ')
    assert len(probes_run)==4
    for name,argv,code,marks in probes(catalog):
        proof(probes_run[name],[node,*argv],code,marks)
    return True

WORKER_SHA='b3f36bee6682ef46123a25b877f92d3843b7bd6defe48d23290bcda9a4c531f4'
WORKER_BINDING=pin(WORKER_CONTROL/'binding.json','47f3eda8108434f4b43ebea254b2142203d44bdd18fda96b722a2b27fb43d6d0')
WORKER_SEAL=pin(WORKER_CONTROL/'deployment-seal-receipt.json','3480a26895c1cd327916297a9a8e50d27abb941a9d4883d4ead8fecb0fd6bec8')
WORKER_PLAN='27503e9539c7c30be7f3947bb408c7b5a7d0b0df85c4232393228b92a99ebca7'
PUBLISHED_WORKER='042614417c28fd9979acc6520c6b51a0973686a4'


def worker_kit(I):
    """Validate the real worker operator before executing any of its code."""
    kit=W['envelope'](WORKER_CONTROL,I,WORKER_BINDING,owner=True)
    binding,ref,sealed=kit
    assert ref==WORKER_BINDING and sealed==WORKER_SEAL
    assert I['read'](sealed)['plan_sha256']==WORKER_PLAN
    assert binding['members']['admit.py']==WORKER_SHA
    assert binding['operator_revision'] in (WORKER_REV,PUBLISHED_WORKER)
    assert binding['published_tip']==PUBLISHED_WORKER
    for name in ('contract.py','pricing.py','admit.py','evidence.py'):
        assert binding['members'][name]==digest(git('show',WORKER_REV+':'+W['OPS']+name))
    assert binding['catalog']==W['EXPECTED_CATALOG']
    return kit


TIMED=V/'horizon230-99695961-stock-window-v1063-dec13-v2'
CLOCK_FILES={'contract.py': 'f5305a24fa8cb0ae832858145fe649cbe9b793892453e2e9ce3c2002ecf332e8',
 'fit.py': '5f942e18bbc5256e866f3ee73d1767bb0eb02c0755906937a5ad234c86b0795a',
 'peer229.py': 'c8f1317f728c9de3fa8900d21ae6d2095b2febeb2d6007dfb0a75ea86652d994',
 'role229.py': 'd0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60',
 'timed.py': 'd0e14e7e996656b740cd572539198c3070dbf5f0809c30376cadff724f4dde02',
 'window.py': 'df036995a892cb7296a63743ac87b680101257d70523d0e05854106f15f3b3eb'}

def worker(I,expected):
    """Replay the original acceptance verifier, including the immutable binary and its PID 1 drain."""
    assert expected==pin(ACCEPTANCE,expected['sha256'])
    kit=worker_kit(I)
    for name,sha in CLOCK_FILES.items():
        st=I['identity'](TIMED/name)
        assert (st['uid'],st['gid'],st['mode'])==(0,0,0o444)
        assert I['ref'](TIMED/name)==pin(TIMED/name,sha)
    actor=runpy.run_path(str(TIMED/'timed.py'))
    assert actor['C']['LIMIT']==1200 and actor['C']['CUSTODY']==180
    assert actor['accepted']('worker',kit)==expected
    rec=I['read'](expected)
    assert rec['backend']==BACKEND and rec['role_contract']['backend']==BACKEND
    assert rec['source_revision']==BUILD and not rec['parent_qualified'] and rec['tests_passed'] is True
    assert rec['accepted_tests']==rec['role_contract']['tests'] and len(rec['accepted_tests'])==19
    assert rec['clock']==actor['W']['verified'](I,actor['C'],actor['E'])
    assert rec['policy']==POLICY
    return dict(clock=rec['clock'],acceptance=expected,worker=rec['artifact']['binary'],worker_seal=rec['artifact']['seal'],
                identity=rec['artifact']['identity'],worker_drain=rec['drain'],worker_iid=rec['invocation_id'],
                build=BUILD,backend=BACKEND,tests=rec['accepted_tests'],evidence=rec['evidence'])


def publication_check(rev,names):
    tip=publication(rev,names)
    git('merge-base','--is-ancestor',WORKER_REV,rev)
    git('merge-base','--is-ancestor',PUBLISHED_WORKER,tip)
    return tip


def tools(cat):
    assert digest(encode(cat))==EXPECTED
    for ref in [*cat['rust'].values(),cat['static'],cat['wrapper']]:
        p=Path(ref['path'])
        assert p.resolve(strict=True)==p and p.is_file() and p.stat().st_size==ref['bytes']
        before=p.stat()
        with p.open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==ref['sha256']
        assert p.stat().st_ctime_ns==before.st_ctime_ns


def checkout(files,cat):
    assert digest(encode(cat))==EXPECTED and cat['source']==scope(files)
    def call(*args):
        return git(*args,repo=Y)
    assert call('rev-parse','HEAD').decode().strip()==BUILD
    assert call('rev-parse','HEAD^{tree}').decode().strip()==TREE
    assert not call('status','--porcelain','--untracked-files=all','--ignored')
    assert Y.resolve()==Y and (Y/'.git').is_file()
    for row in files:
        p=Y/row['file']
        assert p.resolve(strict=True)==p and p.is_file() and p.stat().st_size==row['bytes']
        assert bool(p.stat().st_mode&0o111)==(row['mode']=='100755')
        assert digest(p.read_bytes())==row['sha256']
    assert len(files)==2731 and call('rev-parse','HEAD').decode().strip()==BUILD
    return True


def envelope(I,owner=True):
    sealed=I['ref'](CONTROL/'deployment-seal-receipt.json')
    s=I['read'](sealed)
    assert s['sealer_sha256']==SEALER_HASH and s['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert s['destination']==str(CONTROL)
    assert all(s[k] is False for k in ('replay_launch_authorized','publication_authorized','remote_mutations','r2_mutations'))
    reference=I['ref'](CONTROL/'binding.json')
    b=I['read'](reference)
    assert b['schema']=='foundation-e230-parent-controls-v1' and b['catalog']==EXPECTED and b['policy']==POLICY
    assert b['worker_binding']==WORKER_BINDING and b['worker_seal']==WORKER_SEAL and b['donor_custody']==OLD_CUSTODY
    wanted=b['members']|{'binding.json':reference['sha256']}
    assert len(wanted)==len(s['members'])==len({r['name'] for r in s['members']})
    assert {p.name for p in CONTROL.iterdir()}==set(wanted)|{'deployment-seal-receipt.json','SHA256SUMS'}
    for item in s['members']:
        name=item['name']
        mode='0555' if name=='parent-link.py' else '0444'
        assert name==Path(name).name and item['sha256']==wanted[name] and item['mode']==mode
        verify=I['identity'](CONTROL/name)
        assert (verify['uid'],verify['gid'],verify['mode'],verify['size'])==(0,0,int(mode,8),item['bytes'])
        assert I['ref'](CONTROL/name)==pin(CONTROL/name,wanted[name])
    if owner:publication_check(b['operator_revision'],b['source_files'])
    return b,reference,sealed


def catalog(I):
    cat=I['read'](pin(CONTROL/'catalog.json',EXPECTED))
    assert digest(encode(cat))==EXPECTED
    return cat
