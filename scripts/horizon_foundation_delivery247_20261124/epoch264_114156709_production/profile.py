"""Pure profile rendering. Returns bytes only; performs no staging or host mutation."""
from pathlib import Path
import copy,runpy
C=runpy.run_path(str(Path(__file__).with_name('contract.py')))

def render(selection,selection_ref,read=C['bound']):
 assert selection_ref['sha256']==C['sha'](C['encode'](selection))
 cap=C['budget'](selection);src,old,fixtures=C['inputs'](read)
 state,root=C['STATE'],C['ROOT'];encode=C['encode'];sha=C['sha'];pin=C['pin']
 def reference(name,v):return pin(state/name,sha(encode(v)))
 def move(v):
  if isinstance(v,str):return v.replace(old['run_root'],str(root)).replace(old['state'],str(state))
  if isinstance(v,list):return [move(x) for x in v]
  if isinstance(v,dict):return {k:move(x) for k,x in v.items()}
  return v
 p=move(copy.deepcopy(old))
 for key in ('retry_after','retry_budget_basis','startup_recovery'):p.pop(key,None)
 p.update(schema='foundation-epoch264-114156709-retained-disk-runtime-profile-v1',state=str(state),run_root=str(root),
  unit=C['UNIT'],guard_unit=C['GUARD'],guard_timer=C['GUARD']+'.timer',terminal_unit=C['TERMINAL'],
  slots=[C['FIRST'],C['LAST']],first_slot=C['FIRST'],recorded_first_slot=C['FIRST'],last_slot=C['LAST'],
  expected_positions=28173,expected_poh_blocks=26800,expected_recorded_positions=28173,expected_recorded_poh_blocks=26800,
  new_positions=7433,new_blocks=7100,new_skips=333,expected_terminal_accounts_hash=src['terminal_accounts_hash'],expected_terminal_blockhash=src['target_blockhash'],
  expected_cold_bootstrap=src['cold'],required_warm_seam=src['seam'],previous_intermediate=src['intermediate'],older_intermediate=src['older_intermediate'],
  checkpoint_obligations={str(src[k]['slot']):src[k] for k in ('cold','older_intermediate','intermediate','seam')},
  source=C['CANDIDATE'],prepared_source=C['CANDIDATE'],source_acceptance=C['ACCEPT'],previous_profile=C['OLD_PROFILE'],
  predecessor_terminal=src['closed_predecessor']['terminal'],predecessor_poh_drain=src['closed_predecessor']['drain'],
  exact_disk_namespace_fixture=C['FIXTURES']['workerless'],fixture_pid1_drain=C['FIXTURES']['workerless'],copied_worker_eof_drain=C['FIXTURES']['eof'],
  resource_selection=selection_ref,disk_bytes_whole_tree=cap['tree'],filesystem_guard_sampling_allowance_bytes=cap['sampling'],disk_bytes_evidence=cap['evidence'],
  placement_home_bytes=cap['placement'],producer_ram_bytes=cap['ram'],guard_ram_bytes=cap['guard_ram'],terminal_ram_bytes=cap['terminal_ram'],startup_controller_ram_bytes=cap['controller_ram'],
  runtime_maximum_seconds=cap['runtime'],strict_overlap_required=dict(src['overlap'],raw_write_start=182944945730,raw_write_end_exclusive=183047151723),
  production_admitted=False,publication_authorized=False,normalized_history_accepted=False,retained_input_bytes_to_transfer=0)
 p['archive']=str(root/'output/epoch-264-slots-114128537-114156709.jet')
 p['argv']=[v.replace('--qualification-end-slot=114149276','--qualification-end-slot=114156709').replace('epoch-264-slots-114128537-114149276.jet','epoch-264-slots-114128537-114156709.jet') for v in p['argv']]
 p['properties'].update(AllowedCPUs='28-33',CPUAffinity='28-33',MemoryMax=str(cap['ram']),MemorySwapMax='0',RuntimeMaxSec=str(cap['runtime']))
 p['cpu_selection']=dict(producer=cap['cpus'],guard=cap['guard_cpu'],terminal=cap['terminal_cpu']);p['guard_cpu']=34;p['terminal_cpu']=35;p['exclusive_cpus']=list(range(28,36))+list(range(92,100))
 p['readonly_bindings']=copy.deepcopy(src['held_inputs'])
 for row in p['readonly_bindings']:row['destination']=str(root/Path(row['destination']).relative_to(old['run_root']))
 p['checkpoint_names']=pin(state/'epoch-hashes.txt',src['checkpoint_names']['sha256'])
 ranges=C['NS']['manifest'](src,root);p['slot_ranges']=reference('production-slot-ranges.json',ranges)
 p['environment']['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST']=p['slot_ranges']['path'];p['environment']['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256']=p['slot_ranges']['sha256']
 extent=dict(schema='foundation-epoch264-114156709-retained-recorded-extent-v1',source=C['CANDIDATE'],recorded_start_slot=C['FIRST'],recorded_end_slot=C['LAST'],recorded_positions=28173,recorded_poh_blocks=26800,recorded_skips=1373,indexed_bytes=30951839983,overlap_positions=20740,new_positions=7433,warmup_positions=0,warmup_blocks=0,publication_authorized=False)
 p['extent']=reference('recorded-extent.json',extent)
 f=fixtures['workerless'];e=fixtures['eof'];scope=f['scope'];tested=scope['profile'];eroute=e['scope']['profile']['worker_execution_route']
 # Keep recorded fixture identities unchanged. Only production destinations relocate.
 pre=dict(schema='foundation-epoch264-114156709-retained-disk-preflight-v1',profile=reference('profile.json',p),source=C['CANDIDATE'],source_acceptance=C['ACCEPT'],
  first_slot=C['FIRST'],last_slot=C['LAST'],restored_bank=p['bootstrap_bank_witness'],bootstrap_custody=src['bootstrap_custody'],
  predecessor_terminal=src['closed_predecessor']['terminal'],predecessor_poh_drain=src['closed_predecessor']['drain'],verified_predecessor=src['closed_predecessor']['completion'],
  exact_disk_namespace_fixture=C['FIXTURES']['workerless'],fixture_pid1_drain=C['FIXTURES']['workerless'],copied_worker_eof_drain=C['FIXTURES']['eof'],
  qualified_namespace_stdout=f['drain']['stdout'],qualified_eof_stdout=e['drain']['stdout'],fixture_inputs=tested['readonly_bindings'],fixture_scope=f['drain']['fixture_scope'],fixture_slot_ranges=tested['slot_ranges'],slot_ranges=p['slot_ranges'],
  worker_execution_route=eroute,resource_selection=selection_ref,native_mount_and_cli_preflight_passed=True,copied_worker_eof_qualified=True,
  production_admitted=False,publication_authorized=False,worker_started=False)
 assert p['expected_warmup_positions']==p['expected_warmup_blocks']==p['tmpfs_bytes']==p['swap_bytes']==0
 assert p['argv'][6]=='--qualification-end-slot=114156709' and '--horizon-output='+p['archive'] in p['argv']
 assert p['node']==src['node'] and p['worker']==src['worker'] and len(p['readonly_bindings'])==7
 return {name:encode(value) for name,value in [('profile.json',p),('preflight.json',pre),('recorded-extent.json',extent),('production-slot-ranges.json',ranges),('resource-selection.json',selection)]}
