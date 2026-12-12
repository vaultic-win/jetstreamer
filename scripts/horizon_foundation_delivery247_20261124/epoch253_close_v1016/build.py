"""Compiler payload for the exact private terminal service. No terminal action."""
from pathlib import Path
import hashlib,json,os,re,subprocess

KIT=Path('/var/lib/jetstreamer/horizon253-terminal-build-dec12-v1')
OUT=KIT/'output'
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation253-close-v1015-dec12')
REV='a319a73e36140e5482b04d296613a0a952eb1682'
UNIT='qa-foundation-253-terminal-build-dec12-v1.service'
PLAN='5417dc914dbcea61c77da0ae2a543b8466412df50c541f7e13bfcefad3960690'
RELEASE='849e62dbc868a737d73cfa2c35c1ec774a8d6bc5fd3f1e5543315bbc2a77f387'
BINS=['horizon-epoch257-commit-source','horizon-epoch256-commit-source','horizon-epoch253-commit-source']

def sha(path):
    p=Path(path)
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def ref(path):
    return dict(path=str(path),sha256=sha(path))

def git(*args):
    return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*args])

def verify(plan):
    assert git('rev-parse','HEAD').decode().strip()==REV and not git('status','--porcelain')
    assert plan['checkout']==str(TREE) and plan['output_directory']==str(OUT)
    assert len(plan['source_hashes'])==27 and not plan['features'] and not plan['rustflags']
    for p,d in plan['source_hashes'].items():
        assert sha(TREE/p)==d==hashlib.sha256(git('show',REV+':'+p)).hexdigest(),p
    assert len(plan['dependencies'])==36
    for r in [plan['compiler'],*plan['dependencies']]:
        p=Path(r['path'])
        assert p.resolve(strict=True)==p and p.stat().st_size==r['size'] and sha(p)==r['sha256'],p

def capture(argv):
    result=subprocess.run(argv,cwd='/tmp',stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=65)
    print(result.stdout,flush=True)
    result.check_returncode()
    return result.stdout

def deps(dest,plan):
    d=Path(str(dest)+'.d')
    names=d.read_text().splitlines()[0].split(': ',1)[1].split()
    found={str(Path(p).relative_to(TREE)):sha(p) for p in names}
    assert found and all(plan['source_hashes'][p]==v for p,v in found.items())
    return found

def main():
    assert __debug__ and os.geteuid()==0 and os.sched_getaffinity(0)=={20,21,22,23}
    cg=Path('/sys/fs/cgroup/system.slice')/UNIT
    assert (cg/'memory.max').read_text().strip()==str(4<<30) and (cg/'memory.swap.max').read_text().strip()=='0'
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+UNIT
    iid=os.environ['INVOCATION_ID']
    assert re.fullmatch('[0-9a-f]{32}',iid)
    assert not list(OUT.iterdir()) and sha(KIT/'sources.json')==PLAN
    m=json.loads((KIT/'sources.json').read_bytes())
    ad=json.loads((KIT/'admission.json').read_bytes())
    assert ad['unit']==UNIT and ad['actor']==ref(Path(__file__)) and ad['source']==ref(KIT/'sources.json')
    assert ad['roster_release']['sha256']==RELEASE and ad['roster_release']==ref(ad['roster_release']['path'])
    assert ad['joint_gate']==ref(KIT/'joint_gate.py') and ad['duration_seconds']==180 and not ad['publication_authorized']
    assert ad['fit']['cpus']==[20,21,22,23] and ad['fit']['siblings']==[84,85,86,87]
    assert ad['fit']['ram_bytes']==4<<30 and ad['fit']['persistent_bytes']==512<<20
    verify(m)
    compiled={};artifacts={};logs={};normal={};extra={}
    assert len(m['compiler_commands'])==6
    for index,argv in enumerate(m['compiler_commands']):
        name=BINS[index//2]+('-tests' if index%2 else '')
        dest=OUT/name
        assert argv[0]==m['compiler']['path'] and argv.count('--extern')==6
        assert ('--test' in argv)==bool(index%2)
        assert f'--emit=dep-info={dest}.d,link={dest}' in argv
        logs[name]=capture(argv)
        compiled[name]=deps(dest,m)
        dest.chmod(0o555)
        artifacts[name]=ref(dest)
    union={p:v for item in compiled.values() for p,v in item.items()}
    assert union=={p:v for p,v in m['source_hashes'].items() if '/src/' in p}
    for label,count in zip(BINS,[7,12,13],strict=True):
        row=m['normal_tests'][label];result=capture(row['command'])
        assert f'{count} passed; 0 failed; 1 ignored;' in result
        assert {name for name in re.findall(r'^test (\S+) \.\.\. ok$',result,re.M)}==set(row['must_pass'])
        normal[label]=result
        row=m['additional_exact_tests'][label];result=capture(row['command'])
        key=row['must_pass']
        assert '1 passed; 0 failed; 0 ignored;' in result and 'test '+key+' ... ok' in result.splitlines()
        assert key not in extra
        extra[key]=result
    donor=json.loads(capture(m['donor_static_command']))
    assert donor['epoch']==256 and donor['control_count']==16 and donor['state']=='static-custody-verified'
    assert donor['control_pins_sha256']=='12f232418905683cc2e40b461e5528e3196ccdd26b43085c0513155c96fc5b59'
    assert donor['registration']['sha256']=='d985e9a9d561615a31c4445e8c25cbb391cf73e10e84bb7c9e300f750c539cc4'
    assert all(donor[k] is False for k in ['terminal_checked','capacity_released','publication_authorized'])
    static=json.loads(capture(m['static_command']))
    assert static['state']=='static-custody-verified' and static['epoch']==253 and static['control_count']==17
    assert static['control_pins_sha256']=='1c0d78d8f751f96efaef3ff2ef357c76cc0967a7145e1383ca9df8f4729c5191'
    assert static['registration']['sha256']=='da0333b4a6b964c673eab2aff10009395356bff95931ca59d461fd96f574e030'
    assert all(static[k] is False for k in ['terminal_checked','capacity_released','publication_authorized'])
    verify(m)
    assert all(ref(row['path'])==row for row in artifacts.values())
    result=dict(schema='foundation-epoch253-terminal-compiler-v1',source_revision=REV,
        source_hashes=m['source_hashes'],compiled_depfiles=compiled,artifact=artifacts[BINS[2]],
        artifacts=artifacts,rustc=m['compiler'],dependencies=m['dependencies'],commands=m['compiler_commands'],
        compiler_logs=logs,normal_tests=normal,additional_exact_tests=extra,tests_passed=True,
        donor_static_custody=donor,static_custody=static,admission=ref(KIT/'admission.json'),inputs=ref(KIT/'sources.json'),invocation_id=iid,
        terminal_observed=False,publication_authorized=False)
    with (OUT/'build.json').open('x') as f:
        os.fchmod(f.fileno(),0o400);json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
if __name__=='__main__':main()
