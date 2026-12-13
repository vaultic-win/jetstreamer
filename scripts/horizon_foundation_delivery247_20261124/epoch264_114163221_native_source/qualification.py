"""Inert recipe and actual-evidence matcher; root owns source build and admission."""
from pathlib import Path
import copy,re,runpy
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'review.py'));need=R['need'];pins=R['pins']
PHASES=('test-compile','tests','actual-metadata-test','source-compile','actual-source-validation')
SELECTORS=tuple('tests::'+n for n in ('source_scope','exact_compiled_pins','raw_truncated','raw_nonzero_skip','raw_overflow','raw_gap','raw_skip_and_contiguous','no_metadata_freshness_downgrade','metadata_alias_and_generation','header_rejects_payload'))
ROLES=('accepted_joint_report','native_roster_release','qualified_controllers','current_plan','deployment_plan','source_publication')
NATIVE=HERE.parents[2]/'tools/horizon257-source-profile/src/bin/epoch264_114163221_retained_source.rs'
def reference(r):
    need(set(r)=={'path','sha256'} and Path(r['path']).is_absolute() and '..' not in Path(r['path']).parts and re.fullmatch('[0-9a-f]{64}',r['sha256']) is not None,'exact reference')
def recipe(packet,output):
    reference(packet);out=Path(output);need(out.is_absolute() and '..' not in out.parts,'prospective output')
    p=pins();donor=R['document'](p['template_donor_recipe']);argv=donor['commands'][0]['argv'];old=donor['source']['path'];need(argv.count(old)==1,'donor compiler')
    prefix=argv[:argv.index(old)];need(prefix[0]==donor['rustc']['path'],'exact toolchain')
    test=str(out/'source-tests');source=str(out/'source');candidate=str(out/'source-candidate.json')
    commands=[dict(phase=PHASES[0],argv=prefix+[str(NATIVE),'--test','--emit=link,dep-info','-o',test]),
      dict(phase=PHASES[1],argv=[test,'--test-threads=1'],required_selectors=list(SELECTORS),required_passed=10),
      dict(phase=PHASES[2],argv=[test,'--ignored','--exact','tests::actual_source_metadata','--test-threads=1'],required_selectors=['tests::actual_source_metadata'],required_passed=1),
      dict(phase=PHASES[3],argv=prefix+[str(NATIVE),'--emit=link,dep-info','-o',source]),
      dict(phase=PHASES[4],argv=[source,packet['path'],packet['sha256'],candidate])]
    return dict(schema='foundation-264-114163221-source-recipe-template-v1',donor_recipe=p['template_donor_recipe'],source=dict(path=str(NATIVE),sha256=R['sha'](NATIVE.read_bytes())),pins=dict(path=str(HERE/'pins.json'),sha256=R['PINS_SHA']),
      input_packet=packet,output_directory=str(out),rustc=donor['rustc'],dependencies=donor['dependencies'],commands=commands,
      compile_environment=dict(JETSTREAMER_E264_114163221_PACKET_PATH=packet['path'],JETSTREAMER_E264_114163221_PACKET_SHA256=packet['sha256']),
      controls=None,source_revision=None,qualified=False,compiler_started=False,publication_authorized=False,replay_admitted=False,
      proposed_compile_budget=dict(cpus=2,ram_bytes=1<<30,swap_bytes=0,private_tmpfs_bytes=128<<20,private_tmpfs_included=True,output_bytes=128<<20,seconds=120,reserved=False),
      replay_resource_policy=p['resource_policy'])
def materialize(template,controls,revision):
    need(template['schema']=='foundation-264-114163221-source-recipe-template-v1' and template['controls'] is None,'inert template')
    need(set(controls)==set(ROLES) and re.fullmatch('[a-f0-9]{40}',revision) is not None,'current controls and source')
    for x in controls.values():reference(x)
    need(controls['qualified_controllers']==pins()['current_controls'] and controls['native_roster_release']==pins()['current_bindings']['roster_release'],'actual V5b donor; requalify source if changing generation')
    out=copy.deepcopy(template);out.update(schema='foundation-264-114163221-source-recipe-v1',controls=copy.deepcopy(controls),source_revision=revision);return out

def test_output(text,selectors,count,ignored):
    need(isinstance(text,str) and len(text)<=1<<20,'bounded test output')
    need(re.search(r'^test result: ok\. '+str(count)+r' passed; 0 failed; '+str(ignored)+r' ignored;',text,re.M),'test summary')
    for s in selectors:need(len(re.findall(r'^test '+re.escape(s)+r' \.\.\. ok$',text,re.M))==1,'actual test '+s)

def validate(recipe,build,pid1,drain,candidate):
    need(recipe['schema']=='foundation-264-114163221-source-recipe-v1' and set(recipe['controls'])==set(ROLES),'materialized current controls')
    for k in ('commands','compile_environment','rustc','dependencies','source','pins','input_packet','controls','source_revision'):need(build[k]==recipe[k],'actual build binding '+k)
    need(tuple(x['phase'] for x in recipe['commands'])==PHASES,'five phases')
    results=build['command_results'];need(len(results)==5,'actual five results')
    for r,q in zip(results,recipe['commands'],strict=True):need(r['argv']==q['argv'] and r['phase']==q['phase'] and r['exit_code']==0,'successful exact phase')
    test_output(results[1]['stdout'],SELECTORS,10,1);test_output(results[2]['stdout'],('tests::actual_source_metadata',),1,0)
    need(build['tests_passed'] is True and build['actual_source_validation_succeeded'] is True and build['actual_metadata_test_succeeded'] is True,'real native qualification')
    need(re.fullmatch('[a-f0-9]{32}',build['invocation_id']) and build['invocation_id']!='0'*32,'real invocation')
    need(pid1['_PID']=='1' and pid1['INVOCATION_ID']==build['invocation_id'] and pid1['UNIT']==build['unit'] and pid1['MESSAGE_ID']=='7ad2d189f7e94e70a38c781354912448' and pid1['__CURSOR'].startswith('s='),'PID1 success')
    need(drain['Id']==build['unit'] and drain['InvocationID']==build['invocation_id'] and drain['MainPID']==drain['ControlPID']=='0' and drain['ControlGroup']==drain['Job']=='' and drain['ActiveState']=='inactive' and drain['Result']=='success' and drain['ExecMainStatus']=='0','physical drain')
    need(set(build['depfiles'])=={'source.d','source-tests.d'},'both depfiles')
    for r in (recipe['source'],recipe['pins']):need(build['source_hashes'][r['path']]==r['sha256'],'actual compiled source closure')
    for row in build['depfiles'].values():reference(row['file']);need(row['source_hashes']==build['source_hashes'],'source maps')
    reference(build['artifact']);reference(build['proposal']);out=Path(recipe['output_directory'])
    need(build['artifact']['path']==str(out/'source') and build['proposal']['path']==str(out/'source-candidate.json') and results[4]['stdout']==build['proposal']['sha256']+' '+build['proposal']['path']+'\n','actual native output')
    p=pins();need(candidate['schema']=='foundation-264-114163221-retained-source-candidate-v1' and candidate['source_inputs']==recipe['input_packet'] and candidate['source_pins_sha256']==R['PINS_SHA'],'new candidate scope')
    need((candidate['epoch'],candidate['bootstrap_slot'],candidate['first_slot'],candidate['last_slot'])==(264,114128536,114128537,114163221),'new source interval')
    for k in ('full','new','resource_policy'):need(candidate[k]==p[k],'exact candidate '+k)
    for k,v in dict(strict=p['basis']['strict'],checkpoint_obligations=p['basis']['expected_checkpoints'],checkpoint_names_sha256=p['basis']['checkpoint_names_sha256'],prior_history=p['basis']['prior_history'],input_bindings=p['basis']['proposed_readonly_bindings'],target=p['gcs']['114163221']).items():need(candidate[k]==v,'candidate retained '+k)
    raw=p['expected_index_summary']['index']
    need(candidate['raw_index']==dict(path=raw['path'],sha256=raw['sha256']) and candidate['target_blockhash']==p['rpc_summary']['terminal_blockhash'],'raw table and terminal header identity')
    need(candidate['metadata_and_original_index_validated'] is True and candidate['snapshot_payload_bytes_to_transfer']==0,'native original table validation')
    for k in ('output_custody_rechecked','fresh_fit','runtime_qualified','replay_admitted','publication_authorized'):need(candidate[k] is False,'no runtime authority '+k)
    return dict(matched=True,operational_receipt=False,replay_admitted=False,publication_authorized=False)
