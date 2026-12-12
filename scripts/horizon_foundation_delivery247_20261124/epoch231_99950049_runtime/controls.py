"""Prepare source overlays for retained 231 only from the measured namespace and profile."""
import argparse,ast,hashlib,json,re,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
N=runpy.run_path(str(HERE/'namespace.py'))
V,T,M=(N[k] for k in ('V','TREE','CHECK'))
D=Path('scripts/horizon_foundation_delivery247_20261124')
OLD=D/'epoch231_99941839_retained'; NEW=D/'epoch231_99950049_retained'
NS=V/'horizon231-99950049-retained-namespace-dec12-v1'
RUNTIME=V/'horizon231-99950049-retained-runtime-dec12-v1'
OPERATOR=V/'horizon231-99950049-retained-operator-dec12-v1'
ROSTER=Path('tools/singleton211-launch/src/native262/foundation_roster')
COL=Path('tools/horizon266-overlap-compare/src')
FLEET=Path('jetstreamer-r2/src/fleet/focused_foundation.rs')
GUARD='938889f9dcca0b4bf271cf8c2cbad985edc3d841f944d132f1e96c8fad81386d'
SCOPE={
 '99941839':'99950049','99_941_839':'99_950_049','22465':'30675','22_465':'30_675','22,465':'30,675',
 '20700':'28000','20_700':'28_000','20,700':'28,000','1765':'2675','1_765':'2_675','1,765':'2,675',
 '15114':'22465','15_114':'22_465','15,114':'22,465','13900':'20700','13_900':'20_700','13,900':'20,700','1214':'1765',
 'retained-operator-dec11-v2':'retained-operator-dec12-v1',
 'HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf':N['BLOCK'],
 '6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi':'DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz',
 '5kGrcggjoKaiK9qZSSQCVEkEvsi2SvTYPGGGfFaKvvJm':'4onquDD1bn5HBRe17FJW7pQrvsLKjVY6wWdqHsUyPqvi',
 '99941838':'99950048','retained231_poh':'retained231_99950049_poh',
 'check-retained231-full-overlap-completion':'check-retained231-99950049-full-overlap-completion',
 'qualify-retained231-poh-source':'qualify-retained231-99950049-poh-source','check-retained231-poh-terminal':'check-retained231-99950049-poh-terminal','check-retained231-poh-transcript':'check-retained231-99950049-poh-transcript'}
def rewrite(text,mapping):
    pattern='|'.join(map(re.escape,sorted(mapping,key=len,reverse=True)))
    preserved=r'(?<![a-f0-9])[a-f0-9]{32,64}(?![a-f0-9])'
    replaced=re.sub(preserved+'|'+pattern,lambda m:mapping.get(m[0],m[0]),text)
    return re.sub(r'(99950049[-a-z0-9]*-)dec11-v1',r'\1dec12-v1',replaced)
def git_verify(rev):
    g=['git','-c','safe.directory='+str(T),'-C',str(T)]
    assert subprocess.check_output(g+['rev-parse','HEAD'],text=True).strip()==rev
    assert not subprocess.check_output(g+['status','--porcelain'])
    subprocess.run(g+['merge-base','--is-ancestor',rev,'origin/account-updates'],check=True)
def stage(v,files,facts):
    assert v.is_absolute();v.mkdir(mode=0o700)
    records={}
    for name,body in files.items():
        p=v/name;assert not Path(name).is_absolute() and '..' not in Path(name).parts
        p.parent.mkdir(parents=True,exist_ok=True);p.write_text(body);records[str(name)]=hashlib.sha256(p.read_bytes()).hexdigest()
        if p.suffix=='.py':ast.parse(body)
    print(json.dumps(M['write'](v/'overlay.json',dict(members=records,facts=facts,producer_started=False,publication_authorized=False))))
def profile_source(ns_sha):
    s=rewrite((T/OLD/'prepare_deployment.py').read_text(),SCOPE)
    s=s.replace('e70f08d3c850087c519e2ca4a75cd93bc766d507740cc8fa9bb3de8fcd14ab93',ns_sha)
    s=s.replace('99934488,99950049]','99934488,99941839,99950049]').replace("p['watcher_cpu']==9","p['watcher_cpu']==6")
    s=N['replace_block'](s,'def validate_cpu_reassignment','def main()',"""def runtime_cpu_profile(p):
 assert (p['producer_cpus'],p['guard_cpu'],p['watcher_cpu'],p['exclusive_cpus'])==('0-5',7,6,'0-7,64-71')
 assert p['properties']['AllowedCPUs']=='0-5'
 result=copy.deepcopy(p)
 result.update(producer_cpus='38-43',guard_cpu=45,watcher_cpu=44,exclusive_cpus='38-45,102-109')
 result['properties']['AllowedCPUs']='38-43'
 assert {k for k in p if p[k]!=result[k]}=={'producer_cpus','guard_cpu','watcher_cpu','exclusive_cpus','properties'}
 assert {k for k in p['properties'] if p['properties'][k]!=result['properties'][k]}=={'AllowedCPUs'}
 return result

""")
    s=s.replace("assert ns['cgroup_drained']", "assert ns['fixture']['cpus']==[7] and request['runtime_proposal']['fixture_cpu']==7\n assert ns['cgroup_drained']")
    s=s.replace("expected_terminal_blockhash=bound(p['source'])['blocks']['terminal']['blockhash']",f"expected_terminal_blockhash='{N['BLOCK']}'")
    return {NEW/'prepare_deployment.py':s}
def measured(namespace_sha,ready_ref,profile_sha,preflight_sha):
    r=N['reference'];br=M['bound']
    ns=br(r(NS/'completion.json',namespace_sha));ready=br(ready_ref);cand=br(ready['candidate_profile'])
    assert ns['cgroup_drained'] is ns['mount_drained'] is True and ns['fixture']['kernel_exec_denials']=={'node':13,'worker':13}
    assert ready['namespace']==r(NS/'completion.json',namespace_sha) and ready['request']==ns['request'] and cand['namespace']==ready['namespace']
    profile=br(r(RUNTIME/'profile.json',profile_sha));pf=br(r(RUNTIME/'preflight.json',preflight_sha))
    assert pf['profile']==r(RUNTIME/'profile.json',profile_sha) and profile['runtime_candidate']==ready['candidate_profile'] and profile['candidate_ready']==ready_ref
    assert profile['worker']==ns['fixture']['images']['worker'] and profile['node']==ns['fixture']['images']['node']
    assert pf['candidate_ready']==ready_ref and pf['namespace']==ready['namespace'] and pf['request']==ready['request']
    assert profile['checkpoint_slots']==[99919374,99926737,99934488,99941839,99950049]
    assert (profile['positions'],profile['blocks'],profile['skips'],profile['strict_overlap_required_positions'])==(30675,28000,2675,22465)
    assert profile['node_plan_inputs']['predecessor_verification']==r(N['PREV'],N['PREV_SHA'])
    assert ns['fixture']['invocation_id'] and ready['checked']['verified'] and ready['namespace_verified']
    assert ready_ref['path']==str(Path(ready['candidate_profile']['path']).with_name('candidate-ready.json'))
    return dict(namespace=namespace_sha,ready=ready_ref,profile=profile_sha,preflight=preflight_sha,parent=profile['parent_drain']['sha256'],node=profile['node']['sha256'],worker=profile['worker']['sha256'],layout=ns['layout']['sha256'],request=ns['request']['sha256'],candidate=ready['candidate_profile']['sha256'],fixture_iid=ns['fixture']['invocation_id'],aliases=len(profile['metadata_aliases']))
def controller_source(name, s):
    projection=(HERE/'projection.py.in').read_text()+'\n'
    if name=='launch.py':
        s=s.replace('from hashlib import file_digest','import hashlib\nfrom hashlib import file_digest')
        s=s.replace('def check_fit(',projection+'def check_fit(')
        s=s.replace('    capacity = roster["capacity"]','    original = roster\n    roster, controller = project_registered_controller(original)\n    capacity = roster["capacity"]')
        s=s.replace('    return {"margins":margins','    assert project_registered_controller(original)[1] == controller\n    return {"registered_controller_227":controller,"margins":margins')
    if name=='verify_private.py':
        s=s.replace('@contextmanager\ndef admission_census',projection+'@contextmanager\ndef admission_census')
        s=s.replace('        yield reply, census','        projected, controller = project_registered_controller(census)\n        yield reply, (census, projected, controller)')
        s=s.replace('as (reply, census):','as (reply, projection):\n        original, census, controller = projection')
        s=s.replace('        shared["assert_same_running"](owners,census)','        shared["assert_same_running"](owners,census)\n        assert project_registered_controller(original)[1] == controller')
    return s

def control_source(f,source,refs):
    mappings=SCOPE|{
        'e70f08d3c850087c519e2ca4a75cd93bc766d507740cc8fa9bb3de8fcd14ab93':f['namespace'],
        '008bbedcd906ac680fab03f2ed9cbb96422d441f37d3195e0089c0228de95151':f['profile'],
        '2d9c568a576bc81002f8bdef2ba9d64dcd0d7440aaa45c51343f05277eb9e47a':f['preflight'],
        'e28a7978b6f4488d7ebe624025dbe950db4e23fad9e2834a5af76eef90a46d2d':f['parent'],
        'e184dd609af9b989fa214a5b0bd3bfb76da819fc91aaf4f5c13df213637102fa':f['node'],'2af55a131aab94e3e686ba342c422d6fcb35db27eec17502ea290a47172d4fc2':f['worker'],
        '72517455d3917915f808b7a8362bc01adbe0853b30270015cf1f598e8424aac4':f['layout'],'ddc5ae3a7fe3d3e0bb5208e6ca2628fb32c97705736f886f146f48b1d0060b3c':f['request'],
        '55895df23e0e4133856c20dc730f59b3':f['fixture_iid'],'ff9a303ea8991226c4a86cf35c17771686e02c3e6ff75fc6c0380d94ab445ff1':f['ready']['sha256'],'a7a9e6ff75363c0c68f2431e25449e49188e66905fce7d9c491023519653bfa7':f['candidate'],
        '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-runtime-profile-actual-dec11-v1':str(Path(f['ready']['path']).parent),
        '8ba5173cefcde531e60ce5a3639afa5af750fe3e757702afd5f081364648be25':N['SOURCE_SHA'],
        'a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269':refs['predecessor_terminal']['sha256'],
        'cce5b609bf1231058f9a1fdb87bffc866c8ac726d74a7a230f8d61dfc36c7d0b':refs['predecessor_verification']['sha256']}
    # Applied only to newly emitted replay and verification scopes. The original
    # namespace proposal and actual CPU7 fixture remain bound by profile_source.
    mappings.update({
        "('0-5',7,6)":"('38-43',45,44)", "'0-7,64-71'":"'38-45,102-109'",
        "selected = set(range(8))":"selected = set(range(38,46))",
        'AllowedCPUs=6':'AllowedCPUs=44','CPUAffinity=6':'CPUAffinity=44',
        '["AllowedCPUs"]!="6"':'["AllowedCPUs"]!="44"','["AllowedCPUs"]=="6"':'["AllowedCPUs"]=="44"',
        '(DISPATCH,"6",':'(DISPATCH,"44",','"0-3"':'"38-41"','[0,1,2,3]':'[38,39,40,41]',
        '{0,1,2,3}':'{38,39,40,41}','{0,1,2,3,64,65,66,67}':'{38,39,40,41,102,103,104,105}',
        '[64,65,66,67]':'[102,103,104,105]','AllowedCPUs=0-3':'AllowedCPUs=38-41','CPUAffinity=0-3':'CPUAffinity=38-41',
        '..DIRECT_99926737_231':'cpus: "38-43", ..DIRECT_99926737_231',
        'all_cpus: "0-7"':'all_cpus: "38-45"','"0-7,64-71"':'"38-45,102-109"',
        'guard_cpu: 7, terminal_cpu: 6':'guard_cpu: 45, terminal_cpu: 44','"6,70"':'"44,108"',
        'terminal_cpu,6':'terminal_cpu,44','guard_cpu,7':'guard_cpu,45','in 0..8':'in 38..46',
        '["6","70","7","71"]':'["44","108","45","109"]','"0-5"':'"38-43"',
        '["guard_cpu"]==7':'["guard_cpu"]==45','["watcher_cpu"]==6':'["watcher_cpu"]==44',
        'admin_cores: ("6",':'admin_cores: ("44",','"0-3,64-67"':'"38-41,102-105"',
    })
    def change(s):
        return re.sub(r'99934488,(\s*)99950049\]',r'99934488,\g<1>99941839,\g<1>99950049]',rewrite(s,mappings))
    out={};read=lambda p:(T/p).read_text()
    for name in ('launch.py','guarded_startup.py','seal_dispatch.py','prepare_verification.py','finish_controls.py','verify_private.py'):
        s=controller_source(name,change(read(OLD/name)))
        if name=='launch.py':
            s=s.replace("len(layout['metadata_aliases'])==11",f"len(layout['metadata_aliases'])=={f['aliases']}")
            s=N['replace_block'](s,"    full=bound(profile['node_plan_inputs']['predecessor_verification'])","    for image in (profile['guard'],HOOK,SEALER)", (HERE/'operator_predecessor.py.in').read_text())
            s=s.replace("directory=OPERATOR if name in ('launch.py','guarded_startup.py','seal_dispatch.py') else STATE","directory=OPERATOR")
        if name=='finish_controls.py':
            s=s.replace("STATE/'launch.py'","HERE/'launch.py'").replace("STATE/'prepare_verification.py'","HERE/'prepare_verification.py'").replace("for directory in (STATE,):","for directory in (STATE,HERE):")
        if name=='prepare_verification.py':
            s=s.replace('RUNTIME/"launch.py"','Path(__file__).with_name("launch.py")')
        out[NEW/name]=s
    out.update(profile_source(f['namespace']))
    controls=runpy.run_path(str(HERE/'enroll.py'));out.update(controls['enroll'](T,change,f,refs))
    collector=runpy.run_path(str(HERE/'collector.py'));out.update(collector['enroll'](T,change,f,refs,source))
    return out
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('action',choices=('profile','controls','operator'));a.add_argument('--revision',required=True);a.add_argument('--stage',type=Path,required=True);a.add_argument('--namespace',required=True);a.add_argument('--ready',nargs=2);a.add_argument('--profile');a.add_argument('--preflight');v=a.parse_args();git_verify(v.revision);N['prior']()
    ns=M['bound'](N['reference'](NS/'completion.json',v.namespace));assert ns['unit']=='qa-foundation-231-99950049-retained-namespace-dec12-v1.service' and ns['cgroup_drained'] and ns['fixture']['kernel_exec_denials']=={'node':13,'worker':13}
    if v.action=='profile':
        stage(v.stage,profile_source(v.namespace),{'namespace':v.namespace});return
    f=measured(v.namespace,N['reference'](*v.ready),v.profile,v.preflight)
    if v.action=='controls':
        stage(v.stage,control_source(f,*N['prior']()),f);return
    # At this stage Git already contains the generated operator members.
    names=['launch.py','guarded_startup.py','seal_dispatch.py','prepare_deployment.py','prepare_verification.py','finish_controls.py','verify_private.py']
    members=[]
    for name in names:
        path=T/NEW/name;body=path.read_bytes();assert body==subprocess.check_output(['git','-c','safe.directory='+str(T),'-C',T,'show','origin/account-updates:'+str(NEW/name)])
        members.append(dict(name=name,source=str(path),sha256=hashlib.sha256(body).hexdigest(),mode=0o444))
    v.stage.mkdir(mode=0o700);print(json.dumps(M['write'](v.stage/'operator-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(OPERATOR),members=members))))
if __name__=='__main__':main()
