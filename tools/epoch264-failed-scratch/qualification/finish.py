"""Accept a single exact invocation after its journal success and physical drain."""
import json,os,runpy,subprocess,sys
from pathlib import Path
C=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))

def main(phase):
    kit=C['KIT'];name=C['unit'](phase);d=kit/'control'/phase;out=kit/'output'/phase
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==kit/'finish.py'
    m=C['config']();result=C['bound'](C['ref'](out/'result.json'));launch=C['bound'](C['ref'](d/'launch.json'))
    iid=launch['owner']['InvocationID'];assert C['re'].fullmatch('[a-f0-9]{32}',iid) and iid!='0'*32
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert result['unit']==launch['unit']==name and result['phase']==launch['phase']==phase
    assert result['boot_id']==boot and result['invocation_id']==iid and result['main_pid']==int(launch['owner']['MainPID'])
    assert result['admission']==launch['admission']==C['ref'](d/'admission.json') and result['launch']==C['ref'](d/'launch.json')
    assert result['manifest']==C['ref'](kit/'manifest.json') and result['bytes_retired']==0 and result['disposition_authorized'] is False
    ad=C['bound'](result['admission'])
    assert result['selection']==ad['selection'] and result['fit']==ad['fit'] and result['census']==ad['census']
    if phase=='build':
        commands=m['recipe']['commands'];assert result['tests_passed']==list(C['TESTS'])
        assert result['compiler']==m['recipe']['compiler'] and result['dependencies']==m['recipe']['dependencies']
        assert result['fixture_device']==66305 and result['fixture_fstype']=='ext4'
        artifact=out/'epoch264-failed-scratch';assert artifact.stat().st_uid==0 and artifact.stat().st_mode & 0o777==0o555
        assert result['artifact']==C['ref'](artifact) and result['native_tests']==C['ref'](out/'native-tests')
    else:
        scope=C['SCOPES'][int(phase.split('-')[1])]
        b=C['bound'](C['ref'](kit/'control/build/accepted.json'))
        assert result['acceptance']==ad['acceptance']==C['ref'](kit/'control/build/accepted.json') and b['artifact']==result['artifact']==C['ref'](kit/'output/build/epoch264-failed-scratch')
        commands=[[b['artifact']['path'],'classify',scope]]
        data=json.loads((out/'00.stdout').read_bytes())
        runpy.run_path(str(kit/'actor.py'))['check_classification'](data,scope)
        assert result['classification']==data
    for n,(row,cmd) in enumerate(zip(result['commands'],commands,strict=True)):
        assert row['argv']==cmd and row['exit_code']==0
        for stream in ['stdout','stderr']:assert row[stream]==C['ref'](out/f'{n:02d}.{stream}')
        if phase=='build' and 1<=n<=len(C['TESTS']):
            assert 'test '+C['TESTS'][n-1]+' ... ok' in (out/f'{n:02d}.stdout').read_text().splitlines()
    state=C['props'](name,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])
    assert state==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/name).exists()
    rows=subprocess.check_output(['journalctl','-b','UNIT='+name,'_PID=1','INVOCATION_ID='+iid,'--no-pager','-o','json'],text=True)
    successes=[e for e in map(json.loads,rows.splitlines()) if e['MESSAGE']==name+': Deactivated successfully.']
    assert len(successes)==1 and successes[0]['_BOOT_ID']==boot.replace('-','') and successes[0]['__CURSOR']
    accepted=dict(result=C['ref'](out/'result.json'),manifest=result['manifest'],invocation_id=iid,boot_id=boot,
        unit=name,phase=phase,artifact=result['artifact'],pid1_success=successes[0],physical_drain=state,bytes_retired=0,
        disposition_authorized=False,publication_authorized=False)
    if phase=='build':accepted['tests_passed']=list(C['TESTS'])
    else:accepted['classification']=result['classification']
    print(json.dumps(C['write'](d/'accepted.json',accepted)))

if __name__=='__main__':
    assert len(sys.argv)==2
    main(sys.argv[1])
