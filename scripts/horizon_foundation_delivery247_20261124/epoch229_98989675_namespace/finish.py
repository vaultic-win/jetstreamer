"""Verify the actual compiler and test process exit through PID 1 and seal the acceptance."""
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

KIT=Path('/var/lib/jetstreamer/horizon229-98994104-bank98989675-namespace-build-dec12-v1')
A=runpy.run_path(str(KIT/'admit.py'))

def main():
    assert __debug__ and os.geteuid()==0
    ref,unit=A['ref'],A['UNIT']
    read=lambda path:json.loads(path.read_bytes())
    receipt_path=KIT/'output/compile-receipt.json'
    receipt=read(receipt_path)
    launch=read(KIT/'launch.json')
    iid=launch['owner']['InvocationID']
    assert re.fullmatch('[a-f0-9]{32}',iid) and iid!='0'*32
    assert receipt['invocation_id']==iid
    assert receipt['admission']==launch['admission']==ref(KIT/'admission.json')
    assert receipt['source_manifest']==ref(KIT/'sources.json')
    assert receipt['recipe']==ref(KIT/'native-build-recipe.json')
    recipe=read(KIT/'native-build-recipe.json')
    assert receipt['sources']==recipe['sources'] and receipt['dependencies']==recipe['dependencies']
    assert receipt['tests_passed']==recipe['required_passes']==len(recipe['commands'])-2==14
    selection=read(KIT/'admission.json')['control_selection']
    assert receipt['control_selection']==selection==ref(selection['path'])
    assert receipt['parent_drain']==read(Path(selection['path']))['parent_drain']
    assert receipt['parent_confirmation']==read(Path(selection['path']))['confirmation']
    assert len(receipt['commands'])==len(recipe['commands'])
    for i,(r,cmd) in enumerate(zip(receipt['commands'],recipe['commands'],strict=True)):
        assert r['argv']==cmd
        for stream in ['stdout','stderr']:
            p=KIT/'output'/f'command-{i}.{stream}'
            assert r[stream+'_sha256']==ref(p)['sha256']
        if i>=2:
            assert ('test '+cmd[cmd.index('--exact')+1]+' ... ok') in (KIT/'output'/f'command-{i}.stdout').read_text().splitlines()
    assert receipt['artifact']==ref(KIT/'output/epoch229-namespace')
    for p,h in recipe['sources'].items(): assert ref(p)['sha256']==h
    props=A['props'](unit,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])
    assert props==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    log=subprocess.check_output(['journalctl','-b','UNIT='+unit,'_PID=1','INVOCATION_ID='+iid,'--no-pager','-o','json'],text=True)
    closes=[e for e in map(json.loads,log.splitlines()) if e['MESSAGE']==unit+': Deactivated successfully.']
    assert len(closes)==1 and closes[0]['_UID']=='0' and closes[0]['_BOOT_ID']==Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    print(json.dumps(A['write'](KIT/'accepted-build.json',dict(schema='foundation-229-98994104-bank98989675-namespace-helper-accepted-v1',
        compile_receipt=ref(receipt_path),control_selection=selection,parent_drain=receipt['parent_drain'],
        parent_confirmation=receipt['parent_confirmation'],artifact=receipt['artifact'],invocation_id=iid,unit=unit,pid1_success=closes[0],
        physical_drain=props,source_hashes=recipe['sources'],tests_passed=receipt['tests_passed'],
        fixture_admitted=False,replay_admitted=False,publication_authorized=False))))

if __name__=='__main__': main()
