"""Rerun exact native tests and corrected CLI probes from a read-only retained image."""
import errno,hashlib,json,os,runpy,shutil,socket,stat,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;C=runpy.run_path(str(HERE/'common.py'))
class MountedReader:
 def path(self,p):
  p=Path(p);assert not p.is_absolute() and '..' not in p.parts
  return Path('/work')/p
 def invoke(self,action,p):assert action=='cat';return self.path(p).read_bytes()
 def sha(self,p):return C['ref'](self.path(p))['sha256']
def captured(executable,args,name,iid,env,cwd):
 timed_out=False
 try:
  r=subprocess.run([str(executable),*args],env=env,cwd=cwd,capture_output=True,text=True,timeout=15)
  code,out,err=r.returncode,r.stdout,r.stderr
 except subprocess.TimeoutExpired as e:
  timed_out=True;code=None
  def text(v):return v.decode(errors='replace') if isinstance(v,bytes) else v or ''
  out,err=text(e.stdout),text(e.stderr)
 row=dict(invocation=iid,executable=str(executable),executable_sha256=C['ref'](executable)['sha256'],argv=args,environment=env,cwd=str(cwd),exit_code=code,stdout=out,stderr=err,timed_out=timed_out)
 receipt=C['save'](C['OUT']/(name+'.json'),row)
 return row,receipt

def masked_worker(path):
 p=Path(path);before=p.lstat()
 # systemd masks the executable with its empty mode-000 regular file.
 # CAP_DAC_READ_SEARCH permits opening that placeholder, never execution.
 assert p.resolve()==p and stat.S_ISREG(before.st_mode)
 assert before.st_size==0 and stat.S_IMODE(before.st_mode)==0
 with p.open('rb') as f:
  opened=os.fstat(f.fileno());assert (opened.st_dev,opened.st_ino)==(before.st_dev,before.st_ino)
  content=f.read(1);assert content==b''
 try:
  subprocess.run([str(p)],check=False,timeout=5,capture_output=True)
 except OSError as e:
  denied=e.errno
 else:raise AssertionError('masked worker execution was not denied')
 after=p.lstat();same=all(getattr(before,k)==getattr(after,k) for k in ('st_dev','st_ino','st_size','st_mode','st_mtime_ns','st_ctime_ns'))
 row=dict(path=str(p),regular=True,bytes=before.st_size,permission_bits=stat.S_IMODE(before.st_mode),read_bytes=len(content),exec_errno=denied,identity_unchanged=same,device=before.st_dev,inode=before.st_ino)
 C['masked_worker_contract'](row,p)
 return row

def main():
 assert __debug__ and os.geteuid()==0 and HERE==C['CONTROL']
 b,origin,release=C['check_metadata']();a=C['bound'](C['ref'](C['KIT']/'admission.json'))
 assert a['actor']==C['ref'](__file__) and a['original_compilation_invocation']==C['OLD_IID'] and a['cargo_rerun'] is False
 iid=os.environ['INVOCATION_ID'];assert iid!=C['OLD_IID'] and os.sched_getaffinity(0)=={30,31}
 assert {n for _,n in socket.if_nameindex()}=={'lo'}
 assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+C['UNIT']
 cg=Path('/sys/fs/cgroup/system.slice')/C['UNIT'];assert (cg/'memory.max').read_text().strip()==str(C['MEMORY']) and (cg/'memory.swap.max').read_text().strip()=='0'
 fs,opts=C['run']('findmnt','-T','/work','-no','FSTYPE,OPTIONS').split();assert fs=='ext4' and 'ro' in opts.split(',')
 M=C['original_helpers']();custody=runpy.run_path(str(C['OLD']/'custody.py'))
 assert custody['metadata'](M['IMAGE'])==a['image_before']==origin['image']
 dev=Path('/work').stat().st_dev;backing=Path(f'/sys/dev/block/{os.major(dev)}:{os.minor(dev)}/loop/backing_file').read_text().strip()
 assert Path('/'+backing.lstrip('/')).stat().st_ino==a['image_before']['inode']
 mask=masked_worker(M['WORKER']['path']);mask_ref=C['save'](C['OUT']/'worker-mask.json',mask)
 before=C['original_snapshots'](origin);assert before==a['original_metadata_snapshot']
 reader=MountedReader();retained=C['retained_build'](reader,origin)
 node=reader.path('target/release/jetstreamer-node');harness=reader.path(C['HARNESS'])
 env={'PATH':'/usr/bin:/bin','LANG':'C','RUST_MIN_STACK':'67108864'}
 tests={}
 for index,name in enumerate(origin['recipe']['tests']):
  args=[name,'--exact','--test-threads=1'];row,r=captured(harness,args,'test-'+str(index),iid,env,Path('/tmp'))
  C['validate_transcript'](row,args,iid,C['HARNESS_SHA'],0,['running 1 test','test '+name+' ... ok','test result: ok. 1 passed; 0 failed; 0 ignored;'])
  assert row['stdout'].splitlines().count('test '+name+' ... ok')==1;tests[name]=r
 assert len(tests)==4
 C['PROBE_PARENT'].mkdir(mode=0o700);C['PROBE_ROOT'].mkdir(mode=0o700)
 assert C['PROBE_PARENT'].stat().st_mode&0o777==0o700 and C['PROBE_PARENT'].stat().st_uid==os.geteuid()
 probes={}
 for name,spec in C['probe_specs'](origin['recipe']).items():
  row,r=captured(node,spec['argv'],'probe-'+name,iid,env,C['PROBE_ROOT'])
  C['validate_transcript'](row,spec['argv'],iid,C['PARENT_SHA'],spec['exit_code'],spec['markers']);probes[name]=r
 assert not (C['PROBE_ROOT']/origin['recipe']['bootstrap_name']).exists() and not (C['PROBE_ROOT']/'archive.jet').exists()
 assert C['original_snapshots'](origin)==before and custody['metadata'](M['IMAGE'])==a['image_before']
 with node.open('rb') as src,(C['OUT']/'jetstreamer-node').open('xb') as dst:
  os.fchmod(dst.fileno(),0o500);shutil.copyfileobj(src,dst);dst.flush();os.fsync(dst.fileno())
 assert C['ref'](C['OUT']/'jetstreamer-node')==retained['parent']
 result=dict(schema='foundation-212-parent-artifact-requalification-result-v1',qualification_invocation=iid,original_compilation_invocation=C['OLD_IID'],original_compiler_result='exit-code',cargo_rerun=False,original_failure=C['FAILURE'],private_probe_diagnosis=C['DIAGNOSIS'],source_revision=M['REV'],source=origin['refs']['source'],admission=C['ref'](C['KIT']/'admission.json'),retained_cargo=retained,tests=tests,probes=probes,worker_mask=mask_ref,private_parent_mode=0o700,snapshot_intentionally_absent=True,worker_inaccessible=True,image_unchanged=True,original_metadata_unchanged=True,replay_admitted=False,publication_authorized=False)
 print(json.dumps(C['save'](C['OUT']/'qualification.json',result)))
if __name__=='__main__':main()
