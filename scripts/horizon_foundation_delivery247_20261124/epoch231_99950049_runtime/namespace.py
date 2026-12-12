"""Render the successor namespace source after the worker's actual verified drain."""
import argparse
import ast
import hashlib
import json
import re
import runpy
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
BASE=HERE.parent
BIN=Path('tools/horizon257-source-profile/src/bin')
OLD=BASE/'epoch231_retained99941839_runtime'
NEW=Path('scripts/horizon_foundation_delivery247_20261124/epoch231_retained99950049_runtime')
PARENT=BASE/'epoch231_retained99950049_parent'
V=Path('/var/lib/jetstreamer')
NS=V/'horizon231-99941839-retained-namespace-dec11-v1'
W=V/'horizon231-99950049-retained-worker-build-dec12-v1'
SOURCE_SHA='4e8ba6d9002d41bfbada5395b140bff1901d339cf40007778f2b9c3a5dc5b77c'
DONOR_SHA='72517455d3917915f808b7a8362bc01adbe0853b30270015cf1f598e8424aac4'
SOURCE=V/'horizon231-99950049-retained-source-build-dec11-v1/output/source-candidate.json'
PREV=V/'horizon231-99941839-strict-overlap-recovery-dec11-v1/root-accepted-composite.json'
PREV_SHA='bd7be2b78322cffba92fddc3328fda3c8cd043ed1bcdfbb57c80678f110e548d'
CHECK=runpy.run_path(str(OLD/'common.py'))
RECIPE=json.loads((PARENT/'recipe-template.json').read_bytes())
OLD_SOURCE=OLD.parent/'epoch231_retained99941839_runtime'
END_NAME='snapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst'
BLOCK='Dfy51bcWFqw24pLTDhB9fnTfgozphkX5fj5EypZrb1yF'

def reference(path,sha):return {'path':str(path),'sha256':sha}
def replace_block(text,start,end,body):
    assert text.count(start)==1 and text.count(end)==1,(start,end)
    i=text.index(start);return text[:i]+body+text[text.index(end,i):]

def prior():
    source=CHECK['bound'](reference(SOURCE,SOURCE_SHA))
    s=source['metadata_refs']
    def meta(p):return reference(p,s[str(p)])
    c_ref=reference(PREV,PREV_SHA);assert source['predecessor_composite']==c_ref
    c=CHECK['bound'](c_ref)
    refs=dict(predecessor_terminal=meta(V/'horizon231-99941839-retained-runtime-dec11-v1/terminal.json'),predecessor_verification=c_ref,prior_source=meta(V/'horizon231-99941839-retained-static-dec11-v1/source.json'),predecessor_drain=c['recovery_drain'],predecessor_overlap=c['strict_overlap'],full_poh=c['full_poh'],recovery_completion=c['completion'])
    for r in refs.values():assert meta(Path(r['path']))==r
    t,f,d,o,e=(CHECK['bound'](refs[k]) for k in ('predecessor_terminal','full_poh','predecessor_drain','predecessor_overlap','recovery_completion'))
    assert c['original_unit_succeeded'] is False and c['full_poh_verified'] is c['strict_overlap_verified'] is True
    assert t['invocation_id']==f['producer_invocation']==o['successor_invocation']=='cc1a437b05264bc69f133e5add316fd5'
    assert d['overlap_invocation']==c['overlap_invocation']=='c63fdb7280dc44aeac8f842d80ba2a45'
    assert f['verifier_invocation']==c['full_poh_invocation']=='8867878fe7054c25a4333cb124f66790'
    assert (f['positions'],f['blocks'],f['skipped_slots'])==(22465,20700,1765)
    assert f['terminal']==refs['predecessor_terminal'] and d['completion']==refs['recovery_completion']
    assert d['recovery_cgroup_gone'] and o['strict_overlap_accepted'] and o['positions']==15114
    assert t['private_output']['terminal_checkpoint']==source['strict_overlap']['checkpoint']
    assert [r['checkpoint'] for r in t['private_output']['intermediate_checkpoints']]==source['strict_overlap']['intermediate_checkpoints']
    assert all(x['publication_authorized'] is False for x in (t,f,d,o,e,c,source))
    return source,refs

def worker(drain_sha):
    M=runpy.run_path(str(PARENT/'common.py'))
    dr=reference(W/'worker-drain.json',drain_sha);d=M['bound'](dr)
    worker=d['worker'];recipe=M['ref'](W/'controls/recipe.json')
    checked=M['worker_binding'](dr,worker,recipe)
    assert checked['worker']==worker
    return worker,dr,recipe

def render(pins,source,refs):
    worker,dr,recipe=pins
    original=runpy.run_path(str(OLD/'common.py'))
    snapnames=original['NAMES']+[END_NAME]
    alias_keys=set(CHECK['bound'](reference(NS/'layout.json',DONOR_SHA))['small_inputs'])|set(refs)
    def change(s):
        for old,new in [(original['SOURCE']['sha256'],SOURCE_SHA),(original['WORKER']['sha256'],worker['sha256']),(original['WORKER_DRAIN']['sha256'],dr['sha256']),(original['WORKER_RECIPE']['sha256'],recipe['sha256']),(original['DONOR_LAYOUT']['sha256'],DONOR_SHA),('99941839','99950049'),('retained-dec11','retained-dec12'),('namespace-dec11','namespace-dec12'),('runtime-dec11','runtime-dec12'),('protective-dec11','protective-dec12'),('controller-dec11','controller-dec12'),('static-dec11','static-dec12'),('worker-build-dec11-v2','worker-build-dec12-v1'),('parent-build-dec11-v3','parent-build-dec12-v1'),('99934488-retained-namespace-v1','99941839-retained-namespace-dec11-v1'),('99934488-retained-v1','99941839-retained-dec11-v1'),('tests.len() == 12','tests.len() == TESTS.len()'),("len(d['passed_native_tests'])==12","len(d['passed_native_tests'])==len(TESTS)"),('watcher_cpu=9','watcher_cpu=6'),('"watcher_cpu":9','"watcher_cpu":6'),('0-5,7,9,64-69,71,73','0-7,64-71')]:s=s.replace(old,new)
        return s
    files={}
    def put(path,s):files[str(path)]=s
    p=change((OLD/'common.py').read_text())
    p=replace_block(p,'CHECKPOINTS=','CHECKPOINT_BYTES=',f'CHECKPOINTS={[99919374,99926737,99934488,99941839,99950049]}\nNAMES={snapnames!r}\n')
    p=replace_block(p,"PREFIX='checkpoint_continuation231","TOOLCHAIN=",f"TESTS={RECIPE['test_selectors']!r}\n")
    p=re.sub(r'^IGNORED_TEST=.*$',f"IGNORED_TEST={RECIPE['ignored_tests'][0]!r}",p,flags=re.M)
    p=re.sub(r"^    assert set\(layout\['small_inputs'\]\)==.*$",f"    assert set(layout['small_inputs'])==set({sorted(alias_keys)!r})",p,flags=re.M)
    p=replace_block(p,'    for key,field in [(\'predecessor_terminal\'',"    small['custody']",f'    small.update({refs!r})\n')
    p=p.replace("e['_PID']=='1' and e['INVOCATION_ID']", "e['_PID']=='1' and e['UNIT']==unit and e['INVOCATION_ID']")
    put(NEW/'common.py',p)
    for n in ('fixture.py','qualify.py','finalize.py','prepare.py'):
        s=change((OLD/n).read_text())
        if n=='finalize.py':
            s=s.replace('positions=22465,blocks=20700,skips=1765,strict_overlap_required_positions=15114','positions=30675,blocks=28000,skips=2675,strict_overlap_required_positions=22465').replace('strict15114','strict22465')
        if n=='prepare.py':
            s=s.replace("release=M['bound'](refs['native_release'])","q=runpy.run_path(str(HERE.parent/'epoch227_98257605_parent/qualified_release.py')); ref=lambda p:M['reference'](Path(p),512<<20); release=q['native'](refs['native_release'],M['bound'],ref,M['closed']);q['current_sources'](R,M['bound'](release['build']))")
            s=s.replace("completion=M['bound'](refs['report_completion']);observer=M['bound'](completion['observer'])","deadline=q['report'](refs['report_completion'],refs['native_release'],M['bound'],ref,M['closed'],lambda b:q['current_sources'](R,b))")
            s=s.replace("next_routine_not_before_utc=observer['cadence']['next_routine_observation_not_before_utc']","next_routine_not_before_utc=deadline")

        put(NEW/n,s)
    for n in ('auxiliary.py','prepare-230.py'):put(NEW/n,(PARENT/n).read_text())
    put(NEW/'fit.py',(PARENT/'fit.py').read_text()+"\nLOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'\n")
    s=change((TREE/BIN/'epoch231_99941839_runtime.rs').read_text())
    s=replace_block(s,'const TESTS:','const TOOLCHAIN:',f"const TESTS: [&str; {len(RECIPE['test_selectors'])}] = {json.dumps(RECIPE['test_selectors'])};\n")
    s=re.sub(r'const IGNORED_TEST: &str = "[^"]+";',f'const IGNORED_TEST: &str = "{RECIPE["ignored_tests"][0]}";',s)
    s=replace_block(s,'const TABLE:','fn sha(',f'const TABLE: &str = {json.dumps(chr(10).join(snapnames)+chr(10))};\n')
    most=source['strict_overlap']
    source_body=(HERE/'source_fields.rs.in').read_text()
    s=replace_block(s,'fn source_fields(', 'fn parent_fields(',source_body)
    rustrefs='fn predecessor_refs() -> Value { json!('+json.dumps(refs,sort_keys=True)+') }\n'
    s=replace_block(s,'fn layout_fields(', '    let mut expected = donor.clone();',rustrefs+'fn layout_fields(r: &Value, donor: &Value, _s: &Value, parent: &Value) -> Result<()> {\n')
    s=replace_block(s,'    for (k, field) in [','    expected["small_inputs"]["custody"]', '    for (k,v) in predecessor_refs().as_object().context("predecessor inputs")? {expected["small_inputs"][k]=v.clone();}\n')
    s=replace_block(s,'    let prior = bound(&source["previous_source"])?;','    ensure!(\n        r["parent_drain"]', (HERE/'predecessor.rs.in').read_text())
    s=s.replace('"positions":22465,"blocks":20700','"positions":30675,"blocks":28000').replace('"strict_overlap_required_positions":15114','"strict_overlap_required_positions":22465')
    s=s.replace('"skips":1765','"skips":2675').replace('"strict_overlap_positions":15114','"strict_overlap_positions":22465').replace('source["prior_checkpoint"]','source["strict_overlap"]["intermediate_checkpoints"][1]').replace('source["checkpoint"]','source["strict_overlap"]["checkpoint"]')
    fixtures=dict(source=source['strict_overlap']['checkpoint'],intermediate=most['intermediate_checkpoints'])
    testdata=dict(source={k:v for k,v in source.items() if k in ('schema','epoch','positions','blocks','skips','first_slot','last_slot','bootstrap_slot','new_segment','strict_overlap','target_snapshot','replay_admitted','publication_authorized','predecessor_composite')},terminal={'private_output':{'terminal_checkpoint':fixtures['source'],'intermediate_checkpoints':[{'checkpoint':x} for x in fixtures['intermediate']]}},composite=CHECK['bound'](refs['predecessor_verification']))
    s=replace_block(s,'    fn source() ->','    #[test]\n    fn valid_identifiers', (HERE/'source_tests.rs.in').read_text().replace('TEST_DATA',json.dumps(json.dumps(testdata,separators=(',',':')))))
    put(BIN/'epoch231_99950049_runtime.rs',s)
    return files

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--worker-drain',required=True);a.add_argument('--stage',required=True,type=Path);a.add_argument('--revision',required=True);v=a.parse_args()
    g=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
    assert subprocess.check_output(g+['rev-parse','HEAD'],text=True).strip()==v.revision
    assert not subprocess.check_output(g+['status','--porcelain'])
    subprocess.run(g+['merge-base','--is-ancestor',v.revision,'origin/account-updates'],check=True)
    source,refs=prior();pins=worker(v.worker_drain);files=render(pins,source,refs)
    assert v.stage.is_absolute();v.stage.mkdir(mode=0o700)
    records={}
    for name,text in files.items():
        dst=v.stage/name;dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.suffix=='.py':ast.parse(text)
        dst.write_text(text);records[name]=hashlib.sha256(dst.read_bytes()).hexdigest()
    print(json.dumps(CHECK['write'](v.stage/'overlay.json',dict(revision=v.revision,worker=pins[0],worker_drain=pins[1],recipe=pins[2],source=reference(SOURCE,SOURCE_SHA),members=records,compiler_started=False,namespace_started=False))))
if __name__=='__main__':main()
