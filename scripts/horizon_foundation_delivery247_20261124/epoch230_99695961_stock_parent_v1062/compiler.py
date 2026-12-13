"""Bounded Cargo role. The one executable route probe deliberately omits candidate consent and a snapshot."""
import hashlib,json,os,re,runpy,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
I=runpy.run_path(str((HERE if HERE==C['CONTROL'] else HERE.with_name('epoch231_99958116_launcher_v4'))/'operator_io.py'))
W=Path('/work')
TARGET=W/'target/release'
OUT=C['state']('compiler')/'output'
TREE=C['Y']
NODE=TARGET/'jetstreamer-node'


def digest_file(path):
    """Cargo hardlinks the binary into deps/. Identity and bytes must still be stable."""
    path=Path(path)
    assert path.resolve(strict=True)==path and path.is_file()
    s=path.lstat()
    with path.open('rb') as f:
        data=hashlib.file_digest(f,'sha256').hexdigest()
    t=path.lstat()
    assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns)
    return data


def stream(rows,cat,test):
    assert rows[-1]==dict(reason='build-finished',success=True)
    products=[r for r in rows if r['reason']=='compiler-artifact']
    assert len(products)>900
    node,=[r for r in products if r['package_id']==cat['package'] and r['target']['name']=='jetstreamer-node' and r['executable']]
    assert node['profile']['test'] is test and node['fresh'] is False and node['features']==[]
    assert node['executable'] in node['filenames'] and node['target']['src_path']==str(TREE/'jetstreamer-node/src/main.rs')
    if test:assert re.fullmatch('/work/target/release/deps/jetstreamer_node-[0-9a-f]{16}',node['executable'])
    else:assert node['executable']==str(NODE)
    for m in products:
        assert m['filenames'] and type(m['fresh']) is bool
        if m['package_id'].startswith('path+'):
            assert m['package_id'].startswith('path+'+TREE.as_uri()+'/')
        for name in m['filenames']:
            p=Path(name)
            assert p.is_relative_to(TARGET) and '..' not in p.parts and str(p)==name and '"' not in name
    return Path(node['executable']),products


def manifest(products):
    return [dict(package=r['package_id'],features=r['features'],fresh=r['fresh'],
            filenames=[dict(image_relative_path=str(Path(name).relative_to(W)),sha256=digest_file(name)) for name in r['filenames']])
            for r in products]


def capture(argv,cwd,env):
    r=subprocess.run(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=30)
    return dict(argv=argv,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)


def native_outputs(cat,iid,exe,harness):
    env=dict(cat['environment'])
    tests={}
    for test in C['TESTS']:
        assert digest_file(harness['path'])==harness['sha256']
        args=[harness['path'],test,'--exact','--test-threads=1']
        tests[test]=capture(args,TREE,env)
        if tests[test]['exit_code']:raise RuntimeError(str(tests[test])[-4000:])
        assert digest_file(harness['path'])==harness['sha256']
    probe_env=dict(PATH='/usr/bin:/bin',LANG='C',RUST_MIN_STACK='67108864',RUST_LOG='info')
    private=Path('/tmp/e230-private')
    private.mkdir(mode=0o700)
    root=private/'run'
    root.mkdir(mode=0o700)
    assert not list(root.iterdir())
    probes={}
    for name,argv,code,markers in C['probes'](cat):
        assert digest_file(NODE)==exe['sha256']
        row=capture([str(NODE),*argv],root if name=='bounded' else '/tmp',probe_env)
        try:C['proof'](row,[str(NODE),*argv],code,markers)
        except AssertionError:raise RuntimeError((name,code,markers,str(row)[-4000:]))
        probes[name]=row
        assert digest_file(NODE)==exe['sha256']
    for path in (root/cat['checkpoints'][0],root/'archive.jet'):
        assert not os.path.lexists(path)
    assert C['results'](cat,tests,probes,harness['path'],exe['path'])
    return dict(iid=iid,harness=harness,node=exe,tests=tests,probes=probes,worker_requested=False,
                candidate_opt_in=False,snapshot_present=False,archive_created=False)


def run(a,iid,cat,mount):
    pair=a['worker']
    assert not list(OUT.iterdir())
    assert pair['acceptance']['path']==str(C['ACCEPTANCE'])
    assert I['read'](pair['acceptance'])['artifact']['binary']==pair['worker']
    assert I['ref'](pair['worker']['path'])==pair['worker'] and I['identity'](pair['worker']['path'])==pair['identity']
    assert pair['backend']==cat['backend']==C['BACKEND']
    image=C['IMAGE']
    identity=a['image']
    assert image.stat().st_dev==identity['device'] and image.stat().st_ino==identity['inode']
    assert mount(W)[0]=='ext4' and {'nosuid','nodev','rw'}<=mount(W)[1]
    assert 11<<30 < os.statvfs(W).f_blocks*os.statvfs(W).f_frsize <=12<<30
    dev=W.stat().st_dev
    loop=Path(f'/sys/dev/block/{os.major(dev)}:{os.minor(dev)}/loop/backing_file')
    assert loop.read_text().strip()==str(image)
    assert mount('/tmp')[0]=='tmpfs' and 'noswap' in mount('/tmp')[1]
    assert os.statvfs('/tmp').f_blocks*os.statvfs('/tmp').f_frsize==8<<30
    for p in (TREE,HERE,image,cat['static']['path'],C['TC'],pair['worker']['path'],C['ACCEPTANCE'],'/home/ubuntu/.cargo/registry'):
        assert 'ro' in mount(p)[1],p
    assert 'rw' in mount(OUT)[1]
    files=I['read'](C['pin'](HERE/'parent-sources.json',cat['source']['sha256']))
    C['tools'](cat)
    C['checkout'](files,cat)
    static=W/'sealed-native/librocksdb.a'
    assert digest_file(static)==cat['static']['sha256']
    registry=W/'cargo-home/registry'
    for name in ('cache','index'):
        assert (registry/name).resolve()==Path('/home/ubuntu/.cargo/registry')/name and 'ro' in mount(registry/name)[1]
    assert (registry/'src').is_dir()
    locked=C['packages']((TREE/'Cargo.lock').read_bytes())
    assert locked==I['read'](C['pin'](HERE/'registry.json',cat['registry']))
    for name,h in locked.items():
        paths=list((registry/'cache').glob('*/'+name))
        assert paths and all(digest_file(p.resolve(strict=True))==h for p in paths),name
    env=cat['environment']
    assert env['CARGO_NET_OFFLINE']=='true' and env['CARGO_BUILD_JOBS']=='2'
    argv=[str(C['TC']/'cargo'),'metadata','--frozen','--format-version','1','--manifest-path',
          str(TREE/'jetstreamer-node/Cargo.toml'),'--no-default-features']
    meta=json.loads(subprocess.check_output(argv,cwd=TREE,env=env))
    assert meta['resolve']['root']==cat['package']
    node,=[r for r in meta['resolve']['nodes'] if r['id']==cat['package']]
    assert node['features']==cat['features']==[]
    receipts={}
    def save(name,doc):
        return I['save'](OUT/name,doc,0o400,0)
    for i,label in enumerate(('release','test')):
        log=W/(('test-' if i else '')+'build-'+iid+'.jsonl')
        argv=cat['argv'][i]
        with log.open('xb') as f:
            subprocess.run(argv,cwd=TREE,env=env,stdin=subprocess.DEVNULL,stdout=f,check=True)
            f.flush()
            os.fsync(f.fileno())
        assert 0<log.stat().st_size<=64<<20
        exe,products=stream([json.loads(line) for line in log.read_bytes().splitlines()],cat,bool(i))
        assert 0<exe.stat().st_size<=(128 if i else 96)<<20
        receipts[label]=dict(log=I['ref'](log),argv=argv,executable=C['pin'](exe,digest_file(exe)),
            manifest=save(label+'-artifacts.json',manifest(products)))
    node=receipts['release']['executable']
    harness=receipts['test']['executable']
    assert digest_file(NODE)==node['sha256']
    data=NODE.read_bytes()
    assert data.startswith(b'\x7fELF') and C['BACKEND'].encode() in data
    assert C['digest'](data)==node['sha256']
    results=native_outputs(cat,iid,node,harness)
    transcript=save('transcript.json',results)
    C['checkout'](files,cat)
    C['tools'](cat)
    assert I['ref'](pair['worker']['path'])==pair['worker'] and digest_file(NODE)==node['sha256']
    assert digest_file(static)==cat['static']['sha256']
    retained=I['save'](OUT/'jetstreamer-node',data,0o500,0)
    assert retained['sha256']==node['sha256']
    return dict(worker=pair,artifact=retained,identity=I['identity'](retained['path']),transcript=transcript,
                cargo=receipts,registry=cat['registry'],packages=len(locked),features=[],runtime_executed=False,
                private_source=C['BUILD'],protocol='original',cold_execution=False)
