"""Create a separate checked E231 Cargo cache only under the admitted copy unit."""
import fcntl,hashlib,json,os,runpy,subprocess,sys,time,datetime,socket
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'));Q=runpy.run_path(str(HERE/'qualified_release.py'));C=runpy.run_path(str(HERE/'custody.py'));D=runpy.run_path(str(HERE/'donor.py'))
KIT=M['CLONE'];UNIT='qa-foundation-231-99958116-parent-cargo-clone-dec12-v1.service'
ref,bound,run,save=(M[k] for k in ('ref','bound','run','save'))

def products(d,read):
    build=read(d['build']);result={}
    for key in ('cargo_artifacts','test_cargo_artifacts'):
        for row in read(build[key]):
            for f in row['filenames']:
                name=f['image_relative_path'];p=Path(name)
                assert not p.is_absolute() and '..' not in p.parts and p.parts[0]=='target'
                assert result.setdefault(name,f['sha256'])==f['sha256']
    assert len(result)==d['unique_cargo_files_rehashed_from_unmounted_ext4']==1981
    for name,sha in [('build-'+d['invocation']+'.jsonl',d['cargo_build_stream_sha256']),('test-build-'+d['invocation']+'.jsonl',d['cargo_test_stream_sha256']),('target/release/jetstreamer-node.d',d['cargo_source_depfile_sha256']),(d['native_build_script_output_image_path'],d['native_build_script_output_sha256'])]:assert name not in result;result[name]=sha
    cfg=read(d['preparation'])['exact_compiler_recipe']['parent'];result['sealed-native/librocksdb.a']=cfg['static_rocksdb']['sha256']
    return result

def readback(image,files):
    for name,digest in files.items():
        assert '"' not in name and not Path(name).is_absolute() and '..' not in Path(name).parts
        with subprocess.Popen(['/usr/sbin/debugfs','-R','cat "/'+name+'"',str(image)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as cmd:
            with cmd.stdout as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
            assert cmd.wait()==0 and actual==digest,(name,actual,digest)
    return hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def remaining(deadline,seconds):
    assert time.time()+seconds<datetime.datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp(),'copy or readback window exhausted'

def start(report):
    assert HERE==KIT/'controls' and not M['IMAGE'].exists() and not (KIT/'admission.json').exists()
    release=Q['native'](Q['RELEASE'],bound,ref,M['success']);native=bound(release['build'])
    binding=bound(ref(HERE/'clone-binding.json'));repo=Path(binding['operator_checkout'])
    assert binding['native_release']==Q['RELEASE']
    for name,r in binding['members'].items():assert ref(HERE/name)==r
    Q['current_sources'](repo,native)
    deadline=Q['report'](report,Q['RELEASE'],bound,ref,M['success'],lambda b:Q['current_sources'](repo,b));remaining(deadline,420)
    M['no_unit'](UNIT)
    folder=M['V']/('horizon262-foundation-roster-231-99958116-clone-'+str(time.time_ns()))
    census_ref=json.loads(run(release['roster']['path'],folder,'--active-census-ready-226'));census=bound(census_ref)
    with M['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert Q['report'](report,Q['RELEASE'],bound,ref,M['success'])==deadline
        donor=M['donor_binding'](D['DONOR']);seed=C['metadata'](M['SEED_IMAGE'])
        assert (seed['device'],seed['inode'],seed['mode'],seed['uid'],seed['gid'],seed['links'],seed['bytes'])==(66305,6275088,0o100600,0,0,1,M['IMAGE_BYTES'])
        C['check_donor_image'](donor,seed);C['no_consumers'](seed)
        assert run('blkid','-p','-s','UUID','-o','value',M['SEED_IMAGE'])==M['SEED_UUID']
        fit=runpy.run_path(str(HERE/'fit.py'))['live'](census,KIT,{6,7},1<<30,M['IMAGE_BYTES']+(256<<20))
        remaining(deadline,420)
        admission=save(KIT/'admission.json',dict(actor=ref(__file__),unit=UNIT,donor=D['DONOR'],seed=seed,report=report,native_release=Q['RELEASE'],census=census_ref,fit=fit,deadline=deadline,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),cpus=[6,7],seconds=360,memory=1<<30,swap=0))
        props=['AllowedCPUs=6-7','CPUAffinity=6-7','MemoryMax=1G','MemorySwapMax=0','TasksMax=64','RuntimeMaxSec=360','Restart=no','KillMode=control-group','PrivateNetwork=yes','PrivateDevices=yes','ProtectHome=read-only','ProtectSystem=strict','ReadWritePaths='+str(KIT),'UMask=0077','StandardOutput=append:'+str(KIT/'clone.log'),'StandardError=append:'+str(KIT/'clone.log')]
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+p for p in props],'--','/usr/bin/python3','-IB',__file__,'copy')
        owner=M['props'](UNIT,['InvocationID','MainPID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax']);assert int(owner['MainPID'])>0 and owner['AllowedCPUs']=='6-7'
        print(json.dumps(save(KIT/'launch.json',dict(admission=admission,owner=owner,properties=props))))

def copy():
    a=bound(ref(KIT/'admission.json'));assert a['actor']==ref(__file__) and a['unit']==UNIT and os.sched_getaffinity(0)=={6,7}
    assert {name for _,name in socket.if_nameindex()}=={'lo'}
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+UNIT
    cg=Path('/sys/fs/cgroup/system.slice')/UNIT;assert (cg/'memory.max').read_text().strip()==str(1<<30) and (cg/'memory.swap.max').read_text().strip()=='0'
    mount=lambda p:run('findmnt','-T',str(p),'-no','OPTIONS').split(',')
    assert 'ro' in mount(M['SEED_IMAGE']) and 'rw' in mount(KIT)
    remaining(a['deadline'],360);d=D['metadata'](D['DONOR'],bound);seed=C['metadata'](M['SEED_IMAGE']);assert seed==a['seed'];C['check_donor_image'](d,seed)
    # Full immutable seed equality plus every donor-declared product before and after the UUID edit.
    files=products(d,bound);seed_sha=ref(M['SEED_IMAGE'])['sha256'];assert C['metadata'](M['SEED_IMAGE'])==seed
    assert not M['IMAGE'].exists();subprocess.run(['/usr/bin/cp','--sparse=always','--reflink=never','--no-clobber',str(M['SEED_IMAGE']),str(M['IMAGE'])],check=True)
    os.chmod(M['IMAGE'],0o600);clone_sha=ref(M['IMAGE'])['sha256'];assert clone_sha==seed_sha
    before=readback(M['IMAGE'],files)
    subprocess.run(['/usr/sbin/tune2fs','-U',M['IMAGE_UUID'],str(M['IMAGE'])],check=True,stdout=subprocess.DEVNULL)
    fsck=subprocess.check_output(['/usr/sbin/e2fsck','-fn',str(M['IMAGE'])],stderr=subprocess.STDOUT).decode()
    after=readback(M['IMAGE'],files);assert before==after
    assert run('blkid','-p','-s','UUID','-o','value',M['IMAGE'])==M['IMAGE_UUID']
    with M['IMAGE'].open('rb') as f:os.fsync(f.fileno())
    assert C['metadata'](M['SEED_IMAGE'])==seed
    image=C['metadata'](M['IMAGE']);assert image['inode']!=seed['inode']
    save(KIT/'copy.json',dict(invocation_id=os.environ['INVOCATION_ID'],admission=ref(KIT/'admission.json'),donor=D['DONOR'],original_image=seed|dict(filesystem_uuid=M['SEED_UUID']),image=image|dict(filesystem_uuid=M['IMAGE_UUID']),original_sha256=seed_sha,clone_sha256_before_uuid_change=clone_sha,declared_cache_products=dict(files_checked=len(files),before_uuid=before,after_uuid=after),unmounted_filesystem_check=fsck))

def finish():
    launch=bound(ref(KIT/'launch.json'));a=bound(launch['admission']);result=bound(ref(KIT/'copy.json'));iid=launch['owner']['InvocationID']
    assert result['invocation_id']==iid and result['admission']==launch['admission']
    events=[json.loads(x) for x in run('journalctl','-b','-u',UNIT,'-o','json','--no-pager').splitlines()]
    close=[x for x in events if x.get('_PID')=='1' and x.get('INVOCATION_ID')==iid and x.get('MESSAGE','').endswith('Deactivated successfully.')];assert len(close)==1
    M['success'](UNIT,iid,close[0]['__CURSOR'],a['boot_id'])
    d=M['donor_binding'](D['DONOR']);assert C['metadata'](M['SEED_IMAGE'])==a['seed']
    image=C['metadata'](M['IMAGE']);assert image=={k:v for k,v in result['image'].items() if k!='filesystem_uuid'}
    C['no_consumers'](a['seed']);checks=C['no_consumers'](image)
    c=dict(result,schema='foundation-231-99958116-cache-clone-v1',donor_invocation=d['invocation'],boot_id=d['boot_id'],launch=ref(KIT/'launch.json'),copy=ref(KIT/'copy.json'),copy_pid1_success=close[0]['__CURSOR'],copy_cgroup_drained=True,current_loop_devices=0,direct_consumers=0,consumer_check=checks,replay_admitted=False,publication_authorized=False,capture_actor=ref(__file__),capture_common=ref(HERE/'common.py'),cache_artifacts_trusted=False,requires_complete_cargo_readback=True)
    M['released_fields'](c,D['DONOR'],d);print(json.dumps(save(KIT/'custody.json',c)))

if __name__=='__main__':
    assert __debug__ and os.geteuid()==0
    if sys.argv[1]=='start':assert len(sys.argv)==4;start(dict(path=sys.argv[2],sha256=sys.argv[3]))
    elif sys.argv[1]=='copy':assert len(sys.argv)==2;copy()
    elif sys.argv[1]=='finish':
        assert len(sys.argv)==2
        with M['LOCK'].open('rb') as lock:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);finish()
    else:raise AssertionError('unsupported clone action')
