"""Exact parent227 Cargo/probe contract. Importing performs no runtime action."""
import hashlib,json,os,re,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='scripts/horizon_foundation_delivery247_20261124/'
SOURCE_DIR=BASE+'epoch227_98265248_source/'
PARENT_DIR=BASE+'epoch227_98257605_parent/'
TEMPLATE=json.loads((HERE/'recipe-template.json').read_bytes())
FEATURES=TEMPLATE['resolved_features']
TESTS=TEMPLATE['tests'];IGNORED=TEMPLATE['ignored_tests'];SOURCE=TEMPLATE['source_census']
TC='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/'
ROOT='/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1'
SNAPSHOT='/home/ubuntu/.jetstreamer-private/epoch227-98217355-single-copy-bootstrap-intake-v1/'+TEMPLATE['bootstrap_name']
SOURCE_CANONICAL_SHA='516f11fb125c0ced140ef4561471a0446c0080ce7d0e50e906699e519c589f1a'

def commands():
 common=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node','--no-default-features','--features',','.join(FEATURES),'--message-format=json-render-diagnostics']
 return dict(release=[TC+'cargo','build',*common],test=[TC+'cargo','test','--no-run',*common])

def source_fields(reference,data):
 assert reference==SOURCE and hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()==SOURCE_CANONICAL_SHA
 return True

def recipe_fields(recipe,template=False):
 expected=json.loads(json.dumps(TEMPLATE))
 if not template:
  for k in ('worker','worker_acceptance'):
   assert recipe[k]['path']==expected[k]['path'] and re.fullmatch('[0-9a-f]{64}',recipe[k]['sha256']) and int(recipe[k]['sha256'],16)
   expected[k]=recipe[k]
  expected['environment']['JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256']=recipe['worker']['sha256']
  for k in ('commit','tree'):assert re.fullmatch('[0-9a-f]{40}',recipe[k]) and int(recipe[k],16)
  assert Path(recipe['cwd']).is_absolute() and recipe['cargo_lock']['path']==str(Path(recipe['cwd'])/'Cargo.lock')
  for k in ('commit','tree','cwd'):expected[k]=recipe[k]
  expected['cargo_lock']['path']=recipe['cargo_lock']['path']
 assert recipe==expected and recipe['argv']==commands()
 assert len(TESTS)==14 and len(IGNORED)==2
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
 return ['227',ROOT+'/ledger','--verify','--qualification-end-slot=98265248','--snapshot-archive='+SNAPSHOT,'--epoch-hashes='+TEMPLATE['checkpoint_names']['path'],'--horizon-output='+ROOT+'/output/epoch-227-through-98265248.jet','--replay-scratch='+ROOT+'/scratch']

def negative_probes():
 marker='epoch 227 checkpoint requires its exact private 98265248 replay command'
 return {'help':(['--help'],2,marker),'illegal-end':(['227','/tmp','--verify','--qualification-end-slot=bad'],2,marker),'no-verify':(['227','/tmp','--qualification-end-slot=98265248'],2,marker),'exact_without_candidate':(replay_argv(),2,'epoch 227 checkpoint requires the private candidate archive path')}

def capability_fields(c):
 recipe=json.loads((HERE/'recipe.json').read_bytes());recipe_fields(recipe)
 assert c['schema']=='jetstreamer-private-epoch227-98265248-capability-v1'
 assert (c['epoch'],c['runtime'],c['bootstrap_slot'],c['first_archive_slot'],c['terminal_slot'])==(227,'solana-v1.6.25',98217355,98217356,98265248)
 assert c['argv']==replay_argv() and c['worker_path']==TEMPLATE['worker']['path'] and c['worker_sha256']==recipe['worker']['sha256']
 assert c['worker_started'] is c['publication_authorized'] is False
 data=json.loads((HERE/'source-preparation.json').read_bytes());source_fields(SOURCE,data)
 assert c['terminal_accounts_hash']==(HERE/'epoch-hashes.txt').read_text().splitlines()[-1].split('-')[2].removesuffix('.tar.zst') and c['terminal_blockhash']==data['new_segment']['terminal_blockhash']
 assert c['overlap_checkpoint']==data['observed_checkpoints']['98257605']
 return True

def git_rows(repo,revision,names,roots=()):
    """Read one Git tree and stream the exact selected blobs for this revision."""
    git=(['/usr/sbin/runuser','-u','ubuntu','--'] if os.geteuid()==0 else [])+['/usr/bin/git','--no-replace-objects','-c','safe.directory='+str(repo),'-C',str(repo)]
    names=set(names);prefixes=tuple(r.rstrip('/')+'/' for r in roots)
    listing=subprocess.check_output([*git,'ls-tree','-rz',revision])
    rows=[]
    with subprocess.Popen([*git,'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for line in listing.split(b'\0'):
            if not line:continue
            header,path=line.decode().split('\t',1)
            if path not in names and not path.startswith(prefixes):continue
            mode,kind,oid=header.split()
            assert kind=='blob' and mode in {'100644','100755','120000'}
            proc.stdin.write((oid+'\n').encode());proc.stdin.flush()
            identity,kind,size=proc.stdout.readline().split()
            assert identity.decode()==oid and kind==b'blob'
            raw=proc.stdout.read(int(size));assert len(raw)==int(size) and proc.stdout.read(1)==b'\n'
            rows.append(dict(file=path,mode=mode,git=oid,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        proc.stdin.close();assert proc.wait()==0
    return sorted(rows,key=lambda r:r['file'])

def source_group(repo,revision,donor_names):
    roots={n.split('/')[0] for n in donor_names if n.startswith(('jetstreamer-','historical-runtime/'))}
    roots.update({'vendor/solana-runtime-3.1.12',SOURCE_DIR,PARENT_DIR})
    rows=git_rows(repo,revision,donor_names,roots)
    required={'jetstreamer-node/build.rs','jetstreamer-node/src/epoch227_checkpoint.rs',
        'jetstreamer-node/src/epoch227_checkpoint/retained_98265248.rs',
        'jetstreamer-node/src/epoch227_checkpoint/retained_98265248-predecessor.json',
        'historical-runtime/protocol-schema/src/lib.rs','jetstreamer-node/src/epoch227_checkpoint/retained_98265248-checkpoints.json',
        'jetstreamer-node/src/epoch227_checkpoint/retained_98265248_identity.rs',
        SOURCE_DIR+'checkpoint-names-retained.txt',SOURCE_DIR+'retained/previous-source.json'}
    assert required<={r['file'] for r in rows}
    return dict(schema='foundation-227-98265248-parent-source-group-v1',source_revision=revision,parent_sources=rows)


def group_fields(group,revision):
    rows=group['parent_sources']
    assert group['schema']=='foundation-227-98265248-parent-source-group-v1'
    assert group['source_revision']==revision=='95ed5df146e3eb9f8309b7d61ef773392c31d46c'
    assert len(rows)==len({r['file'] for r in rows})==3572
    assert hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='1eeb9d5c1c862c27562afae2292a5fb91aac47dc48c07f951b97ffb1624b4880'
    return True
