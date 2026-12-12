"""Recheck exact Git source separately from immutable deployment references."""
from pathlib import Path
import os,stat,hashlib,subprocess
FIELDS=('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_uid','st_gid','st_mode','st_nlink')
def source_reference(path,tree,revision,expected,expected_identity):
 path,tree=Path(path),Path(tree)
 assert path.resolve()==path and tree.resolve()==tree and path.is_relative_to(tree)
 g=['git','-c','safe.directory='+str(tree),'-C',str(tree)]
 env=os.environ|{'GIT_OPTIONAL_LOCKS':'0'}
 def git(*args):return subprocess.check_output(g+list(args),env=env)
 assert git('rev-parse','HEAD').decode().strip()==revision
 assert not git('status','--porcelain','--untracked-files=all')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb') as f:
  before=os.fstat(f.fileno());body=f.read();after=os.fstat(f.fileno())
 assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
 assert set(expected_identity)==set(FIELDS)
 assert {k:getattr(before,k) for k in FIELDS}==expected_identity, 'source differs from captured original Git metadata'
 identity={k:getattr(before,k) for k in FIELDS}
 assert identity=={k:getattr(after,k) for k in FIELDS}=={k:getattr(path.lstat(),k) for k in FIELDS}
 result={'path':str(path),'sha256':hashlib.sha256(body).hexdigest()};assert result==expected
 assert git('show',revision+':'+path.relative_to(tree).as_posix())==body
 assert git('rev-parse','HEAD').decode().strip()==revision and not git('status','--porcelain','--untracked-files=all')
 assert identity=={k:getattr(path.lstat(),k) for k in FIELDS}
 return result,identity
