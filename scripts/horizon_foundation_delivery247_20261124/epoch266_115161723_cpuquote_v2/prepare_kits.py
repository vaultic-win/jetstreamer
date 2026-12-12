"""Render only private native/fleet compiler metadata. No describe, build, seal or fit."""
import argparse,ast,copy,hashlib,json,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;TREE=HERE.parents[2]
OLD_TREE='/home/ubuntu/.jetstreamer-private/foundation266-production-v1003-dec12'
OLD_REV='2aff9ff02acea8985b1e385402c757bffba634d4'
OLD_UNION='horizon266-115161723-controls-production-v1003-dec12-v1'
NEW_UNION='horizon266-115161723-controls-cpuquote-v1004-dec12-v2'
V=Path('/var/lib/jetstreamer');CONTRACT=json.loads((HERE/'donor-contract.json').read_bytes());EXTRA=json.loads((HERE/'new-selectors.json').read_bytes())
ROOTS=['tools/horizon257-source-profile','tools/singleton211-launch','jetstreamer-r2/src','jetstreamer-horizon-observe/src','scripts/horizon_foundation_delivery247_20261124']
def encoded(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(Path(p).read_bytes()))
def bound(r):assert ref(r['path'])==r;return json.loads(Path(r['path']).read_bytes())
def git(*a):return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*a])
def render(kind,revision):
 donor=CONTRACT[kind]
 for r in donor.values():assert ref(r['path'])==r
 manifest=bound(donor['sources.json']);accepted=bound(donor['accepted-build.json'])
 files=git('ls-files','--',*ROOTS).decode().splitlines();names=sorted(set(files)|set(manifest['sources']))
 sources={name:ref(TREE/name)['sha256'] for name in names}
 oldkit=V/(OLD_UNION+'-'+kind);kit=V/(NEW_UNION+'-'+kind)
 old=Path(donor['build.py']['path']).read_text();s=old.replace(str(oldkit),str(kit)).replace(OLD_UNION.removeprefix('horizon')+'-'+kind,NEW_UNION.removeprefix('horizon')+'-'+kind).replace(OLD_TREE,str(TREE)).replace(OLD_REV,revision)
 lines=s.splitlines(keepends=True)
 targets=[i for i,line in enumerate(lines) if line.startswith('assert set(sources) <= set(')]
 assert len(targets)==1;i=targets[0];assert lines[i+1].startswith('for coverage_name in [')
 lines[i]='assert set(sources) <= set('+repr(names)+')\n';lines[i+1]='for coverage_name in '+repr(names)+':\n';s=''.join(lines)
 if kind=='native':
  anchor='compiled={}';assert s.count(anchor)==1
  extra=''
  for name in EXTRA:extra+="output=run(tests,'--exact',"+repr(name)+",'--test-threads=1')\nassert "+repr('test '+name+' ... ok')+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output\nadditional_tests["+repr(name)+"]=output\n"
  s=s.replace(anchor,extra+'\n'+anchor)
 ast.parse(s)
 m=copy.deepcopy(manifest);m['source_revision']=revision;m['sources']=sources;m['commands']=[[a.replace(OLD_TREE,str(TREE)) for a in cmd] for cmd in manifest['commands']]
 # Commands and dependency identities are the accepted donor's exact vectors.
 assert m['dependency_hashes']==manifest['dependency_hashes'] and m['compiler']==manifest['compiler'] and len(m['commands'])==3
 for a,b in zip(m['commands'],manifest['commands']):assert [x.replace(str(TREE),OLD_TREE) for x in a]==b
 admit=Path(donor['admit.py']['path']).read_text().replace(str(oldkit),str(kit)).replace(OLD_UNION.removeprefix('horizon')+'-'+kind,NEW_UNION.removeprefix('horizon')+'-'+kind)
 admit=admit.replace('/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-native/native-roster-release.json','/var/lib/jetstreamer/'+OLD_UNION+'-native/native-roster-release.json').replace('c0e732ddf5974c647971e51495a3a5c08973fb8bd8d1f3387e42a1ab96ec0634','8ad3e9b3a0c28eb4e4487e8a2b44c875c7ac3be77e39f08feb9c0b8d56695553')
 assert 'AllowedCPUs=0-3' in admit and 'RAM=6<<30' in admit and ('DURATION=180' if kind=='native' else 'DURATION=240') in admit
 ast.parse(admit)
 result={'build.py':s.encode(),'admit.py':admit.encode(),'sources.json':encoded(m),'account_controller.py':Path(donor['account_controller.py']['path']).read_bytes()}
 review=dict(schema='foundation266-cpuquote-compiler-derivation-v2',kind=kind,donor=donor,revision=revision,old_sources_retained=set(manifest['sources'])<=set(sources),sources=len(sources),new_native_selectors=EXTRA if kind=='native' else [],retained_exact_selectors=sorted(accepted['additional_exact_tests']),dependency_count=len(m['dependency_hashes']),compiler_vectors_preserved=True,compiler_started=False,publication_authorized=False)
 return result,review

def main():
 cli=argparse.ArgumentParser();cli.add_argument('--revision',required=True);cli.add_argument('--stage',type=Path,required=True);a=cli.parse_args()
 assert re.fullmatch('[a-f0-9]{40}',a.revision) and git('rev-parse','HEAD').decode().strip()==a.revision and not git('status','--porcelain')
 assert a.stage.is_absolute() and not a.stage.exists();a.stage.mkdir(mode=0o700)
 summary={}
 for kind in ('native','fleet'):
  files,review=render(kind,a.revision);out=a.stage/kind;out.mkdir(mode=0o700)
  for n,b in files.items():(out/n).write_bytes(b)
  destination=V/(NEW_UNION+'-'+kind)
  deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(destination),members=[dict(name=n,source=str(out/n),sha256=sha(b),mode=0o444) for n,b in files.items()]);(out/'deployment-plan.json').write_bytes(encoded(deployment));(out/'derivation.json').write_bytes(encoded(review))
  summary[kind]=dict(deployment_plan=ref(out/'deployment-plan.json'),derivation=ref(out/'derivation.json'),admission_argv=['sudo','-n','/usr/bin/python3','-IB',str(destination/'admit.py')],expected_exact_selector_count=len(review['retained_exact_selectors'])+len(review['new_native_selectors']),required_registry='new native release/acceptance/drain and both new tests must be bound before fleet admission' if kind=='fleet' else None)
 summary.update(schema='foundation266-cpuquote-compiler-kits-draft-v2',revision=a.revision,root_owns_source_publication_and_all_admission=True,compiler_started=False,source_sealed=False,resource_fit_performed=False,publication_authorized=False)
 (a.stage/'prepared-kits.json').write_bytes(encoded(summary));print(json.dumps(ref(a.stage/'prepared-kits.json')))
if __name__=='__main__':main()
