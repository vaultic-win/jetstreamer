"""Construct the second production attempt only from the measured profile and linked operators."""
from pathlib import Path
import json, runpy

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'retry.py'))
sha,encode,once,prior,dispatch=(R[k] for k in ('sha','encode','once','PRIOR','DISPATCH'))
B=(HERE/'basis.json').read_bytes()
PINS=runpy.run_path(str(HERE/'bind_receipts.py'))['PINS']
assert PINS==json.loads(B)['metadata_pins']


def retained():
    previous=json.loads((prior/'source-policy.json').read_bytes())
    result=previous['retained'].copy()
    for row in previous['paths'].values():
        alias=row['compiled_copy']
        assert alias not in result or result[alias]==row['compiled_sha256']
        result[alias]=row['compiled_sha256']
    for item in ('lineage.rs','basis.json','verify_private.py','epoch-hashes.txt','finalized.bits','verified_prefix.rs'):
        path=prior/item
        result[str(path.relative_to(R['REPO']))]=sha(path.read_bytes())
    actor=prior.with_name('epoch264_114156709_after212_dispatch_v1')/'dispatch.py'
    result[str(actor.relative_to(R['REPO']))]=sha(actor.read_bytes())
    assert len(result)==989,len(result)
    return result


def common():
    out={}
    out['disk_startup.py']=R['startup'](PINS).encode()
    changes={**R['bind_docs'](PINS),sha((prior/'basis.json').read_bytes()):sha(B),
       sha((prior/'disk_startup.py').read_bytes()):sha(out['disk_startup.py']),
       'retained264_after212_dispatch_':'retained264_after212_v2_dispatch_',
       'foundation-212-91692166-joint-qualified-controls-v1':'foundation-212-91692166-joint-qualified-controls-v2'}
    for name in ('lineage.rs','verified_prefix.rs','prepare_deployment.py','finish_controls.py',
                 'seal_dispatch.py','prepare_verification.py','test_production.py','selectors.json'):
        raw=R['shift']((prior/name).read_text(),changes)
        if name=='prepare_deployment.py':
            raw=once(raw,"'account_controller.py','basis.json'","'account_controller.py','account_controller_v1.py','basis.json'")
            raw=once(raw,'    return runtime, assets',"""    import ast
    node=ast.parse((HERE/'disk_startup.py').read_text())
    pins,=[ast.literal_eval(n.value) for n in node.body if isinstance(n,ast.Assign)
           and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='HELPERS']
    assert {Path(name).stem:sha(source) for name,source,mode in assets if mode==0o444}==pins
    assert len(pins)==5 and len(assets)==6
    return runtime, assets""")
        if name=='test_production.py':
            raw=raw.replace("N=HERE.parent/'epoch212_91692166_namespace'","N=HERE.parent/'epoch212_91692166_namespace_retry_v2'")
            raw=once(raw,"(HERE/'collector.rs.in')","(ROOT/'tools/horizon266-overlap-compare/src/terminal/hourly212_91692166_v2.rs')")
        if name=='lineage.rs':
            raw=once(raw,'    ensure!(started["privileges_dropped"]',
             '    let helpers:Value=serde_json::from_str(r#"'+json.dumps({k:sha(p.read_bytes()) for k,p in R['helpers']().items()},sort_keys=True)+'"#)?;\n'
             '    ensure!(ready["asset_hashes"]==helpers, "E212 startup helper set changed");\n'
             '    ensure!(started["privileges_dropped"]')
        out[name]=raw.encode()
    for name in ('epoch-hashes.txt','finalized.bits'):
        out[name]=(prior/name).read_bytes()
    return out,changes


def complete(overlay,projector):
    out,changes=common()
    assert projector and b'def projected(' in projector
    out['account_controller.py']=projector
    out['account_controller_v1.py']=(prior/'account_controller.py').read_bytes()
    changes[sha((prior/'account_controller.py').read_bytes())]=sha(projector)
    base=json.loads((prior/'source-policy.json').read_bytes())
    policy=dict(base,paths=overlay['paths'],retained=retained())
    out['source-policy.json']=encode(policy)
    changes[sha((prior/'source-policy.json').read_bytes())]=sha(out['source-policy.json'])
    out['source_policy.py']=R['shift']((prior/'source_policy.py').read_text(),changes).encode()
    changes[sha((prior/'source_policy.py').read_bytes())]=sha(out['source_policy.py'])
    for name in ('launch.py','verify_private.py'):
        text=R['shift']((prior/name).read_text(),changes)
        if name=='launch.py':
            text=once(text,'        local + "account_controller.py":', '''        local + "account_controller_v1.py": STATE / "account_controller_v1.py",
        local + "account_controller.py":''')
            text=once(text,'    binds=[]\n    startup=runpy.run_path(STARTUP["path"])',
              '''    binds=[]
    startup=runpy.run_path(STARTUP["path"])
    startup["proof_directory"](proofdir.lstat())''')
        out[name]=text.encode()
    return out
