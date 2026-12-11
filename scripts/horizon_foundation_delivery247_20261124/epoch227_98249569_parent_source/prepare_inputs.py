"""Stage the two exact parent metadata inputs; no sealing, fit, compiler or service.
Usage: python3 -IB prepare_inputs.py CHECKOUT EXACT_REVISION NEW_STAGE
"""
from pathlib import Path
import hashlib,json,os,subprocess,sys
DEST='/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-runtime-inputs-v1'
MEMBERS={
 'epoch-hashes.txt':('scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_retained_source/checkpoint-names.txt','717b156cd0faeef701d45680d4b958138e718a49a396a79b738e28908aca5d73'),
 'predecessor-segment.json':('jetstreamer-node/src/epoch227_checkpoint/retained_98249569-predecessor.json','782c62721edd9ef5deba039a6e1a4078b3dac15a309f014a4c144ef4ae695ac4')}

def prepare(tree,revision,stage):
 tree=Path(tree).resolve();stage=Path(stage).absolute()
 assert len(revision)==40 and not stage.exists()
 git=['git','-c','safe.directory='+str(tree),'-C',str(tree)]
 assert subprocess.check_output([*git,'rev-parse',revision],text=True).strip()==revision
 rows=[];payloads={}
 for name,(path,digest) in MEMBERS.items():
  raw=subprocess.check_output([*git,'show',revision+':'+path]);assert hashlib.sha256(raw).hexdigest()==digest
  payloads[name]=raw
 stage.mkdir(mode=0o700)
 for name,raw in payloads.items():
  p=stage/name
  with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
  rows.append(dict(name=name,source=str(p),sha256=hashlib.sha256(raw).hexdigest(),mode=0o444))
 plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=DEST,members=rows)
 out=stage/'deployment-plan.json'
 with out.open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(plan,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 return dict(path=str(out),sha256=hashlib.sha256(out.read_bytes()).hexdigest(),metadata_only=True,sealed=False)
if __name__=='__main__':
 assert len(sys.argv)==4
 print(json.dumps(prepare(*sys.argv[1:]),indent=2))
