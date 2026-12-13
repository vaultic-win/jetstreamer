"""Pure additive E264 source transform on the complete frozen E227 controls."""
from collections import Counter
from pathlib import Path
import hashlib,json,re,runpy,subprocess
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
D='scripts/horizon_foundation_delivery247_20261124/';P=D+'epoch264_114156709_production/'
PREVIOUS='234303882b99fc158a2116fb8dc0a64a6848e493';RESTORED='a2f2c89b7c148763ed006ca43e781592637176f1'
X=runpy.run_path(str(HERE.with_name('epoch227_after229_dispatch_v1')/'overlay.py'))
S=runpy.run_path(str(HERE.with_name('epoch264_114149276_startup3')/'render.py'));A=S['A']
N=A['N'];C=A['C'];MAP=A['MAP'];INSERTIONS=A['INSERTIONS']
NATIVE=N+'/retained264_114156709.rs';COLLECTOR=C+'terminal/hourly264_114156709.rs'
CHANGED=tuple(MAP.get(n,n) for n in INSERTIONS)
sha=lambda b:hashlib.sha256(b.encode() if isinstance(b,str) else b).hexdigest()
encode=lambda v:json.dumps(v,sort_keys=True,indent=2)+'\n'
def blob(name,revision=PREVIOUS):return subprocess.check_output(['/usr/bin/git','--no-replace-objects','-c','safe.directory='+str(REPO),'-C',str(REPO),'show',revision+':'+name])
def fill(text,tokens):
 for k,v in tokens.items():text=text.replace(k,str(v))
 return text

def old_tokens():
 meta={n:json.loads((HERE.with_name('epoch264_114149276_startup3')/'prepared'/n).read_text()) for n in ('profile.json','preflight.json','recorded-extent.json','production-slot-ranges.json')}
 return {**{'E264_RETRY_'+k+'_SHA256':sha(encode(meta[n])) for k,n in [('PROFILE','profile.json'),('PREFLIGHT','preflight.json'),('EXTENT','recorded-extent.json'),('SLOT_RANGES','production-slot-ranges.json')]},'E264_RETRY_FIXTURE_RANGES_SHA256':meta['preflight.json']['fixture_slot_ranges']['sha256']}
def move(text):
 text=S['move'](A['shifted'](text))
 for a,b in (
  ('E264_RETRY_','E264_NEXT_'),('epoch264_114149276_startup3/','epoch264_114156709_production/'),
  ('114149276_STARTUP3','114156709'),('114149276_startup3','114156709'),('114149276-startup3','114156709'),
  ('114149276-retained','114156709-retained'),('114149276-disk','114156709-disk'),
  ('qualification-264-114156709-retained-v3','qualification-264-114156709-retained-v1'),
  ('114156709-retained-disk-v3','114156709-retained-disk-v1'),('114156709-retained-disk-protective-v3','114156709-retained-disk-protective-v1'),
  ('114156709-retained-disk-terminal-v3','114156709-retained-disk-terminal-v1'),
  ('114156709-retained-private-verification-v3','114156709-retained-private-verification-v1'),
  ('114156709-retained-verification-dispatch-v3','114156709-retained-verification-dispatch-v1'),
  ('114156709-retained-verification-collect-v3','114156709-retained-verification-collect-v1'),
  ('114156709-retained-startup3-disk-window','114156709-retained-disk-window'),
  ('484 << 30','E264_NEXT_TREE_GIB << 30')):text=text.replace(a,b)
 return text

def checkpoint(cp):return 'historical checkpoint slot={slot} bank_hash={bank_hash} accounts_hash={accounts_hash} last_blockhash={last_blockhash} capitalization={capitalization} transactions={transaction_count} tick_height={tick_height} complete=true writes={write_count} next_write_version={next_write_version}'.format(**cp)
def new_fragment(name,index,raw,profile):
 text=move(raw)
 if name.endswith('focused_foundation.rs'):
  if index==9:
   start=text.index('        ensure!(profile["retry_after"]');end=text.index('        let predecessor =',start);text=text[:start]+text[end:]
   for a,b in [('DISK_114141852_264_UNIT','DISK_114149276_STARTUP3_264_UNIT'),('114_141_852','114_149_276'),('completion["positions"] == 13316','completion["positions"] == 20740'),('completion["blocks"] == 12600','completion["blocks"] == 19700'),('completion["skipped_slots"] == 716','completion["skipped_slots"] == 1040'),('completion["overlap_positions"] == 6770','completion["overlap_positions"] == 13316'),('114_128_537u64, 114_149_276u64','114_128_537u64, 114_156_709u64')]:text=text.replace(a,b)
   text=text.replace('        let predecessor =','        ensure!(profile["source"]["sha256"] == "e95089e3bc8784c735ef8e7cbdbc09de5ad0a4caffe8a138214b046d2713548b" && profile["strict_overlap_required"]["positions"] == 20740, "complete successor source required");\n        let predecessor =')
  if index==11:
   for a,b in [('114_149_276','114_156_709'),('expected_recorded_poh_blocks"], 19700','expected_recorded_poh_blocks"], 26800'),('DISK_114141852_264_UNIT','DISK_114149276_STARTUP3_264_UNIT'),('DISK_114141852_264_PROFILE','DISK_114149276_STARTUP3_264_PROFILE')]:text=text.replace(a,b)
   text=text.replace('        let registration =','        assert!(contains(DISK_114156709_264_UNIT));\n        assert!(disk_quote_memory_matches(DISK_114156709_264_UNIT, &json!((E264_NEXT_RAM_GIB << 30) + (3u64 << 30) + (512u64 << 20))));\n        let registration =')
 if name.endswith('/terminal/hourly.rs'):
  if index==1:
   for a,b in [('last: 114_149_276','last: 114_156_709'),('114128537-114149276.jet','114128537-114156709.jet'),('3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD',profile['expected_terminal_accounts_hash']),('E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q',profile['expected_terminal_blockhash'])]:text=text.replace(a,b)
   start=text.index('    intermediate: &[');end=text.index('\n    ..EPOCH264_',start)
   text=text[:start]+'    intermediate: &[EPOCH264_114149276_STARTUP3_RETAINED_DISK.intermediate[0], EPOCH264_114149276_STARTUP3_RETAINED_DISK.intermediate[1], (114_149_276, '+json.dumps(checkpoint(profile['required_warm_seam']))+')],'+text[end:]
   text=text.replace('..EPOCH264_114141852_RETAINED_DISK','..EPOCH264_114149276_STARTUP3_RETAINED_DISK')
  if index==5:
   text=text.replace('first_record + 1, 20740','first_record + 1, 28173').replace('scope.intermediate.len(), 2','scope.intermediate.len(), 3')
   text+='        assert_eq!(scope.intermediate[2].0, 114_149_276);\n'
 return text

def insertions(base,profile):
 out={};tokens=old_tokens()
 for original,doc in INSERTIONS.items():
  name=MAP.get(original,original);text=base[name];entries=[];count=Counter(r['insert'] for r in doc['insertions']);seen=Counter()
  for index,row in enumerate(doc['insertions']):
   needle=fill(S['move'](A['shifted'](row['insert'])),tokens)
   if original.endswith('focused_foundation.rs') and index==11:
    marker='    fn retained_264_114149276_startup3_binds_the_ext4_bootstrap_and_rejects_the_previous_profile() {\n'
    extra='        assert!(contains(DISK_114149276_STARTUP3_264_UNIT));\n        assert!(disk_quote_memory_matches(DISK_114149276_STARTUP3_264_UNIT, &json!(158_376_919_040_u64)));\n        assert!(!disk_quote_memory_matches(DISK_114149276_STARTUP3_264_UNIT, &json!(209_916_526_592_u64)));\n'
    assert needle.count(marker)==1;needle=needle.replace(marker,marker+extra)
   choices=[]
   def prefix(a,b):return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
   for m in re.finditer(re.escape(needle),text):choices.append((prefix(text[:m.start()][::-1],row['before'][::-1])+prefix(text[m.end():],row['after']),m.end()))
   assert choices,(name,index,needle[:100])
   top=[v for v in choices if v[0]==max(s for s,_ in choices)]
   if len(top)==count[row['insert']]:score,at=top[seen[row['insert']]];seen[row['insert']]+=1
   elif len(choices)==count[row['insert']]:score,at=choices[seen[row['insert']]];seen[row['insert']]+=1
   else:
    score,at=max(choices);assert len(top)==1,(name,index,choices)
   assert score>=24,(name,index,score)
   entries.append((at,new_fragment(original,index,row['insert'],profile)))
  assert len({p for p,_ in entries})==len(entries)
  changed=text
  for at,new in sorted(entries,reverse=True):changed=changed[:at]+new+changed[at:]
  inverse=changed
  for at,new in sorted(entries,reverse=True):
   at+=sum(len(s) for p,s in entries if p<at)
   assert inverse[at:at+len(new)]==new;inverse=inverse[:at]+inverse[at+len(new):]
  assert inverse==text;out[name]=changed
 fleet='jetstreamer-r2/src/fleet/focused_foundation.rs';text=out[fleet];marker='fn disk_quote_memory_matches('
 assert text.count(marker)==1
 at=text.index('{',text.index(marker))+1
 text=text[:at]+'\n    if unit == DISK_114156709_264_UNIT { return charged.as_u64() == Some(((E264_NEXT_RAM_GIB + 3u64) << 30) + (512u64 << 20)); }\n'+text[at:]
 out[fleet]=text
 handoff=N+'/verification_handoff.rs';text=out[handoff]
 marker='"horizon227-checkpoint-98265248-retained-production-v1"].contains(&self.runtime)'
 assert text.count(marker)==1
 text=text.replace(marker,'"horizon227-checkpoint-98265248-retained-production-v1","horizon264-114156709-retained-disk-v1"].contains(&self.runtime)')
 out[handoff]=runpy.run_path(str(HERE/'peer_native.py'))['compose'](text+(HERE/'lifecycle_test.rs.in').read_text())
 out[NATIVE]=(HERE/'native.rs.in').read_text();out[COLLECTOR]=(HERE/'collector.rs.in').read_text()
 return out

def compose(metadata):
 profile=json.loads(metadata['profile.json']);pre=json.loads(metadata['preflight.json'])
 assert profile['resource_selection']['sha256']==sha(metadata['resource-selection.json'])
 base={n:blob(n).decode() for n in CHANGED};result=insertions(base,profile)
 tokens={**{'E264_NEXT_'+k+'_SHA256':sha(metadata[n]) for k,n in [('PROFILE','profile.json'),('PREFLIGHT','preflight.json'),('SLOT_RANGES','production-slot-ranges.json'),('EXTENT','recorded-extent.json')]},'E264_NEXT_FIXTURE_RANGES_SHA256':pre['fixture_slot_ranges']['sha256'],'E264_NEXT_RAM_GIB':profile['producer_ram_bytes']>>30,'E264_NEXT_TREE_GIB':profile['disk_bytes_whole_tree']>>30}
 result={n:fill(s,tokens) for n,s in result.items()}
 assert all(not re.search('E264_(NEXT|RETRY)_[A-Z_]+',s) for s in result.values())
 aliases={n:n[:-3]+'_after264_114156709.rs' for n in CHANGED};prior_private,retained,prior_aliases=X['overlay']()
 paths={n:dict(compiled_sha256=sha(v),compiled_copy=prior_aliases[n]) for n,v in prior_private.items()}
 paths.update({n:dict(compiled_sha256=sha(result[n]),compiled_copy=aliases[n]) for n in CHANGED})
 for n,body in prior_private.items():
  assert blob(n)==body and blob(prior_aliases[n],RESTORED)==body;retained[prior_aliases[n]]=sha(body)
 selectors={role:[] for role in ('native','collector','fleet')}
 selectors['native']=A['tests_in'](result[NATIVE],'native262::foundation_roster::retained264_114156709::tests::')
 selectors['native']+=A['tests_in']((HERE/'lifecycle_test.rs.in').read_text(),'native262::foundation_roster::verification_handoff::retained264_114156709_lifecycle::')
 selectors['native']+=A['tests_in']((HERE/'peer_tests.rs.in').read_text(),'native262::foundation_roster::verification_handoff::after264_114156709_dispatch_tests::')
 selectors['collector']=A['tests_in'](result[COLLECTOR],'terminal::hourly::retained264_114156709_poh::tests::')
 for original,doc in INSERTIONS.items():
  snippets=''.join(fill(new_fragment(original,i,r['insert'],profile),tokens) for i,r in enumerate(doc['insertions']))
  if original.endswith('/terminal/hourly.rs'):selectors['collector']+=A['tests_in'](snippets,'terminal::hourly::tests::')
  elif original.endswith('focused_foundation.rs'):selectors['fleet']+=A['tests_in'](snippets,'fleet::focused_foundation::tests::')
 return result,dict(schema='foundation-264-114156709-e227-source-overlay-v1',donor=PREVIOUS,restored_donor=RESTORED,retained=retained,paths=paths,changes=list(CHANGED),additions={n:sha(result[n]) for n in (NATIVE,COLLECTOR)},selectors=selectors,compiled=False,admission_issued=False)
