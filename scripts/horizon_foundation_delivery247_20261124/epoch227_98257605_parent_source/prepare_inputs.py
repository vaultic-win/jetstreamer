"""Stage the two exact parent metadata inputs; no sealing, fit, compiler or service.
Usage: python3 -IB prepare_inputs.py CHECKOUT EXACT_REVISION NEW_STAGE
"""
from pathlib import Path
import hashlib,json,os,subprocess,sys
DEST='/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-runtime-inputs-v1'
MEMBERS={
 'epoch-hashes.txt':('scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained_source/checkpoint-names.txt','a2388200be8291338e3444f3a9aab3bfb20d74c5ca133b0597fad85a6d7834d8'),
 'predecessor-segment.json':('jetstreamer-node/src/epoch227_checkpoint/retained_98257605-predecessor.json','5d3bd96d237132b5ffe24c14d8c89157b7e13b0bbc3b0d773aabc09663943d35')}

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
