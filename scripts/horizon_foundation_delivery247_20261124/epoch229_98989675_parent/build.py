"""Offline Rust 1.98 parent and native fixture build for the cold 98,989,675 epoch-229 comparison."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tomllib

CONTROLS = Path(__file__).resolve().parent
SITE = Path('/var/lib/jetstreamer')
KIT = SITE/'horizon229-98994104-bank98989675-parent-build-dec12-v1'
OUT = KIT/'output'
WORK = Path('/work')
def read(p): return json.loads(Path(p).read_bytes())
def ref(p):
    p=Path(p)
    with p.open('rb') as f: return {'path':str(p),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}
def bound(r):
    p=Path(r['path'])
    assert ref(p)['sha256']==r['sha256'] and ('bytes' not in r or r['bytes']==p.stat().st_size),p
    return p
def save(name,value):
    p=OUT/name
    with p.open('x') as f:
        os.fchmod(f.fileno(),0o400); json.dump(value,f,indent=2,sort_keys=True); f.write('\n'); f.flush(); os.fsync(f.fileno())
    fd=os.open(OUT,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
    return ref(p)
def mount(path):return subprocess.check_output(['findmnt','-T',str(path),'-no','FSTYPE,OPTIONS'],text=True).strip().split()
assert __debug__ and os.geteuid()==0 and CONTROLS==KIT/'controls'
a=read(KIT/'admission.json')
assert a['unit']=='qa-foundation-229-98994104-bank98989675-parent-build-dec12-v1.service'
assert a['schema']=='foundation-229-98994104-bank98989675-parent-compiler-admission-v1'
assert a['revision']=='2c41352a89e42f26d0ee0a344e36763aa760de70' and a['swap_bytes']==0
manifest=read(bound(a['manifest']))
assert a['actor']==ref(__file__) and a['revision']==manifest['parent_remote_containment']['pinned_source']
assert a['time_limit']==1200 and a['cpus']==[0,1,2,3] and a['hard_memory_bytes']==28<<30
cmds=manifest['exact_compiler_recipe']['parent']
assert cmds==read(CONTROLS/'recipe.json') and cmds['commit']==a['revision']
assert cmds['feature']=='epoch229-hourly-window-98994104-bank98989675-qualification' and len(cmds['resolved_features'])==8
iid=os.environ['INVOCATION_ID']
tree=Path(cmds['cwd'])
tc=Path(cmds['toolchain']['cargo']['path']).parent
assert os.sched_getaffinity(0)==set(a['cpus']) and {n for _,n in socket.if_nameindex()}=={'lo'}
assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+a['unit']
cg=Path('/sys/fs/cgroup/system.slice')/a['unit']
assert (cg/'memory.max').read_text().strip()==str(28<<30) and (cg/'memory.swap.max').read_text().strip()=='0'
assert (11<<30)<os.statvfs(WORK).f_blocks*os.statvfs(WORK).f_frsize<=(12<<30) and mount(WORK)[0]=='ext4'
custody=read(bound(a['target_custody']))
image=Path(custody['image']['path']);assert image.stat().st_ino==custody['image']['inode']
assert custody['image']['filesystem_uuid']=='18b83d44-9ccc-56d0-b61a-3904f54390b8'
assert image==SITE/'horizon229-98994104-bank98989675-cargo-clone-dec12-v1/target.raw'
assert image.stat().st_dev==custody['image']['device'] and image.stat().st_size==12<<30
assert a['target_custody']['sha256']==a['released_custody']['sha256'] and custody['worker_binding']['worker']==a['worker']
assert set(mount(WORK)[1].split(','))>={'nosuid','nodev','rw'}
device=WORK.stat().st_dev
assert Path(f'/sys/dev/block/{os.major(device)}:{os.minor(device)}/loop/backing_file').read_text().strip()==str(image)
assert 'noswap' in mount('/tmp')[1].split(',') and os.statvfs('/tmp').f_blocks*os.statvfs('/tmp').f_frsize==8<<30
for p in [tree,CONTROLS,Path('/home/ubuntu/.cargo/registry'),bound(a['worker']),bound(a['worker_drain']),bound(a['manifest'])]:
    assert 'ro' in mount(p)[1].split(','),p
for t in cmds['toolchain'].values(): bound(t)
assert json.loads((CONTROLS/'verified-worker-input.json').read_bytes())['worker']==a['worker']
worker=bound(a['worker'])
assert ref(worker)==a['worker'] and worker!=Path('/nonexistent') and bound(a['worker_drain']).stat().st_uid==0
for f in read(bound(manifest['checkout_source_groups']))['parent_sources']:
    p=tree/f['file']
    actual=hashlib.sha256(os.readlink(p).encode()).hexdigest() if p.is_symlink() else ref(p)['sha256']
    assert actual==f['sha256'],p
env={'PATH':str(tc)+':/usr/bin:/bin',**cmds['environment'],'JETSTREAMER_EPOCH229_98989675_WORKER_SHA256':a['worker']['sha256'],
     'GIT_CONFIG_COUNT':'1','GIT_CONFIG_KEY_0':'safe.directory','GIT_CONFIG_VALUE_0':str(tree)}
linker=bound(a['linker_wrapper']); assert ref(linker)['sha256']==cmds['link_wrapper']['sha256']
env['RUSTC_WRAPPER']=str(linker)
static=bound(cmds['static_rocksdb'])
assert 'ro' in mount(static)[1].split(',') and ref(WORK/'sealed-native/librocksdb.a')['sha256']==cmds['static_rocksdb']['sha256']
registry=WORK/'cargo-home/registry'
for n in ('cache','index'):
    assert (registry/n).resolve()==Path('/home/ubuntu/.cargo/registry')/n and 'ro' in mount(registry/n)[1].split(',')
assert (registry/'src').is_dir()
def capture(cmd):return subprocess.check_output(cmd,cwd=tree,env=env,text=True)
def clean():
    assert capture(['git','rev-parse','HEAD']).strip()==a['revision'] and not capture(['git','status','--porcelain'])
clean()
locked={}
for p in tomllib.loads((tree/'Cargo.lock').read_text())['package']:
    if not p.get('source'): continue
    assert p['source']=='registry+https://github.com/rust-lang/crates.io-index'
    n=p['name']+'-'+p['version']+'.crate'
    arcs=list((registry/'cache').glob('*/'+n))
    assert arcs and all(ref(x)['sha256']==p['checksum'] for x in arcs),n
    locked[n]=p['checksum']
assert len(locked)==1171 and locked==read(bound(manifest['references']['modern_locked_crates']))
metadata=json.loads(capture([str(tc/'cargo'),'metadata','--frozen','--format-version','1','--manifest-path',str(tree/'jetstreamer-node/Cargo.toml'),'--no-default-features','--features',cmds['feature']]))
package=metadata['resolve']['root']; features=next(x['features'] for x in metadata['resolve']['nodes'] if x['id']==package)
assert set(features)==set(cmds['resolved_features'])
src=save('source.json',dict(invocation_id=iid,source=a['revision'],compiler_manifest=a['manifest'],locked_feature_request=cmds['feature'],resolved_node_features=features,
    cargo_lock=ref(tree/'Cargo.lock'),worker=a['worker'],worker_drain=a['worker_drain'],target_custody=a['target_custody'],registry_packages_verified=len(locked),
    registry_package_digests=save('registry-inputs.json',locked),original_native_rocksdb=ref(static),linker_wrapper=ref(linker),parent_source_group=manifest['checkout_source_groups']))
node=WORK/'target/release/jetstreamer-node'
build,*tests_cmd=cmds['argv']
messages=WORK/('build-'+iid+'.jsonl')
with messages.open('x') as log:
    subprocess.run(build,cwd=tree,env=env,stdout=log,check=True)
assert node.is_file() and 0<node.stat().st_size<96<<20
tests={}
for cmd in tests_cmd:
    name=cmd[cmd.index('--')+1]
    assert name not in tests and cmd[-2:]==['--exact','--test-threads=1']
    txt=capture(cmd)
    lines=txt.splitlines()
    assert lines.count('running 1 test')==lines.count('test '+name+' ... ok')==1
    results=[x for x in lines if x.startswith('test result:')]
    assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')
    tests[name]=txt
assert len(tests)==3
checkenv={'PATH':'/usr/bin:/bin','LANG':'C','RUST_MIN_STACK':'67108864'}
setting=cmds['post_build']['worker_environment']
probes={}
def probe(k,args,exe,status,expected):
    result=subprocess.run([node,*args],cwd=tree,env=checkenv|{setting:str(exe)},capture_output=True,text=True,timeout=40)
    merged=result.stdout+result.stderr
    assert result.returncode==status and expected in merged,(k,result.returncode,merged[-2000:])
    probes[k]={'argv':args,'worker':str(exe),'exit_code':status,'stdout':result.stdout.strip(),'stderr':result.stderr.strip(),'message':merged.strip()}
    return result.stdout
probe('foreign-epoch',['230','/x','--verify'],worker,2,'epoch 229 requires its focused private entrypoint')
cap_arg=cmds['post_build']['capability_arg']
probe('wrong-worker',[cap_arg],node,2,'candidate worker SHA-256 pinned at build time')
cap=json.loads(probe('correct-worker',[cap_arg],worker,0,'foundation-epoch229-retained-98994104-bank98989675-parent-capability-v1'))
assert [cap[k] for k in ['bootstrap_slot','output_slot_start','bank_hash_slot','terminal_slot']]==cmds['post_build']['expected_slots']
assert cap['schema']==cmds['post_build']['capability_schema'] and cap['epoch']==229 and cap['runtime_profile']==cmds['post_build']['expected_backend'] and cap['worker_sha256']==a['worker']['sha256']
assert Path(cap['worker_executable']).resolve()==worker and cap['worker_spawned'] is cap['runtime_promotion_authorized'] is cap['publication_authorized'] is False
assert cap['output_leaf']==manifest['frozen_parent_constants']['OUTPUT'] and cap['run_root']==manifest['working_trial']['run_root']
clean()
with node.open('rb') as initial,(OUT/'jetstreamer-node').open('xb') as disk:
    os.fchmod(disk.fileno(),0o500);shutil.copyfileobj(initial,disk);disk.flush();os.fsync(disk.fileno())
parent=ref(OUT/'jetstreamer-node');assert parent['sha256']==ref(node)['sha256']
assert parent['sha256']!='011da09f533e176dfec9dbd8fd98926f06c595ab49a162cf46034f4998ee16d6'
data=[json.loads(x) for x in messages.read_bytes().splitlines()]
assert data[-1]=={'reason':'build-finished','success':True}
artifacts=[]
for report in data:
    if report['reason']!='compiler-artifact':continue
    files=[]
    for name in report['filenames']:
        path=Path(name); relative=path.relative_to(WORK)
        assert relative.parts[0]=='target' and path.is_file()
        files.append({'image_relative_path':str(relative),'sha256':ref(path)['sha256']})
    artifacts.append({'package':report['package_id'],'features':report['features'],'fresh':report['fresh'],'filenames':files})
assert [r['fresh'] for r in artifacts if r['package']==package and any(f['image_relative_path']=='target/release/jetstreamer-node' for f in r['filenames'])]==[False]
assert len(artifacts)>900 and sum(r['package']==package and sorted(r['features'])==sorted(features) for r in artifacts)>=1
print(json.dumps(save('build.json',dict(invocation_id=iid,source_receipt=src,source=a['revision'],parent=parent,worker=a['worker'],worker_drain=a['worker_drain'],
    worker_pin_setting='JETSTREAMER_EPOCH229_98989675_WORKER_SHA256',worker_pin_value=a['worker']['sha256'],cargo_argv=build,test_argv=tests_cmd,tests=tests,probes=probes,capability=cap,cargo_artifacts=save('cargo-artifacts.json',artifacts),
    cargo_target_custody=a['target_custody'],replay_admitted=False,publication_authorized=False))),flush=True)
