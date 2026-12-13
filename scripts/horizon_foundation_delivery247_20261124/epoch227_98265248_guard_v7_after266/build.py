"""Guard compiler child: root must separately admit the exact 4 GiB no-swap service."""
from pathlib import Path
import hashlib,json,os,re,runpy,subprocess
KIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v7')
UNIT='qa-foundation-227-98265248-retained-guard-build-dec13-v7.service'

def ref(path):
 p=Path(path);before=p.stat()
 with p.open('rb') as f:
  raw=f.read();assert (before.st_dev,before.st_ino,before.st_size,before.st_ctime_ns)==(os.fstat(f.fileno()).st_dev,os.fstat(f.fileno()).st_ino,os.fstat(f.fileno()).st_size,os.fstat(f.fileno()).st_ctime_ns)
 return dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest())

def bound(ref_):
 p=Path(ref_['path']);assert p.resolve()==p and p.stat().st_uid==0 and not p.stat().st_mode&0o222 and p.stat().st_nlink==1
 assert ref(p)==ref_;return json.loads(p.read_bytes())

def main():
 assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==KIT/'build.py' and os.sched_getaffinity(0)=={38,39}
 iid=os.environ['INVOCATION_ID'];assert re.fullmatch('[0-9a-f]{32}',iid)
 assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+UNIT
 cg=Path('/sys/fs/cgroup/system.slice')/UNIT
 assert (cg/'memory.max').read_text().strip()==str(4<<30) and (cg/'memory.swap.max').read_text().strip()=='0'
 a=bound(ref(KIT/'admission.json'));r=bound(ref(KIT/'compiler-recipe.json'))
 assert a['actor']==ref(__file__) and a['recipe']==ref(KIT/'compiler-recipe.json') and a['unit']==UNIT
 assert a['fit']['ram_bytes']==4<<30 and a['fit']['persistent_bytes']==128<<20 and a['fit']['cpus']==[38,39] and a['fit']['siblings']==[102,103]
 assert a['roster_release']['sha256']=='151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30'
 assert a['control_pair']['activation']['closed264']['drain']['sha256']=='0805c1cbf2aa62004a2da6123e4f9df7c539dfc44d983e0918407bdce1379cb5'
 assert a['control_pair']['active266']['registration']['sha256']=='46f11120373478f81d0bf9d85520e7219208b27887f9e965ddfbfeed81a7c91a'
 assert a['publication_authorized'] is a['production_admitted'] is False
 C=runpy.run_path(str(KIT/'common.py'));C['verify_source'](r,bound(C['ref'](KIT/'source-publication.json')))
 Q=runpy.run_path(str(KIT/'qualify.py'))
 Q['admission_fields'](a,ref(KIT/'compiler-recipe.json'),ref(__file__),a['controls'],ref(KIT/'source-publication.json'))
 assert Q['M']['archived'](a['controls'],bound)==Q['M']['binding'](bound)
 assert r['schema']=='foundation-227-98265248-guard-compiler-recipe-v7' and r['kit']==str(KIT) and r['unit']==UNIT
 for item in [r['compiler'],*r['dependency_identities'],*r['sources'].values()]:assert ref(item['path'])==item
 G=runpy.run_path(str(KIT/'guard_binding.py'));old=bound(G['OLD'])
 assert r['sources']=={n:dict(path=str(KIT/n),sha256=h) for n,h in G['SOURCES'].items()}
 assert r['donor_acceptance']==G['OLD'] and r['failed_fixture']==G['FAILED']
 assert r['compiler']==old['compiler'] and r['dependency_identities']==old['dependencies']
 for kind,argv in old['commands'].items():assert r['commands'][kind]==[s.replace('guard-build-dec13-v4','guard-build-dec13-v7') for s in argv]
 assert r['selected_test_commands']==[['/tmp/guard-tests',n,'--exact','--test-threads=1'] for n in G['TESTS']]
 root=Path(r['checkout']);git=['git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(root),'-C',str(root)]
 assert subprocess.check_output(git+['rev-parse','HEAD'],text=True).strip()==r['source_revision']
 assert not subprocess.check_output(git+['status','--porcelain','--untracked-files=all'])
 subprocess.run(git+['merge-base','--is-ancestor',r['source_revision'],'origin/account-updates'],check=True)
 for name,h in {**r['input_hashes'],**r['source_operator']}.items():
  assert hashlib.sha256(subprocess.check_output(git+['show',r['source_revision']+':'+name])).hexdigest()==h
  assert ref(root/name)['sha256']==h
 opts=subprocess.check_output(['findmnt','-n','-T','/tmp','-o','OPTIONS'],text=True).strip().split(',')
 assert 'noswap' in opts and os.statvfs('/tmp').f_blocks*os.statvfs('/tmp').f_frsize==512<<20
 for name in ('test','production'):subprocess.run(r['commands'][name],cwd=root,check=True,timeout=120)
 selected=[]
 for argv in r['selected_test_commands']:
  text=subprocess.check_output(argv,cwd=root,text=True,timeout=30);assert ('test '+argv[1]+' ... ok') in text.splitlines() and '1 passed; 0 failed; 0 ignored;' in text
  selected.append(dict(argv=argv,output=text))
 text=subprocess.check_output(r['full_test_command'],cwd=root,text=True,timeout=60)
 assert '104 passed; 0 failed; 1 ignored;' in text and 'FAILED' not in text
 guard=KIT/'output/guard';guard.chmod(0o500)
 result=dict(schema='foundation-227-98265248-guard-compiler-result-v7',source_revision=r['source_revision'],source_hashes=G['SOURCES'],source_inputs=r['input_hashes'],
  compiler=r['compiler'],dependencies=r['dependency_identities'],commands=r['commands'],prerequisites=r['prerequisites'],selected_tests=selected,full_test_output=text,
  tests_passed=True,guard=ref(guard),recipe=ref(KIT/'compiler-recipe.json'),admission=ref(KIT/'admission.json'),invocation_id=iid,production_admitted=False,publication_authorized=False)
 assert sum(p.stat().st_blocks*512 for p in (KIT/'output').rglob('*') if p.is_file())<128<<20
 with (KIT/'output/build.json').open('x') as f:
  os.fchmod(f.fileno(),0o400);json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(ref(KIT/'output/build.json')),flush=True)
if __name__=='__main__':main()
