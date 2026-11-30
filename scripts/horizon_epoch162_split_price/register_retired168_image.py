"""Carry native retirement of the 168 reader compiler through the shared capacity quote."""
import argparse
import ast
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'horizon_epoch168_private_verify/publication'))
import stage_closed172_compute as stage

FAMILY = stage.FAMILY
PARENT = FAMILY / 'issued-price-v77'
TARGET = FAMILY / 'issued-price-v78'
PARENT_SHA = '83aff4f77ac0773dc2351c9030a7b05ffc5e87618e074128e4a4cbad6b637ec8'
SOURCE_SHA = '869ae5de376b6544a0f12262b68fcd79dba16ead3fd22180c189871917784999'
RECEIPT_SHA = '907b5c1ae0cf8d4fddb0731e3a07d1f7fd15ce374976e33a2289c31d08ff997c'


def plan(work):
    parent = stage.reference(PARENT/'deployment-seal-receipt.json')
    stage.need(parent['sha256'] == PARENT_SHA, 'wrong parent')
    files = stage.read_package(PARENT, PARENT_SHA)
    original, mode = files['after_assembly.py']
    stage.need(sha256(original).hexdigest() == SOURCE_SHA, 'different post-assembly accounting')
    rev = stage.git(REPO, 'rev-parse', 'HEAD').decode().strip()
    stage.git(REPO, 'merge-base', '--is-ancestor', rev, 'origin/account-updates')
    module = HERE/'after_assembly.py'
    for path in (module, Path(__file__)):
        stage.need(path.read_bytes() == stage.git(REPO,'show',rev+':'+str(path.relative_to(REPO))),
                   'different published source')
    text = module.read_text()
    check = next(node for node in ast.parse(text).body if getattr(node,'name',None) == 'check_compiler_image')
    old = original.decode()
    entry = 'def budget169('
    old = stage.change(old,entry,ast.get_source_segment(text,check)+'\n\n\n'+entry)
    line = '    compiler = support.compiler_reservation()'
    old = stage.change(old,line,line+'\n    check_compiler_image(core, compiler)')
    old = stage.change(old,"and compiler['image_physically_funded_bytes'] == 4*G and",'and')
    files['after_assembly.py'] = (old.encode(),mode)
    history = json.loads(files['SOURCE.json'][0])
    history.update(revision=rev,prior_shared_price=parent,retired_reader168_compiler=RECEIPT_SHA)
    files['SOURCE.json'] = ((json.dumps(history,indent=2,sort_keys=True)+'\n').encode(),0o444)
    members = work/'members'
    members.mkdir(mode=0o700,exist_ok=True)
    rows = []
    for name,(body,mode) in sorted(files.items()):
        if name == 'SHA256SUMS':
            continue
        if name.endswith('.py'):
            body = body.replace(bytes(PARENT),bytes(TARGET))
            ast.parse(body,name)
        dest = members/name
        stage.persist(dest,body)
        rows.append(dict(name=name,source=str(dest),mode=mode,sha256=sha256(body).hexdigest()))
    return stage.save(work/'PLAN.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
                      destination=str(TARGET),members=rows))


def qualify(binding):
    stage.need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt')
               and not any('shared:' in row.split(' - ',1)[0] or 'master:' in row.split(' - ',1)[0]
                           for row in Path('/proc/self/mountinfo').read_text().splitlines()),
               'fixture requires a private mount namespace')
    with tempfile.TemporaryDirectory(dir='/tmp') as temp:
        upper, work = Path(temp)/'upper', Path(temp)/'work'
        upper.mkdir()
        work.mkdir()
        subprocess.run(['mount','-t','overlay','overlay','-o',f'lowerdir={FAMILY},upperdir={upper},workdir={work}',str(FAMILY)],check=True)
        try:
            seal = stage.install(binding)
            q = runpy.run_path(str(TARGET/'capacity.py'))['complete_roster'](False,active143_for_retry=True)
            c = q['base_169']['accounting']['compiler']
            stage.need(c['image_physically_funded_bytes']==0 and c['image_inode']==97854169
                       and q['package']==seal and q['closed172_compute_return']['returned_ram']==70_464_307_200
                       and q['publication167_allocation']['charged'] and not q['resource_credit_bytes'],
                       'incorrect compiler or sibling accounting')
            actors = q['base_169']['native']['observed_actors']
            return dict(plan=binding,package=seal,fleet=q['fleet'],writer=q['writer'],actors=actors,
                        compiler=c,home_margin=q['home_margin'],ram_margin=q['ram_margin'],
                        fits=q['fits'],protected_home=q['required_home'],receipt=RECEIPT_SHA)
        finally:
            subprocess.run(['umount',str(FAMILY)],check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('stage','fixture','issue'))
    parser.add_argument('work',type=Path)
    args = parser.parse_args()
    work = args.work
    stage.need(os.geteuid()==0 and work.resolve(strict=True)==work and work.is_relative_to('/home/sol/.jetstreamer-private')
               and work.stat().st_uid==0 and work.stat().st_mode & 0o077 == 0,'invalid private workspace')
    with stage.LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        stage.need(stage.current()==PARENT and not os.path.lexists(TARGET),'shared parent changed')
        binding = plan(work)
        if args.action == 'fixture':
            print(json.dumps(stage.save(work/'QUALIFIED.json',qualify(binding))),flush=True)
        elif args.action == 'issue':
            evidence = stage.reference(work/'QUALIFIED.json')
            qa = stage.read(evidence)
            active = stage.reference(stage.ROOT/'survivor172-cadence-20261122-v1/FAILED166_CADENCE_V107_ACTIVE.json')
            latest = max(stage.ROOT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns)
            stage.need(qa['plan']==binding and qa['receipt']==RECEIPT_SHA and qa['writer']==active
                       and qa['fleet']==stage.reference(latest), 'fixture or roster changed')
            result = stage.install(binding)
            print(json.dumps(stage.save(work/'ISSUED.json',dict(package=result,qualification=evidence))),flush=True)
        else:
            print(json.dumps(binding),flush=True)


if __name__=='__main__':
    main()
