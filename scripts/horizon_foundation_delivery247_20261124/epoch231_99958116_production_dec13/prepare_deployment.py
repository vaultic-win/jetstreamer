"""Generate the sealed operator plan after publishing the actual contract-bound source gate."""
from pathlib import Path
import argparse
import ast
import json
import os
import re
import runpy
HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operator.py'))
I,C,DEST,MEMBERS=(O[k] for k in ('I','C','OPERATOR','MEMBERS'))
CACHE=runpy.run_path(str(HERE/'source_cache.py'))


def operator_files(revision,head,git):
    for rev in (revision,head):assert re.fullmatch('[a-f0-9]{40}',rev) and int(rev,16)
    git('merge-base','--is-ancestor',revision,head)
    out={}
    for name,path in MEMBERS.items():
        assert path.startswith(O['PREFIX']) and Path(path).name==name
        out[name]=git('show',revision+':'+path)
        assert git('show',head+':'+path)==out[name]
        ast.parse(out[name],path)
    return out


def make(stage,revision):
    assert O['CHECKOUT'] and not os.geteuid() and __debug__
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert stage.parent.resolve(strict=True)==stage.parent and not os.path.lexists(DEST)
    head=CACHE['tip']()
    files=operator_files(revision,head,CACHE['git'])
    repo=HERE.parents[2]
    for name,path in MEMBERS.items():assert (repo/path).read_bytes()==files[name]
    assert (HERE/'prepare_deployment.py').read_bytes()==files['prepare_deployment.py']
    gate=runpy.run_path(str(repo/MEMBERS['source_gate.py']))
    contract=I['read'](gate['EXPECTED_CONTRACT'])
    builder=runpy.run_path(str(repo/O['GATE_DIR']/'materialize_gate.py'))
    assert builder['render'](gate['EXPECTED_CONTRACT'],contract)==files['source_gate.py']
    assert gate['PRIVATE']==contract['private'] and gate['RESTORED']==contract['restored']
    accepted=I['read'](O['ACCEPTED'])
    for n in ('contract.py','startup.py','namespace.py'):
        assert C['sha'](files[n])==accepted['production_sources'][n]
    assert CACHE['tip']()==head
    I['mkdir'](stage)
    entries=[]
    for n,body in files.items():
        ref=I['save'](stage/n,body,0o400,0)
        entries.append(dict(name=n,source=ref['path'],sha256=ref['sha256'],mode=0o444))
    plan=I['save'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
            destination=str(DEST),members=entries),0o400,0)
    sealer=O['SEALER']
    assert I['ref'](sealer['path'])==sealer
    return dict(revision=revision,checked_tip=head,plan=plan,sealed=False,admission_issued=False,
        command=[sealer['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sealer['sha256']])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--revision',required=True)
    p.add_argument('--stage',type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(make(args.stage,args.revision),sort_keys=True))
