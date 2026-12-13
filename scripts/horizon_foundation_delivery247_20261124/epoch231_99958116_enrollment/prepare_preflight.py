"""Prepare inert preflight bytes only after real independent actor qualification.

No fit, launch, install, mount, rehash of payloads, or receipt manufacture occurs.
The source is inert until root supplies an authenticated complete acceptance.
"""
import argparse,hashlib,json,os,re,runpy,stat,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
Q=HERE.with_name('epoch231_99958116_production')
C=runpy.run_path(str(Q/'contract.py'));R=runpy.run_path(str(Q/'rehearsal.py'))
need=C['need']
FRESH=C['ref']('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-next-99958116-gcs-v1020.json',
              'ef8362ca30698df516f5a365e4bbb74601a1d19928a251e522f6a8276f2d97dd')


def read(ref,binary=False):
    p=Path(ref['path']);st=p.lstat()
    need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1
         and not st.st_mode&0o222 and st.st_size<=4<<20, 'small immutable root evidence')
    raw=p.read_bytes();after=p.lstat()
    need((st.st_dev,st.st_ino,st.st_size,st.st_ctime_ns,st.st_mtime_ns)==
         (after.st_dev,after.st_ino,after.st_size,after.st_ctime_ns,after.st_mtime_ns), 'evidence drift')
    need(hashlib.sha256(raw).hexdigest()==ref['sha256'], 'evidence digest')
    return raw if binary else json.loads(raw)


def qualify(acceptance_ref,readfn):
    accepted=readfn(acceptance_ref);e=accepted['execution_evidence']
    need(set(e)=={'scope','attempt','stderr','terminal','drain','guard_samples','source_containment'}, 'complete independent actor evidence')
    scope=readfn(e['scope']);observed=readfn(e['attempt']);stderr=readfn(e['stderr'],binary=True)
    terminal=readfn(e['terminal']);drain=readfn(e['drain']);guards=[readfn(r) for r in e['guard_samples']]
    profile=readfn(C['PROFILE']);admission=readfn(scope['admission'])
    R['authority'](scope,admission,readfn(R['PARENT_VIEW']),readfn(R['REJECTION_SOURCE']),profile)
    expected=R['finish'](e['scope'],scope,observed,stderr,terminal,drain,guards)
    need(all(accepted[k]==v for k,v in expected.items()), 'acceptance differs from actual independently collected evidence')
    source=readfn(e['source_containment'])
    need(admission['source_containment']==e['source_containment'] and source['profile']==C['PROFILE']
         and source['actor']==accepted['actor'] and source['publication_authorized'] is False, 'actual admitted source provenance')
    fresh=readfn(FRESH)
    need(fresh['matched'] is True and fresh['metadata_only'] is True and fresh['prior']==profile['source'], 'fresh exact terminal identity')
    need(fresh['observed']==fresh['expected'] and fresh['observed']['generation']=='1633715442173132'
         and fresh['observed']['size']==10297474046, 'terminal generation/length')
    preflight=dict(schema='foundation-231-99958116-production-preflight-v1',profile=C['PROFILE'],
        production_namespace_qualification=acceptance_ref,
        terminal_metadata=C['ref'](C['STATE']/'fresh-terminal-metadata.json',FRESH['sha256']),
        replay_admitted=False,publication_authorized=False)
    for key in ('parent_confirmation','workerless_fixture','zero_frame_eof_fixture','namespace_scope','predecessor_terminal','predecessor_composite'):
        preflight[key]=profile[key];readfn(profile[key])
    return preflight,accepted,source


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actor-acceptance',nargs=2,required=True,metavar=('PATH','SHA256'))
    parser.add_argument('--source-revision',required=True);parser.add_argument('--stage',type=Path,required=True)
    a=parser.parse_args();need(os.geteuid()==0 and re.fullmatch('[0-9a-f]{40}',a.source_revision), 'root and exact published source')
    ref=C['ref'](*a.actor_acceptance);need(re.fullmatch('[0-9a-f]{64}',ref['sha256']), 'acceptance digest')
    preflight,accepted,source=qualify(ref,read)
    repo=Path('/home/ubuntu/workspace/jetstreamer')
    git=['git','--no-replace-objects','-c','safe.directory='+str(repo),'-C',str(repo)]
    tip=subprocess.check_output([*git,'rev-parse','origin/account-updates'],text=True).strip()
    subprocess.run([*git,'merge-base','--is-ancestor',a.source_revision,tip],check=True)
    prefix='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_production/'
    for name in ('startup.py','namespace.py','contract.py','rehearsal.py'):
        expected=source['production_sources'][name]
        need(expected['path']==str(C['STATE']/'production'/name), 'canonical production source custody')
        actual=read(expected,binary=True)
        need(subprocess.check_output([*git,'show',a.source_revision+':'+prefix+name])==actual
             ==subprocess.check_output([*git,'show',tip+':'+prefix+name]), 'source identity changed after qualification')
    stage=a.stage;need(stage.is_absolute() and stage.resolve()==stage and not stage.exists(), 'fresh inert stage only')
    stage.mkdir(mode=0o700)
    for name,raw in [('production-preflight.json',C['encode'](preflight)),('fresh-terminal-metadata.json',read(FRESH,binary=True))]:
        fd=os.open(stage/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    digest=hashlib.sha256(C['encode'](preflight)).hexdigest()
    print(json.dumps(dict(preflight=C['ref'](stage/'production-preflight.json',digest),
        required_compile_environment={'JETSTREAMER_EPOCH231_99958116_PREFLIGHT_SHA256':digest},
        install_performed=False,build_performed=False,replay_admitted=False),sort_keys=True))
if __name__=='__main__':main()
