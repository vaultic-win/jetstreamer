"""Root-only lifecycle composition for the accepted Rust strict-overlap actor.

Integrity decisions and comparison remain in the qualified Rust actor. This file
reuses the exact accepted native fitter and controller supplement. No PoH command
or legacy-state write is present. Each resource action is explicitly root-timed.
"""
from pathlib import Path
import fcntl, hashlib, json, os, re, runpy, shlex, stat, subprocess, sys, time

V = Path('/var/lib/jetstreamer')
REPO = Path('/home/ubuntu/workspace/jetstreamer')
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
STAGE = AUDIT/'212-strict-runtime-preparation-dec11-v4'
STATE = V/'horizon212-91656907-strict-overlap-recovery-dec11-v1'
OPERATOR = V/'horizon212-91656907-strict-overlap-operator-dec11-v1'
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch212_strict_recovery/'
REV = '0223c32542cbf4b70870047d1153629b4cf80698'
UNIT = 'foundation-212-91656907-strict-overlap-recovery-v1.service'
COLLECT = 'foundation-212-91656907-strict-overlap-recovery-collect-v1.service'
FIXTURE = 'qa-foundation-212-strict-sandbox-'
OLD = V/'horizon212-91656907-retained-private-verification-v1'
RUNTIME = V/'horizon212-91656907-retained-disk-dec11-v1'
TINY = V/'horizon212-91656907-strict-overlap-actor-build-dec11-v2'
RELEASE = V/'horizon212-227-verification-native-build-dec11-v3/native-roster-release.json'
COMMON = V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
SEALER = V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
LOCK = V/'horizon-seven-publication-controller-v222/cycle.lock'
PINS = {
 str(COMMON): 'c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba',
 str(SEALER): '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853',
 str(TINY/'admit.py'): '26d1257b2f5d0a2ea7dcddd173c38c228ae012dcdd2c39b2e01042402fa8d968',
 str(TINY/'controller227.py'): '4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf',
 str(TINY/'accepted-build.json'): '231c9be961a81335c91eefe0d552b97c61281b32dde551fce8e015e87b8bb29f',
 str(TINY/'output/recover'): '16e53169fb13ef3ef64494e50877db3672442b55521100421e34cd6c1e5577d1',
 str(RELEASE): '9273899e2645180706ccee8e8628d6b228ecbd46133693f28b9cfec6c261cefa',
}
BUILDS = {
 'native':'669d2c853ecab6f70b7bf834269c06a248367bee9edca62e4047bb65486abbdc',
 'collector':'2a703b3d573d3d1e5b3c21ed03d053f154b5640be1ddffb945d57deea77f01c3',
 'fleet':'f7a56e8be1094b6744e4ac3d459b9d9965bf1195a46fc72fc6ddfec3e864986c',
}

def digest(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def command(*args, timeout=90):
    return subprocess.check_output([str(a) for a in args],text=True,timeout=timeout).strip()

def helpers():
    for p,d in PINS.items(): assert digest(p)==d, p
    return runpy.run_path(str(COMMON))

def git(*args):
    return subprocess.check_output(['/usr/bin/git','-c','safe.directory='+str(REPO),'-C',str(REPO),*args],timeout=30)

def source_proof(h, network):
    tip=git('rev-parse','origin/account-updates').decode().strip()
    if network:
        assert git('ls-remote','origin','refs/heads/account-updates').decode().split()[0]==tip, 'Refresh origin before action'
    git('merge-base','--is-ancestor',REV,tip)
    mapping={}
    refs={}
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    for kind,sha in BUILDS.items():
        p=V/f'horizon212-227-verification-{kind}-build-dec11-v3/accepted-build.json'
        r={'path':str(p),'sha256':sha}; b=h['bound'](r)
        assert b['tests_passed'] and b['pid1_success'] and b['source_revision']==REV
        assert h['reference'](b['artifact']['path'])==b['artifact']
        launch=h['bound'](b['launch']);invocation=launch['owner']['InvocationID']
        if 'invocation_id' in b: assert b['invocation_id']==invocation
        h['drained'](f'qa-foundation-212-227-verification-{kind}-build-dec11-v3.service')
        assert h['clean_success'](f'qa-foundation-212-227-verification-{kind}-build-dec11-v3.service',invocation,boot)==b['pid1_success']
        for p,d in b['source_hashes'].items():
            assert hashlib.sha256(git('show',tip+':'+p)).hexdigest()==d, p
            assert mapping.setdefault(p,d)==d
        refs[kind]=r
    tiny=h['bound']({'path':str(TINY/'accepted-build.json'),'sha256':PINS[str(TINY/'accepted-build.json')]})
    assert tiny['tests_passed'] and tiny['cgroup_drained'] and tiny['normal_test_count']==6 and tiny['actual_metadata_test_count']==1
    assert tiny['artifact']==h['reference'](TINY/'output/recover')
    for p,d in tiny['source_hashes'].items(): assert hashlib.sha256(git('show',tip+':'+p)).hexdigest()==d
    # Only new owner branches and two informational controller fields were added.
    # Existing checkpoint227 accounting sources are byte-identical to the original
    # controller binding; supplement still proves actual reserve algebra at fit.
    binding=json.loads((TINY/'controller227-binding.json').read_bytes())
    for p,d in binding['compiled_source_hashes'].items():
        if p.endswith('/foundation_roster.rs'): continue
        assert mapping[p]==d
    if network:
        for name in ('runtime.py','sandbox.py',UNIT+'.in',COLLECT+'.in'):
            assert hashlib.sha256(git('show',tip+':'+SOURCE+name)).hexdigest()==digest(Path(__file__).parent/name), name
    return dict(revision=tip,compiled_revision=REV,compiled_paths=len(mapping),builds=refs,
                actor_acceptance=h['reference'](TINY/'accepted-build.json'),network_checked=network)

def save(h,p,value): return h['publish'](Path(p),value)

def stage(h):
    proof=source_proof(h,False)
    assert not STATE.exists() and not OPERATOR.exists(), 'Preserve existing generation'
    STAGE.mkdir(mode=0o700)
    plan=dict(schema='foundation-epoch212-strict-overlap-recovery-plan-v1',
      actor={'path':str(STATE/'recover'),'sha256':PINS[str(TINY/'output/recover')]},
      source_sha256='a8e509e9e9ade72c651a145d435a486e36c0639330c0209aac7bf607698d2d5d',
      policy_sha256='040083e555d1c1570d1bc67c9ea839dc7592b3fb5e99e9219c9cb72178951683',
      comparator={'path':str(V/'horizon212-91656907-retained-controls-collector-build-dec11-v2/output/horizon266-overlap-compare'),'sha256':'563fd90432417922e39d0e14f08cea084807407ee3b48cb61f482f18b8ec1969'},
      comparator_acceptance={'path':str(V/'horizon212-91656907-retained-controls-collector-build-dec11-v2/accepted-build.json'),'sha256':'1eeec2d1acf9942daf2ecc3270a6e413528a2647d18dcfd96a3716d920fc11d3'},
      terminal={'path':str(RUNTIME/'terminal.json'),'sha256':'6b59312cb3afc537157013502ed1a7cdd90a074704a1b923ea16e0515a0c3a56'},
      full_poh={'path':str(OLD/'poh-completion.json'),'sha256':'b31c2634a547b5f13d45d2a58755e4810ce1acc9ce0908eb85ad791bc5b1991a'},
      failure={'path':str(AUDIT/'212-91656907-strict-overlap-timeout-v1.json'),'sha256':'a47d7d4259bcc52de646450edd28e6c624207026d92f7ab6a9335f624b3855fa'},
      comparison_timeout_seconds=1800,memory_bytes=5<<30,evidence_bytes=64<<20,
      collection_memory_bytes=1<<30,collection_evidence_bytes=4<<20,replay_authorized=False,publication_authorized=False)
    for k in ('comparator_acceptance','terminal','full_poh','failure'): h['bound'](plan[k])
    pr=save(h,STAGE/'plan.json',plan)
    native=h['bound'](h['reference'](RELEASE))
    assert native['build']==proof['builds']['native']
    runtime_members=[dict(name='recover',source=str(TINY/'output/recover'),sha256=PINS[str(TINY/'output/recover')],mode=0o555),
                     dict(name='plan.json',source=pr['path'],sha256=pr['sha256'],mode=0o444)]
    template_names=[UNIT+'.in',COLLECT+'.in']
    op_members=[]
    for name in ['runtime.py','sandbox.py',*template_names]:
        p=Path(__file__).parent/name
        copied=STAGE/name
        data=p.read_bytes()
        with copied.open('xb') as f:
            os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
        assert digest(copied)==digest(p)
        op_members.append(dict(name=name,source=str(copied),sha256=digest(p),mode=0o444))
    plans={}
    for label,dest,members in [('runtime',STATE,runtime_members),('operator',OPERATOR,op_members)]:
        plans[label]=save(h,STAGE/(label+'-deployment.json'),dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(dest),members=members))
    return save(h,STAGE/'prepared.json',dict(schema='foundation-strict212-runtime-prepared-v1',
      source=proof,plans=plans,plan={'path':str(STATE/'plan.json'),'sha256':pr['sha256']},
      operator_files={m['name']:m['sha256'] for m in op_members},services_started=False,publication_authorized=False))

def seal(h):
    source_proof(h,True)
    prepared=h['bound'](h['reference'](STAGE/'prepared.json'))
    for label in ('runtime','operator'):
        r=prepared['plans'][label];h['bound'](r)
        command(SEALER,r['path'],'--plan-sha256',r['sha256'],'--self-sha256',PINS[str(SEALER)])
    result=json.loads(command(STATE/'recover','check',prepared['plan']['sha256']))
    return save(h,STAGE/'sealed.json',dict(prepared=h['reference'](STAGE/'prepared.json'),
        runtime_seal=h['reference'](STATE/'deployment-seal-receipt.json'),operator_seal=h['reference'](OPERATOR/'deployment-seal-receipt.json'),
        check=result,actual_sandbox_proof_pending=True,services_started=False))

def locked_fit(h):
    release=h['bound'](h['reference'](RELEASE))
    assert h['reference'](release['roster']['path'])==release['roster']
    folder=V/('horizon262-foundation-roster-212-strict-'+str(time.time_ns()))
    cr=json.loads(command(release['roster']['path'],folder,'--active-census-ready-226'))
    census=h['bound'](cr)
    # Native takes its own cycle lock; caller acquires it only after census.
    lock=LOCK.open('rb');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    try:
        supplement=runpy.run_path(str(TINY/'controller227.py'))
        projected,witness=supplement['projected'](census)
        fitter=runpy.run_path(str(TINY/'admit.py'))
        fit=fitter['live'](projected,STATE,{40,41,45},(6<<30)+(512<<20),68<<20)
        supplement['recheck'](witness)
        fit['supplemental_controller227']=witness
        fit['census']=cr;fit['roster_release']=h['reference'](RELEASE)
        fit['admission_controller_memory_bytes']=512<<20
        return lock,fit
    except BaseException:
        lock.close();raise

def admission_controller(h,phase):
    unit='foundation212-strict-overlap-'+phase+'-startup-v1.scope'
    p=h['props'](unit,'ActiveState,ControlGroup,MemoryMax,MemorySwapMax')
    assert p['ActiveState']=='active' and p['MemoryMax']==str(512<<20) and p['MemorySwapMax']=='0'
    assert p['ControlGroup']=='/system.slice/'+unit
    assert Path('/proc/self/cgroup').read_text()=='0::'+p['ControlGroup']+'\n'
    return dict(unit=unit,properties=p,pid=os.getpid(),memory_bytes=512<<20)

def sandbox_policy(qualification,plan_ref,plan,receipts,sandbox_ref):
    q=qualification
    assert q['schema']=='foundation-strict212-sandbox-qualification-v1'
    assert q['plan']==plan_ref and q['services_drained'] is True and q['admission_not_created'] is True
    assert q['full_poh_repeated'] is False and q['publication_authorized'] is False
    assert q['sandbox_script']==sandbox_ref
    assert set(q['phases'])==set(receipts)=={'run','collect'}
    for phase,cpu,ram in [('run','40-41',5<<30),('collect','45',1<<30)]:
        row=q['phases'][phase];r=receipts[phase];unit=FIXTURE+phase+'-v1.service'
        assert row['unit']==r['unit']==unit and row['cgroup_gone'] is True
        assert row['receipt']['path']==str(STATE/('sandbox-'+phase+'.json'))
        assert re.fullmatch('[0-9a-f]{64}',row['receipt']['sha256'])
        assert row['pid1_success'].startswith('s=') and re.fullmatch('[0-9a-f]{32}',r['invocation'])
        assert re.fullmatch('[0-9a-f]{32}',r['boot_id'])
        assert r['schema']=='foundation-strict212-sandbox-proof-v1' and r['phase']==phase
        assert r['plan']==plan_ref and r['actor']==plan['actor']
        assert r['source_sha256']==plan['source_sha256'] and r['policy_sha256']==plan['policy_sha256']
        assert r['sandbox_script']==sandbox_ref
        assert r['capabilities']==6 and r['effective_uids']==r['effective_gids']==['0']*4
        assert r['archive_payload_bytes_read']==0 and r['admission_absent'] is True
        assert r['receipt_create_fsync_readback'] is True and r['publication_authorized'] is False
        owner=r['owner']
        assert owner['Id']==unit and owner['InvocationID']==r['invocation'] and int(owner['MainPID'])>0
        assert owner['AllowedCPUs']==cpu and owner['MemoryMax']==str(ram) and owner['MemorySwapMax']=='0'
        assert owner['ProtectSystem']=='strict' and owner['ProtectHome']=='read-only'
        assert owner['PrivateNetwork']==owner['NoNewPrivileges']=='yes'
        assert owner['ReadWritePaths']==str(STATE)
        protected={str(STATE/n) for n in ('recover','plan.json','deployment-seal-receipt.json','SHA256SUMS')}
        assert protected.issubset(owner['ReadOnlyPaths'].split())
        opened={x['path']:x for x in r['opened']};assert len(opened)==len(r['opened']) and len(opened)>=14
        assert protected.issubset(opened)
        assert all(x['readonly_open'] is True and x['write_rejected_errno']==30 and x['payload_bytes_read']==0 for x in opened.values())

PRODUCTION_FIELDS='Id,LoadState,ActiveState,Transient,DropInPaths,NeedDaemonReload,FragmentPath,Type,User,Group,Slice,ExecStart,ExecStartPre,ExecStartPost,ExecCondition,OnSuccess,OnFailure,After,AllowedCPUs,CPUAffinity,MemoryMax,MemorySwapMax,RuntimeMaxUSec,TimeoutStopUSec,KillMode,Restart,TasksMax,LimitFSIZE,UMask,NoNewPrivileges,PrivateNetwork,PrivateTmp,ProtectSystem,ProtectHome,ReadWritePaths,ReadOnlyPaths,CapabilityBoundingSet,AmbientCapabilities,Environment,EnvironmentFiles,PassEnvironment,RootDirectory,RootImage'

def production_policy(p,unit,plan_sha,admission_sha,fragment):
    collect=unit==COLLECT;assert unit in (UNIT,COLLECT)
    assert p['Id']==unit and p['LoadState']=='loaded' and p['ActiveState']=='inactive'
    assert p['Transient']=='no' and not p['DropInPaths'] and p['NeedDaemonReload']=='no'
    assert p['FragmentPath'] in (fragment,str(Path('/etc/systemd/system')/unit))
    for key in ('ExecStartPre','ExecStartPost','ExecCondition','OnFailure','EnvironmentFiles','PassEnvironment','RootDirectory','RootImage'):
        assert p[key]=='',key
    assert p['Type']=='exec' and p['User']==p['Group']=='root' and p['Slice']=='system.slice'
    argv=[str(STATE/'recover'),'collect' if collect else 'run',plan_sha]
    if not collect:argv.append(admission_sha)
    prefix='{ path='+str(STATE/'recover')+' ; argv[]='+' '.join(argv)+' ; ignore_errors=no ; '
    assert p['ExecStart'].startswith(prefix) and p['ExecStart'].count('argv[]=')==p['ExecStart'].count('{')==1
    assert p['OnSuccess']==('' if collect else COLLECT)
    if collect:assert UNIT in p['After'].split()
    assert p['AllowedCPUs']==('45' if collect else '40-41')
    affinity=set()
    for token in p['CPUAffinity'].replace(',',' ').split():
        first,_,last=token.partition('-');affinity.update(range(int(first),int(last or first)+1))
    assert affinity==({45} if collect else {40,41})
    assert p['MemoryMax']==str((1 if collect else 5)<<30) and p['MemorySwapMax']=='0'
    assert p['RuntimeMaxUSec']==('2min' if collect else '33min') and p['TimeoutStopUSec']=='15s'
    assert p['KillMode']=='control-group' and p['Restart']=='no' and p['TasksMax']=='128' and p['LimitFSIZE']=='8388608'
    assert p['UMask']=='0077' and p['NoNewPrivileges']==p['PrivateNetwork']==p['PrivateTmp']=='yes'
    assert p['ProtectSystem']=='strict' and p['ProtectHome']=='read-only'
    assert p['ReadWritePaths'].split()==[str(STATE)]
    assert set(p['ReadOnlyPaths'].split())=={str(STATE/n) for n in ('recover','plan.json','admission.json','deployment-seal-receipt.json','SHA256SUMS')}
    assert set(p['CapabilityBoundingSet'].split())==set(p['AmbientCapabilities'].split())=={'cap_dac_override','cap_dac_read_search'}
    assert set(shlex.split(p['Environment']))=={'RUST_MIN_STACK=67108864','MALLOC_ARENA_MAX=2'}

def fixtures(h):
    controller=admission_controller(h,'sandbox')
    source_proof(h,True)
    prepared=h['bound'](h['reference'](STAGE/'prepared.json'))
    assert h['bound'](h['reference'](STAGE/'sealed.json'))['prepared']==h['reference'](STAGE/'prepared.json')
    assert not (STATE/'admission.json').exists() and not (STATE/'launch.json').exists()
    lock,fit=locked_fit(h)
    with lock:
        fitref=save(h,STAGE/'fixture-fit.json',fit|dict(admission_controller=controller))
        results={}
        for phase,cpu,ram in [('run','40-41','5G'),('collect','45','1G')]:
            name=FIXTURE+phase+'-v1.service'
            assert h['props'](name,'LoadState,ActiveState,Job')==dict(LoadState='not-found',ActiveState='inactive',Job='')
            ro=' '.join(str(STATE/n) for n in ('recover','plan.json','deployment-seal-receipt.json','SHA256SUMS'))
            props=[f'AllowedCPUs={cpu}',f'CPUAffinity={cpu}',f'MemoryMax={ram}','MemorySwapMax=0','RuntimeMaxSec=60s',
              'User=root','Group=root','TasksMax=128','LimitFSIZE=8388608','UMask=0077','KillMode=control-group','Restart=no',
              'NoNewPrivileges=yes','PrivateNetwork=yes','PrivateTmp=yes','ProtectSystem=strict','ProtectHome=read-only',
              f'ReadWritePaths={STATE}',f'ReadOnlyPaths={ro}','CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH',
              'AmbientCapabilities=CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH','Environment=RUST_MIN_STACK=67108864 MALLOC_ARENA_MAX=2']
            argv=['/usr/bin/systemd-run','--quiet','--wait','--service-type=exec','--unit='+name,
                   *('--property='+p for p in props),'--','/usr/bin/python3','-IB',str(OPERATOR/'sandbox.py'),phase,prepared['plan']['sha256'],
                   os.readlink('/proc/self/ns/mnt'),os.readlink('/proc/self/ns/net')]
            subprocess.run(argv,check=True,timeout=80)
            r=h['reference'](STATE/('sandbox-'+phase+'.json')); result=h['bound'](r)
            h['drained'](name)
            cursor=h['clean_success'](name,result['invocation'],result['boot_id'])
            results[phase]=dict(receipt=r,pid1_success=cursor,unit=name,cgroup_gone=True,argv=argv)
        return save(h,STAGE/'sandbox-qualified.json',dict(schema='foundation-strict212-sandbox-qualification-v1',fit=fitref,phases=results,plan=prepared['plan'],sandbox_script=h['reference'](OPERATOR/'sandbox.py'),services_drained=True,
          admission_not_created=True,full_poh_repeated=False,publication_authorized=False))

def install_and_launch(h):
    controller=admission_controller(h,'run')
    source=source_proof(h,True)
    prepared=h['bound'](h['reference'](STAGE/'prepared.json'))
    for name,d in prepared['operator_files'].items(): assert digest(OPERATOR/name)==d
    q=h['bound'](h['reference'](STAGE/'sandbox-qualified.json'))
    plan=h['bound'](prepared['plan'])
    receipts={phase:h['bound'](row['receipt']) for phase,row in q['phases'].items()}
    sandbox_policy(q,prepared['plan'],plan,receipts,h['reference'](OPERATOR/'sandbox.py'))
    h['bound'](q['fit'])
    for phase,x in q['phases'].items():
        r=receipts[phase];h['drained'](x['unit'])
        assert r['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        assert h['clean_success'](x['unit'],r['invocation'],r['boot_id'])==x['pid1_success']
    for unit in (UNIT,COLLECT):
        assert h['props'](unit,'LoadState,ActiveState,Job')==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert not Path('/etc/systemd/system',unit).exists()
    assert not (STATE/'admission.json').exists() and not (STATE/'launch.json').exists()
    command(STATE/'recover','check',prepared['plan']['sha256'])
    lock,fit=locked_fit(h)
    with lock:
        p=h['bound'](prepared['plan'])
        admission=dict(schema='foundation-epoch212-strict-overlap-recovery-admission-v1',plan=prepared['plan'],
           **{k:p[k] for k in ('actor','terminal','full_poh','failure')},
           boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),admitted_unix_ms=int(time.time()*1000),
           publication_authorized=False,source=source,admission_controller=controller,sandbox=h['reference'](STAGE/'sandbox-qualified.json'),
           fit=fit|dict(memory_bytes=5<<30,evidence_bytes=64<<20,cpus=[40,41],siblings=[104,105],
               collection_memory_bytes=1<<30,collection_evidence_bytes=4<<20,collection_cpus=[45],collection_siblings=[109]))
        ar=save(h,STATE/'admission.json',admission)
        rendered={}
        for unit in (COLLECT,UNIT):
            data=(OPERATOR/(unit+'.in')).read_text().replace('@PLAN_SHA@',prepared['plan']['sha256']).replace('@ADMISSION_SHA@',ar['sha256'])
            assert '@PLAN_SHA@' not in data and '@ADMISSION_SHA@' not in data
            path=STAGE/unit
            with path.open('x') as f:
                os.fchmod(f.fileno(),0o444);f.write(data);f.flush();os.fsync(f.fileno())
            rendered[unit]=h['reference'](path)
        command('/usr/bin/systemd-analyze','verify',*(r['path'] for r in rendered.values()))
        for unit,r in rendered.items():os.symlink(r['path'],Path('/etc/systemd/system')/unit)
        command('/usr/bin/systemctl','daemon-reload')
        loaded={}
        for unit in (UNIT,COLLECT):
            pr=h['props'](unit,PRODUCTION_FIELDS)
            production_policy(pr,unit,prepared['plan']['sha256'],ar['sha256'],rendered[unit]['path'])
            assert Path(pr['FragmentPath']).resolve()==Path(rendered[unit]['path'])
            assert h['reference'](rendered[unit]['path'])==rendered[unit]
            loaded[unit]=pr
        assert 0<=int(time.time()*1000)-admission['admitted_unix_ms']<60000, 'Admission aged during installation; preserve and reconcile'
        save(h,STAGE/'installation.json',dict(admission=ar,units=rendered,effective_units=loaded,source=source,sandbox=q,publication_authorized=False))
        command('/usr/bin/systemctl','start',UNIT)
        deadline=time.monotonic()+15
        while not (STATE/'launch.json').exists():
            assert time.monotonic()<deadline,'No actual launch; preserve failure evidence'
            assert h['props'](UNIT,'ActiveState')['ActiveState'] in ('active','activating')
            time.sleep(0.1)
        launch=h['bound'](h['reference'](STATE/'launch.json'))
        assert launch['admission']==ar and launch['plan']==prepared['plan']
        return save(h,STAGE/'root-launch.json',dict(launch=h['reference'](STATE/'launch.json'),admission=ar,
            reserve_until_both_phases_drained=dict(memory_bytes=6<<30,evidence_bytes=68<<20,cpus=[40,41,45],siblings=[104,105,109]),
            full_poh_repeated=False,publication_authorized=False))

def main():
    assert os.geteuid()==0 and __debug__;os.umask(0o077)
    h=helpers()
    actions={'prepare':stage,'seal':seal,'sandbox':fixtures,'launch':install_and_launch}
    assert len(sys.argv)==2 and sys.argv[1] in actions
    print(json.dumps(actions[sys.argv[1]](h)),flush=True)

if __name__=='__main__':main()
