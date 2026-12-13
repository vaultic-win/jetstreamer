"""Derive V7 read-only phase checks from the exact accepted V1050 reporter source."""
from pathlib import Path
import ast,hashlib
DONOR_SHA='239d210f5643dd05fe744b5c90683d033774dad42ece55a9f26055b03564a38c'
NAMES=('valid_iid227','claim227','terminal227','owner227','admission227','completion227','sample227','phase227')

FUNCTION_HASHES={'valid_iid227': '8c2a7a9978650e63f744fc5154174ce4fb2c684b29e57f4c9556fbdf1b4d1da3', 'claim227': '7e6077ebfff137c4ed543c7bfb88f0d33f9f5544bdf206ca28bac655ca9fc892', 'terminal227': '4c775ce7764da94a6babb481a87023ed9567318baae8f91d7182b56ffc6f7189', 'owner227': '31bf840d283d12461b4df7f624a982c0bd512ecf2fb999a367ab36c2f98a8754', 'admission227': 'b0daa48431cb28a0087c04b2df6172a64b85394ad0af253d575f6195bc14d917', 'completion227': '78c5c644c04efa07ef7b2e1021f4c3e0b597305d54792bb3d03170d633ef2c3e', 'sample227': '47c212865902f2ef6ba88c202e4f0b4fd04884ce30866859c92762ceb43839c0', 'phase227': '25652aa035c71760e205d1d1c25bed3c7b0e591ef32dc350d8da455ee04ebdc6'}

def render(text):
 tree=ast.parse(text);functions={n.name:ast.get_source_segment(text,n) for n in tree.body if isinstance(n,ast.FunctionDef)}
 out={n:functions[n] for n in NAMES}
 assert {n:hashlib.sha256(v.encode()).hexdigest() for n,v in out.items()}==FUNCTION_HASHES
 claim=out['claim227']
 assert claim.count("SCHEMA227+'-first-launch-plan-v1'")==1
 claim=claim.replace("SCHEMA227+'-first-launch-plan-v1'","SCHEMA227+'-first-launch-plan-v7'")
 # Startup and guard use separately qualified V7 constants; the original routine
 # still checks the real controller, release, guard, PID, log inode and argv.
 out['claim227']=claim
 completion=out['completion227']
 for name in ('foundation-epoch227-98265248-retained-overlap-plan','foundation-epoch227-98265248-retained-overlap'):
  assert completion.count("'"+name+"-v1'")==1
  completion=completion.replace("'"+name+"-v1'","'"+name+"-v7'")
 out['completion227']=completion
 for name,source in out.items():ast.parse(source,name)
 return out

def namespace(previous,api,sources):
 """Return a disjoint namespace; never rebind the historic module's globals."""
 assert set(sources)==set(NAMES)
 env=dict(previous)
 env.update(ROOT227=api['ROOT'],STATE227=api['STATE'],TOOLS227=api['TOOLS'],PLAN227=api['PLAN'],REG227=api['REG'],
  PRODUCER227=api['PRODUCER'],CONTROLLER227=api['CONTROLLER'],VERIFY227=api['VERIFY'],OVERLAP227=api['OVERLAP'],
  UNITS227=api['UNITS'],PROFILE227=api['PROFILE'],STARTUP227=api['STARTUP'],GUARD227=api['GUARD'],
  OUTPUT227=api['ROOT']/'output/epoch-227-through-98265248.jet',PRIMARY227=api['STATE']/'verification-run-v1/completion.json')
 env['PHASES227']={'poh':(api['VERIFY'],api['UNITS'][:3],3600),'strict':(api['OVERLAP'],api['UNITS'][3:],7200)}
 env['current227']=lambda e,claim:str(e)=='227' and claim.get('schema')=='foundation-epoch227-checkpoint-98265248-launch-v7'
 for name in NAMES:exec(compile(sources[name],'<retained227-v7-'+name+'>','exec'),env)
 return env
