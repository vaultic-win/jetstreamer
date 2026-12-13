"""Pure E227-to-E264 compiler recipe transformations; no compiler or service execution."""
from pathlib import Path
import ast,copy,json,re,runpy
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'));X=R['X'];C=R['C']
V=Path('/var/lib/jetstreamer');OLD='horizon227-98265248-replay-build-dec13-v1-';NEW='horizon264-114156709-controls-dec13-v1-'
OLD_TREE='/home/ubuntu/.jetstreamer-private/foundation227-triple-private-v1032-dec13'
TREE='/home/ubuntu/.jetstreamer-private/foundation264-114156709-controls-private-dec13'
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
OLD_AUDIT=AUDIT/'227-98265248-replay-build-dec13-v1';NEW_AUDIT=AUDIT/'264-114156709-controls-dec13-v1'
RELEASE=C['pin'](V/(OLD+'native')/'native-roster-release.json','c6debbda30b2e6b8232253e4862c7c57a6bba5b1a9234e2e7d7fa88c5447f317')
PREV_RELEASE=C['pin']('/var/lib/jetstreamer/horizon229-99001853-controls-v1029-dec13-v1-native/native-roster-release.json','e18578971004ce5377d3de30aab661b5a1f78d2d57093e31f6e82250687a60bc')
ROLES=('native','collector','fleet')
def once(text,a,b,count=1):
 assert text.count(a)==count,(a[:100],text.count(a),count)
 return text.replace(a,b)
def key(role):return 'roster' if role=='native' else role
def unit(role,old=False):return 'qa-foundation-'+((OLD if old else NEW)+role).removeprefix('horizon')+'.service'
def kit(role,old=False):assert role in ROLES;return V/((OLD if old else NEW)+role)
def tests(role,review):return [dict(name=row['selector'],ignored=row['ignored']) for row in review['selectors'][role]]
def coverage(mapping):
 values=repr(sorted(mapping));return 'assert set(sources) <= set('+values+')\nfor coverage_name in '+values+':\n    sources[coverage_name]=ref(tree/coverage_name)["sha256"]\n'
def source_maps(role,donor,files,review):
 maps={};depkey='compiled_depfiles' if role=='collector' else 'per_depfile_source_hashes'
 for dep,m in donor[depkey].items():
  m=m.copy()
  for path in review['changes']:
   if path in m:m[path]=X['sha'](files[path])
  if role=='collector' and X['C']+'terminal/hourly_retained230_next.rs' in m:added=[X['COLLECTOR'],X['P']+'epoch-hashes.txt']
  elif role!='collector' and X['N']+'.rs' in m:added=[X['NATIVE'],X['P']+'verify_private.py',X['P']+'peer_dispatch.py',X['P']+'peer227_dispatch.py']
  else:added=[]
  for path in added:assert path not in m;m[path]=X['sha'](files[path])
  maps[dep]=m
 return maps

def build(role,origin,spec,revision,mapping,donor,files,review):
 assert role in ROLES and re.fullmatch('[a-f0-9]{40}',revision)
 assert spec['revision' if role=='collector' else 'source_revision']==X['PREVIOUS']
 source=origin.decode();updated=copy.deepcopy(spec)
 for a,b in [(str(kit(role,True)),str(kit(role))),(unit(role,True),unit(role)),(OLD_TREE,TREE),(X['PREVIOUS'],revision)]:source=once(source,a,b)
 namekey='source_paths' if role=='collector' else 'sources';revkey='revision' if role=='collector' else 'source_revision'
 updated[namekey]=mapping;updated[revkey]=revision
 updated['commands']=[[a.replace(OLD_TREE,TREE) for a in cmd] for cmd in spec['commands']]
 expected=source_maps(role,donor,files,review)
 prefix='    expected_joint=' if role=='collector' else 'expected_joint='
 line,=[s for s in source.splitlines() if s.startswith(prefix)]
 source=once(source,line,prefix+repr({k:sorted(v) for k,v in sorted(expected.items())}))
 if role=='collector':source=once(source,repr(sorted(spec[namekey])),repr(sorted(mapping)),2)
 else:source=once(source,coverage(spec[namekey]),coverage(mapping))
 extra=[]
 for row in tests(role,review):
  name=row['name'];flags=['--exact',name,'--test-threads=1']+(['--ignored'] if row['ignored'] else [])
  assert name not in source
  if role=='collector':
   extra+=['    output=command([str(harness)]+'+repr(flags)+',env).stdout','    full_results.append(output)','    assert '+repr('test '+name+' ... ok')+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output",'    additional_tests['+repr(name)+']=output']
  else:extra+=['output=run(tests,*'+repr(flags)+')','assert '+repr('test '+name+' ... ok')+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output",'additional_tests['+repr(name)+']=output']
 marker='    compiled={}' if role=='collector' else '\ncompiled={}'
 source=once(source,marker,'\n'.join(extra)+'\n'+marker)
 if role!='collector':
  guard="assert json.loads((kit/'sources.json').read_bytes())==bound"
  for name in ('profile.json','preflight.json','resource-selection.json'):
   r=C['pin'](C['STATE']/name,X['sha'](files[X['P']+'prepared/'+name]));source=once(source,guard,guard+'\nassert ref(Path('+repr(r['path'])+'))=='+repr(r))
 ast.parse(source)
 assert len(updated['commands'])=={'native':3,'collector':5,'fleet':3}[role] and len(updated['dependency_hashes'])=={'native':34,'collector':56,'fleet':34}[role]
 assert updated['dependency_hashes']==spec['dependency_hashes']
 return source.encode(),updated

def admission(role,origin,projector):
 source=origin.decode()
 for a,b in [(kit(role,True).name,kit(role).name),(unit(role,True),unit(role)),('227-98265248-replay-v1-'+role+'-compile-','264-114156709-v1-'+role+'-compile-'),(PREV_RELEASE['path'],RELEASE['path']),(PREV_RELEASE['sha256'],RELEASE['sha256']),('2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994',X['sha'](projector))]:source=once(source,a,b)
 start=source.index("        selected=configuration['after229_dispatches']");end=source.index('        observer=json.loads',start)
 expected={r:R['DONORS'][key(r)] for r in ROLES}
 block="""        selected=configuration['after227_controls']
        assert selected['builds']==EXPECTED_BUILDS and selected['release']==EXPECTED_RELEASE
        assert receipt['controls']==selected['builds']=={k:configuration[k+'_acceptance'] for k in ('native','collector','fleet')}
        assert selected['overlay']['schema']=='foundation-227-98265248-controls-triple-overlay-v1'
        assert selected['overlay']['compiled'] is False and len(selected['overlay']['paths'])==17
        assert len(selected['overlay']['retained'])>=69
""".replace('EXPECTED_BUILDS',repr(expected)).replace('EXPECTED_RELEASE',repr(RELEASE))
 source=source[:start]+block+source[end:]
 assert "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)" in source
 assert 'time_window(observer,now,DURATION)' in source and "CPUS={8,9,10,11}" in source
 ast.parse(source);return source.encode()

def donor_metadata(role):
 """Read only small immutable receipts and scripts; never open a compiler artifact."""
 reference=R['DONORS'][key(role)];a=C['bound'](reference);assert a['source_revision']==X['PREVIOUS'] and a['tests_passed'] is True
 launch=C['bound'](a['launch']);admit=C['bound'](launch['admission']);spec=C['bound'](admit['source'])
 sealpath=kit(role,True)/'deployment-seal-receipt.json';seal=C['bound'](C['pin'](sealpath,X['sha'](sealpath.read_bytes())))
 assert seal['destination']==str(kit(role,True)) and seal['publication_authorized'] is False
 members={m['name']:m for m in seal['members']};out={}
 for name in ('build.py','admit.py','account_controller.py'):
  p=kit(role,True)/name;data=p.read_bytes();assert X['sha'](data)==members[name]['sha256'];out[name]=data
 assert X['sha']((kit(role,True)/'sources.json').read_bytes())==admit['source']['sha256']==members['sources.json']['sha256']
 assert admit['actor']['sha256']==X['sha'](out['build.py'])
 out['sources.json']=spec
 return a,out
