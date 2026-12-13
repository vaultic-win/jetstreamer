"""Authenticate exact installed successors while retaining all original worker receipts."""
from pathlib import Path
import hashlib,runpy
ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation227-joint-operator-v1052-dec13')
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after256_peers_v1/'
if 'OLD' not in globals():OLD=runpy.run_path(str(Path(__file__).resolve().parent.with_name('epoch227_98265248_joint_compilers_v7')/'peers.py'))

def operators(contract,read,ref,git,tip,gate_path):
 expected=contract['peer_source_hashes']
 names={'transition.py','transition212.py','transition266.py','dispatch212.py','dispatch266.py','account_controller.py','account_controller_previous.py','account_controller_v1.py'}
 assert set(expected)=={PACKAGE+n for n in names}
 for path,digest in expected.items():
  assert ref(ROOT/path)==dict(path=str(ROOT/path),sha256=digest)
  for revision in (contract['restored'],tip):assert hashlib.sha256(git('show',revision+':'+path)).hexdigest()==digest
 # The installed gate and source-tree gate must be identical before importing an operator.
 gate=ref(gate_path);source=ref(ROOT/PACKAGE/'source_gate.py')
 assert source['sha256']==gate['sha256']
 assert hashlib.sha256(git('show',tip+':'+PACKAGE+'source_gate.py')).hexdigest()==gate['sha256']
 return {str(e):runpy.run_path(str(ROOT/PACKAGE/f'transition{e}.py'))['operator'] for e in (212,266)}

def successor(epoch,bindings,record,contract,op,read,ref):
 prior=contract['overlay']['peer_predecessors'][epoch]
 assert op['PREVIOUS_REF']==prior['receipt'] and op['ORIGINAL']==prior['worker_scope']
 op['GATE']['exact'](record,op['NEW']/'verified-installation.json')
 proof=op['evidence'](dict(bound=read,reference=ref),record['sha256'])
 refs=proof['additive_references'];scope=read(refs['scope'])
 assert refs['verified_installation']==record and scope['previous_dispatch']==prior['receipt']
 installation=read(refs['installation'])
 op['preceding'](dict(bound=read,reference=ref),True)
 assert op['link_id'](op['LINK'],op['NEW']/op['A'].DISPATCH)==installation['replacement_link']
 assert op['link_id'](op['SYSTEM']/op['A'].COLLECTION,op['OLD']/op['A'].COLLECTION)==installation['collection_link']
 assert scope['control_bindings']==bindings and proof['controls']==bindings
 assert scope['collector']==contract['peer_collector']
 assert scope['joint_collector']==bindings['collector']
 assert refs['qualified_controls']==scope['qualified']
 assert all(scope[k]==prior[k] for k in ('worker_scope','registration','watcher'))
 assert scope['roster_release']==bindings['roster_release']
 assert proof['installed_only'] is True and proof['publication_authorized'] is False
 return dict(epoch=int(epoch),mode='qualified-dispatch',accepted_controls={r:bindings[r] for r in ('native','collector','fleet')},
  native_release=bindings['roster_release'],worker_collector=scope['worker_collector'],joint_collector=bindings['collector'],
  worker_scope=scope['worker_scope'],dispatch_scope=refs['scope'],installed_dispatch=record,
  evidence=list(refs.values()),publication_authorized=False)

def disposition_path(epoch,mode):
 assert str(epoch) in ('212','266') and mode in ('verification-started','verified-closed')
 return Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-launch-tools-v7/peer-dispositions')/f'epoch-{epoch}-{mode}.json'

def preceding_worker(epoch,bindings,reference,contract,op,read,ref):
 """A started verifier keeps its original dispatcher; never reinstall a used route."""
 prior=contract['overlay']['peer_predecessors'][epoch]
 old=op['OLD_GATE'];record=read(reference)
 OLD['pin'](reference,disposition_path(epoch,record['mode']))
 assert record['schema']=='foundation-227-v7-after256-peer-disposition-v1'
 assert record['epoch']==int(epoch) and record['publication_authorized'] is False
 assert record['previous_installation']==prior['receipt'] and record['joint_scope']==prior['scope']
 assert record['registration']==prior['registration'] and record['worker_scope']==prior['worker_scope']
 assert record['qualified_controls']==bindings['delivery256_controls']==prior['controls']
 assert record['accepted_controls']=={role:bindings[role] for role in ('native','collector','fleet')}
 assert record['native_release']==bindings['roster_release']
 # Original historical evidence may be read after the worker starts. It does not
 # run unused(), live-producer checks, prepare(), install() or exchange().
 proof=old['evidence'](dict(bound=read,reference=ref),prior['receipt']['sha256'])
 refs=proof['additive_references']
 assert refs['verified_installation']==prior['receipt'] and refs['scope']==prior['scope']
 assert refs['qualified_controls']==prior['controls'] and refs['worker_scope']==prior['worker_scope']
 # The actual used dispatcher and original collector remain installed. Historical
 # receipts alone cannot authorize a substituted current systemd link.
 installation=read(refs['installation'])
 old['preceding'](dict(bound=read,reference=ref),True)
 assert old['link_id'](old['LINK'],old['NEW']/old['A'].DISPATCH)==installation['replacement_link']
 assert old['link_id'](old['SYSTEM']/old['A'].COLLECTION,old['OLD']/old['A'].COLLECTION)==installation['collection_link']
 previous_controls=read(prior['controls'])['scope_bindings']
 assert proof['controls']==previous_controls
 assert all(proof['controls'][role]==refs[role] for role in ('native','collector','fleet'))
 base=dict(contract['peer_baselines'][epoch],dispatch_scope=prior['scope'],dispatch_actor=read(prior['scope'])['actor'])
 assert base['registration']==prior['registration'] and base['worker_scope']==prior['worker_scope']
 # Reuse the original exact terminal, full/strict, worker-envelope and dispatcher
 # PID1/physical drain checks with the actual after256 scope bound above.
 projected=dict(record,schema='foundation-227-v7-original-peer-disposition-v1')
 mode=record['mode'];assert mode in ('verification-started','verified-closed')
 if mode=='verification-started':row=OLD['original_started'](epoch,base,projected,read,ref)[0]
 else:row=OLD['closed'](epoch,base,projected,read,ref)
 launch=read(record['launch']);admission=read(launch['admission'])
 assert admission['joint_scope']==prior['scope']
 price=admission['fit'];scope=read(prior['scope'])
 assert price['roster_release']==previous_controls['roster_release']
 assert price['verification_roster']==previous_controls['native'] and price['fleet']==previous_controls['fleet']
 assert price['worker_collector']==scope['worker_collector']
 assert price['memory_bytes']==5<<30 and price['evidence_bytes']==64<<20
 assert price['cpus']==base['verifier_cpus'] and price['siblings']==[v+64 for v in base['verifier_cpus']]
 if mode=='verified-closed':
  completion=read(record['verified_drain'])['completion']
 else:completion=None
 return dict(row,worker_unit=base['worker'],collector_unit=base['collection'],producer_unit=base['producer'],dispatcher_unit=base['dispatcher'],
  verifier_admission=launch['admission'],verifier_launch=record['launch'],verifier_owner=launch['owner'],completion=completion,
  accepted_controls=record['accepted_controls'],native_release=record['native_release'],
  preceding_controls=prior['controls'],preceding_scope=prior['scope'],original_dispatch_retained=True,
  worker_collector=scope['worker_collector'],evidence=row['evidence']+[reference,prior['receipt'],prior['controls'],prior['scope']])

def validate(bindings,refs,read,ref,git,tip,contract,gate_path):
 assert set(refs)=={'212','264','266'}
 expected=contract['closed264'];assert refs['264']==expected
 d,f,s,c,r=(read(expected[k]) for k in ('drain','full','strict','completion','reconciliation'))
 assert d['guarded_producer_closed'] is f['full_poh_verified'] is s['strict_overlap_accepted'] is c['strict_overlap_verified'] is True
 assert c['full_poh']==expected['full'] and c['strict_overlap']==expected['strict'] and r['verification']==expected['drain']
 assert r['full_poh']==expected['full'] and r['strict']==expected['strict'] and r['collector_invocation']=='9fed495ec18e42138f783bc36b708e08'
 rows={'264':dict(epoch=264,mode='verified-closed',full_verified=True,strict_verified=True,producer_drained=True,guard_drained=True,verifier_drained=True,collector_drained=True,evidence=list(expected.values()),publication_authorized=False)}
 ops=operators(contract,read,ref,git,tip,gate_path)
 for epoch in ('212','266'):
  document=read(refs[epoch])
  if document.get('schema')=='foundation-227-v7-after256-peer-disposition-v1':
   rows[epoch]=preceding_worker(epoch,bindings,refs[epoch],contract,ops[epoch],read,ref)
  else:rows[epoch]=successor(epoch,bindings,refs[epoch],contract,ops[epoch],read,ref)
 return dict(schema='foundation-227-98265248-after266-peer-proof-v1',scope_bindings=bindings,source_tip=tip,peers=rows,publication_authorized=False,admission_issued=False)
