"""Prepare a sealed short-compiler kit; do not admit or launch it."""
from pathlib import Path
import ast,hashlib,json,os,re,subprocess,sys
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115155416')
STAGE=A/'compiler-preparation-dec12-v2'
DEST=Path('/var/lib/jetstreamer/horizon266-115155416-retained-source-build-dec12-v1')
OLD=Path('/var/lib/jetstreamer/horizon266-115150480-retained-source-build-dec12-v1')
DONOR=Path('/var/lib/jetstreamer/horizon231-99950049-controls-dec12-v3-native')
REV='4cac80288c4577fe5dd362f9b67a058dc326c7cc'
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation266-retained115155416-source-dec12')
SOURCE='tools/horizon257-source-profile/src/bin/epoch266_115155416_retained_source.rs'
SOURCE_SHA='e79dcfa3e17be181010ad75d7e56decdca9fda9158c8afb85ada4c24bc897429'
PACKET=A/'retained-source-dec12-v1/source-prospect.json'
PACKET_SHA='d48ff17c9ef3a4de5b10761ffdf978412dca470292c3537e8a2da66deeb2ce1c'
BINDING=A/'retained-source-dec12-v1/predecessor-closure-binding.json'
RECIPE=A/'source-qualification-recipe-v1.json'
RECIPE_SHA='c1cb8ca9a24e9d28304e26d96fd274c3c8ac28d68193f9911767d2dabbbf51d3'
RELEASE=DONOR/'native-roster-release.json'
RELEASE_SHA='2115a0f08931ee65ec51d384b292b3f8136a2330c499e15cfc02f22c3819c1b2'
def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def get(p):return json.loads(Path(p).read_bytes())
def save(p,v):
 data=v.encode() if isinstance(v,str) else (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()
 if p.exists():assert p.read_bytes()==data,p
 else:
  with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
  fd=os.open(p.parent,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 return ref(p)
def main():
 assert os.geteuid()==0 and __debug__ and len(sys.argv)==2
 STAGE.mkdir(mode=0o700,exist_ok=True)
 binding_sha=sys.argv[1];assert re.fullmatch('[0-9a-f]{64}',binding_sha)
 assert ref(BINDING)['sha256']==binding_sha and ref(PACKET)['sha256']==PACKET_SHA and ref(RECIPE)['sha256']==RECIPE_SHA
 binding=get(BINDING);assert binding['schema']=='foundation-266-115155416-predecessor-closure-binding-v1' and binding['plan']==ref(PACKET)
 for r in binding['receipts'].values():assert ref(r['path'])==r
 assert get(binding['receipts']['drain']['path'])['guarded_producer_closed'] is True
 assert ref(RELEASE)['sha256']==RELEASE_SHA
 release=get(RELEASE);accepted=get(release['build']['path']);assert ref(release['build']['path'])==release['build'] and accepted['tests_passed'] and accepted['artifact']==release['roster']
 assert ref(release['roster']['path'])==release['roster']
 git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
 assert subprocess.check_output(git+['rev-parse','HEAD'],text=True).strip()==REV and not subprocess.check_output(git+['status','--porcelain'])
 subprocess.run(git+['merge-base','--is-ancestor',REV,'origin/account-updates'],check=True)
 assert ref(TREE/SOURCE)['sha256']==SOURCE_SHA
 recipe=get(RECIPE);assert recipe['source']==ref(TREE/SOURCE) and recipe['prospect']==ref(PACKET)
 recipe['commands'][-1]['argv'][3]=binding_sha
 assert recipe['commands'][-1]['argv']==[str(DEST/'output/source'),str(PACKET),str(BINDING),binding_sha,str(DEST/'output/source-candidate.json')]
 recipe['closure_binding']=ref(BINDING);recipe['source_published']=True
 selectors=recipe['commands'][1]['required_selectors'];assert len(selectors)==6
 build=(OLD/'build.py').read_text().replace('115150480','115155416').replace('retained-source-v1/source-inputs.json','retained-source-dec12-v1/source-prospect.json')
 for old,new in [('7ed7ee0f64e40dd3946593793e034c8731c78db4',REV),('594d89b6fa1bd7fdad78467b4450c1a0dc10433b75b80d2e34b0f9218cd29c6c',SOURCE_SHA),('ad95f08b2256763195f6ebab56a70e277f3f97bf38ce71b07238197c19cd95ac',PACKET_SHA)]:build=build.replace(old,new)
 start=build.index('SELECTORS=');end=build.index('\ndef sha(',start);build=build[:start]+'SELECTORS='+repr(selectors)+'\nCLOSURE=Path('+repr(str(BINDING))+')\nCLOSURE_SHA='+repr(binding_sha)+build[end:]
 for old,new in [('12 passed; 0 failed; 0 ignored;','6 passed; 0 failed; 0 ignored;'),('required_passed=12','required_passed=6'),('normal_test_count=12','normal_test_count=6'),('foundation-266-115155416-source-qualification-recipe-v1','foundation-266-115155416-retained-source-qualification-recipe-v1'),("str(PACKET),str(KIT/'output/source-candidate.json')","str(PACKET),str(CLOSURE),CLOSURE_SHA,str(KIT/'output/source-candidate.json')"),('os.sched_getaffinity(0)=={38,39}','os.sched_getaffinity(0)=={56,57}'),('==(16747,13200,10029)','==(21683,17200,16747)')]:build=build.replace(old,new)
 build=build.replace("assert ref(PACKET)==m['input_packet']","assert ref(PACKET)==m['input_packet']\n  assert ref(CLOSURE)==m['closure_binding']==dict(path=str(CLOSURE),sha256=CLOSURE_SHA)")
 ast.parse(build)
 admit=(DONOR/'admit.py').read_text()
 for old,new in [('horizon231-99950049-controls-dec12-v3-native','horizon266-115155416-retained-source-build-dec12-v1'),('horizon264-114149276-controls-dec12-v2-native/native-roster-release.json',str(RELEASE.relative_to('/var/lib/jetstreamer'))),('4427850e949f63b189b700dffceca78670cf1d9296e656f846ed1da36a534388',RELEASE_SHA),('qa-foundation-231-99950049-controls-dec12-v3-native.service','qa-foundation-266-115155416-retained-source-build-dec12-v1.service'),('CPUS={38,39}','CPUS={56,57}'),('DURATION=180','DURATION=120'),('RAM=6<<30','RAM=1<<30'),('38-39','56-57'),('MemoryMax=6G','MemoryMax=1G'),('231-99950049-native-compile-','266-115155416-retained-source-compile-'),('import fcntl,runpy','import fcntl,runpy,sys,datetime,re')]:admit=admit.replace(old,new)
 timing='''
def cadence_boundary():
    assert len(sys.argv)==3, "accepted completion path and SHA required"
    p=Path(sys.argv[1]);expected=sys.argv[2]
    assert p.parent.parent==Path('/home/ubuntu/.codex/diagnostics') and re.fullmatch('horizon-foundation-seven-lane-v[0-9]+',p.parent.name) and p.name=='completion.json'
    assert ref(p)['sha256']==expected
    c=json.loads(p.read_bytes())
    for k in ('observer','fleet'):assert ref(c[k]['path'])==c[k]
    observer=json.loads(Path(c['observer']['path']).read_bytes())
    stamp=datetime.datetime.fromisoformat(observer['recorded_at_utc'].replace('Z','+00:00')).timestamp()
    assert 0<=time.time()-stamp and time.time()+DURATION+45<stamp+1800, "short compiler must drain before next observation"
    return dict(completion=ref(p),deadline_unix_seconds=stamp+1800,maximum_seconds=DURATION,drain_allowance_seconds=45)
'''
 admit=admit.replace('\ndef main():',timing+'\ndef main():')
 admit=admit.replace('    assert ref(RELEASE)',"    timing=cadence_boundary()\n    closure=KIT/'closure-binding.json'\n    assert ref(closure)['sha256']=="+repr(binding_sha)+"\n    assert ref(RELEASE)",1)
 admit=admit.replace('        helper=Path(',"        assert cadence_boundary()==timing\n        helper=Path(",1)
 admit=admit.replace('census=binding,fit=fit,duration_seconds=DURATION','census=binding,fit=fit,cadence=timing,closure_binding=ref(closure),duration_seconds=DURATION')
 ast.parse(admit)
 files={'build.py':build,'admit.py':admit,'recipe.json':recipe,'published-source.json':dict(schema='foundation-266-retained-source-publication-v1',build_checkout_revision=REV,published_revision=REV,remote_branch='refs/heads/account-updates',source_bytes_published=True,source_hashes={SOURCE:SOURCE_SHA})}
 for name,value in files.items():save(STAGE/name,value)
 save(STAGE/'account_controller.py',(DONOR/'account_controller.py').read_text());assert ref(STAGE/'account_controller.py')['sha256']=='8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab'
 save(STAGE/'closure-binding.json',BINDING.read_text())
 inputs=dict(schema='foundation-266-115155416-retained-source-build-inputs-v1',revision=REV,source_hashes={SOURCE:SOURCE_SHA},rustc=recipe['rustc'],dependencies=recipe['dependencies'],input_packet=ref(PACKET),closure_binding=ref(BINDING),recipe=dict(path=str(DEST/'recipe.json'),sha256=ref(STAGE/'recipe.json')['sha256']),original_recipe=ref(RECIPE),commands=recipe['commands'],publication_authorized=False)
 save(STAGE/'sources.json',inputs)
 names=[*files,'account_controller.py','closure-binding.json','sources.json']
 deploy=save(STAGE/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(DEST),members=[dict(name=n,source=str(STAGE/n),sha256=ref(STAGE/n)['sha256'],mode=0o444) for n in names]))
 sealer=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment');sealer_sha='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853';assert ref(sealer)['sha256']==sealer_sha
 answer=save(STAGE/'prepared-kit.json',dict(schema='foundation-266-115155416-retained-compiler-preparation-v1',closure_binding=ref(BINDING),release=ref(RELEASE),deployment_plan=deploy,build=ref(STAGE/'build.py'),admit=ref(STAGE/'admit.py'),files={n:ref(STAGE/n) for n in names},commands=dict(seal=['sudo','-n',str(sealer),deploy['path'],'--plan-sha256',deploy['sha256'],'--self-sha256',sealer_sha],prepare_output=['sudo','-n','mkdir','-m','0700',str(DEST/'output')],admit=['sudo','-n','/usr/bin/python3','-IB',str(DEST/'admit.py'),'ACTUAL_ACCEPTED_COMPLETION_PATH','ACTUAL_ACCEPTED_COMPLETION_SHA256']),cpus=[56,57],siblings=[120,121],memory_bytes=1<<30,output_bytes=128<<20,maximum_seconds=120,census_performed=False,compiler_started=False))
 print(json.dumps(answer))
if __name__=='__main__':main()
