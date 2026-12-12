"""Materialize one complete source overlay from a genuine, fixture-qualified retained229 profile."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/'register.py'))
C=runpy.run_path(str(HERE/'prepare.py'))
V=C['V']
OLD=G['DONOR']
NEW=G['TARGET']
STATE=C['STATE']
def h(data):
    return hashlib.sha256(data).hexdigest()
def encode(v):
    return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
class Files:
    def __init__(self,root):
        self.root=root
        self.rows={}
    def read(self,path):
        return (self.root/path).read_text()
    def put(self,path,s):
        assert path not in self.rows
        self.rows[path]=s

def render(root,stage,p,q,inputs,parent,source):
    f=Files(root)
    old=json.loads(f.read(OLD/'prepared/profile.json'));oldq=json.loads(f.read(OLD/'prepared/preflight.json'))
    pairs=[(h((root/OLD/'prepared/profile.json').read_bytes()),q['profile']['sha256']),
           (h((root/OLD/'prepared/preflight.json').read_bytes()),inputs['preflight']['sha256']),
           (oldq['fixture_output']['sha256'],q['fixture_output']['sha256']),
           (old['node']['path'],p['node']['path']), (old['worker']['path'],p['worker']['path']),
           ('df26f7302150444b98c76a6c2112c2e4',parent['invocation']),
           ('2df46606496105da1c9e6da995632724a04314c5',p['parent_source_revision']),
           ('7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ',p['expected_terminal_blockhash']),
           ('GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW',p['expected_terminal_accounts_hash']),
           ('dd82b09f5be22d64d32af052f10cdf6aaf75cf98e39c057d40452d16f88675d9',inputs['assets'][0]['sha256'])]
    for key in ('node','worker','fixture_plan','exact_disk_namespace_fixture','compiler_drain','fixture_retirement'):
        pairs.append((old[key]['sha256'],p[key]['sha256']))
    def T(s):
        for a,b in pairs:s=s.replace(a,b)
        return G['apply_names'](s)
    def member(name):
        return (stage/name).read_text()
    ck=source['overlap']['checkpoint']
    seam='historical checkpoint slot={slot} bank_hash={bank_hash} accounts_hash={accounts_hash} last_blockhash={last_blockhash} capitalization={capitalization} transactions={transaction_count} tick_height={tick_height} complete=true writes={write_count} next_write_version={next_write_version}'.format(**ck)
    G['native'](f,T)
    G['terminal'](f,T,seam)
    G['fleet'](f,T)
    for path in (root/OLD).glob('*.py'):
        if path.name in ('seal_dispatch.py','prepare_verification.py','disk_startup.py'):continue
        s=T(path.read_text())
        if path.name=='launch.py':
            start=s.index('PREDECESSOR =');end=s.index('TOKEN_CONTROLLER',start)
            s=s[:start]+'''PREDECESSOR = BASE/"horizon229-98986209-bank98985338-disk-v1/terminal.json"
PREDECESSOR_POH = BASE/"horizon229-98986209-fourth-causal-private-verification-v1/verified-drain.json"
PREDECESSOR_UNIT = "horizon-qualify-229-98986209-bank98985338-disk-v1.service"
PREDECESSOR_GUARD = "horizon-229-98986209-bank98985338-disk-protective-v1"

'''+s[end:]
            start=s.index('def require_turnover');end=s.index('def standing(',start)
            s=s[:start]+G['template']('turnover.py.in')+'\n'+s[end:]
            s=s.replace('def match_live(',G['template']('project_controller.py.in')+'\ndef match_live(')
            s=s.replace('    owners, guards, supplemental','    projected, controller = project_registered_controller(owner_snapshot)\n    owners, guards, supplemental')
            s=s.replace('scope"](owner_snapshot, extra)','scope"](projected, extra)')
            s=s.replace('    return {"ram_custody":', '    assert project_registered_controller(owner_snapshot)==(projected,controller)\n    return {"registered_controller_227":controller,"ram_custody":')
        if path.name=='verify_private.py':
            s=s.replace('@contextmanager\ndef admission_census',G['template']('project_controller.py.in')+'\n@contextmanager\ndef admission_census')
            s=s.replace('        yield reply, census','        projected, controller=project_registered_controller(census)\n        yield reply, projected')

            s=s.replace('positions=7741,blocks=7200,skipped_slots=541','positions=15636,blocks=14500,skipped_slots=1136')
        if path.name=='first_progress.py':
            s=s.replace('98986209','98994104')
        ast.parse(s); f.put(NEW/path.name,s)
    f.put(NEW/'disk_startup.py',member('disk_startup.py'))
    selectors=json.loads(f.read(OLD/'prepared/control-selectors.json'))
    for kind in ('native','collector','fleet'):
        for row in selectors[kind]:row['selector']=T(row['selector'])
    strict_tests=['retained229_rejects_cursor_translation_and_missing_boundary','retained229_rejects_missing_or_changed_checkpoint_fields','retained229_rejects_partial_poh_foreign_invocation_or_unclosed_output']
    selectors['collector'].extend({'selector':'terminal::hourly::hourly229_98994104_retained::tests::'+k,'ignored':False} for k in strict_tests)
    selectors['native'].append(dict(selector='native262::foundation_roster::strict229_prefix::tests::strict229_plan_requires_private_exact_bounds',ignored=False))
    selectors['schema']='foundation229-98994104-retained-control-selectors-v1'
    f.put(NEW/'prepared/control-selectors.json',encode(selectors).decode())
    f.put(NEW/'strict_prefix.py',G['template']('strict_prefix.py.in').replace('@PROFILE@',q['profile']['sha256']))
    launch=h(f.rows[NEW/'launch.py'].encode())
    pairs.append((h((root/OLD/'launch.py').read_bytes()),launch))
    for name in ('prepare_verification.py','seal_dispatch.py'):
        s=T(f.read(OLD/name))
        if name=='seal_dispatch.py':
            a=s.index('def main():')
            s=s[:a]+'''REQUIRED_TESTS['roster'].append('native262::foundation_roster::strict229_prefix::tests::strict229_plan_requires_private_exact_bounds')
REQUIRED_TESTS['collector'].extend([
    'terminal::hourly::hourly229_98994104_retained::tests::'+name for name in (
    'retained229_rejects_cursor_translation_and_missing_boundary','retained229_rejects_missing_or_changed_checkpoint_fields',
    'retained229_rejects_partial_poh_foreign_invocation_or_unclosed_output')])
'''+s[a:]
        f.put(NEW/name,s)
    f.put(NEW/'prepared/profile.json',member('profile.json'))
    f.put(NEW/'prepared/preflight.json',member('preflight.json'))
    for kind in ('assets','runtime'):
        olddir=C['OLD']/('assets' if kind=='assets' else '')
        spec=json.loads(f.read(OLD/'prepared/deployment-spec.json'))[kind]
        target=STATE/('assets' if kind=='assets' else '')
        members=[]
        for row in spec['members']:
            name=row['name']
            if name=='finalized-census.json':continue
            rel=NEW/('prepared' if name in ('preflight.json','profile.json') else '')/name
            if rel in f.rows:
                path=root/rel;digest=h(f.rows[rel].encode())
            else:
                path=olddir/name;digest=row['sha256']
            members.append(dict(name=name,source=str(path),sha256=digest,mode=0o444))
        if kind=='runtime':
            for idx,row in enumerate(p['finalized_census_segments']):
                members.append(dict(name=f'finalized-census-{idx}.json',source=row['path'],sha256=row['sha256'],mode=0o444))
        f.put(NEW/'prepared'/(kind+'-deployment-plan.json'),encode(dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(target),members=members)).decode())
    return f

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate',nargs=2,required=True)
    ap.add_argument('--stage',type=Path,required=True)
    ap.add_argument('--source-checkout',type=Path,required=True)
    args=ap.parse_args()
    assert __debug__ and os.geteuid()==0
    root=args.source_checkout.resolve(strict=True)
    assert (root/'.git').exists() and not (root/NEW).exists()
    import subprocess
    assert not subprocess.check_output(['git','-c','safe.directory='+str(root),'-C',root,'status','--porcelain'])
    subprocess.run(['/usr/bin/python3','-IB',str(HERE/'prepare.py'),'--candidate',*args.candidate,'--stage',str(args.stage)],check=True)
    p,q,inputs=(json.loads((args.stage/n).read_bytes()) for n in ('profile.json','preflight.json','consumer-inputs.json'))
    parent=C['CHECK']['getref'](inputs['compiler'])
    source=C['CHECK']['getref'](inputs['retained_source'])
    f=render(root,args.stage,p,q,inputs,parent,source)
    # Render every source and syntax-check Python first; checkout writes occur only after all derivations.
    for path,text in f.rows.items():
        if path.suffix=='.py':ast.parse(text)
    for path,text in f.rows.items():
        dst=root/path; dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_text(text)
    manifest={str(path):h(text.encode()) for path,text in f.rows.items()}
    C['write'](args.stage/'rendered-sources.json',encode(manifest))
    print(json.dumps({'profile':inputs['profile'],'preflight':inputs['preflight'],'source_files':len(manifest),'compiled':False}))
if __name__=='__main__':
    main()
