"""Prepare only the immutable worker controls from published source. No service or capacity probes."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'launch.py'))
Q=M['Q']
ref,git,save=Q['ref'],Q['git'],M['save']
CONTROL=M['CONTROL']


def binding(head,tip):
    assert HERE==Q['REPO']/Q['REL']
    assert git('rev-parse','HEAD').decode().strip()==head and not git('status','--porcelain','--untracked-files=all')
    files={str(p.relative_to(Q['REPO'])):ref(p)['sha256'] for p in HERE.iterdir() if p.is_file()}
    controls={n:dict(path=str(CONTROL/n),sha256=files[Q['REL']+'/'+n]) for n in sorted(M['MEMBERS'])}
    rows=json.loads((HERE/'worker-sources.json').read_bytes())
    assert len(rows)==291 and sum(r['bytes'] for r in rows)==4929011
    Q['provenance'](tip,head,files,rows)
    recipe=json.loads((HERE/'recipe.json').read_bytes())
    runpy.run_path(str(HERE/'test_contract.py'))['validate_recipe'](recipe)
    donor=Q['bound'](M['DONOR'])
    assert recipe['timing']['most_recent_donor_receipt_sha256']==M['DONOR']['sha256']
    assert donor['worker']['sha256']==M['OLD_WORKER'] and donor['invocation_id']=='bfea02323dfb400fae0cd06f4ce5ab2c'
    old=Q['bound'](donor['receipt'])
    assert len(old['native_test_selectors'])==20 and set(old['native_test_selectors'])<set(recipe['test_selectors'])
    return dict(schema='foundation-229-sixth-compiler-static-controls-v1',compile_admitted=False,
        controls=controls,worker_revision=Q['SOURCE'],operator_revision=head,operator_sources=files,
        donor=M['DONOR'],donor_timing=recipe['timing'],parent_212_drain=M['PARENT212'],
        cpus=[0,1,2,3],physical_cpus=[0,1,2,3,64,65,66,67],runtime_limit=1440,custody_window=180,
        memory=M['MEMORY'],handback_bytes=M['HANDBACK'],evidence_bytes=M['EVIDENCE'],
        private_tmpfs_bytes_included=8<<30,accepted_controls=Q['ACCEPTED'],native_release=Q['RELEASE'],
        checked_tip=tip,publication_authorized=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--revision',required=True)
    ap.add_argument('--stage',type=Path,required=True)
    ap.add_argument('--seal',action='store_true')
    args=ap.parse_args()
    assert __debug__ and os.geteuid()==0
    b=binding(args.revision,Q['origin']())
    stage=args.stage
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert not os.path.lexists(M['KIT']) and not os.path.lexists(M['STATE'])
    stage.mkdir(mode=0o700)
    members=[]
    for name,item in b['controls'].items():
        data=(HERE/name).read_bytes()
        assert Q['sha'](data)==item['sha256']
        p=stage/name
        with p.open('xb') as f:
            os.fchmod(f.fileno(),0o400)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        members.append(dict(source=str(p),name=name,mode=0o444,sha256=item['sha256']))
    meta=save(stage/'static-binding.json',b)
    members.append(dict(source=meta['path'],name='static-binding.json',mode=0o444,sha256=meta['sha256']))
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(CONTROL),members=members)
    proof=save(stage/'deployment-plan.json',plan)
    result=dict(deployment_plan=proof,binding=meta,sealed=False,compiler_started=False,publication_authorized=False)
    if args.seal:
        M['KIT'].mkdir(mode=0o755)
        M['KIT'].chmod(0o755)
        result.update(seal=Q['seal'](plan,proof),sealed=True)
        subprocess.run(['/usr/bin/python3','-IB',str(CONTROL/'launch.py'),'static-check'],check=True)
    print(json.dumps(save(stage/'prepared.json',result),sort_keys=True))


if __name__=='__main__':
    main()
