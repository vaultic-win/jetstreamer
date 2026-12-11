"""Seal only the prepared compiler controls. No census, fit, compiler or service."""
import argparse,ast,hashlib,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
FIT=Path('/var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/controls/fit.py')
FIT_SHA='66f0a62c3313def70084243f61e61f14c4992291e48d97edaa3a31a714734b4e'
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
HELPERS={'auxiliary.py':'4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c','prepare-230.py':'3a1f7daf31e85c835652791035b5ddc6d2d540b2bf8a2ecfa580d17e3b7e6609'}

def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def save(p,raw):
 with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
def encoded(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()
def main():
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--recipe',type=Path,required=True);cli.add_argument('--recipe-sha256',required=True);cli.add_argument('--publication',type=Path,required=True);cli.add_argument('--publication-sha256',required=True);cli.add_argument('--stage',type=Path,required=True);args=cli.parse_args()
 assert os.geteuid()==0 and __debug__ and ref(args.recipe)['sha256']==args.recipe_sha256 and ref(args.publication)['sha256']==args.publication_sha256
 recipe=json.loads(args.recipe.read_bytes());pub=json.loads(args.publication.read_bytes());root=Path(recipe['checkout']);revision=recipe['source_revision'];kit=Path(recipe['kit'])
 assert pub['source_revision']==revision and pub['remote_contained'] is True
 assert not kit.exists() and not args.stage.exists() and args.stage.is_absolute() and args.stage.resolve()==args.stage
 git=['git','-c','safe.directory='+str(root),'-C',str(root)]
 assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==revision and not subprocess.check_output([*git,'status','--porcelain','--untracked-files=all'])
 subprocess.run([*git,'merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
 for name in ('build.py','qualify.py','prepare.py','seal_compiler.py','candidate-envelope.json','method-donor.json'):
  p=HERE/name;assert p.is_relative_to(root)
  assert p.read_bytes()==subprocess.check_output([*git,'show',revision+':'+str(p.relative_to(root))])
 assert ref(FIT)['sha256']==FIT_SHA and ref(SEALER)['sha256']==SEALER_SHA
 args.stage.mkdir(mode=0o700)
 files={'build.py':HERE/'build.py','qualify.py':HERE/'qualify.py','compiler-recipe.json':args.recipe,'source-publication.json':args.publication,'fit.py':FIT}
 for name,digest in HELPERS.items():
  path=FIT.parent/name;assert ref(path)['sha256']==digest;files[name]=path
 members=[]
 for name,source in files.items():
  p=args.stage/name;save(p,source.read_bytes());members.append(dict(name=name,source=str(p),sha256=ref(p)['sha256'],mode=0o444))
 plan=args.stage/'deployment-plan.json';save(plan,encoded(dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=members)))
 subprocess.run([str(SEALER),str(plan),'--plan-sha256',ref(plan)['sha256'],'--self-sha256',SEALER_SHA],check=True)
 (kit/'output').mkdir(mode=0o700)
 actual=runpy.run_path(str(kit/'qualify.py'));build=runpy.run_path(str(kit/'build.py'))
 assert actual['KIT']==build['KIT']==kit and actual['UNIT']==build['UNIT']==recipe['unit']
 assert actual['CPUS']==build['CPUS']=={28,29} and actual['RAM']==build['RAM']==4<<30 and actual['DISK']==128<<20 and actual['TMP']==512<<20 and actual['DURATION']==180
 assert actual['RELEASE_SHA']=='009ac42302cca23517a324c93da0d7524b4c8b4946f2fa230cd2127bd7d4a386'
 actual['setup']()  # source/dependency/custody validation only; never calls live().
 donor=ast.parse(FIT.read_text());sealed=ast.parse((kit/'fit.py').read_text())
 live=lambda tree:ast.dump(next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='live'),include_attributes=False)
 assert live(donor)==live(sealed)
 assert not (kit/'admission.json').exists() and not (kit/'launch.json').exists() and not list((kit/'output').iterdir())
 proof=dict(schema='foundation-227-98249569-guard-compiler-prepared-v1',source_revision=revision,source_publication=ref(kit/'source-publication.json'),recipe=ref(kit/'compiler-recipe.json'),seal=ref(kit/'deployment-seal-receipt.json'),
  qualifier=ref(kit/'qualify.py'),build=ref(kit/'build.py'),fitter=ref(kit/'fit.py'),fitter_live_ast_unchanged=True,sealed_import_and_source_checks_passed=True,
  command=['sudo','-n','/usr/bin/python3','-IB',str(kit/'qualify.py'),'run'],compiler_started=False,current_resource_fit_performed=False,production_admitted=False)
 p=args.stage/'prepared.json';save(p,encoded(proof));print(json.dumps(ref(p)),flush=True)
if __name__=='__main__':main()
