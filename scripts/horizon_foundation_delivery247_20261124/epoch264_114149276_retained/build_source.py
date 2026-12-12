"""Execute the exact admitted offline Rust source recipe; business validation remains in Rust."""
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess
KIT=Path('/var/lib/jetstreamer/horizon264-114149276-retained-source-build-dec12-v1')
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation264-retained114149276-source-dec12')
REV='efdf9991541fae27b44fe3c1b4fb2e5921cfe9c9'
UNIT='qa-foundation-264-114149276-retained-source-build-dec12-v1.service'
SOURCE='tools/horizon257-source-profile/src/bin/epoch264_114149276_retained_source.rs'
SOURCE_SHA='db10aa70a9a59a68fe64aa7a0e4f51576f048a310e0a8a7cfa453092e9c47367'
PACKET=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-next-114149276/retained-source-dec12-v1/source-prospect.json')
PACKET_SHA='848948413181f86b415a7c0b9a35041cc2d363bfecd9a684f4daa4254891da35'
SELECTORS=['tests::real_source_and_disjoint_intervals', 'tests::altered_scope_or_counts_rejected', 'tests::held_inode_or_owner_drift_rejected', 'tests::raw_extent_overflow_and_skipped_offsets_rejected', 'tests::verifier_digest_and_iid_require_lower_hex', 'tests::real_closure_and_mutations']
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def git(*a):return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*a])
def validate_tests(output):
 assert 'test result: ok. 6 passed; 0 failed; 0 ignored;' in output
 for selector in SELECTORS:assert output.splitlines().count('test '+selector+' ... ok')==1,selector

def validate_recipe(recipe):
 assert recipe['schema']=='foundation-264-114149276-retained-source-recipe-v1'
 assert recipe['revision']==REV and recipe['worktree']==str(TREE)
 assert recipe['source']==dict(path=str(TREE/SOURCE),sha256=SOURCE_SHA)
 deps=recipe['dependencies'];assert len(deps)==3
 args=[recipe['rustc']['path'],'--edition=2024','-C','opt-level=1','-C','link-arg=-Wl,--threads=1','-L','dependency=/home/ubuntu/workspace/jetstreamer/target/release/deps']
 for crate in ['anyhow','serde_json','sha2']:
  matches=[p for p in deps if Path(p).name.startswith('lib'+crate+'-')];assert len(matches)==1 and str(Path(matches[0]).parent)=='/home/ubuntu/workspace/jetstreamer/target/release/deps'
  args.extend(['--extern',crate+'='+matches[0]])
 commands=[dict(phase='test-compile',argv=args+[str(TREE/SOURCE),'--test','--emit=link,dep-info','-o',str(KIT/'output/source-tests')]),dict(phase='tests',argv=[str(KIT/'output/source-tests'),'--test-threads=1'],required_passed=6,required_selectors=SELECTORS),dict(phase='source-compile',argv=args+[str(TREE/SOURCE),'--emit=link,dep-info','-o',str(KIT/'output/source')]),dict(phase='actual-source-validation',argv=[str(KIT/'output/source'),str(PACKET),'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-next-114149276/retained-source-dec12-v1/predecessor-closure-binding.json','ACTUAL_CLOSURE_BINDING_SHA256',str(KIT/'output/source-candidate.json')])]
 assert recipe['commands']==commands
 return commands


def refs_for_candidate(packet_ref, packet, binding_ref, binding, prior, census):
    refs = [packet_ref,binding_ref,prior['source_inputs'],*binding['receipts'].values()]
    refs.extend(packet[k] for k in (
        'prior_prospect','index','census','listing','checkpoint_names',
        'profile','registration','bank','custody'))
    for row in [*census['pages'],*(census['edges'][slot] for slot in ('114141852','114141853','114149276'))]:
        refs.extend((row['request'],row['response']))
    unique={}
    for row in refs:
        assert set(row)=={'path','sha256'} and re.fullmatch('[a-f0-9]{64}',row['sha256'])
        assert unique.setdefault(row['path'],row['sha256'])==row['sha256']
    return unique

def candidate_fields(packet_ref, packet, binding_ref, binding, prior, census, full):
    rows=refs_for_candidate(packet_ref,packet,binding_ref,binding,prior,census)
    return dict(schema='foundation-264-114149276-retained-source-candidate-v1',epoch=264,
        bootstrap_slot=114128536,first_slot=114128537,last_slot=114149276,recorded_first_slot=114128537,new_first_slot=114141853,
        full=packet['full'],new=packet['new'],overlap=packet['overlap'],strict_all_record_fields_required=True,
        raw_write_translation=False,cold=packet['cold'],intermediate=packet['intermediate'],seam=binding['actual_predecessor_checkpoint'],
        closure_binding=binding_ref,closed_predecessor=binding['receipts'],verified_archive=full['archive'],verified_manifest=full['manifest'],
        source_inputs=packet_ref,source_refs=rows,node=packet['node'],worker=packet['worker'],held_inputs=packet['input_bindings'],
        bootstrap_custody=packet['custody'],target_uri=packet['target'],terminal_generation=None,terminal_size=None,terminal_accounts_hash=packet['target_accounts_hash'],checkpoint_names=packet['checkpoint_names'],
        target_blockhash='E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q',fresh_gcs_metadata=False,
        snapshot_payload_bytes_to_transfer=0,successor_full_poh_verified=False,successor_strict_overlap_verified=False,
        replay_admitted=False,publication_authorized=False)

def validate_expected(actual,expected):
    # JSON types distinguish 0 and false, which Python dictionary equality conflates.
    assert json.dumps(actual,sort_keys=True)==json.dumps(expected,sort_keys=True),'candidate field set, type or binding'

def validate_outputs(manifest,stdout,finished):
    def read_json(row):
        assert ref(row['path'])==row
        return json.loads(Path(row['path']).read_bytes())
    output=KIT/'output'
    expected={'source','source-tests','source-tests.d','source.d','source-candidate.json'}
    if finished:expected.add('build.json')
    assert {p.name for p in output.iterdir()}==expected
    for name in expected:
        file=output/name
        assert file.is_file() and file.resolve()==file and file.stat().st_nlink==1 and file.stat().st_uid==0
    packet_ref=manifest['input_packet'];packet=read_json(packet_ref)
    binding_ref=manifest['closure_binding'];binding=read_json(binding_ref)
    prior=read_json(packet['prior_prospect']);census=read_json(packet['census'])
    full=read_json(binding['receipts']['full_poh'])
    candidate_ref=ref(output/'source-candidate.json')
    expected=candidate_fields(packet_ref,packet,binding_ref,binding,prior,census,full)
    validate_expected(read_json(candidate_ref),expected)
    assert stdout==candidate_ref['sha256']+' '+candidate_ref['path']+'\n'
    assert (output/'source-candidate.json').stat().st_mode&0o7777==0o400
    return candidate_ref

def main():
 assert os.geteuid()==0 and __debug__ and os.sched_getaffinity(0)=={16,17}
 assert git('rev-parse','HEAD').decode().strip()==REV and not git('status','--porcelain')
 cg=Path('/sys/fs/cgroup/system.slice')/UNIT
 assert (cg/'memory.max').read_text().strip()==str(1<<30) and (cg/'memory.swap.max').read_text().strip()=='0'
 assert re.fullmatch('[0-9a-f]{32}',os.environ['INVOCATION_ID'])
 m=json.loads((KIT/'sources.json').read_bytes());ad=json.loads((KIT/'admission.json').read_bytes());pub=json.loads((KIT/'published-source.json').read_bytes())
 assert m['revision']==REV and ad['unit']==UNIT and ad['actor']==ref(Path(__file__)) and ad['source']==ref(KIT/'sources.json')
 assert pub['source_hashes']==m['source_hashes']=={SOURCE:SOURCE_SHA} and pub['build_checkout_revision']==REV
 assert ref(KIT/'recipe.json')==m['recipe'];recipe=json.loads((KIT/'recipe.json').read_bytes());commands=validate_recipe(recipe)
 assert m['commands']==commands and m['input_packet']==ref(PACKET)==dict(path=str(PACKET),sha256=PACKET_SHA)
 def recheck():
  assert sha(TREE/SOURCE)==SOURCE_SHA and hashlib.sha256(git('show',REV+':'+SOURCE)).hexdigest()==SOURCE_SHA
  assert ref(recipe['rustc']['path'])==recipe['rustc']
  for p,d in recipe['dependencies'].items():assert sha(p)==d
  assert ref(PACKET)==m['input_packet'] and ref('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-next-114149276/retained-source-dec12-v1/predecessor-closure-binding.json')==m['closure_binding']==recipe['closure_binding']
 recheck();results=[];test_output=None;actual_output=None
 for row in commands:
  if row['phase'] in ('test-compile','source-compile'):
   subprocess.run(row['argv'],check=True);output=''
  else:
   ran=subprocess.run(row['argv'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);output=ran.stdout;print(output,flush=True);ran.check_returncode()
   if row['phase']=='tests':validate_tests(output);test_output=output
   else:actual_output=output
  results.append(dict(phase=row['phase'],argv=row['argv'],exit_code=0,stdout=output))
 depfiles={}
 for name in ('source.d','source-tests.d'):
  p=KIT/'output'/name;text=p.read_text().replace('\\\n','');first=text.split('\n\n')[0].split(': ',1)[1]
  paths={str(Path(v).resolve()) for v in shlex.split(first)};assert paths=={str(TREE/SOURCE)},(name,paths)
  depfiles[name]=dict(file=ref(p),source_hashes={SOURCE:SOURCE_SHA})
 recheck();assert test_output and actual_output
 exe=KIT/'output/source';exe.chmod(0o555);proposal=KIT/'output/source-candidate.json'
 candidate=json.loads(proposal.read_bytes());assert candidate['schema']=='foundation-264-114149276-retained-source-candidate-v1'
 assert (candidate['full']['positions'],candidate['full']['blocks'],candidate['overlap']['positions'])==(20740,19700,13316) and candidate['closure_binding']==m['closure_binding']
 for key in ('fresh_gcs_metadata','successor_full_poh_verified','successor_strict_overlap_verified','replay_admitted','publication_authorized'):assert candidate[key] is False
 assert validate_outputs(m,actual_output,False)==ref(proposal)
 out=dict(schema='foundation-264-114149276-retained-source-build-v1',source_revision=pub['published_revision'],build_checkout_revision=REV,source_hashes=m['source_hashes'],artifact=ref(exe),proposal=ref(proposal),rustc=recipe['rustc'],dependencies=recipe['dependencies'],commands=commands,command_results=results,depfiles=depfiles,test_output=test_output,tests_passed=True,normal_test_count=6,actual_source_validation_succeeded=True,actual_source_validation_output=actual_output,published_source=ref(KIT/'published-source.json'),admission=ref(KIT/'admission.json'),invocation_id=os.environ['INVOCATION_ID'],archive_payload_scanned=False,full_poh_repeated=False,publication_authorized=False)
 with (KIT/'output/build.json').open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(out,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
if __name__=='__main__':main()
