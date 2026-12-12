"""Render the exact next bounded source recipe. This never invokes a compiler."""
import argparse,copy,hashlib,json,os,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
D=Path('/home/ubuntu/.jetstreamer-private/231-successor-v999-evidence-dec12')
SOURCE=TREE/'tools/horizon257-source-profile/src/bin/epoch231_99958116_retained_source.rs'
KIT=Path('/var/lib/jetstreamer/horizon231-99958116-retained-source-build-dec12-v1')
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def prepare(revision):
    assert re.fullmatch('[a-f0-9]{40}',revision)
    refs=json.loads((D/'metadata-refs-expanded.json').read_bytes());old=json.loads((D/'metadata/source_acceptance.json').read_bytes())
    assert ref(D/'metadata/source_acceptance.json')['sha256']==refs['source_acceptance']['sha256']
    assert old['tests_passed'] is True and old['normal_test_count']==7 and old['ignored_test_count']==1 and old['actual_source_validation_succeeded'] is True
    commands=copy.deepcopy(old['commands'])
    for row in commands:
        row['argv']=[str(SOURCE) if a.endswith('/src/bin/epoch231_99950049_retained_source.rs') else a.replace('/var/lib/jetstreamer/horizon231-99950049-retained-source-build-dec11-v1',str(KIT)) for a in row['argv']]
        if row['phase']=='actual-source-validation':row['argv'][1]=str(D/'source-inputs.json')
    assert [r['phase'] for r in commands]==['test-compile','tests','actual-metadata-test','source-compile','actual-source-validation']
    return dict(schema='foundation-231-99958116-source-qualification-recipe-draft-v1',revision=revision,worktree=str(TREE),source=ref(SOURCE),source_inputs=ref(D/'source-inputs.json'),commands=commands,rustc=old['rustc'],dependencies=old['dependencies'],additional_dynamic_library=old['additional_dynamic_library'],dynamic_link_name='libxxhash.so.0',donor_acceptance={k:refs['source_acceptance'][k] for k in ['path','sha256']},donor_actor={k:refs['source_actor'][k] for k in ['path','sha256']},output_directory=str(KIT/'output'),proposed_envelope=dict(physical_cpus=2,candidate_logical_cpus=[56,57],excluded_siblings=[120,121],memory_max_bytes=1<<30,memory_swap_max_bytes=0,persistent_growth_bytes=128<<20,runtime_max_seconds=120,reserved=False),requirements_before_execution=['Root publishes all required source and verifies fetched account-updates containment and exact bytes.','Re-render exact final build revision; seal all pinned metadata and recipe.','Use actual qualified E212 34e5dca041 controls and completed observation only after genuine acceptance, or root exact equivalent accepted donor.','Fresh full-roster fit and actual bounded source service, all direct compiler/library rehashes and dep-info source coverage.','Run seven native tests plus explicitly selected actual-metadata test and actual source validation.','Accept only actual PID1 success/full drain; separately qualify new parent/worker/namespace/replay/full-and-strict controls.'],source_published=False,source_sealed=False,compiler_started=False,tests_executed=False,qualification_executed=False,replay_admitted=False,publication_authorized=False)
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--revision',required=True);cli.add_argument('--output',type=Path,required=True);a=cli.parse_args();v=prepare(a.revision)
    with a.output.open('x') as f:json.dump(v,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    print(json.dumps(ref(a.output)))
