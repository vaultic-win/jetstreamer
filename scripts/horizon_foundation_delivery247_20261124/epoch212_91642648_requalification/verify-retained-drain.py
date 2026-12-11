"""Independent retained Cargo/source readback after the new qualifier has drained."""
import datetime,fcntl,hashlib,json,os,runpy,signal,subprocess,tomllib
from pathlib import Path
HERE=Path('/var/lib/jetstreamer/horizon212-91642648-parent-requalification-dec11-v2/controls');C=runpy.run_path(str(HERE/'common.py'))
def validate_qualification(q,origin,admission,iid):
 assert q['schema']=='foundation-212-parent-artifact-requalification-result-v1'
 assert q['qualification_invocation']==iid and iid!=C['OLD_IID'] and q['original_compilation_invocation']==C['OLD_IID']
 assert q['original_compiler_result']=='exit-code' and q['cargo_rerun'] is False
 assert q['original_failure']==C['FAILURE'] and q['private_probe_diagnosis']==C['DIAGNOSIS'] and q['source']==origin['refs']['source']
 assert q['source_revision']==origin['recipe']['commit'] and q['admission']==admission
 assert q['private_parent_mode']==0o700
 for k in ('snapshot_intentionally_absent','worker_inaccessible','image_unchanged','original_metadata_unchanged'):assert q[k] is True
 assert q['replay_admitted'] is q['publication_authorized'] is False
 assert set(q['tests'])==set(origin['recipe']['tests']) and len(q['tests'])==4
 assert set(q['probes'])==set(C['probe_specs'](origin['recipe']))

def validate():
 assert __debug__ and os.geteuid()==0 and HERE==C['CONTROL']
 b,origin,release=C['check_metadata']();M=C['original_helpers']();C['original_failed_and_drained'](origin)
 ar=C['ref'](C['KIT']/'admission.json');a=C['bound'](ar);lr=C['ref'](C['KIT']/'launch.json');launch=C['bound'](lr)
 assert launch['admission']==ar and launch['cargo_rerun'] is False and a['cargo_rerun'] is False and a['image_readonly'] is True
 assert a['binding']==C['ref'](C['CONTROL']/'binding.json') and a['actor']==C['ref'](C['CONTROL']/'qualify.py') and a['unit']==C['UNIT']
 owner=launch['owner'];iid=owner['InvocationID'];assert owner['AllowedCPUs']=='30-31' and owner['MemoryMax']==str(C['MEMORY']) and owner['MemorySwapMax']=='0'
 assert owner['ControlGroup']=='/system.slice/'+C['UNIT'] and iid!=C['OLD_IID'] and min(a['fit']['margins'].values())>=0
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();assert a['boot_id']==boot
 events=[json.loads(l) for l in C['run']('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+C['UNIT'],'INVOCATION_ID='+iid).splitlines()]
 success=[r for r in events if r.get('MESSAGE','').endswith('Deactivated successfully.')];assert len(success)==1
 M['success'](C['UNIT'],iid,success[0]['__CURSOR'],boot)
 qr=C['ref'](C['OUT']/'qualification.json');q=C['bound'](qr);validate_qualification(q,origin,ar,iid)
 assert q['worker_mask']['path']==str(C['OUT']/'worker-mask.json');C['masked_worker_contract'](C['bound'](q['worker_mask']),M['WORKER']['path'])
 assert C['original_snapshots'](origin)==a['original_metadata_snapshot']
 env={'PATH':'/usr/bin:/bin','LANG':'C','RUST_MIN_STACK':'67108864'}
 for index,name in enumerate(origin['recipe']['tests']):
  rr=q['tests'][name];assert rr['path']==str(C['OUT']/('test-'+str(index)+'.json'));row=C['bound'](rr)
  C['validate_transcript'](row,[name,'--exact','--test-threads=1'],iid,C['HARNESS_SHA'],0,['running 1 test','test '+name+' ... ok','test result: ok. 1 passed; 0 failed; 0 ignored;'])
  assert row['stdout'].splitlines().count('test '+name+' ... ok')==1 and row['executable']=='/work/'+C['HARNESS'] and row['environment']==env and row['cwd']=='/tmp'
 for name,spec in C['probe_specs'](origin['recipe']).items():
  rr=q['probes'][name];assert rr['path']==str(C['OUT']/('probe-'+name+'.json'));row=C['bound'](rr)
  C['validate_transcript'](row,spec['argv'],iid,C['PARENT_SHA'],spec['exit_code'],spec['markers'])
  assert row['executable']=='/work/target/release/jetstreamer-node' and row['environment']==env and row['cwd']==str(C['PROBE_ROOT'])
 retained=q['retained_cargo'];assert retained['parent']==C['ref'](C['OUT']/'jetstreamer-node') and retained['parent']['sha256']==C['PARENT_SHA']
 p=C['OUT']/'jetstreamer-node';assert p.stat().st_mode&0o777==0o500 and p.stat().st_uid==0 and p.stat().st_nlink==1
 source=origin['source'];recipe=origin['recipe'];assert source['cargo_lock']==C['ref'](M['REPO']/'Cargo.lock')
 assert source['build_cargo']['sha256']==recipe['toolchain']['cargo']['sha256'] and source['rustc']['sha256']==recipe['toolchain']['rustc']['sha256']
 for r in recipe['toolchain'].values():assert C['ref'](r['path'])['sha256']==r['sha256']
 assert source['linker_wrapper']==origin['admission']['linker_wrapper']==C['ref'](C['OLD']/'parent-link.py')
 assert source['native_rocks']=={k:v for k,v in recipe['static_rocksdb'].items() if k in ('path','sha256')}
 registry={p['name']+'-'+p['version']+'.crate':p['checksum'] for p in tomllib.loads((M['REPO']/'Cargo.lock').read_text())['package'] if p.get('source')}
 assert len(registry)==1171 and registry==C['bound'](source['registry_packages'])
 for name,sha in registry.items():
  matches=list(Path('/home/ubuntu/.cargo/registry/cache').glob('*/'+name));assert matches and all(C['ref'](p)['sha256']==sha for p in matches),name
 custody=runpy.run_path(str(C['OLD']/'custody.py'));before=custody['metadata'](M['IMAGE']);assert before==a['image_before']==origin['image'];custody['no_consumers'](before)
 R=runpy.run_path(str(C['OLD']/'cargo_readback.py'));W=runpy.run_path(str(C['OLD']/'source_watches.py'))
 with M['IMAGE'].open('rb') as opened:
  assert (os.fstat(opened.fileno()).st_dev,os.fstat(opened.fileno()).st_ino)==(before['device'],before['inode'])
  reader=R['Readback'](opened.fileno());opts={'pass_fds':(opened.fileno(),)}
  uuid=subprocess.check_output(['blkid','-p','-s','UUID','-o','value',reader.image],text=True,**opts).strip();assert uuid==M['IMAGE_UUID']
  fsck=subprocess.check_output(['/usr/sbin/e2fsck','-fn',reader.image],stderr=subprocess.STDOUT,text=True,**opts)
  assert C['retained_build'](reader,origin)==retained
  proof=R['artifact_readback'](retained,reader,C['OLD_IID'])
  assert reader.sha(Path('sealed-native/librocksdb.a'))==recipe['static_rocksdb']['sha256']
  depfile=reader.invoke('cat',Path('target/release/jetstreamer-node.d'))
  raw=reader.invoke('cat',retained['artifacts']['release']['cargo_stream_image_path']);assert hashlib.sha256(raw).hexdigest()==retained['artifacts']['release']['cargo_stream_sha256']
  output_path=W['output_path']([json.loads(l) for l in raw.splitlines()],M['REPO']);output=reader.invoke('cat',output_path)
  scope={r['file']:r for r in C['bound'](C['ref'](C['OLD']/'parent-sources.json'))['parent_sources']}
  watches=ALIAS['validate'](depfile,scope,M['REPO'],M['REV'],output,W,C,reader,origin)
 assert custody['metadata'](M['IMAGE'])==before;consumers=custody['no_consumers'](before)
 assert C['original_snapshots'](origin)==a['original_metadata_snapshot'];C['original_failed_and_drained'](origin)
 M['success'](C['UNIT'],iid,success[0]['__CURSOR'],boot);assert C['ref'](C['OUT']/'qualification.json')==qr and C['ref'](p)==retained['parent']
 assert ALIAS['validate'](depfile,scope,M['REPO'],M['REV'],output,W,C,reader,origin)==watches
 total=sum(p.stat().st_blocks*512 for p in C['OUT'].iterdir() if p.is_file())+(C['KIT']/'qualification.log').stat().st_blocks*512;assert total<C['EVIDENCE']
 result=dict(schema='foundation-212-91642648-parent-artifact-requalified-drain-v1',observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_revision=M['REV'],original_compilation_invocation=C['OLD_IID'],original_compiler_result='exit-code',original_failure=C['FAILURE'],original_compiler_success_claimed=False,qualification_invocation=iid,unit=C['UNIT'],boot_id=boot,pid1_success_cursor=success[0]['__CURSOR'],admission=ar,launch=lr,qualification=qr,parent=retained['parent'],worker=recipe['worker'],worker_binding=source['worker_binding'],cargo_compilation_repeated=False,cargo_artifact_readback=proof,retained_cargo=retained,locked_registry_packages=len(registry),source=origin['refs']['source'],source_manifest=source['source_manifest'],tests=q['tests'],probes=q['probes'],worker_mask=q['worker_mask'],effective_node_features=[],original_metadata_preserved=a['original_metadata_snapshot'],original_metadata_unchanged=True,cargo_source_depfile_sha256=hashlib.sha256(depfile).hexdigest(),native_build_script_output_image_path=str(output_path),image=before,image_filesystem_uuid=uuid,clean_ext4_check=fsck,consumer_check=consumers,cgroup_drained=True,mount_drained=True,image_unchanged=True,output_and_log_allocated_bytes=total,cold_bank_pending=True,exact_runtime_namespace_preflight_pending=True,replay_admitted=False,publication_authorized=False)
 result.update(watches);result['replacement_independent_verifier']=C['ref'](__file__);result['replacement_independent_verifier_plan']=C['ref'](Path(__file__).resolve().parent/'plan.json');result['prior_independent_verifier_refusal']=C['ref'](C['KIT']/'source-depfile-reconciliation-needed.json');print(json.dumps(C['save'](C['KIT']/'verified-drain.json',result)))
def verify_replacement():
 plan=C['bound'](C['ref'](Path(__file__).resolve().parent/'plan.json'))
 assert plan['schema']=='foundation-212-retained-dependency-verifier-v1'
 assert Path(__file__).resolve().parent==Path(plan['directory'])
 assert C['ref'](__file__)==plan['verifier'] and C['ref'](Path(__file__).resolve().parent/'retained_protocol.py')==plan['protocol_adapter']
 assert C['ref'](C['KIT']/'output/qualification.json')==plan['actual_qualification']
 assert plan['qualifier_invocation']=='f7d41657571a400aae760b9c9bf16956'
 assert plan['native_release']==C['bound'](C['ref'](HERE/'binding.json'))['native_release']
 M=C['original_helpers']();git=['git','-c','safe.directory='+str(M['REPO']),'-C',str(M['REPO'])]
 C['run'](*git,'merge-base','--is-ancestor',plan['source_revision'],'origin/account-updates')
 for name,sha in plan['source_hashes'].items():assert hashlib.sha256(subprocess.check_output([*git,'show',plan['source_revision']+':'+name])).hexdigest()==sha
 assert datetime.datetime.now(datetime.timezone.utc).timestamp()+C['VERIFY_SECONDS']<datetime.datetime.fromisoformat(plan['next_routine_not_before_utc'].replace('Z','+00:00')).timestamp()

ALIAS=runpy.run_path(str(Path(__file__).resolve().parent/'retained_protocol.py'))
if __name__=='__main__':
 assert __debug__ and os.geteuid()==0
 verify_replacement()
 signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('independent verifier 180-second bound')));signal.alarm(C['VERIFY_SECONDS'])
 os.sched_setaffinity(0,{30,31})
 scope='/system.slice/qa-foundation-212-91642648-parent-independent-verifier-dec11-v3.scope';assert Path('/proc/self/cgroup').read_text().strip()=='0::'+scope
 cg=Path('/sys/fs/cgroup'+scope);assert (cg/'memory.max').read_text().strip()==str(C['MEMORY']) and (cg/'memory.swap.max').read_text().strip()=='0'
 M=C['original_helpers']()
 with M['LOCK'].open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);validate()
