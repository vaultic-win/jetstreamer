"""Run only inside the admitted private-network/tmpfs compiler service."""
from pathlib import Path
import socket,hashlib,json,os,runpy,shutil,subprocess,time,tomllib
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
KIT=C['KIT']

def a_check(ad,m):
 assert ad['source_revision']==m['revision'] and ad['cpus']==sorted(C['CPUS'])
 assert ad['roster_release']==m['native_release'] and ad['qualified_controls']['accepted']==m['acceptances']
 assert ad['prefix']==m['prefix'] and ad['duration_seconds']==C['DURATION'] and ad['private_tmpfs_bytes']==C['TMPFS']
 assert min(ad['fit']['margins'].values())>=0 and ad['publication_authorized'] is False
 return True

def main():
 assert __debug__ and HERE==C['KIT']/'controls' and os.geteuid()==0
 m=runpy.run_path(str(HERE/'source_gate.py'))['source_gate'](HERE)
 admission=C['ref'](KIT/'admission.json');ad=C['bound'](admission)
 iid=os.environ['INVOCATION_ID'];assert len(iid)==32 and int(iid,16)>0
 assert ad['actor']==C['ref'](__file__) and ad['unit']==C['UNIT'] and ad['source']==C['ref'](HERE/'sources.json')
 assert a_check(ad,m)
 assert os.sched_getaffinity(0)==C['CPUS'] and {n for _,n in socket.if_nameindex()}=={'lo'}
 assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+C['UNIT']
 cg=Path('/sys/fs/cgroup/system.slice')/C['UNIT']
 assert int((cg/'memory.max').read_text())==C['RAM'] and (cg/'memory.swap.max').read_text().strip()=='0'
 assert os.statvfs('/tmp').f_frsize*os.statvfs('/tmp').f_blocks==C['TMPFS']
 assert 'noswap' in subprocess.check_output(['findmnt','-n','-T','/tmp','-o','OPTIONS'],text=True).strip().split(',')
 assert Path('/proc/self/ns/net').readlink()!=Path('/proc/1/ns/net').readlink()
 mount_namespace=os.readlink('/proc/self/ns/mnt');assert mount_namespace!=os.readlink('/proc/1/ns/mnt')
 work=Path('/tmp');tree=work/'exact-source';target=work/'worker-target';cargo=work/'cargo-home'
 for p in (tree,target,cargo):p.mkdir(mode=0o700)
 env=dict(PATH=str(Path(m['toolchain']['cargo']['path']).parent)+':/usr/bin:/bin',
          RUSTC=m['toolchain']['rustc']['path'],RUSTDOC=m['toolchain']['rustdoc']['path'],CARGO_HOME=str(cargo),
          CARGO_TARGET_DIR=str(target),TMPDIR='/tmp',CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',
          GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null',
          RUST_MIN_STACK='67108864',LIBCLANG_PATH='/usr/lib/llvm-21/lib',LANG='C',LC_ALL='C')
 runpy.run_path(str(HERE/'materialize.py'))['materialize'](m['tree'],m['revision'],HERE/'worker-sources.json',tree,env,m['source_manifest'])
 dependency_check=runpy.run_path(str(HERE/'dependencies.py'))['check']
 lock_path=tree/'historical-runtime/v1_6_25/Cargo.lock'
 dependency_manifest=dependency_check(lock_path,m['solana'],C['git'])
 donor=C['bound'](C['ref'](HERE/'donor-references.json'))
 assert dependency_manifest==C['bound'](donor['dependencies'])
 dependencies=C['write'](KIT/'output/dependencies.json',dependency_manifest)
 checkout=Path(m['solana']['checkout'])
 assert C['git'](checkout,'rev-parse','HEAD').decode().strip()==m['solana']['revision']
 assert not C['git'](checkout,'status','--porcelain','--untracked-files=no') and (checkout/'.cargo-ok').is_file()
 alias=cargo/'git/checkouts/solana-58d818797bb1766e';alias.mkdir(parents=True)
 (alias/'7de8a55').symlink_to(checkout)
 (cargo/'git/db').symlink_to('/home/ubuntu/.cargo/git/db')
 (cargo/'registry').symlink_to('/home/ubuntu/.cargo/registry')
 features=tomllib.loads((tree/'historical-runtime/v1_6_25/worker/Cargo.toml').read_text())['features']
 assert features[C['FEATURE']]==['epoch227-v1-6-25-qualification'] and features['epoch227-v1-6-25-qualification']==[]
 runs=[];artifact=KIT/'output'/C['PACKAGE'];before=None
 for index,argv in enumerate(C['vectors']()):
  log=KIT/'output'/f'command-{index}.log'
  result=subprocess.run(argv,cwd=tree/'historical-runtime/v1_6_25',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=C['DURATION'],check=False)
  # Compiler output is charged to the cgroup; cap handback before any persistent write.
  assert len(result.stdout)<8<<20
  with log.open('xb') as stream:
   os.fchmod(stream.fileno(),0o400);stream.write(result.stdout);stream.flush();os.fsync(stream.fileno())
  text=result.stdout.decode();assert result.returncode==0,text[-4000:]
  if index:C['exact_test'](text,C['SELECTORS'][index-1])
  runs.append(C['write'](KIT/'output'/f'command-{index}.json',dict(argv=argv,returncode=result.returncode,stdout=text,log=C['ref'](log))))
  current=target/'release'/C['PACKAGE']
  if index==0:
   before=C['ref'](current)['sha256'];assert current.stat().st_size<160<<20
   with current.open('rb') as src,artifact.open('xb') as dst:shutil.copyfileobj(src,dst)
   artifact.chmod(0o500);assert C['ref'](artifact)['sha256']==before
  assert C['ref'](current)['sha256']==before and C['ref'](artifact)['sha256']==before
  assert sum(p.stat().st_blocks*512 for p in (KIT/'output').iterdir())<C['DISK']
 # Exact Git source materialization and toolchain pins remain unchanged after all tests.
 assert runpy.run_path(str(HERE/'source_gate.py'))['source_gate'](HERE)==m
 assert dependency_check(lock_path,m['solana'],C['git'])==dependency_manifest
 for row in json.loads((HERE/'worker-sources.json').read_bytes()):
  assert hashlib.sha256((tree/row['file']).read_bytes()).hexdigest()==row['sha256']
 b=dict(schema='foundation-227-98265248-worker-build-v1',invocation_id=iid,main_pid=os.getpid(),mount_namespace=mount_namespace,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),admission=admission,source_revision=m['revision'],
        source_manifest=m['source_manifest'],commands=C['vectors'](),feature=C['FEATURE'],
        resolved_features=[C['FEATURE'],'epoch227-v1-6-25-qualification'],runs=runs,tests_passed=len(C['SELECTORS']),
        production_before_tests=before,production_after_tests=C['ref'](target/'release'/C['PACKAGE'])['sha256'],
        artifact=C['ref'](artifact),dependencies=dependencies,publication_authorized=False,replay_admitted=False)
 C['validate_build'](m,b,admission,iid)
 print(json.dumps(C['write'](KIT/'output/build.json',b)),flush=True)

if __name__=='__main__':main()
