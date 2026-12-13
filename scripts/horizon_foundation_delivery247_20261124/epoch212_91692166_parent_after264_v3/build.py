"""Compile the exact corrected generic parent offline; never execute a historical worker."""
import hashlib,json,os,runpy,shutil,socket,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
KIT,CONTROL,TREE,REV=(M[k] for k in ('KIT','CONTROL','REPO','REV'))
OUT=KIT/'output';WORK=Path('/work')
def ref(p):return M['ref'](p)
def read(p):return json.loads(Path(p).read_bytes())
def bound(r):
    p=Path(r['path']);assert ref(p)['sha256']==r['sha256'];return p
def save(name,value):return M['save'](OUT/name,value)
def mount(p):return subprocess.check_output(['findmnt','-T',str(p),'-no','FSTYPE,OPTIONS'],text=True).strip().split()

def index_evidence():
    source=M['bound'](M['SOURCE'])
    entry,=[row for row in source['held_inputs'] if row['kind']=='slot-to-cid']
    path=Path(entry['path']);st=path.lstat()
    assert path.resolve(strict=True)==path and path.is_file() and not path.is_symlink()
    assert (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==tuple(
        entry[key] for key in ('device','inode','size','mtime_ns','ctime_ns'))
    assert 'ro' in mount(path)[1].split(',')
    assert ref(path)=={key:entry[key] for key in ('path','sha256')}
    return entry

def main():
    assert __debug__ and os.geteuid()==0 and HERE==CONTROL
    a=M['read'](KIT/'admission.json');recipe=M['read'](CONTROL/'recipe.json');manifest=M['read'](CONTROL/'parent-sources.json')
    runpy.run_path(str(CONTROL/'contract.py'))['recipe_fields'](recipe)
    assert recipe['source_census']==M['SOURCE'] and a['actor']==ref(__file__) and a['revision']==recipe['commit']==manifest['source_revision']==REV
    assert a['unit']==M['UNIT'] and a['time_limit']==M['MAXIMUM'] and a['cpus']==[20,21] and a['hard_memory_bytes']==M['MEMORY']
    iid=os.environ['INVOCATION_ID'];assert os.sched_getaffinity(0)=={20,21} and {n for _,n in socket.if_nameindex()}=={'lo'}
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+M['UNIT']
    cg=Path('/sys/fs/cgroup/system.slice')/M['UNIT']
    assert (cg/'memory.max').read_text().strip()==str(M['MEMORY']) and (cg/'memory.swap.max').read_text().strip()=='0'
    assert mount(WORK)[0]=='ext4' and 11<<30 < os.statvfs(WORK).f_blocks*os.statvfs(WORK).f_frsize <= 12<<30
    c=M['bound'](a['target_custody']);image=Path(c['image']['path']);assert image.stat().st_ino==c['image']['inode']
    assert a['schema']=='foundation-212-91692166-parent-compiler-admission-v3'
    assert a['interrupted_parent']==c['interrupted_parent']==M['INCIDENT']['history'](M['bound'])
    assert image==M['IMAGE'] and c['image']['filesystem_uuid']==M['IMAGE_UUID']
    M['INCIDENT']['independent'](c['image'],c['scope_iid'],c['interrupted_parent'])
    assert iid not in (c['interrupted_parent']['original_iid'],c['interrupted_parent']['replacement_iid'])
    dev=WORK.stat().st_dev;assert Path(f'/sys/dev/block/{os.major(dev)}:{os.minor(dev)}/loop/backing_file').read_text().strip()==str(image)
    assert 'noswap' in mount('/tmp')[1].split(',') and os.statvfs('/tmp').f_blocks*os.statvfs('/tmp').f_frsize==8<<30
    for p in (TREE,CONTROL,Path('/home/ubuntu/.cargo/registry'),bound(a['worker']),bound(a['worker_capability'])):
        assert 'ro' in mount(p)[1].split(','),p
    assert M['worker_binding']()==M['read'](CONTROL/'verified-worker-input.json')
    for row in manifest['parent_sources']:
        p=TREE/row['file'];data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
        assert hashlib.sha256(data).hexdigest()==row['sha256'],p
    for tool in recipe['toolchain'].values():bound(tool)
    tc=Path(recipe['toolchain']['cargo']['path']).parent
    env=recipe['environment']|{'GIT_CONFIG_COUNT':'1','GIT_CONFIG_KEY_0':'safe.directory','GIT_CONFIG_VALUE_0':str(TREE)}
    assert not any(k.startswith('JETSTREAMER_EPOCH229_') for k in env)
    linker=bound(a['linker_wrapper']);assert linker==CONTROL/'parent-link.py' and ref(linker)['sha256']==recipe['link_wrapper']['sha256']
    env['RUSTC_WRAPPER']=str(linker)
    static=bound(recipe['static_rocksdb']);assert 'ro' in mount(static)[1].split(',')
    assert ref(WORK/'sealed-native/librocksdb.a')['sha256']==recipe['static_rocksdb']['sha256']
    registry=WORK/'cargo-home/registry'
    for n in ('cache','index'):
        assert (registry/n).resolve()==Path('/home/ubuntu/.cargo/registry')/n and 'ro' in mount(registry/n)[1].split(',')
    assert (registry/'src').is_dir()
    def capture(argv):return subprocess.check_output([str(x) for x in argv],cwd=TREE,env=env,text=True)
    def clean():
        assert capture(['git','rev-parse','HEAD']).strip()==REV and not capture(['git','status','--porcelain'])
    clean();locked={}
    for package in tomllib.loads((TREE/'Cargo.lock').read_text())['package']:
        if not package.get('source'):continue
        assert package['source']=='registry+https://github.com/rust-lang/crates.io-index'
        name=package['name']+'-'+package['version']+'.crate';arcs=list((registry/'cache').glob('*/'+name))
        assert arcs and all(ref(p)['sha256']==package['checksum'] for p in arcs),name
        locked[name]=package['checksum']
    assert len(locked)==1171
    metadata=json.loads(capture([tc/'cargo','metadata','--frozen','--format-version','1','--filter-platform','x86_64-unknown-linux-gnu','--manifest-path',TREE/'jetstreamer-node/Cargo.toml','--no-default-features']))
    package=next(p['id'] for p in metadata['packages'] if p['name']=='jetstreamer-node')
    features=next(p['features'] for p in metadata['resolve']['nodes'] if p['id']==package)
    assert features==recipe['resolved_features']==[]
    source=save('source.json',dict(invocation=iid,revision=REV,source_manifest=a['source_manifest'],features=features,
        registry_packages=save('registry-inputs.json',locked),cargo_lock=ref(TREE/'Cargo.lock'),linker_wrapper=ref(linker),native_rocks=ref(static),
        static_archive_in_target=ref(WORK/'sealed-native/librocksdb.a'),target_custody=a['target_custody'],worker=a['worker'],
        worker_binding=a['worker_binding'],build_cargo=ref(tc/'cargo'),rustc=ref(tc/'rustc')))
    artifacts={};commands={}
    def cargo(kind):
        cmd=recipe['argv'][kind];commands[kind]=cmd
        log=WORK/f'epoch212-{iid}-{kind}.jsonl'
        with log.open('x') as f:subprocess.run(cmd,cwd=TREE,env=env,stdout=f,check=True)
        messages=[json.loads(x) for x in log.read_bytes().splitlines()]
        assert messages[-1]=={'reason':'build-finished','success':True}
        rows=[r for r in messages if r['reason']=='compiler-artifact'];assert len(rows)>900
        entries=[r for r in rows if r['package_id']==package and r.get('executable') and r['target']['name']=='jetstreamer-node']
        assert len(entries)==1 and entries[0]['features']==[] and entries[0]['profile']['test'] is (kind=='test')
        receipts=[]
        for row in rows:
            files=[]
            for name in row['filenames']:
                p=Path(name);relative=p.relative_to(WORK);assert relative.parts[0]=='target' and '..' not in relative.parts
                files.append({'image_path':str(relative),'sha256':ref(p)['sha256']})
            receipts.append({'package':row['package_id'],'features':row['features'],'fresh':row['fresh'],'files':files})
        artifacts[kind]=dict(cargo_stream_sha256=ref(log)['sha256'],cargo_stream_image_path=log.name,manifest=save(kind+'-artifacts.json',receipts))
        return Path(entries[0]['executable'])
    node=cargo('release');assert node==WORK/'target/release/jetstreamer-node' and 0<node.stat().st_size<96<<20
    harness=cargo('test');tests={};index=index_evidence()
    for name in recipe['tests']:
        args=[harness,name,'--exact','--test-threads=1']+(['--ignored'] if name in recipe['ignored_tests'] else [])
        result=subprocess.run([str(x) for x in args],cwd=TREE,env=env,text=True,capture_output=True)
        transcript=save('test-'+str(len(tests))+'.json',dict(invocation=iid,argv=[str(x) for x in args],exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==0,transcript
        text=result.stdout+result.stderr
        assert text.splitlines().count('test '+name+' ... ok')==1 and 'test result: ok. 1 passed; 0 failed' in text
        tests[name]=text
    assert len(tests)==26 and index_evidence()==index
    assert M['worker_binding']()==M['read'](CONTROL/'verified-worker-input.json')
    probe_env={'PATH':'/usr/bin:/bin','LANG':'C','RUST_MIN_STACK':'67108864'}
    probes={}
    for name,args,code,mark in [('help',['--help'],0,'--qualification-end-slot runs a focused qualification'),
      ('illegal-end',['212','/tmp','--verify','--qualification-end-slot=bad'],2,'invalid --qualification-end-slot'),
      ('no-verify',['212','/tmp','--qualification-end-slot=91692166'],2,'requires an explicit --verify')]:
        result=subprocess.run([node,*args],cwd='/tmp',env=probe_env,timeout=30,text=True,capture_output=True)
        save('probe-'+name+'.json',dict(invocation=iid,argv=args,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==code and mark in result.stdout+result.stderr
        probes[name]=dict(argv=args,exit_code=code,matched=mark,stdout=result.stdout,stderr=result.stderr)
    probe_parent=Path('/tmp/epoch212-probe-private');probe_parent.mkdir(mode=0o700)
    root=probe_parent/'run';root.mkdir(mode=0o700)
    assert probe_parent.stat().st_mode&0o777==0o700
    snapshot=root/recipe['bootstrap_name'];assert not snapshot.exists()
    checkpoints=bound(recipe['checkpoint_names'])
    args=['212',str(root),'--verify','--qualification-end-slot=91692166',f'--snapshot-archive={snapshot}',f'--epoch-hashes={checkpoints}',f'--horizon-output={root}/archive.jet',f'--replay-scratch={root}/scratch']
    result=subprocess.run([node,*args],cwd=root,env=probe_env,timeout=30,text=True,capture_output=True)
    route_transcript=save('workerless-route.json',dict(invocation=iid,stdout=result.stdout,stderr=result.stderr,argv=args,exit_code=result.returncode))
    marks=['focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91692166',recipe['expected_backend'],'is candidate-only']
    assert result.returncode!=0 and all(m in result.stdout+result.stderr for m in marks)
    assert not snapshot.exists() and not (root/'archive.jet').exists()
    probes['actual_bounded_candidate']=dict(argv=args,exit_code=result.returncode,markers=marks,worker_spawned=False,
        snapshot_intentionally_absent=True,output_absent=True,transcript=route_transcript)
    clean()
    with node.open('rb') as src,(OUT/'jetstreamer-node').open('xb') as dst:
        os.fchmod(dst.fileno(),0o500);shutil.copyfileobj(src,dst);dst.flush();os.fsync(dst.fileno())
    assert ref(node)['sha256']==ref(OUT/'jetstreamer-node')['sha256']
    print(json.dumps(save('build.json',dict(invocation=iid,source=source,revision=REV,worker=a['worker'],parent=ref(OUT/'jetstreamer-node'),
        effective_node_features=[],compact_index=index,verified_prefix=M['PREFIX'],tests=tests,test_harness={'image_relative_path':str(harness.relative_to(WORK)),'sha256':ref(harness)['sha256']},
        cargo_commands=commands,artifacts=artifacts,probes=probes,namespace_preflight_pending=True,cold_bank_pending=True,replay_admitted=False,publication_authorized=False))))
if __name__=='__main__':main()
