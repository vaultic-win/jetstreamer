"""Render one self-contained source gate; no deployment or receipt is created."""
from pathlib import Path
import ast,hashlib,json,runpy
HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'qualification.py'))
BASE=HERE.with_name('epoch227_98265248_joint_compilers_v7')
DELIVERY=HERE.with_name('epoch256_delivery_recovery_v1')

def render(reference,contract):
 Q['exact'](reference,Q['BASE']/'contract.json')
 assert Q['sha'](Q['encode'](contract))==reference['sha256'] and contract['schema']==Q['SCHEMA']
 for key in ('base','private','restored'):Q['D']['hex_id'](contract[key],40)
 assert contract['peer_collector']==Q['D']['pin'](Q['D']['kit']('collector')/'accepted-build.json','727c1fc18d470ae0887ef3e0611b1ca8c21467f20af9f4731ae286129690f9a8')
 modules={'capture_peer.py':(HERE/'capture_peer.py').read_text(),'old_peers.py':(HERE/'archived_peers.py').read_text(),'prior_gate.py':(BASE/'prior_gate.py').read_text(),'delivery256_gate.py':(DELIVERY/'source_gate.py').read_text(),'qualification.py':(HERE/'qualification.py').read_text(),'peers.py':(HERE/'peers.py').read_text()}
 prefix='"""Exact combined controls; embedded dependencies are immutable source bytes."""\nfrom pathlib import Path\nimport hashlib\n'
 prefix+='EXPECTED_CONTRACT='+repr(reference)+'\nPRIVATE='+repr(contract['private'])+'\nRESTORED='+repr(contract['restored'])+'\n'
 prefix+='DELIVERY256_CONTROLS='+repr(contract['delivery256_controls'])+'\nPEER_COLLECTOR='+repr(contract['peer_collector'])+'\n'
 prefix+='MODULES='+repr(modules)+'\nMODULE_HASHES='+repr({n:hashlib.sha256(s.encode()).hexdigest() for n,s in modules.items()})+'\n'
 body=(HERE/'source_gate.py.in').read_text();source=prefix+body;ast.parse(source)
 return source.encode()
