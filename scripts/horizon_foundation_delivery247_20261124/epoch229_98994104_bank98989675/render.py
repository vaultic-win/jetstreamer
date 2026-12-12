"""Review or write the E229 source additions in a clean private E230 BUILD checkout."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
O=SimpleNamespace(**runpy.run_path(str(HERE/'operators.py')))
R,E=O.R,O.E
W=E.TREE
BASE='54949a8a15f9fcee45e09a246a62f35916f10f15'
NAMESPACE='60416b713c724c74f01073a4f4663970e3bb4cf0'
MANIFEST=O.OP+'prepared/sixth-render.json'


def joint_base(revision):
    assert re.fullmatch('[0-9a-f]{40}',revision)
    assert R.git('rev-parse','HEAD').decode().strip()==revision
    assert not R.git('status','--porcelain')
    for value in (BASE,R.DONOR,NAMESPACE):
        R.git('merge-base','--is-ancestor',value,revision)
    snapshot={name:R.git('show',revision+':'+name).decode() for name in
              [*R.SLICES,R.DISK,O.SOURCE_GATE,R.N+'/retained230_99698428.rs',R.C+'terminal/hourly230_99698428.rs']}
    assert snapshot[R.DISK]==R.donor(R.DISK)
    assert all((W/name).read_text()==data for name,data in snapshot.items())
    assert 'path = "terminal_retained230_next.rs"' in snapshot[R.M]
    assert 'path = "terminal/hourly_retained230_next.rs"' in snapshot[R.T]
    assert 'hourly230_99698428.rs' in snapshot[R.H] and '115161723' in snapshot[R.H]
    assert 'retained230_99698428' in snapshot[R.ROOT]
    assert O.sha(snapshot[O.SOURCE_GATE])=='0dd7b67eedaf55dfa358a65938f14e6e787484f0e2198a3fcc92a370c14132c1'
    gate=E.load(W/O.SOURCE_GATE)
    assert gate.BASE==BASE and set(gate.CANONICAL)=={R.ROOT,R.FOCUSED,R.HANDOFF,R.DISK,R.F}
    assert gate.SUPPLEMENTS=={x:x[:-3]+'_retained230_99698428.rs' for x in gate.CANONICAL}
    return {name:snapshot[name] for name in R.SLICES},snapshot[O.SOURCE_GATE]


def compose(revision,base,gate,inputs):
    candidate,link,parent,output=inputs
    profile,preflight=E.production(*inputs,O.source('disk_layout.py'))
    changes=R.changes(base,profile,preflight,parent)
    changes.update(O.operators(profile,preflight,gate))
    assert len(changes)==29 and set(base)==set(R.SLICES)
    for name,data in changes.items():
        assert data and data.endswith('\n') and not Path(name).is_absolute() and '..' not in Path(name).parts
        if name.endswith('.py'):
            ast.parse(data)
        if name.endswith('.json'):
            json.loads(data)
    manifest=dict(schema='foundation-229-98989675-sixth-render-v1',
        revision_before_sixth=revision,control_ancestor=R.DONOR,source_gate_sha256=O.sha(gate),
        profile=preflight['profile'],preflight=E.pin(E.STATE/'preflight.json',O.sha(E.render(preflight))),
        verified_candidate=link,compiler=profile['compiler_drain'],confirmation=profile['parent_confirmation'],
        worker=profile['worker'],node=profile['node'],negative=profile['exact_disk_namespace_fixture'],
        copied_worker_eof=profile['copied_worker_eof_drain'],previous_failure=E.RES.FAILED,
        modified={k:O.sha(data) for k,data in base.items()},generated={k:O.sha(v) for k,v in changes.items()},
        sampled_tree_bytes=E.RES.TREE,home_bytes=E.RES.HOME,memory_bytes=E.RES.HARD,exclusive=E.RES.EXCLUSIVE,
        compiled_tests_run=False,producer_admitted=False,publication_authorized=False)
    return dict(changes,**{MANIFEST:E.render(manifest)})


def emit(changes,base,write):
    for name,body in changes.items():
        path=W/name
        assert path.resolve()==path and (path.parent.exists() or path.parent==HERE/'prepared')
        if name in base:
            assert path.is_file() and path.lstat().st_nlink==1 and path.read_text()==base[name]
        else:
            assert not os.path.lexists(path),path
    if not write:
        return
    (HERE/'prepared').mkdir(exist_ok=False)
    for name,body in changes.items():
        path=W/name
        if name in base:
            assert path.read_text()==base[name]
            temp=path.with_name('.'+path.name+'.sixth-229')
        else:
            temp=path
        with temp.open('x',encoding='utf-8') as handle:
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        if name in base:
            assert path.read_text()==base[name]
            os.replace(temp,path)
        assert path.read_text()==body
    assert R.git('diff','--name-only').decode().splitlines()==sorted(base)
    assert R.git('show','HEAD:'+R.DISK)==(W/R.DISK).read_bytes()


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('base-revision','denial-sha','eof-sha','candidate-sha'):
        cli.add_argument('--'+name,required=True)
    cli.add_argument('--apply',action='store_true')
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    base,gate=joint_base(args.base_revision)
    inputs=E.real(E.PARENT_DRAIN,E.CONFIRMATION,args.denial_sha,args.eof_sha,args.candidate_sha)
    changes=compose(args.base_revision,base,gate,inputs)
    assert O.sha(changes[O.OP+'prepared/profile.json'])==E.PROFILE
    assert O.sha(changes[O.OP+'prepared/preflight.json'])==E.PREFLIGHT
    assert O.sha(changes[R.C+'terminal/hourly229_sixth_causal.rs'])==E.HOURLY
    assert E.real(E.PARENT_DRAIN,E.CONFIRMATION,args.denial_sha,args.eof_sha,args.candidate_sha)==inputs
    assert joint_base(args.base_revision)==(base,gate)
    emit(changes,base,args.apply)
    print(json.dumps(dict(manifest=MANIFEST,sha256=O.sha(changes[MANIFEST]),
                          written=args.apply,**json.loads(changes[MANIFEST])),sort_keys=True))


if __name__=='__main__':
    main()
