"""Normalize rustc dependency spelling while preserving exact source custody."""
from pathlib import Path
import hashlib,os,stat
FIELDS=('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_uid','st_gid','st_mode','st_nlink')
def identity(meta):return {k:getattr(meta,k) for k in FIELDS}
def canonical_dependency(spelling,tree):
 tree=Path(tree)
 assert tree.is_absolute() and tree.resolve(strict=True)==tree and tree.is_dir()
 assert isinstance(spelling,str) and spelling.startswith(str(tree)+'/')
 assert not any(c.isspace() for c in spelling) and '\\' not in spelling and ':' not in spelling
 current=tree
 for component in spelling[len(str(tree))+1:].split('/'):
  assert component not in ('','.'),'ambiguous dependency component'
  if component=='..':
   assert current!=tree,'dependency escapes frozen source tree'
   current=current.parent
  else:
   current=current/component
   observed=current.lstat()
   assert not stat.S_ISLNK(observed.st_mode),'symlink dependency component'
 assert Path(spelling).resolve(strict=True)==current and current.is_relative_to(tree)
 assert stat.S_ISREG(current.lstat().st_mode),'dependency is not regular file'
 return current

def validate_declared_paths(declared,source_inputs,tree):
 assert isinstance(declared,list) and len(declared)==len(source_inputs)>0
 expected={r['reference']['path']:r for r in source_inputs}
 assert len(expected)==len(source_inputs)
 result=[];seen=set()
 for spelling in declared:
  canonical=canonical_dependency(spelling,tree);name=str(canonical)
  assert name in expected and name not in seen,'foreign or duplicate dependency'
  seen.add(name);row=expected[name];saved=row['identity']
  assert set(saved)==set(FIELDS) and identity(canonical.lstat())==saved
  assert saved['st_nlink']==1 and stat.S_ISREG(saved['st_mode'])
  fd=os.open(canonical,os.O_RDONLY|os.O_NOFOLLOW)
  with os.fdopen(fd,'rb') as stream:
   assert identity(os.fstat(stream.fileno()))==saved
   digest=hashlib.file_digest(stream,'sha256').hexdigest()
   assert digest==row['reference']['sha256'],'dependency hash changed'
   assert identity(os.fstat(stream.fileno()))==saved,'dependency changed while hashing'
  assert canonical_dependency(spelling,tree)==canonical
  assert identity(canonical.lstat())==saved,'dependency path changed while hashing'
  result.append(dict(lexical=spelling,canonical=name,reference=row['reference'],identity=saved))
 assert seen==set(expected),'missing dependency'
 return result

def validate_depinfo(body,output,source_inputs,tree):
 assert isinstance(body,str) and body and not body.startswith('\n')
 first=body.splitlines()[0]
 target,separator,right=first.partition(': ')
 assert separator and target in (str(output),str(Path(output).with_suffix('.d'))),'foreign dep-info target'
 declared=right.split()
 assert ' '.join(declared)==right,'ambiguous dep-info escaping'
 rows=validate_declared_paths(declared,source_inputs,tree)
 return dict(declared_source_paths=declared,canonical_source_paths=[r['canonical'] for r in rows],source_identity_proofs=rows)
