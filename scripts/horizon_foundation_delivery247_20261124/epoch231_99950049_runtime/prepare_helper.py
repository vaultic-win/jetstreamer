"""Prepare the bounded namespace consumer from the remotely contained successor overlay."""
import argparse,ast,json,hashlib,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
N=runpy.run_path(str(HERE/'namespace.py'))
TREE=N['TREE'];V=N['V'];M=N['CHECK'];P=N['PARENT']
PRICING=HERE.parent/'epoch212_91671049_parent'
OLD=V/'horizon231-99941839-namespace-helper-build-dec11-v1'
KIT=V/'horizon231-99950049-namespace-helper-build-dec12-v1'
REL=N['BIN']/'epoch231_99950049_runtime.rs'
ORIG_REV='3c2dcc73570375070af1f186e2230a91fff6815d'
def swap(text,old,new):
    assert old in text,old
    return text.replace(old,new)
def render(rev,source,release_ref):
    oldinputs=M['bound'](M['reference'](OLD/'sources.json'))
    h=hashlib.sha256(source).hexdigest()
    raw=lambda name:M['immutable'](OLD/name).decode()
    def scope(text):
        return text.replace('99941839-namespace-helper-build-dec11','99950049-namespace-helper-build-dec12').replace(ORIG_REV,rev).replace('/home/ubuntu/.jetstreamer-private/foundation231-namespace-helper-qualification-dec11',str(TREE)).replace('epoch231_99941839_runtime.rs',REL.name)
    build=scope(raw('build.py'))
    build=swap(build,'for target,extra in',"""assert src.read_bytes()==(kit/'runtime.rs').read_bytes()==subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',tree,'show',revision+':'+str(src.relative_to(tree))])
for target,extra in""")
    build=swap(build,'[*args,src,*extra', "[*args,kit/'runtime.rs',*extra")
    build=swap(build,'result=dict(source=ref(src)',"result=dict(sealed_source=ref(kit/'runtime.rs'),source=ref(src)")
    verify=scope(raw('verify-drain.py'))
    verify=swap(verify,"b['source']==inputs['source']==ref(inputs['source']['path'])","b['source']==inputs['source'] and b['sealed_source']==ref(KIT/'runtime.rs') and b['sealed_source']['sha256']==b['source']['sha256']")
    verify=swap(verify,"acceptance=save(", """assert hashlib.sha256(subprocess.check_output([*git,'show',REVISION+':'+str(Path(b['source']['path']).relative_to(TREE))])).hexdigest()==b['source']['sha256']
acceptance=save(""").replace('import json,runpy,subprocess','import json,runpy,subprocess,hashlib')
    admit=raw('admit.py').replace('99941839-namespace-helper-build-dec11','99950049-namespace-helper-build-dec12').replace('horizon229-98985338-controls-native-build-dec11-v1',Path(release_ref['path']).parent.name).replace('79c8dbe6fdb642f2a68fcdd3442139b22ba865d801efa302312f538015ca222a',release_ref['sha256'])
    admit=N['replace_block'](admit,'def live(','def main():',"""def live(basis,kit,cpus,ram,disk):
    return runpy.run_path(str(KIT/'fit.py'))['live'](basis,kit,cpus,ram,disk,ref(RELEASE))

""")
    # The retained replay now owns 30–31. Keep both the quote and PID 1 on the shared build cores.
    assert admit.count('30-31')==3 and admit.count('CPUS={30,31}')==1
    admit=admit.replace('30-31','38-39').replace('CPUS={30,31}','CPUS={38,39}')
    commands=[[str(KIT/'runtime.rs') if a==oldinputs['source']['path'] else a.replace(str(OLD),str(KIT)) for a in command] for command in oldinputs['commands']]
    build=swap(build,"for target,extra in [(tests,['--test']),(exe,[])]:subprocess.run([*args,kit/'runtime.rs',*extra,'--emit=link,dep-info','-o',target],check=True)","for index,(target,extra) in enumerate([(tests,['--test']),(exe,[])]):\n cmd=[*args,str(kit/'runtime.rs'),*extra,'--emit=link,dep-info','-o',str(target)];assert cmd==manifest['commands'][index];subprocess.run(cmd,check=True)")
    inputs=oldinputs|dict(commands=commands,source={'path':str(TREE/REL),'sha256':h},revision=rev)
    return {'build.py':build.encode(),'admit.py':admit.encode(),'verify-drain.py':verify.encode(),'sources.json':(json.dumps(inputs,indent=2,sort_keys=True)+'\n').encode(),'fit.py':(PRICING/'fit.py').read_bytes(),'controller227_next.py':(PRICING/'controller227_next.py').read_bytes(),'runtime.rs':source}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--revision',required=True);a.add_argument('--native-release',nargs=2,required=True,metavar=('PATH','SHA256'));a.add_argument('--stage',type=Path,required=True);a.add_argument('--seal',action='store_true');v=a.parse_args()
    assert os.geteuid()==0 and __debug__
    git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
    assert subprocess.check_output(git+['rev-parse','HEAD'],text=True).strip()==v.revision
    assert not subprocess.check_output(git+['status','--porcelain'])
    subprocess.run(git+['merge-base','--is-ancestor',v.revision,'origin/account-updates'],check=True)
    assert (TREE/REL).read_bytes()==subprocess.check_output(git+['show','origin/account-updates:'+str(REL)])
    accepted=M['bound']({'path':str(OLD/'accepted-build.json'),'sha256':'e68d7b4cce7a39b357f7534efff433b276ec47db4ab21c6ac25be78d682b3892'});assert accepted['normal_tests_passed']==10 and accepted['cgroup_drained']
    release_ref=dict(zip(('path','sha256'),v.native_release)); ro=runpy.run_path(str(PRICING/'qualified_release.py'))
    assert ro['generation'](release_ref)==ro['NEXT227']
    release=ro['native'](release_ref,M['bound'],lambda p:M['reference'](Path(p),512<<20),M['closed']);b=M['bound'](release['build'])
    assert b['tests_passed'] and b['artifact']==release['roster'];M['artifact'](b['artifact'])
    for path,h in b['source_hashes'].items():assert hashlib.sha256(subprocess.check_output(git+['show','origin/account-updates:'+path])).hexdigest()==h
    stage=v.stage;assert stage.is_absolute() and not KIT.exists();stage.mkdir(mode=0o700)
    rows=[]
    for name,body in render(v.revision,(TREE/REL).read_bytes(),release_ref).items():
        if name.endswith('.py'):ast.parse(body)
        r=M['write'](stage/name,body);rows.append(dict(name=name,source=r['path'],sha256=r['sha256'],mode=0o444))
    plan=M['write'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=rows))
    if v.seal:
        sealer=V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment';sha='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        assert M['reference'](sealer,128<<20)['sha256']==sha
        subprocess.run([sealer,plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sha],check=True)
        (KIT/'output').mkdir(mode=0o700)
    print(json.dumps(plan))
if __name__=='__main__':main()
