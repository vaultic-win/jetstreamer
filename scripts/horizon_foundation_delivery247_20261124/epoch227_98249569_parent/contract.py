"""Exact parent227 Cargo/probe contract. Importing performs no runtime action."""
import hashlib,json,re,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='scripts/horizon_foundation_delivery247_20261124/'
SOURCE_DIR=BASE+'epoch227_98249569_retained_source/'
PARENT_DIR=BASE+'epoch227_98249569_parent/'
TEMPLATE=json.loads((HERE/'recipe-template.json').read_bytes())
FEATURES=TEMPLATE['resolved_features']
TESTS=TEMPLATE['tests'];IGNORED=TEMPLATE['ignored_tests'];SOURCE=TEMPLATE['source_census']
TC='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/'
ROOT='/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98249569-v1'
SNAPSHOT='/home/ubuntu/.jetstreamer-private/epoch227-98217355-single-copy-bootstrap-intake-v1/'+TEMPLATE['bootstrap_name']
SOURCE_CANONICAL_SHA='105b42164a0583bead56cfd2bd4998f2ba4aead0b1a4b800b730519dc3bfaa69'

def commands():
 common=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node','--no-default-features','--features',','.join(FEATURES),'--message-format=json-render-diagnostics']
 return dict(release=[TC+'cargo','build',*common],test=[TC+'cargo','test','--no-run',*common])

def source_fields(reference,data):
 assert reference==SOURCE and hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()==SOURCE_CANONICAL_SHA
 return True

def recipe_fields(recipe,template=False):
 expected=json.loads(json.dumps(TEMPLATE))
 if not template:
  for k in ('commit','tree'):assert re.fullmatch('[0-9a-f]{40}',recipe[k]) and int(recipe[k],16)
  assert Path(recipe['cwd']).is_absolute() and recipe['cargo_lock']['path']==str(Path(recipe['cwd'])/'Cargo.lock')
  for k in ('commit','tree','cwd'):expected[k]=recipe[k]
  expected['cargo_lock']['path']=recipe['cargo_lock']['path']
 assert recipe==expected and recipe['argv']==commands()
 assert len(TESTS)==15 and len(IGNORED)==2
 return True

def feature_closure(cargo):
 features=tomllib.loads(cargo)['features'];assert features['default']==[]
 found=set();pending=[FEATURES[-1]]
 while pending:
  n=pending.pop()
  if n in found:continue
  assert n in features;found.add(n);pending.extend(features[n])
 assert sorted(found)==FEATURES
 return FEATURES

def replay_argv():
 return ['227',ROOT+'/ledger','--verify','--qualification-end-slot=98249569','--snapshot-archive='+SNAPSHOT,'--epoch-hashes='+TEMPLATE['checkpoint_names']['path'],'--horizon-output='+ROOT+'/output/epoch-227-through-98249569.jet','--replay-scratch='+ROOT+'/scratch']

def negative_probes():
 marker='epoch 227 checkpoint requires its exact private 98249569 replay command'
 return {'help':(['--help'],2,marker),'illegal-end':(['227','/tmp','--verify','--qualification-end-slot=bad'],2,marker),'no-verify':(['227','/tmp','--qualification-end-slot=98249569'],2,marker),'exact_without_candidate':(replay_argv(),2,'epoch 227 checkpoint requires the private candidate archive path')}

def capability_fields(c):
 assert c['schema']=='jetstreamer-private-epoch227-98249569-capability-v1'
 assert (c['epoch'],c['runtime'],c['bootstrap_slot'],c['first_archive_slot'],c['terminal_slot'])==(227,'solana-v1.6.25',98217355,98217356,98249569)
 assert c['argv']==replay_argv() and c['worker_path']==TEMPLATE['worker']['path'] and c['worker_sha256']==TEMPLATE['worker']['sha256']
 assert c['worker_started'] is c['publication_authorized'] is False
 data=json.loads((HERE/'source-preparation.json').read_bytes());source_fields(SOURCE,data)
 assert c['terminal_accounts_hash']==data['next_checkpoint']['canonical_accounts_hash'] and c['terminal_blockhash']==data['next_checkpoint']['canonical_last_blockhash']
 assert c['overlap_checkpoint']==data['observed_retained_checkpoints']['98241655']
 return True

def source_group(repo,revision,donor_names):
    # Retain the donor's singleton files; enumerate all crate/source/watch roots at
    # the final revision, including the new cfg(test) include outside node/src.
    git=['git','-c','safe.directory='+str(repo),'-C',str(repo)]
    roots={n.split('/')[0] for n in donor_names if n.startswith(('jetstreamer-','historical-runtime/'))}
    roots.update({'vendor/solana-runtime-3.1.12',SOURCE_DIR,PARENT_DIR})
    names=set(donor_names)
    listing=subprocess.check_output([*git,'ls-tree','-rz',revision,'--',*sorted(roots)])
    for row in listing.split(b'\0'):
        if row:names.add(row.decode().split('\t',1)[1])
    sources=[]
    for name in sorted(names):
        row=subprocess.check_output([*git,'ls-tree',revision,'--',name]).decode().strip()
        if not row:continue
        header,path=row.split('\t');mode,kind,oid=header.split();assert kind=='blob' and path==name and mode in {'100644','100755','120000'}
        body=subprocess.check_output([*git,'show',revision+':'+name])
        sources.append(dict(file=name,mode=mode,git=oid,bytes=len(body),sha256=hashlib.sha256(body).hexdigest()))
    required={'jetstreamer-node/src/epoch227_checkpoint.rs','jetstreamer-node/src/epoch227_checkpoint/retained_98249569.rs',
        'historical-runtime/protocol-schema/src/lib.rs',SOURCE_DIR+'source-preparation.json'}
    assert required<={s['file'] for s in sources}
    return dict(schema='foundation-227-98249569-parent-source-group-v1',source_revision=revision,parent_sources=sources)
