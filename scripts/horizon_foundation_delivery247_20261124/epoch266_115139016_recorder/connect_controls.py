"""Connect the tested, private joint controls to the admitted epoch 266 checkpoint."""
import argparse, hashlib, json, os, re, runpy, stat, subprocess
from pathlib import Path
V=Path('/var/lib/jetstreamer')
STATE=V/'horizon266-115139016-recorder-disk-v1'
PKG=STATE/'control-assets'
VSTATE=V/'horizon266-115139016-recorder-private-verification-v1'
META=V/'horizon266-115139016-recorder-roster-dec10-v1/native-roster-release.json'
PRIOR=V/'horizon266-115133733-recorder-disk-v1/dispatch-release-838ddf9c93c7170e2df1d082fc49c9977c50b56e0f63c8003690e1b7fb4fdfc7.json'
def git(*args):
    return subprocess.check_output(['git','-c','safe.directory=/home/ubuntu/workspace/jetstreamer','-C','/home/ubuntu/workspace/jetstreamer',*args],timeout=40)
def bind_control(ops,name,path,revision,tip):
    ref,bound=ops['reference'],ops['bound']
    pointer=ref(path);proof=bound(pointer)
    assert proof['tests_passed'] and proof['publication_authorized'] is False
    image=proof['artifact']; assert ref(image['path'])==image
    assert proof['source_hashes'] and not git('merge-base','--is-ancestor',proof['source_revision'],revision)
    for member,sha in proof['source_hashes'].items():
        assert hashlib.sha256(git('show',f'{tip}:{member}')).hexdigest()==sha,member
    required={
        'roster':'tools/singleton211-launch/src/native262/foundation_roster/recorder266_115139016.rs',
        'collector':'tools/horizon266-overlap-compare/src/terminal/hourly.rs',
        'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs',
    }
    assert required[name] in proof['source_hashes']
    raw=bound(proof['native_build']); launch=bound(proof['launch']);admission=bound(raw['admission'])
    assert raw['artifact']==image and launch['owner']['InvocationID']==raw['invocation_id']
    ops['drained'](admission['unit'])
    assert proof['pid1_success']==ops['clean_success'](admission['unit'],raw['invocation_id'],Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
    if name=='collector':
        assert proof['retained_tests'] == raw['tests'] and proof['retained_tests']
        assert all('test result: ok.' in result and '0 failed;' in result and 'running 0 tests' not in result for result in proof['retained_tests'])
        selector='terminal::hourly::tests::following266_accepts_local_cursor_translation_only_at_the_verified_bank'
        assert any('test '+selector+' ... ok' in result for result in proof['retained_tests'])
    else:
        selector={'roster':'native262::foundation_roster::recorder266_115139016::tests::following_266_accepts_the_verified_predecessor_and_workerless_fixture',
                  'fleet':'fleet::focused_foundation::tests::following_recorder_266_binds_the_measured_bank_and_rejects_foreign_profile_and_cold_cursor'}[name]
        assert selector in raw['additional_exact_tests']
        assert '1 passed; 0 failed' in raw['additional_exact_tests'][selector]
        assert proof['additional_exact_tests']==raw['additional_exact_tests']
        if name=='roster':
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch266_115139016_recorder/verify_private.py' in proof['source_hashes']
    return pointer,image

def main():
    p=argparse.ArgumentParser()
    for c in ['revision','roster','fleet','collector']:p.add_argument(c)
    a=p.parse_args()
    assert os.geteuid()==0 and __debug__ and re.fullmatch('[0-9a-f]{40}',a.revision)
    launch=runpy.run_path(str(PKG/'launch.py'));ops=launch['common']();ref,bound,publish=ops['reference'],ops['bound'],ops['publish']
    tip=git('rev-parse','origin/account-updates').decode().strip();git('merge-base','--is-ancestor',a.revision,tip)
    assert ref(PRIOR)['sha256']==PRIOR.stem.removeprefix('dispatch-release-')
    assert git('show',a.revision+':scripts/horizon_foundation_delivery247_20261124/epoch266_115139016_recorder/launch.py')==(PKG/'launch.py').read_bytes()
    proofs={};images={}
    for tag,path in [('roster',Path(a.roster)),('fleet',Path(a.fleet)),('collector',Path(a.collector))]:
        proofs[tag],images[tag]=bind_control(ops,tag,path,a.revision,tip)
    prof=bound(launch['PROFILE']); scope=launch['check_scope'](ops,prof)
    assert scope['startup_scope_verified'] and len(scope['rejected_changed_inputs'])==6 and scope['mounts']==6
    assert not launch['ROOT'].exists() and not (STATE/'admission.json').exists()
    body=dict(schema='foundation-epoch266-115139016-recorder-dispatch-release-v1',operator_revision=a.revision,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,admission_issued=False,
        roster=images['roster'],fleet=images['fleet'],native_builds=proofs,controller_scope=scope,previous_dispatch=ref(PRIOR),
        recorder266_115139016=dict(launcher=ref(PKG/'launch.py'),startup=launch['STARTUP'],profile=launch['PROFILE'],preflight=launch['PREFLIGHT'],collector=images['collector']))
    sha=hashlib.sha256(launch['encoded'](body)).hexdigest(); release=publish(STATE/f'dispatch-release-{sha}.json',body);assert release['sha256']==sha
    META.parent.mkdir(mode=0o700,exist_ok=True)
    assert META.parent.resolve()==META.parent and META.parent.stat().st_uid==0 and not META.parent.stat().st_mode&0o022
    roster=publish(META,dict(schema='foundation-private-verification-roster-release-v1',source_revision=bound(proofs['roster'])['source_revision'],
        build=proofs['roster'],roster=images['roster'],producer_admitted=False,publication_authorized=False))
    prep=json.loads(subprocess.check_output(['/usr/bin/python3','-IB',str(PKG/'prepare_verification.py'),sha,a.revision,roster['sha256']],text=True,timeout=75))
    assert prep['scope']==ref(VSTATE/'dispatch-scope.json') and prep['units_installed'] is False and len(prep['unit_files'])==2
    service=runpy.run_path(str(PKG/'prepare_verification.py')); units=service['render'](prep['scope']['sha256'])
    assert set((VSTATE/u).name for u in units)==set(Path(row['path']).name for row in prep['unit_files'])
    for u,content in units.items():
        src=VSTATE/u; target=Path('/etc/systemd/system')/u
        assert ref(src) in prep['unit_files'] and src.read_text()==content and stat.S_IMODE(src.stat().st_mode)==0o444 and src.stat().st_uid==0
        props=ops['props'](u,'ActiveState,Job,MainPID,LoadState')
        assert props['ActiveState']=='inactive' and not props['Job'] and props['MainPID']=='0'
        if target.is_symlink(): assert target.resolve()==src
        else:
            assert props['LoadState']=='not-found' and not target.exists()
            subprocess.run(['systemctl','link','--no-reload',str(src)],check=True,timeout=30)
    subprocess.run(['systemctl','daemon-reload'],check=True,timeout=30)
    enrolled={}
    for u,content in units.items():
        row=ops['props'](u,'LoadState,ActiveState,MainPID,Job,FragmentPath,DropInPaths,AllowedCPUs,MemoryMax,MemorySwapMax')
        assert not row['Job'] and not row['DropInPaths'] and row['LoadState']=='loaded' and row['ActiveState']=='inactive' and row['MainPID']=='0'
        assert row['AllowedCPUs']=='63' and row['MemoryMax']==str(1<<30) and row['MemorySwapMax']=='0' and Path(row['FragmentPath']).resolve()==VSTATE/u
        enrolled[u]=row
    installed=publish(VSTATE/'installation.json',dict(scope=prep['scope'],release=release,units=enrolled,unit_files=prep['unit_files'],roster=roster,publication_authorized=False))
    print(json.dumps(dict(release=release,verification_scope=prep['scope'],installation=installed,controls=proofs)))
if __name__=='__main__':main()
