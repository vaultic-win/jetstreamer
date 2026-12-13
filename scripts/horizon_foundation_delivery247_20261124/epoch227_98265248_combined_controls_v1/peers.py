"""Authenticate exact installed successors while retaining all original worker receipts."""
from pathlib import Path
import hashlib,runpy
ROOT=Path('/home/ubuntu/workspace/jetstreamer')
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after256_peers_v1/'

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

def validate(bindings,refs,read,ref,git,tip,contract,gate_path):
 assert set(refs)=={'212','264','266'}
 expected=contract['closed264'];assert refs['264']==expected
 d,f,s,c,r=(read(expected[k]) for k in ('drain','full','strict','completion','reconciliation'))
 assert d['guarded_producer_closed'] is f['full_poh_verified'] is s['strict_overlap_accepted'] is c['strict_overlap_verified'] is True
 assert c['full_poh']==expected['full'] and c['strict_overlap']==expected['strict'] and r['verification']==expected['drain']
 assert r['full_poh']==expected['full'] and r['strict']==expected['strict'] and r['collector_invocation']=='9fed495ec18e42138f783bc36b708e08'
 rows={'264':dict(epoch=264,mode='verified-closed',full_verified=True,strict_verified=True,producer_drained=True,guard_drained=True,verifier_drained=True,collector_drained=True,evidence=list(expected.values()),publication_authorized=False)}
 ops=operators(contract,read,ref,git,tip,gate_path)
 for epoch in ('212','266'):rows[epoch]=successor(epoch,bindings,refs[epoch],contract,ops[epoch],read,ref)
 return dict(schema='foundation-227-98265248-after266-peer-proof-v1',scope_bindings=bindings,source_tip=tip,peers=rows,publication_authorized=False,admission_issued=False)
