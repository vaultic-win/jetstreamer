"""Derive the guarded E266 fixture inputs from the accepted V3 packet and prior closed replay."""
from pathlib import Path
import copy,hashlib,json,re,runpy
HERE=Path(__file__).resolve().parent
CONTRACT=json.loads((HERE/'contract.json').read_bytes())
ROOT='/home/ubuntu/.jetstreamer-private/qualification-266-115174703-retained-v1'
KIT='/var/lib/jetstreamer/horizon266-115174703-retained-workerless-dec13-v1'
SLOTS=[115133733,115139016,115143762,115150480,115155416,115161723,115167580]
FIELDS={'slot','bank_hash','accounts_hash','capitalization','last_blockhash','next_write_version','slot_complete','tick_height','transaction_count','write_count'}
PHASES=['test-compile','tests','actual-metadata-test','source-compile','actual-source-validation']
LOCAL=HERE.name=='epoch266_115174703_namespace'
SOURCE=HERE.with_name('epoch266_115174703_source_inhibited_v3') if LOCAL else HERE
def need(ok,why):
    if not ok:raise ValueError(why)

def source_qualification(read):
    c=CONTRACT
    a,b,l,ad,manifest,recipe,seal,plan,pub=(read(c[k]) for k in (
        'acceptance','build','launch','admission','source_manifest','recipe','source_seal','source_plan','published_source'))
    path=SOURCE/'build.py'
    need(hashlib.sha256(path.read_bytes()).hexdigest()==c['source_members']['build.py'],'accepted recipe validator')
    actor=runpy.run_path(str(path))
    commands=actor['validate_recipe'](recipe)
    need(a==dict(b,build=c['build'],launch=c['launch'],pid1_success=a['pid1_success'],cgroup_drained=True),'full acceptance and compiler drain')
    need(a['schema']=='foundation-266-115174703-retained-source-build-v1' and a['pid1_success'].startswith('s='),'PID1 acceptance')
    need(a['invocation_id']==l['owner']['InvocationID']==c['invocation'],'actual source compiler invocation')
    need(a['admission']==l['admission']==c['admission'] and ad['unit']==actor['UNIT'],'admission unit')
    need(l['owner']['AllowedCPUs']=='56-57' and l['owner']['ControlGroup']=='/system.slice/'+ad['unit'],'compiler placement')
    need(l['owner']['MemoryMax']==str(1<<30) and l['owner']['MemorySwapMax']=='0','source RAM and swap')
    need(ad['source']==c['source_manifest'] and ad['deployment_plan']==c['source_plan'],'source package lineage')
    need(ad['actor']==dict(path=str(actor['KIT']/'build.py'),sha256=c['source_members']['build.py']),'actual admitted compiler actor')
    need(ad['completed_report']==c['source_report'] and all(ad['controls'][k]==v for k,v in c['controls'].items()),'actual accepted report and controls')
    need(ad['control_pair']['activation']==ad['controls'] and ad['control_pair']['scope_bindings']['native']==c['native'],'native acceptance')
    need(ad['roster_release']==c['release'] and ad['fleet_acceptance']==c['fleet'],'qualified source control pair')
    need(ad['publication_authorized'] is manifest['publication_authorized'] is pub['publication_authorized'] is False,'source authority')
    need(manifest['recipe']==c['recipe'] and manifest['members']==c['source_members'],'exact source manifest')
    need(manifest['input_packet']==recipe['prospect']==c['prospect'],'original approved input')
    need(manifest['closure_binding']==recipe['closure_binding']==ad['closure_binding']==c['closure'],'exact predecessor binding')
    need(a['published_source']==c['published_source'] and pub['source_bytes_published'] is True,'published source')
    need(manifest['source_metadata']==pub['source_metadata'] and len(pub['source_metadata'])==6,'source metadata')
    need(a['source_revision']==pub['published_revision']==c['source_revision'],'published revision')
    need(manifest['operator_revision']==pub['operator_revision']==c['source_operator_revision'] and manifest['operator_worktree']==c['operator_tree'],'published operator')
    need(a['build_checkout_revision']==manifest['revision']==pub['build_checkout_revision']==c['build_revision'],'actual build revision')
    hashes={c['rust_source']:c['rust_sha256']}
    need(a['source_hashes']==manifest['source_hashes']==pub['source_hashes']==hashes,'actual compiled source')
    need(set(a['depfiles'])=={'source.d','source-tests.d'} and all(x['source_hashes']==hashes for x in a['depfiles'].values()),'both depfile sets')
    need(all(manifest['operator_source_hashes'][v]==c['source_members'][k] for k,v in c['control_sources'].items()),'sealed operator sources')
    expected={**c['source_members'],'sources.json':c['source_manifest']['sha256']}
    need(seal['destination']==plan['destination']==str(actor['KIT']) and seal['plan_sha256']==c['source_plan']['sha256'],'exact destination and plan')
    need(seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and plan['schema']=='jetstreamer-sealed-deployment-plan-v1','native source seal')
    need(seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853','qualified sealer')
    need(all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations')),'seal authority')
    for doc,mode in ((seal,'0444'),(plan,0o444)):
        need(len(doc['members'])==len(expected)==20 and {x['name']:x['sha256'] for x in doc['members']}==expected,'all sealed source members')
        need(all(x['mode']==mode for x in doc['members']),'read-only source package')
    need(a['proposal']==c['candidate'] and a['artifact']['path']==str(actor['KIT']/'output/source'),'qualified source output')
    need(a['tests_passed'] is a['actual_metadata_test_succeeded'] is a['actual_source_validation_succeeded'] is True,'tests and source validation')
    need(a['normal_test_count']==manifest['normal_test_count']==13 and manifest['metadata_test_count']==1,'required 13 plus actual')
    need(a['commands']==manifest['commands']==commands and [cmd['phase'] for cmd in commands]==PHASES,'all five exact vectors')
    need(a['rustc']==recipe['rustc'] and a['dependencies']==recipe['dependencies'],'exact toolchain and dependencies')
    actor['validate_tests'](a['test_output'])
    actor['validate_metadata_test'](a['actual_metadata_test_output'])
    output=c['candidate']['sha256']+' '+c['candidate']['path']+'\n'
    need(a['actual_source_validation_output']==output,'genuine proposal')
    stdouts=['',a['test_output'],a['actual_metadata_test_output'],'',output]
    need(a['command_results']==[dict(phase=r['phase'],argv=r['argv'],exit_code=0,stdout=s) for r,s in zip(commands,stdouts,strict=True)],'all successful command results')
    need(a['publication_authorized'] is a['archive_payload_scanned'] is a['full_poh_repeated'] is False,'source authority')
    return actor

def validate_source(read):
    actor=source_qualification(read)
    c=CONTRACT
    p,closed,s=(read(c[k]) for k in ['prospect','closure','candidate'])
    actor['candidate_fields'](s,c['prospect'],c['closure'])
    need(s['recorded_first_slot']==115133734 and s['new_segment_first_slot']==115167581,'recorded and disjoint starts')
    need(s['new_segment']['indexed_bytes']==7395345490 and s['indexed_bytes']==33759263681,'full and new raw bytes')
    need(s['held_identities']==p['held_input_custody'] and (s['bootstrap_custody'],s['cold_bank'])==(p['custody'],p['bank']),'original six inputs and Bank')
    need(s['source_inputs']==closed['source_inputs']==c['prospect'] and s['closure_binding']==c['closure'],'original source and closure refs')
    need(closed['raw_write_start']==188195934302 and closed['raw_write_end_exclusive']==188318781042 and closed['strict_overlap_required_positions']==33847,'raw cursor range')
    need(closed['producer_invocation']==p['expected_producer']=='b2a851cce4094015bf98df5d67debdb2' and closed['verifier_invocation']=='508043d430504282a9470835c457aa88','prior replay and verifier')
    need(closed['all_ten_checkpoint_fields_required'] is True and closed['output_custody_rechecked'] is closed['successor_replay_admitted'] is closed['publication_authorized'] is False,'closure authority')
    chain=s['checkpoint_chain']
    need(chain==p['checkpoint_chain'] and [x['slot'] for x in chain]==SLOTS,'seven actual checkpoints')
    need(all(set(x)==FIELDS and x['slot_complete'] is True for x in chain),'complete ten-field Bank records')
    need(chain[-1]==closed['actual_predecessor_checkpoint']==s['overlap']['checkpoint']==p['seam'] and chain[0]==closed['cold_checkpoint']==p['cold'],'cold and predecessor Bank')
    need(s['checkpoint_names']==p['checkpoint_names']==c['names'],'eight names')
    need(s['cursor_policy']['cold']==chain[0] and s['cursor_policy']['seam']==chain[-1],'raw cursor continuity')
    need((chain[0]['next_write_version'],chain[-1]['next_write_version'])==(188195934302,188318781042),'exact raw endpoints')
    route=s['runtime_provenance']
    need(s['worker_execution_route']==p['worker_execution_route'] and route['parent']==p['node'] and route['worker']==p['worker'],'source runtime images')
    need(route['build']==p['parent_build'] and route['revision']==p['worker_execution_route']['parent_revision'],'compiled parent')
    need(route['new_scope_namespace_qualified'] is route['new_scope_runtime_qualified'] is False,'fresh fixtures required')
    need(s['target_snapshot']['fresh_metadata_authenticated'] is True and s['target_snapshot']['fresh_metadata']==p['fresh_target_metadata'],'authenticated terminal metadata')
    m=s['target_snapshot']['row']['metadata']
    need((m['generation'],m['size'],m['crc32c'],m['md5Hash'])==('1641767239367223','16623720539','yBp/4w==','H+fLy/EnPOFVnzCz/PG15w=='),'exact terminal identity')
    for key in ['terminal','completion','drain','full_poh','strict_overlap']:
        need(s['closed_predecessor'][key]==closed['receipts'][key],'closed predecessor '+key)
    return p,closed,s

def prior_history(read):
    c=CONTRACT;negative=read(c['prior_negative_drain']);ns=read(c['prior_negative_scope']);eof=read(c['prior_eof_drain']);es=read(c['prior_eof_scope'])
    for phase,d,scope in [('workerless',negative,ns),('eof',eof,es)]:
        need(d['schema']=='foundation-266-115167580-'+phase+'-namespace-drain-v1','actual prior generation')
        need(d['fixture_scope']==c['prior_negative_scope' if phase=='workerless' else 'prior_eof_scope'],'prior exact scope')
        need(d['fixture_drained'] is d['namespace_preflight_passed'] is d['privileges_dropped'] is True,'prior genuine qualification')
        need(d['worker_started']==(phase=='eof') and d['copied_worker_eof_qualified']==(phase=='eof'),'negative versus positive fixture')
        need(d['production_admitted'] is d['publication_authorized'] is False,'fixture authority')
        need(d['historical_failure']==scope['historical_failure']==c['historical_failure'],'preserve historical V1 failure')
        need(scope['profile']['last_slot']==115167580 and d['pid1_success_cursor'].startswith('s='),'prior extent and PID1 closure')
        need(d['source_acceptance']==scope['profile']['source_acceptance']==c['prior_acceptance'] and d['source_candidate']==scope['profile']['source']==c['prior_candidate'],'prior acceptance identity')
    need(negative['negative_fixture'] is None and eof['negative_fixture']==es['negative_fixture']==c['prior_negative_drain'],'actual EOF follows actual negative')
    need(negative['producer']['InvocationID']=='109add10728d48f0982774930b3d8a8a' and eof['producer']['InvocationID']=='d1ba90612e264754ac11114ce8adad20','prior genuine invocations')
    return dict(negative=c['prior_negative_drain'],eof=c['prior_eof_drain'],historical_failure=c['historical_failure'])

def build_plan(read):
    p,closed,candidate=validate_source(read);history=prior_history(read);prior=read(CONTRACT['prior_profile']);old=read(CONTRACT['prior_negative_scope'])['profile']
    need(p['profile']==CONTRACT['prior_profile'] and p['prior_prospect']==CONTRACT['prior_candidate'] and p['prior_acceptance']==CONTRACT['prior_acceptance'],'accepted prior lineage')
    need(prior['last_slot']==115167580 and prior['run_root']==old['run_root'] and prior['argv']==old['argv'],'actual prior profile')
    need(prior['checkpoint_chain']==old['checkpoint_chain']==candidate['checkpoint_chain'][:-1],'extend genuine six-checkpoint prefix')
    need(p['worker_execution_route']==prior['worker_execution_route'],'retain actual production copied-worker route')
    d=copy.deepcopy(old);oldroot=old['run_root']
    need([x['kind'] for x in p['held_input_custody']]==['bootstrap','index','index','index','genesis','worker'],'six distinct held inputs')
    need(len(old['readonly_bindings'])==5 and len({(x['device'],x['inode']) for x in p['held_input_custody']})==6,'six original inodes')
    rows=[]
    for a,b in zip([*old['readonly_bindings'],old['worker_binding']],p['held_input_custody'],strict=True):
        need(all(a[k]==b[k] for k in ('path','sha256','device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')),'held source identity preserved')
        r=copy.deepcopy(b);r['destination']=str(Path(ROOT)/Path(b['destination']).relative_to(oldroot));rows.append(r)
    need(all(old[k]['sha256']==p[k]['sha256'] for k in ['node','worker']),'artifact/source-view hashes agree')
    # Keep the original compiled artifact references, and separately preserve the
    # runtime image-view references from the native source candidate.
    d.update(run_root=ROOT,last_slot=115174703,readonly_bindings=rows[:5],worker_binding=rows[5],source=CONTRACT['candidate'],source_acceptance=CONTRACT['acceptance'],checkpoint_chain=candidate['checkpoint_chain'],overlap=copy.deepcopy(candidate['overlap']),checkpoint_names=dict(path=KIT+'/epoch-hashes.txt',sha256=CONTRACT['names']['sha256']),predecessor_terminal=closed['receipts']['terminal'],predecessor_poh=closed['receipts']['drain'],target_provenance='root-authenticated exact NY5 generation; payload not transferred',production_admitted=False,publication_authorized=False)
    d['unit']='horizon-qualify-266-115174703-retained-namespace-dec13-v1.service'
    d['environment']={k:v.replace(oldroot,ROOT) for k,v in d['environment'].items()}
    d['argv']=[v.replace(oldroot,ROOT).replace('115167580.jet','115174703.jet') for v in old['argv']]
    d['argv'][5]='--epoch-hashes='+d['checkpoint_names']['path'];d['argv'][6]='--qualification-end-slot=115174703'
    need(d['argv'][7]=='--horizon-output='+ROOT+'/output/epoch-266-slots-115133734-115174703.jet','new output destination')
    d['worker_execution_route']=copy.deepcopy(p['worker_execution_route'])
    d['worker_execution_route']['probe_directory']=ROOT+'/scratch/worker-execution-proof'
    return dict(schema='foundation-266-115174703-independent-namespace-plan-v1',epoch=266,profile=d,source_runtime_provenance=candidate['runtime_provenance'],source_prospect=CONTRACT['prospect'],closure_binding=CONTRACT['closure'],source_acceptance=CONTRACT['acceptance'],source_candidate=CONTRACT['candidate'],source_acceptance_pending=False,historical_namespace=history,raw_overlap_start=188195934302,raw_overlap_end_exclusive=188318781042,proposed_cpus=[60,61],excluded_siblings=[124,125],producer_memory_bytes=2<<30,guard_memory_bytes=1<<30,swap_bytes=0,maximum_seconds=90,placement_disk_bytes=144<<20,required_readonly_flags=['ro','nosuid','nodev','noexec'],private_network=True,required_actual_interface_names=['lo'],host_mount_namespace_copied=False,boot_id_copied=False,namespace_qualified=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False)
