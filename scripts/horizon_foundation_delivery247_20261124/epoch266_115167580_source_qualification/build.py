"""Execute the exact admitted offline Rust source recipe; business validation remains in Rust."""
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess
KIT=Path('/var/lib/jetstreamer/horizon266-115167580-retained-source-build-dec12-v1')
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation266-successor-v1014-dec12')
REV='ae462fde632d45c87c91e2adbf8c119615009e44'
UNIT='qa-foundation-266-115167580-retained-source-build-dec12-v1.service'
SOURCE='tools/horizon257-source-profile/src/bin/epoch266_115167580_retained_source.rs'
SOURCE_SHA='f2398db67eb84841f568713dd30b0bfb96faf917bf77637723bd301016b03fb5'
PACKET=Path('/home/ubuntu/.jetstreamer-private/foundation266-successor-v1014-dec12/scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained_source/source-prospect.json')
PACKET_SHA='61518366a4fc316351e67d48d2eeb844eaf5adceadabfc986f7944a769a337f1'
SELECTORS=['tests::exact_interval_counts', 'tests::altered_counts_rejected', 'tests::raw_extent_overflow_and_skipped_offsets_rejected', 'tests::raw_discontinuous_extent_rejected', 'tests::digest_and_invocation_require_lower_hex', 'tests::finalized_rpc_scope_rejected', 'tests::incomplete_closure_and_identity_rejected']
CLOSURE=Path('/home/ubuntu/.jetstreamer-private/foundation266-successor-v1014-dec12/scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained_source/closure-binding-draft.json')
CLOSURE_SHA='d440ab9593e922b886a9ee5ea954649db88f80e5a69b9de3552539ed4711408b'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def git(*a):return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*a])
def validate_tests(output):
 assert 'test result: ok. 7 passed; 0 failed; 1 ignored;' in output
 for selector in SELECTORS:assert output.splitlines().count('test '+selector+' ... ok')==1,selector

def validate_metadata_test(output):
 assert output.splitlines().count('test tests::actual_source_metadata ... ok')==1
 assert 'test result: ok. 1 passed; 0 failed; 0 ignored;' in output


def validate_recipe(recipe):
 assert recipe['schema']=='foundation-266-115167580-retained-source-qualification-recipe-v1'
 assert recipe['revision']==REV and recipe['worktree']==str(TREE) and recipe['output_directory']==str(KIT/'output')
 assert recipe['source']==dict(path=str(TREE/SOURCE),sha256=SOURCE_SHA)
 deps=recipe['dependencies'];assert len(deps)==3
 args=[recipe['rustc']['path'],'--edition=2024','-C','opt-level=1','-C','link-arg=-Wl,--threads=1','-L','dependency=/home/ubuntu/workspace/jetstreamer/target/release/deps']
 for crate in ['anyhow','serde_json','sha2']:
  matches=[p for p in deps if Path(p).name.startswith('lib'+crate+'-')];assert len(matches)==1 and str(Path(matches[0]).parent)=='/home/ubuntu/workspace/jetstreamer/target/release/deps'
  args.extend(['--extern',crate+'='+matches[0]])
 commands=[dict(phase='test-compile',argv=args+[str(TREE/SOURCE),'--test','--emit=link,dep-info','-o',str(KIT/'output/source-tests')]),dict(phase='tests',argv=[str(KIT/'output/source-tests'),'--test-threads=1'],required_passed=7,required_selectors=SELECTORS),dict(phase='actual-metadata-test',argv=[str(KIT/'output/source-tests'),'--ignored','--exact','tests::actual_source_metadata','--test-threads=1'],required_passed=1,required_selectors=['tests::actual_source_metadata']),dict(phase='source-compile',argv=args+[str(TREE/SOURCE),'--emit=link,dep-info','-o',str(KIT/'output/source')]),dict(phase='actual-source-validation',argv=[str(KIT/'output/source'),str(PACKET),str(CLOSURE),CLOSURE_SHA,str(KIT/'output/source-candidate.json')])]
 assert recipe['commands']==commands
 return commands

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
 candidate=json.loads(proposal.read_bytes());assert candidate['schema']=='foundation-266-115167580-retained-source-candidate-v1'
 assert (candidate['positions'],candidate['blocks'],candidate['overlap']['positions'])==(33847,27600,27990)
 for key in ('archive_payload_read','snapshot_payload_read','current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized'):assert candidate[key] is False
 out=dict(schema='foundation-266-115167580-retained-source-build-v1',source_revision=pub['published_revision'],build_checkout_revision=REV,source_hashes=m['source_hashes'],artifact=ref(exe),proposal=ref(proposal),rustc=recipe['rustc'],dependencies=recipe['dependencies'],commands=commands,command_results=results,depfiles=depfiles,test_output=test_output,tests_passed=True,normal_test_count=7,actual_metadata_test_succeeded=True,actual_metadata_test_output=metadata_output,actual_source_validation_succeeded=True,actual_source_validation_output=actual_output,published_source=ref(KIT/'published-source.json'),admission=ref(KIT/'admission.json'),invocation_id=os.environ['INVOCATION_ID'],archive_payload_scanned=False,full_poh_repeated=False,publication_authorized=False)
 with (KIT/'output/build.json').open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(out,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
if __name__=='__main__':main()
