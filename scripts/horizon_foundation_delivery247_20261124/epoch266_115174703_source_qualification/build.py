"""Execute the exact admitted offline Rust source recipe; business validation remains in Rust."""
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess
KIT=Path('/var/lib/jetstreamer/horizon266-115174703-retained-source-build-dec13-v1')
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation266-independent115174703-joint-dec13-v1')
REV='0fec5dcd879b660d0aeed509fc17578885abd089'
UNIT='qa-foundation-266-115174703-retained-source-build-dec13-v1.service'
SOURCE='tools/horizon257-source-profile/src/bin/epoch266_115174703_retained_source.rs'
SOURCE_SHA='eec1bfad45a16fe0f2c6547ea24bb7c491f91af8dd6c4b8243e74404b9be9641'
PACKET=Path('/home/ubuntu/.jetstreamer-private/foundation266-independent115174703-joint-dec13-v1/scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained_source/source-prospect.json')
PACKET_SHA='88d10faf58ed34b1d3797133a548061ada0775f7bcd0f0878ed90db6d1f4ea65'
SELECTORS=['tests::exact_interval_counts', 'tests::altered_counts_rejected', 'tests::raw_extent_overflow_and_skipped_offsets_rejected', 'tests::raw_discontinuous_extent_rejected', 'tests::digest_and_invocation_require_lower_hex', 'tests::finalized_rpc_scope_rejected', 'tests::incomplete_closure_and_identity_rejected', 'tests::require_adjacent_authenticated_generation', 'tests::reject_relabelled_edge_or_different_header', 'tests::reject_historical_cursor_substitution', 'tests::reject_dropped_or_replaced_checkpoint', 'tests::reject_each_closed_file_identity_change', 'tests::reject_reordered_or_undrained_collector']
CLOSURE=Path('/home/ubuntu/.jetstreamer-private/foundation266-independent115174703-joint-dec13-v1/scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained_source/closure-binding.json')
CLOSURE_SHA='b1ffe3401a76a8135dcd03688a1d77b762a3855e07261a28c81a84fa3d4dc503'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def git(*a):return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),*a])
def validate_tests(output):
 assert output.splitlines().count('running 14 tests')==1
 assert len(SELECTORS)==13 and 'FAILED' not in output
 assert sum(line.startswith('test tests::actual_source_metadata ... ignored') for line in output.splitlines())==1
 assert sum(line.startswith('test result: ok. 13 passed; 0 failed; 1 ignored;') for line in output.splitlines())==1
 for selector in SELECTORS:assert output.splitlines().count('test '+selector+' ... ok')==1,selector

def validate_metadata_test(output):
 assert output.splitlines().count('test tests::actual_source_metadata ... ok')==1
 assert output.splitlines().count('running 1 test')==1 and 'FAILED' not in output
 assert sum(line.startswith('test result: ok. 1 passed; 0 failed; 0 ignored;') for line in output.splitlines())==1


def validate_recipe(recipe):
 assert recipe['schema']=='foundation-266-115174703-retained-source-qualification-recipe-v1'
 assert recipe['revision']==REV and recipe['worktree']==str(TREE) and recipe['output_directory']==str(KIT/'output')
 assert recipe['source']==dict(path=str(TREE/SOURCE),sha256=SOURCE_SHA)
 assert recipe['prospect']==dict(path=str(PACKET),sha256=PACKET_SHA)
 assert recipe['closure_binding']==dict(path=str(CLOSURE),sha256=CLOSURE_SHA)
 assert recipe['rustc']=={'path': '/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustc', 'sha256': '3690cc576ede140504698405d5d8fa3826aaadbe71699c6c4ed0a565d6f493e2'}
 assert recipe['dependencies']=={'/home/ubuntu/workspace/jetstreamer/target/release/deps/libanyhow-5e6d7aa3e78d5ad7.rlib': '90f06f773ac88133929fe4290dae13bcac1c7723018d3bb6134ed66efb731f6b', '/home/ubuntu/workspace/jetstreamer/target/release/deps/libserde_json-6ff4b8d59ee742d8.rlib': '37a3e71a8345706eb51352810e7129289f8e06e3fc28ea851bef62c0282a3074', '/home/ubuntu/workspace/jetstreamer/target/release/deps/libsha2-104d7c128ea151cf.rlib': '495dc81f6c49f9482401e64c2f54ae61ec7a6fb364125c934ea83e4d44515cb0'}
 assert recipe['candidate_budget']=={'excluded_siblings': [120, 121], 'logical_cpus': [56, 57], 'output_bytes': 134217728, 'private_tmpfs_bytes': 134217728, 'private_tmpfs_included_in_memory_max': True, 'ram_bytes': 1073741824, 'report_headroom_seconds': 90, 'reserved': False, 'seconds': 120, 'swap_bytes': 0}
 assert recipe['donor_acceptance']=={'path': '/var/lib/jetstreamer/horizon266-115167580-retained-source-build-dec12-v1/accepted-build.json', 'sha256': 'be6e7053fd53a50ce42f2723799cec519128d9eb71581dade188fec9432913dd'}
 assert recipe['donor_recipe']=={'path': '/var/lib/jetstreamer/horizon266-115167580-retained-source-build-dec12-v1/recipe.json', 'sha256': '7ae9172c79c1c56d73bd63b4ac14f610f6b7ddc4b5c0fc3af7db60baa2a0ca36'}
 assert not any(recipe[k] for k in ('tests_executed','qualification_executed','replay_admitted','publication_authorized','compiler_started','source_sealed'))
 deps=recipe['dependencies'];assert len(deps)==3
 args=[recipe['rustc']['path'],'--edition=2024','-C','opt-level=1','-C','link-arg=-Wl,--threads=1','-L','dependency=/home/ubuntu/workspace/jetstreamer/target/release/deps']
 for crate in ['anyhow','serde_json','sha2']:
  matches=[p for p in deps if Path(p).name.startswith('lib'+crate+'-')];assert len(matches)==1 and str(Path(matches[0]).parent)=='/home/ubuntu/workspace/jetstreamer/target/release/deps'
  args.extend(['--extern',crate+'='+matches[0]])
 commands=[dict(phase='test-compile',argv=args+[str(TREE/SOURCE),'--test','--emit=link,dep-info','-o',str(KIT/'output/source-tests')]),dict(phase='tests',argv=[str(KIT/'output/source-tests'),'--test-threads=1'],required_passed=13,required_selectors=SELECTORS),dict(phase='actual-metadata-test',argv=[str(KIT/'output/source-tests'),'--ignored','--exact','tests::actual_source_metadata','--test-threads=1'],required_passed=1,required_selectors=['tests::actual_source_metadata']),dict(phase='source-compile',argv=args+[str(TREE/SOURCE),'--emit=link,dep-info','-o',str(KIT/'output/source')]),dict(phase='actual-source-validation',argv=[str(KIT/'output/source'),str(PACKET),str(CLOSURE),CLOSURE_SHA,str(KIT/'output/source-candidate.json')])]
 assert recipe['commands']==commands
 return commands

def candidate_fields(candidate,packet,closure):
 assert candidate['schema']=='foundation-266-115174703-retained-source-candidate-v1'
 assert (candidate['epoch'],candidate['bootstrap_slot'],candidate['first_slot'],candidate['last_slot'])==(266,115133733,115133734,115174703)
 assert candidate['source_inputs']==packet==dict(path=str(PACKET),sha256=PACKET_SHA)
 assert candidate['closure_binding']==closure==dict(path=str(CLOSURE),sha256=CLOSURE_SHA)
 assert (candidate['positions'],candidate['blocks'],candidate['skips'])==(40970,34000,6970)
 prior=candidate['overlap'];extension=candidate['new_segment']
 assert (prior['first'],prior['last'],prior['positions'],prior['blocks'],prior['skips'],prior['indexed_bytes'])==(115133734,115167580,33847,27600,6247,26363918191)
 assert (extension['first'],extension['last'],extension['positions'],extension['blocks'],extension['skips'])==(115167581,115174703,7123,6400,723)
 assert extension['indexed_bytes']>0 and candidate['indexed_bytes']==extension['indexed_bytes']+prior['indexed_bytes']
 assert prior['strict_comparison_required'] is prior['all_ten_checkpoint_fields_required'] is True
 assert candidate['cursor_policy']['normalize'] is candidate['cursor_policy']['historical_delta_may_be_applied'] is False
 assert candidate['checkpoint_chain'][-1]==prior['checkpoint']==candidate['cursor_policy']['seam']
 assert len(candidate['checkpoint_chain'])==7 and len(candidate['held_identities'])==6
 assert len(candidate['finalized_new_slots'])==6400 and candidate['new_snapshot_payload_bytes']==0
 assert candidate['metadata_refs'][str(CLOSURE)]==CLOSURE_SHA
 assert candidate['metadata_refs'][str(PACKET)]==PACKET_SHA
 for key in ('archive_payload_read','snapshot_payload_read','current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized'):assert candidate[key] is False

def main():
 assert os.geteuid()==0 and __debug__ and os.sched_getaffinity(0)=={56,57}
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
  for name,digest in m['source_metadata'].items():
   assert sha(TREE/name)==digest==hashlib.sha256(git('show',REV+':'+name)).hexdigest()
  assert ref(PACKET)==m['input_packet']
  assert ref(CLOSURE)==m['closure_binding']==dict(path=str(CLOSURE),sha256=CLOSURE_SHA)
 recheck();results=[];test_output=None;metadata_output=None;actual_output=None
 for row in commands:
  if row['phase'] in ('test-compile','source-compile'):
   subprocess.run(row['argv'],check=True);output=''
  else:
   output=subprocess.check_output(row['argv'],text=True);print(output,flush=True)
   if row['phase']=='tests':validate_tests(output);test_output=output
   elif row['phase']=='actual-metadata-test':validate_metadata_test(output);metadata_output=output
   else:actual_output=output
  results.append(dict(phase=row['phase'],argv=row['argv'],exit_code=0,stdout=output))
 depfiles={}
 for name in ('source.d','source-tests.d'):
  p=KIT/'output'/name;text=p.read_text().replace('\\\n','');first=text.split('\n\n')[0].split(': ',1)[1]
  paths={str(Path(v).resolve()) for v in shlex.split(first)};assert paths=={str(TREE/SOURCE)},(name,paths)
  depfiles[name]=dict(file=ref(p),source_hashes={SOURCE:SOURCE_SHA})
 recheck();assert test_output and metadata_output and actual_output
 exe=KIT/'output/source';exe.chmod(0o555);proposal=KIT/'output/source-candidate.json'
 candidate=json.loads(proposal.read_bytes());candidate_fields(candidate,m['input_packet'],m['closure_binding'])
 assert actual_output==sha(proposal)+' '+str(proposal)+'\n'
 assert sum(p.stat().st_blocks*512 for p in (KIT/'output').iterdir()) < (127<<20)
 out=dict(schema='foundation-266-115174703-retained-source-build-v1',source_revision=pub['published_revision'],build_checkout_revision=REV,source_hashes=m['source_hashes'],artifact=ref(exe),proposal=ref(proposal),rustc=recipe['rustc'],dependencies=recipe['dependencies'],commands=commands,command_results=results,depfiles=depfiles,test_output=test_output,tests_passed=True,normal_test_count=13,actual_metadata_test_succeeded=True,actual_metadata_test_output=metadata_output,actual_source_validation_succeeded=True,actual_source_validation_output=actual_output,published_source=ref(KIT/'published-source.json'),admission=ref(KIT/'admission.json'),invocation_id=os.environ['INVOCATION_ID'],archive_payload_scanned=False,full_poh_repeated=False,publication_authorized=False)
 with (KIT/'output/build.json').open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(out,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
if __name__=='__main__':main()
