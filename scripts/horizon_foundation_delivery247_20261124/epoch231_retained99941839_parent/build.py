"""Offline Cargo qualification of the retained epoch231 successor; never replay."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tomllib
import runpy

CONTROLS = Path(__file__).resolve().parent
SITE = Path('/var/lib/jetstreamer')
KIT = SITE/'horizon231-99941839-retained-parent-build-dec11-v2'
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
a=read(KIT/'admission.json')
manifest=read(bound(a['manifest']))
assert a['actor']==ref(__file__) and a['revision']==manifest['parent_remote_containment']['pinned_source']
assert a['time_limit']==900 and a['cpus']==[30,31] and a['hard_memory_bytes']==28<<30
cmds=manifest['exact_compiler_recipe']['parent']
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
device=WORK.stat().st_dev
assert Path(f'/sys/dev/block/{os.major(device)}:{os.minor(device)}/loop/backing_file').read_text().strip()==str(image)
assert 'noswap' in mount('/tmp')[1].split(',') and os.statvfs('/tmp').f_blocks*os.statvfs('/tmp').f_frsize==8<<30
for p in [tree,CONTROLS,Path('/home/ubuntu/.cargo/registry'),bound(a['worker']),bound(a['worker_drain']),bound(a['manifest'])]:
    assert 'ro' in mount(p)[1].split(','),p
for t in cmds['toolchain'].values(): bound(t)
assert json.loads((CONTROLS/'verified-worker-input.json').read_bytes())['worker']==a['worker']
worker=bound(a['worker'])
source_packet=bound(a['source_packet']);assert 'ro' in mount(source_packet)[1].split(',')
assert ref(worker)==a['worker'] and worker!=Path('/nonexistent') and bound(a['worker_drain']).stat().st_uid==0
for f in read(bound(manifest['checkout_source_groups']))['parent_sources']:
    p=tree/f['file']
    actual=hashlib.sha256(os.readlink(p).encode()).hexdigest() if p.is_symlink() else ref(p)['sha256']
    assert actual==f['sha256'],p
env={'PATH':str(tc)+':/usr/bin:/bin',**cmds['environment'],'JETSTREAMER_EPOCH231_99941839_WORKER_SHA256':a['worker']['sha256'],
     'JETSTREAMER_EPOCH231_99941839_SOURCE_SHA256':a['source_packet']['sha256'],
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
    cargo_lock=ref(tree/'Cargo.lock'),worker=a['worker'],worker_drain=a['worker_drain'],source_packet=a['source_packet'],target_custody=a['target_custody'],registry_packages_verified=len(locked),
    registry_package_digests=save('registry-inputs.json',locked),original_native_rocksdb=ref(static),linker_wrapper=ref(linker),parent_source_group=manifest['checkout_source_groups']))
node=WORK/'target/release/jetstreamer-node'
build,test_compile=cmds['argv']
messages=WORK/('build-'+iid+'.jsonl')
with messages.open('x') as log:
    subprocess.run(build,cwd=tree,env=env,stdout=log,check=True)
assert node.is_file() and 0<node.stat().st_size<96<<20
production_before=ref(node)
harness_messages=WORK/('test-build-'+iid+'.jsonl')
with harness_messages.open('x') as log:
    subprocess.run(test_compile,cwd=tree,env=env,stdout=log,check=True)
harness_stream=[json.loads(x) for x in harness_messages.read_bytes().splitlines()]
contract=runpy.run_path(str(CONTROLS/'contract.py'))
harness=contract['harness_artifact'](harness_stream,package,features)
harness_ref=ref(harness);assert 0<harness.stat().st_size<128<<20
tests={};test_runs={}
for name in cmds['test_selectors']:
    assert ref(harness)==harness_ref
    cmd=contract['test_command'](harness,name)
    result=subprocess.run(cmd,cwd=tree,env=env,text=True,capture_output=True)
    test_runs[name]=save('native-test-'+str(len(tests))+'.json',dict(invocation_id=iid,argv=cmd,harness=harness_ref,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
    assert result.returncode==0,test_runs[name]
    txt=result.stdout+result.stderr
    assert f'test {name} ... ok' in txt and 'test result: ok. 1 passed; 0 failed' in txt,(name,txt[-2000:])
    tests[name]=txt
    assert ref(harness)==harness_ref
assert len(tests)==12 and list(tests)==cmds['test_selectors']
contract['test_results'](cmds,tests)
assert ref(source_packet)==a['source_packet'] and ref(worker)==a['worker']
clean()
assert ref(node)==production_before,'production parent changed during tests'
with node.open('rb') as initial,(OUT/'jetstreamer-node').open('xb') as disk:
    os.fchmod(disk.fileno(),0o500);shutil.copyfileobj(initial,disk);disk.flush();os.fsync(disk.fileno())
parent=ref(OUT/'jetstreamer-node');assert parent['sha256']==ref(node)['sha256']
def artifact_manifest(data):
    assert data[-1]=={'reason':'build-finished','success':True}
    artifacts=[]
    for report in data:
        if report['reason']!='compiler-artifact':continue
        files=[]
        for name in report['filenames']:
            path=Path(name);relative=path.relative_to(WORK)
            assert relative.parts[0]=='target' and '..' not in relative.parts and path.is_file()
            files.append({'image_relative_path':str(relative),'sha256':ref(path)['sha256']})
        artifacts.append({'package':report['package_id'],'features':report['features'],'fresh':report['fresh'],'filenames':files})
    assert len(artifacts)>900 and sum(r['package']==package and sorted(r['features'])==sorted(features) for r in artifacts)>=1
    return artifacts
artifacts=artifact_manifest([json.loads(x) for x in messages.read_bytes().splitlines()])
test_artifacts=artifact_manifest(harness_stream)
assert ref(harness)==harness_ref and ref(node)==production_before
print(json.dumps(save('build.json',dict(invocation_id=iid,source_receipt=src,source=a['revision'],parent=parent,worker=a['worker'],worker_drain=a['worker_drain'],
    cargo_argv=build,test_compile_argv=test_compile,test_harness=harness_ref,test_runs=test_runs,tests=tests,source_packet=a['source_packet'],runtime_probes_run=False,
    cargo_artifacts=save('cargo-artifacts.json',artifacts),test_cargo_artifacts=save('test-cargo-artifacts.json',test_artifacts),
    cargo_target_custody=a['target_custody'],replay_admitted=False,publication_authorized=False))),flush=True)
