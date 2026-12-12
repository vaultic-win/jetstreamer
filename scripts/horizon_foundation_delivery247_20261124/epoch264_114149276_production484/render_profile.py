"""Render inert E264 runtime metadata from two genuine independent fixture drains."""
import argparse,copy,hashlib,json,os,re,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
NS=HERE.with_name('epoch264_114149276_retry484_v3')
EOF_NS=HERE.with_name('epoch264_114149276_retry484_eof_v4')
I=runpy.run_path(str(EOF_NS/'namespace_inputs.py'));S=runpy.run_path(str(NS/'source_policy.py'))
W=runpy.run_path(str(EOF_NS/'worker_exec_probe.py'));M=runpy.run_path(str(NS/'mount_namespace.py'))
EOF_POLICY=runpy.run_path(str(EOF_NS/'failure_policy.py'))
V=Path('/var/lib/jetstreamer');STATE=V/'horizon264-114149276-retained-disk-v2';ROOT=S['PRODUCTION']
UNIT='horizon-qualify-264-114149276-retained-disk-v2.service';GUARD='horizon-264-114149276-retained-disk-protective-v2';TERMINAL='epoch264-114149276-retained-disk-terminal-v2.service'
FIRST,LAST=114128537,114149276

def encode(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def sha(data):return hashlib.sha256(data).hexdigest()
def ref(name,value):return dict(path=str(STATE/name),sha256=sha(encode(value)))
def pin(path,digest):assert I['digest_ok'](digest);return dict(path=str(path),sha256=digest)

def guard(drain,scope,result,read):
    phase_sources=NS if scope['profile']['unit']==I['UNITS']['workerless'] else EOF_NS
    sample=read(drain['guard_sample']);producer=drain['producer']
    assert re.fullmatch('[a-f0-9]{32}',producer['InvocationID']) and int(producer['InvocationID'],16)>0
    assert sample['producer_invocation_id']==producer['InvocationID'] and sample['producer_stop_enabled'] is True
    assert sample['trip_reason'] is None and sample['workers']==[] and sample['root_physical_observation']['exceeds_budget'] is False
    assert sample['guard_sha256']==scope['profile']['guard']['sha256']
    transport=runpy.run_path(str(phase_sources/'guard_proof.py'))
    assert drain['guard_copy_helper']['sha256']==sha((phase_sources/'guard_proof.py').read_bytes())
    ready=dict(invocation=producer['InvocationID'],pid=int(producer['MainPID']),scope_sha256=drain['fixture_scope']['sha256'])
    kit=Path(drain['fixture_scope']['path']).parent
    transport['validate_transport'](drain['guard_copy'],kit,ready,drain['fixture_scope']['sha256'])
    assert drain['guard_copy']['original']==drain['guard_sample']
    assert read(drain['guard_copy']['readable'])==sample
    transport['validate_sample'](sample,ready,scope['profile']['unit'],drain['guard_plan'],scope['profile']['guard'])
    failure=runpy.run_path(str(NS/'failure_policy.py'))
    assert drain['prior_namespace_failure']==failure['FAILURE']
    failure['validate'](read(failure['FAILURE']))
    assert drain['pid1_success_cursor'].startswith('s=') and drain['fixture_drained'] is True
    remount=read(drain['remount_proof'])
    phase_mounts=runpy.run_path(str(phase_sources/'mount_namespace.py'))
    phase_mounts['validate_proof'](remount,scope,drain['fixture_scope']['sha256'],producer['InvocationID'],int(producer['MainPID']),remount['private_mount_namespace'])
    assert result['remount_proof']==drain['remount_proof'] and result['privileges_dropped'] is True

def fixture_pair(negative_ref,eof_ref,read=I['bound']):
    assert negative_ref['path']==str(I['NEGATIVE']/'verified-drain.json') and eof_ref['path']==str(I['POSITIVE']/'verified-drain.json')
    assert negative_ref==EOF_POLICY['NEGATIVE']
    assert I['digest_ok'](negative_ref['sha256']) and I['digest_ok'](eof_ref['sha256']) and negative_ref!=eof_ref
    original=read(S['data']('contract.json')['original']);S['validate_source'](original,read);S['parent_metadata'](original,read)
    binding=dict(acceptance=original['source_acceptance'],candidate=original['source'])
    negative=read(negative_ref);nscope=read(negative['fixture_scope']);nresult=read(negative['stdout'])
    I['validate_negative'](negative,nscope,nresult,binding,negative_ref);guard(negative,nscope,nresult,read)
    eof=read(eof_ref);escope=read(eof['fixture_scope']);eresult=read(eof['stdout'])
    assert eof['schema']=='foundation-264-114149276-eof-namespace-drain-v1' and escope['schema']=='foundation-264-114149276-eof-namespace-v1'
    assert escope['profile']['run_root']==str(I['EOF_ROOT']) and escope['profile']['unit']==I['UNITS']['eof']
    assert eof['negative_fixture']==escope['negative_fixture']==negative_ref
    assert eof['prior_eof_failure']==EOF_POLICY['EOF_FAILURE']
    EOF_POLICY['validate_eof'](read(EOF_POLICY['EOF_FAILURE']))
    assert eof['source_acceptance']==negative['source_acceptance']==original['source_acceptance']
    assert eof['source_candidate']==negative['source_candidate']==original['source']
    assert eof['worker_started'] is eof['copied_worker_eof_qualified'] is eof['namespace_preflight_passed'] is eof['privileges_dropped'] is True
    assert eof['production_admitted'] is eof['publication_authorized'] is False
    assert eresult['scope']==eof['fixture_scope']['sha256'] and eresult['invocation']==eof['producer']['InvocationID']
    assert eresult['exit']==0 and eresult['worker_started'] is eresult['copied_worker_eof_qualified'] is True
    guard(eof,escope,eresult,read)
    W['validate_receipt'](eresult['worker_exec_proof'],escope['profile'],eof['fixture_scope']['sha256'],eof['producer']['InvocationID'],int(eof['producer']['MainPID']))
    assert eresult['worker_exec_proof']['guard_release']==eof['guard_sample']
    assert eresult['worker_exec_proof']['copy_mount']==read(eof['remount_proof'])['exec_child']['child_mount']
    for phase,drain,scope in [('workerless',negative,nscope),('eof',eof,escope)]:
        phase_sources=NS if phase=='workerless' else EOF_NS
        assert drain['runner']['sha256']==sha((phase_sources/('fixture_'+phase+'.py')).read_bytes())
        assert drain['mount_helper']['sha256']==sha((phase_sources/'mount_namespace.py').read_bytes())
        p=scope['profile'];assert p['node']==original['node'] and p['worker']==original['worker']
        assert p['source']==original['source'] and p['source_acceptance']==original['source_acceptance']
        for real,mounted in zip(original['read_only_source_bindings'],p['readonly_bindings'],strict=True):
            assert {k:v for k,v in real.items() if k!='destination'}=={k:v for k,v in mounted.items() if k!='destination'}
            assert mounted['destination']==str(Path(p['run_root'])/Path(real['destination']).relative_to(S['OLDROOT']))
        assert len(p['readonly_bindings'])==7 and p['last_slot']==LAST and p['argv'][6]=='--qualification-end-slot=114149276'
        manifest=read(p['slot_ranges']);assert manifest==S['manifest_for'](original,Path(p['run_root']),read)
        assert p['checkpoint_names']['sha256']==original['checkpoint_names']['sha256']
        assert p['environment']['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256']==p['slot_ranges']['sha256']
    return original,negative,nscope,eof,escope

def render(negative_sha,eof_sha,read=I['bound']):
    negative_ref=pin(I['NEGATIVE']/'verified-drain.json',negative_sha);eof_ref=pin(I['POSITIVE']/'verified-drain.json',eof_sha)
    original,negative,nscope,eof,escope=fixture_pair(negative_ref,eof_ref,read)
    source=read(original['source']);old=read(original['previous_profile']);bank=read(original['bootstrap_bank_witness'])
    prior=read(original['predecessor_full_poh_drain']);result=bank['result'];cold,retained=result['checkpoint'],result['reference']
    failure=runpy.run_path(str(NS/'retry_policy.py'))['resource_failure']();budget=S['validate_budget'](S['data']('budget484.json'))
    assert cold['next_write_version']==182944945730 and cold['write_count']==0 and source['seam']['next_write_version']==183010474163
    def move(s):return s.replace(str(S['OLDROOT']),str(ROOT))
    rows=[dict(r,destination=move(r['destination'])) for r in original['read_only_source_bindings']]
    ranges=S['manifest_for'](original,ROOT,read);ranges_ref=ref('production-slot-ranges.json',ranges)
    names=dict(path=str(STATE/'epoch-hashes.txt'),sha256=original['checkpoint_names']['sha256'])
    argv=list(map(move,original['argv']));argv[5]='--epoch-hashes='+names['path']
    env={k:move(v) for k,v in original['environment'].items()}
    env['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST']=ranges_ref['path'];env['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256']=ranges_ref['sha256']
    extent=dict(schema='foundation-epoch264-114149276-retained-recorded-extent-v1',source=original['source'],recorded_start_slot=FIRST,recorded_end_slot=LAST,recorded_positions=20740,recorded_poh_blocks=19700,recorded_skips=1040,indexed_bytes=22880728035,overlap_positions=13316,new_positions=7424,warmup_positions=0,warmup_blocks=0,publication_authorized=False)
    profile={k:copy.deepcopy(old[k]) for k in ('properties','ext4_layout_helper','readonly_directories','runtime_maximum_seconds','disk_bytes_evidence','guard_ram_bytes','terminal_ram_bytes','startup_controller_ram_bytes','producer_ram_bytes','filesystem_device','filesystem_guard_sampling_allowance_bytes','scratch_fstype','kernel_tree_quota','tmpfs_bytes','swap_bytes')}
    profile.update(schema='foundation-epoch264-114149276-retained-disk-runtime-profile-v1',epoch=264,run_root=str(ROOT),state=str(STATE),unit=UNIT,guard_unit=GUARD,guard_timer=GUARD+'.timer',terminal_unit=TERMINAL,guard=nscope['profile']['guard'],slots=[FIRST,LAST],first_slot=FIRST,recorded_first_slot=FIRST,last_slot=LAST,bootstrap_slot=FIRST-1,expected_positions=20740,expected_poh_blocks=19700,expected_recorded_positions=20740,expected_recorded_poh_blocks=19700,expected_warmup_positions=0,expected_warmup_blocks=0,expected_terminal_accounts_hash=source['terminal_accounts_hash'],expected_terminal_blockhash=source['target_blockhash'],expected_restored_write_cursor=cold['next_write_version'],retained_predecessor_write_cursor=retained['next_write_version'],archive=str(ROOT/'output/epoch-264-slots-114128537-114149276.jet'),prepared_source=original['source'],source=original['source'],extent=ref('recorded-extent.json',extent),previous_profile=original['previous_profile'],exact_disk_namespace_fixture=negative_ref,fixture_pid1_drain=negative_ref,copied_worker_eof_drain=eof_ref,bootstrap_bank_witness=original['bootstrap_bank_witness'],predecessor_terminal=original['predecessor_terminal'],predecessor_poh_drain=original['predecessor_full_poh_drain'],readonly_bindings=rows,disk_bytes_whole_tree=484<<30,placement_home_bytes=530562678784,cpu_selection=dict(producer=list(range(28,34)),guard=34,terminal=35),guard_cpu=34,terminal_cpu=35,exclusive_cpus=[*range(28,36),*range(92,100)],retained_input_bytes_to_transfer=0,production_admitted=False,publication_authorized=False,argv=argv,environment=env,node=original['node'],worker=original['worker'],slot_ranges=ranges_ref,bootstrap_custody=original['bootstrap_custody'],checkpoint_names=names)
    profile['properties'].update(AllowedCPUs='28-33',CPUAffinity='28-33')
    profile.update(normalized_history_accepted=False,expected_cold_bootstrap=cold,required_warm_seam=source['seam'],new_positions=7424,new_blocks=7100,new_skips=324,previous_intermediate=source['intermediate'],strict_overlap_required=dict(source['overlap'],raw_write_start=182944945730,raw_write_end_exclusive=183010474163),retry_after=failure,retry_budget_basis=S['data']('contract.json')['budget'])
    preflight=dict(schema='foundation-epoch264-114149276-retained-disk-preflight-v1',profile=ref('profile.json',profile),retry_after=failure,first_slot=FIRST,last_slot=LAST,restored_bank=original['bootstrap_bank_witness'],bootstrap_custody=original['bootstrap_custody'],predecessor_terminal=original['predecessor_terminal'],predecessor_poh_drain=original['predecessor_full_poh_drain'],verified_predecessor=prior['completion'],exact_disk_namespace_fixture=negative_ref,fixture_pid1_drain=negative_ref,copied_worker_eof_drain=eof_ref,qualified_namespace_stdout=negative['stdout'],fixture_inputs=nscope['profile']['readonly_bindings'],fixture_scope=negative['fixture_scope'],fixture_slot_ranges=nscope['profile']['slot_ranges'],slot_ranges=ranges_ref,native_mount_and_cli_preflight_passed=True,copied_worker_eof_qualified=True,worker_started=False,production_admitted=False,publication_authorized=False)
    return {'profile.json':profile,'preflight.json':preflight,'recorded-extent.json':extent,'production-slot-ranges.json':ranges}

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('negative_sha');cli.add_argument('eof_sha');cli.add_argument('stage',type=Path)
    a=cli.parse_args();assert __debug__ and os.geteuid()==0 and a.stage.is_absolute() and not a.stage.exists()
    result=render(a.negative_sha,a.eof_sha)
    a.stage.mkdir(mode=0o700)
    for name,value in result.items():
        with (a.stage/name).open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(encode(value));f.flush();os.fsync(f.fileno())
    print(json.dumps({name:ref(name,value) for name,value in result.items()}))
