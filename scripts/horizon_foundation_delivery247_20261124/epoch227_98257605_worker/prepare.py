"""Prepare a reviewable stage and Rust-sealer plan, never seal/admit/build it.

Usage: python3 -IB prepare.py CHECKOUT EXACT_COMMIT NEW_STAGE
The caller publishes source and has the root coordinator seal/admit later.
"""
from pathlib import Path
import ast,hashlib,json,os,runpy,sys
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))

def prepare(tree,revision,stage):
 tree=Path(tree).resolve();stage=Path(stage).absolute()
 assert len(revision)==40 and C['git'](tree,'rev-parse',revision).decode().strip()==revision
 assert not stage.exists()
 packet=tree/C['PACKET'];plan=json.loads((packet/'qualification-plan.json').read_bytes())
 for name,want in [('qualification-plan.json',C['PLAN_SHA']),('source-preparation.json',C['PACKET_SHA']),('checkpoint-names.txt',C['NAMES_SHA'])]:
  raw=(packet/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==want
  assert C['git'](tree,'show',revision+':'+C['PACKET']+'/'+name)==raw
 C['validate_plan'](plan)
 listing=C['git'](tree,'ls-tree','-r',revision,'--',*C['SCOPE']).decode()
 manifest=[]
 for line in listing.splitlines():
  header,path=line.split('\t',1);mode,kind,oid=header.split()
  assert kind=='blob' and mode in ('100644','100755')
  raw=C['git'](tree,'cat-file','blob',oid)
  manifest.append(dict(file=path,mode=mode,git=oid,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
 assert any(r['file']=='historical-runtime/v1_6_25/Cargo.lock' for r in manifest)
 stage.mkdir(mode=0o700)
 C['write'](stage/'worker-sources.json',manifest)
 operators={}
 for src in sorted(HERE.iterdir()):
  if src.suffix not in ('.py','.json') or src.name.startswith('test_'):continue
  raw=src.read_bytes();rel=src.relative_to(tree).as_posix()
  assert C['git'](tree,'show',revision+':'+rel)==raw,rel
  dest=stage/src.name;dest.write_bytes(raw);dest.chmod(0o400)
  operators[src.name]=dict(repository_path=rel,sha256=hashlib.sha256(raw).hexdigest())
 raw=(packet/'qualification-plan.json').read_bytes();(stage/'qualification-plan.json').write_bytes(raw);(stage/'qualification-plan.json').chmod(0o400)
 local=C['ref'](stage/'worker-sources.json')
 source_manifest=dict(path=str(C['KIT']/'worker-sources.json'),sha256=local['sha256'],files=len(manifest),bytes=sum(r['bytes'] for r in manifest))
 m=dict(schema='foundation-227-98257605-worker-kit-v1',tree=str(tree),revision=revision,operators=operators,
        source_manifest=source_manifest,commands=C['vectors'](),source_packet_sha256=C['PACKET_SHA'],
        toolchain=plan['worker']['toolchain'],solana=plan['worker']['solana'],plan_sha256=C['PLAN_SHA'],
        candidate_budget=dict(cpus=sorted(C['CPUS']),siblings=sorted(i+64 for i in C['CPUS']),ram=C['RAM'],swap=0,tmpfs_within_ram=C['TMPFS'],persistent=C['DISK'],seconds=C['DURATION']),
        current_availability_proven=False,root_timing_required=True,source_publication_required=True,compiler_started=False)
 C['write'](stage/'sources.json',m)
 members=[]
 for f in sorted(stage.iterdir()):
  if f.is_file():members.append(dict(name=f.name,source=str(f),sha256=C['ref'](f)['sha256'],mode=0o444))
 deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(C['KIT']),members=members)
 C['write'](stage/'deployment-plan.json',deployment)
 # Return staged metadata only: no installed output directory, service or fit.
 return dict(stage=str(stage),deployment_plan=C['ref'](stage/'deployment-plan.json'),source_manifest=source_manifest,revision=revision,
             future_admit=['sudo','-n','/usr/bin/python3','-IB',str(C['KIT']/'admit.py'),'ACCEPTED_REPORT_COMPLETION_PATH','ACCEPTED_REPORT_COMPLETION_SHA256'],future_accept=['sudo','-n','/usr/bin/python3','-IB',str(C['KIT']/'verify-drain.py')])

if __name__=='__main__':
 assert len(sys.argv)==4
 print(json.dumps(prepare(*sys.argv[1:]),indent=2))
