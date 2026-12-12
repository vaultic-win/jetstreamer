"""Use the exact seven-category E264 inspection with current V3 controls and E256/E266 evidence."""
import ast
from pathlib import Path
import runpy

if not __debug__:
    raise RuntimeError('E264 review requires assertions')
HERE=Path(__file__).resolve().parent
OP=runpy.run_path(str(HERE/'proof.py'))


def updated():
    src=(HERE.parent/'review_retry_v1001/inspect264.py').read_text()
    assert OP['D']['sha'](src.encode())=='e815309ca86c13b17d90713155e2407480789ab8c466183872e9f6ba9fce30e2'
    for left,right in [
            ("Q/'review_retry_v1001/prepare.py'","Q/'activation_joint_v1014/proof.py'"),
            ("E212=PREP['A']","DELIVERY,HELPER=PREP['D'],PREP['H']"),
            ('original-shard-ledger-dec12-v4','original-shard-ledger-dec12-v8'),
            ('original-reference-build-dec12-v3','original-reference-build-dec12-v7'),
            ('original-shard-ledger-build-dec12-v4','original-shard-ledger-build-dec12-v8'),
            ("E212['validate'](m['controls_activation'])","DELIVERY['validate'](m['controls_activation'],HELPER)"),
            ("['compiled_source_count']==709","['compiled_source_count']==852"),
            ('==[0,1]','==[18,19]'),('==[64,65]','==[82,83]'),('>=1001','>=1014'),
            (" for u,v in f['auxiliary'].items():", """ DELIVERY['historical'](bound,HELPER,s,m)
 DELIVERY['bind_census'](c,s,f)
 assert done['census']==a['census'] and done['fit']==f
 assert done['launch']==ref(K/'control/build/launch.json',sha((K/'control/build/launch.json').read_bytes()))
 launch=bound(done['launch'])
 assert launch['admission']==AD and launch['owner']['InvocationID']==b['invocation_id']
 assert launch['owner']['AllowedCPUs']=='18-19' and launch['unit']==b['unit']
 assert bound(ref(K/'control/build/release.json',sha((K/'control/build/release.json').read_bytes())))==dict(launch=done['launch'],invocation_id=b['invocation_id'])
 for u,v in f['auxiliary'].items():"""),
            ("historical_only=True)","historical_only=True,delivery256=s['delivery256'])"),
            (" fleet=bound(r['fleet'])", """ DELIVERY['same_delivery'](m['delivery256'],DELIVERY['report_claim'](report,bound,HELPER))
 fleet=bound(r['fleet'])"""),
            ("  validate(t,r,int(time.time()))","""  current=DELIVERY['report_claim'](t['current_report'],bound,HELPER)
  DELIVERY['same_delivery'](m['delivery256'],current)
  assert r['owner_invocations'].get(DELIVERY['UPLOADER'])==(current['iid'] if current['live'] else None)
  e266=current['replay266']
  expected266=({DELIVERY['PRODUCER266']:e266['invocation_id']} if e266['state']=='replay' else e266['verification_owners'])
  names={DELIVERY['PRODUCER266'],*DELIVERY['VERIFIERS266']}
  assert {u:i for u,i in r['owner_invocations'].items() if u in names}==expected266
  assert DELIVERY['REPLAY'] not in r['owner_invocations']
  validate(t,r,int(time.time()))""")]:
        src=OP['one'](src,left,right)
    ast.parse(src)
    return src


if __name__=='__main__':
    exec(compile(updated(),__file__,'exec'),{'__file__':__file__,'__name__':'__main__'})
