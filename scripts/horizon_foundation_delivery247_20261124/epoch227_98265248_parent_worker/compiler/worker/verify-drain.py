"""Root-timed post-exit acceptance, with current and predecessor tests and actual PID1 success."""
from pathlib import Path
import json,os,runpy
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
KIT=C['KIT']

def main():
 assert __debug__ and HERE==C['KIT']/'controls' and os.geteuid()==0
 m,checks,_=runpy.run_path(str(HERE/'source_gate.py'))['source_gate'](HERE,host=True)
 q=runpy.run_path(str(HERE/'qualification.py'));assert q['ref'](q['SHARED'])['sha256']==q['SHARED_SHA']
 h=runpy.run_path(str(q['SHARED']))
 launch_ref=C['ref'](KIT/'launch.json');launch=C['bound'](launch_ref);iid=launch['owner']['InvocationID']
 h['drained'](C['UNIT'])
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 cursor=h['clean_success'](C['UNIT'],iid,boot.replace('-',''))
 build_ref=C['ref'](KIT/'output/build.json');b=C['bound'](build_ref)
 ad=C['bound'](launch['admission'])
 assert ad['actor']==C['ref'](HERE/'build.py') and ad['source']==C['ref'](HERE/'sources.json') and ad['unit']==C['UNIT']
 assert runpy.run_path(str(HERE/'build.py'))['a_check'](ad,m)
 assert ad['prefix']==checks['prefix'] and ad['qualified_controls']['release']==checks['qualified_controls']['release']
 assert b['boot_id']==boot and b['main_pid']==int(launch['owner']['MainPID'])
 C['validate_build'](m,b,launch['admission'],iid)
 for r in b['runs']:
  row=C['bound'](r);assert C['ref'](row['log']['path'])==row['log']
  assert Path(row['log']['path']).read_text()==row['stdout']
 dependencies=C['bound'](b['dependencies'])
 check=runpy.run_path(str(HERE/'dependencies.py'))['check']
 assert check(Path(m['tree'])/'historical-runtime/v1_6_25/Cargo.lock',m['solana'],C['git'])==dependencies
 assert C['ref'](b['artifact']['path'])==b['artifact']
 assert not Path('/proc/'+str(b['main_pid'])).exists()
 cg=launch['owner']['ControlGroup'];assert cg=='/system.slice/'+C['UNIT'] and not (Path('/sys/fs/cgroup')/cg.lstrip('/')).exists()
 # No process may still hold the compiler mount namespace, including an ns FD.
 for proc in Path('/proc').glob('[0-9]*'):
  try:
   assert os.readlink(proc/'ns/mnt')!=b['mount_namespace'],proc
   for fd in (proc/'fd').iterdir():
    try:assert os.readlink(fd)!=b['mount_namespace'],fd
    except FileNotFoundError:pass
  except (FileNotFoundError,ProcessLookupError):pass
 assert sum(p.stat().st_blocks*512 for p in (KIT/'output').iterdir())<C['DISK']
 assert runpy.run_path(str(HERE/'source_gate.py'))['source_gate'](HERE)==m
 out=dict(b,launch=launch_ref,build=build_ref,pid1_success=cursor,cgroup_drained=True,private_mount_namespace_drained=True,
          independent_validator=C['ref'](__file__),parent_qualification_pending=True)
 print(json.dumps(C['write'](KIT/'accepted-build.json',out)),flush=True)

if __name__=='__main__':main()
