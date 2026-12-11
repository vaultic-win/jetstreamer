"""Production-predicate tests; only small owned metadata fixtures are mutated."""
from pathlib import Path
from unittest import mock
import copy,hashlib,json,os,runpy,tempfile
H=runpy.run_path(str(Path(__file__).with_name('depinfo.py')))
identity=H['identity'];validate=H['validate_declared_paths'];validate_depinfo=H['validate_depinfo']
def ref(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def row(p):return {'reference':ref(p),'identity':identity(p.stat())}
def run_tests(parent):
 results=[]
 def case(name,change=None,expected=False,read_race=False,body_change=None):
  with tempfile.TemporaryDirectory(prefix='depinfo-',dir=parent) as temp:
   tree=Path(temp)/'tree';a=tree/'tools/src/bin/main.rs';b=tree/'scripts/source.json'
   a.parent.mkdir(parents=True);b.parent.mkdir(parents=True);a.write_bytes(b'fn main() {}\n');b.write_bytes(b'{"bound":true}\n')
   inputs=[row(a),row(b)];spelling=str(a.parent/'../../../scripts/source.json');declared=[str(a),spelling]
   output='/tmp/retained-helper-tests';body=output+'.d: '+' '.join(declared)+'\n\n'+output+': '+' '.join(declared)+'\n'
   if change:change(tree,a,b,inputs,declared)
   body=output+'.d: '+' '.join(declared)+'\n' if change else body
   if body_change:body=body_change(body)
   original=hashlib.file_digest
   def mutating(stream,algorithm):
    value=original(stream,algorithm)
    # The actual opened expected source is changed after hashing but before fstat.
    with a.open('ab') as f:f.write(b'changed-during-read')
    return value
   try:
    if read_race:
     with mock.patch('hashlib.file_digest',mutating):proof=validate_depinfo(body,output,inputs,tree)
    else:proof=validate_depinfo(body,output,inputs,tree)
    accepted=True
   except (AssertionError,FileNotFoundError,NotADirectoryError,OSError):accepted=False
   assert accepted==expected,(name,accepted,expected)
   if expected:assert proof['canonical_source_paths']==[str(a),str(b)] and proof['declared_source_paths']==declared
   results.append({'name':name,'passed':True,'expected_acceptance':expected})
 case('canonical and dot-dot spelling accepts exact bytes and identity',expected=True)
 case('already canonical spelling accepts',lambda t,a,b,i,d:d.__setitem__(1,str(b)),True)
 case('missing source rejects',lambda t,a,b,i,d:b.unlink())
 def foreign(t,a,b,i,d):
  p=t/'foreign.json';p.write_bytes(b.read_bytes());d[1]=str(p)
 case('foreign same-byte file rejects',foreign)
 def final_link(t,a,b,i,d):
  p=t/'scripts/alias.json';p.symlink_to(b);d[1]=str(p)
 case('final symlink to expected source rejects',final_link)
 def directory_link(t,a,b,i,d):
  p=t/'alias';p.symlink_to(t/'scripts',target_is_directory=True);d[1]=str(p/'source.json')
 case('directory symlink to expected source rejects',directory_link)
 case('tree escape and return rejects',lambda t,a,b,i,d:d.__setitem__(1,str(t)+'/../tree/scripts/source.json'))
 case('duplicate normalized source rejects',lambda t,a,b,i,d:d.__setitem__(1,str(a)))
 case('missing declared source rejects',lambda t,a,b,i,d:d.pop())
 case('relative spelling rejects',lambda t,a,b,i,d:d.__setitem__(1,'scripts/source.json'))
 case('changed hash with current metadata rejects',lambda t,a,b,i,d:i[1]['reference'].__setitem__('sha256','0'*64))
 def replacement(t,a,b,i,d):
  tmp=t/'replacement';tmp.write_bytes(b.read_bytes());tmp.replace(b)
 case('same-byte inode replacement rejects',replacement)
 case('changed ownership metadata rejects',lambda t,a,b,i,d:i[1]['identity'].__setitem__('st_uid',999))
 def hardlink(t,a,b,i,d):
  os.link(b,t/'alias-hardlink');i[1]['identity']=identity(b.stat())
 case('hardlinked source rejects even if manifest updated',hardlink)
 case('source mutation during hashing rejects',read_race=True)
 case('foreign dep-info target rejects',body_change=lambda b:b.replace('/tmp/retained-helper-tests.d:','/tmp/foreign.d:',1))
 case('backslash escape rejects',lambda t,a,b,i,d:d.__setitem__(1,d[1]+'\\'))
 return results
if __name__=='__main__':
 import sys
 print(json.dumps({'synthetic_metadata_tests':run_tests(sys.argv[1]),'compiler_executed':False,'runtime_mutated':False},indent=2))
