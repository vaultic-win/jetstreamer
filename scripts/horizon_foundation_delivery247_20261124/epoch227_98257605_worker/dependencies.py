"""Run only in the future compiler/acceptance phase; bind locked cached crate bytes."""
from pathlib import Path
import hashlib,json,stat,tomllib

def checked_registry(lock,root):
 rows={}
 for package in lock['package']:
  source=package.get('source','')
  if not source.startswith('registry+'):continue
  assert source=='registry+https://github.com/rust-lang/crates.io-index'
  name=package['name']+'-'+package['version']+'.crate'
  files=sorted((root/'cache').glob('*/'+name));assert files,name
  refs=[]
  for p in files:
   before=p.stat();assert stat.S_ISREG(before.st_mode)
   with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
   after=p.stat();assert before==after and digest==package['checksum'],name
   refs.append(dict(path=str(p),sha256=digest,bytes=after.st_size))
  rows[name]=refs
 assert len(rows)==266
 return rows

def check(lock_path,solana,git):
 lock=tomllib.loads(Path(lock_path).read_text())
 git_packages=[p for p in lock['package'] if p.get('source','').startswith('git+')]
 assert len(git_packages)==15 and all(p['source']=='git+https://github.com/solana-labs/solana.git?rev='+solana['revision']+'#'+solana['revision'] for p in git_packages)
 checkout=Path(solana['checkout'])
 assert git(checkout,'rev-parse','HEAD').decode().strip()==solana['revision']
 assert not git(checkout,'status','--porcelain','--untracked-files=no') and (checkout/'.cargo-ok').is_file()
 return dict(schema='foundation-227-98249569-worker-dependencies-v1',registry=checked_registry(lock,Path('/home/ubuntu/.cargo/registry')),
             solana=solana,git_packages=git_packages,path_packages=[p for p in lock['package'] if not p.get('source')],cargo_lock_sha256=hashlib.sha256(Path(lock_path).read_bytes()).hexdigest())
