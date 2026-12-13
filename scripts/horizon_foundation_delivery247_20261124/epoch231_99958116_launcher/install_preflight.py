"""Inert custody plan and exact no-replace installation of two preflight metadata files."""
from pathlib import Path
import argparse,ctypes,fcntl,hashlib,json,os,runpy,stat
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];STATE=C['STATE']
I=runpy.run_path(str(HERE/'operator_io.py'));P=runpy.run_path(str(HERE/'preflight.py'))
CUSTODY=STATE/'preflight-custody-dec13-v1'
NAMES=('production-preflight.json','fresh-terminal-metadata.json')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
LOCK=C['V']/'horizon-seven-publication-controller-v222/cycle.lock'

def read(ref,binary=False):
    if not binary:return I['read'](ref)
    p=Path(ref['path']);s=p.lstat()
    assert s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222 and s.st_size<=4<<20 and I['ref'](p)==ref
    return p.read_bytes()

def checked(stage):
    pf=I['ref'](stage/NAMES[0]);body=read(pf)
    expected,_,_=P['qualify'](body['production_namespace_qualification'],read)
    assert body==expected
    fresh=I['ref'](stage/NAMES[1]);assert fresh['sha256']==P['FRESH']['sha256']
    return {NAMES[0]:pf,NAMES[1]:fresh}

def plan(stage,output):
    refs=checked(stage)
    assert output.is_absolute() and not output.exists() and not CUSTODY.exists()
    for n in NAMES:assert not os.path.lexists(STATE/n)
    body=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(CUSTODY),
        members=[dict(name=n,source=refs[n]['path'],sha256=refs[n]['sha256'],mode=0o444) for n in NAMES])
    return I['save'](output,body,0o400)

def rename_no_replace(source,dest):
    assert source.parent==CUSTODY and dest.parent==STATE and source.name==dest.name in NAMES
    libc=ctypes.CDLL(None,use_errno=True);fn=libc.renameat2
    fn.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint);fn.restype=ctypes.c_int
    if fn(-100,os.fsencode(source),-100,os.fsencode(dest),1):
        error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(dest))

def install():
    seal=I['ref'](CUSTODY/'deployment-seal-receipt.json');receipt=read(seal)
    assert receipt['schema']=='jetstreamer-sealed-deployment-receipt-v1' and receipt['destination']==str(CUSTODY)
    assert receipt['sealer_sha256']==SEALER_SHA and not receipt['publication_authorized']
    rows={r['name']:r for r in receipt['members']};assert len(receipt['members'])==len(NAMES) and set(rows)==set(NAMES)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        I['absent_units']([C['UNIT'],C['GUARD_UNIT'],C['GUARD_UNIT'].removesuffix('.service')+'.timer',C['WATCHER']])
        assert not (STATE/'cadence-registration.json').exists() and not (STATE/'admitted').exists()
        before={}
        for n in NAMES:
            assert not os.path.lexists(STATE/n)
            p=CUSTODY/n;before[n]=I['identity'](p)
            assert before[n]['mode']==0o444 and before[n]['uid']==0 and I['ref'](p)['sha256']==rows[n]['sha256']
        checked(CUSTODY)
        intent=I['save'](STATE/'preflight-installation-intent.json',dict(seal=seal,members=rows,identities=before,publication_authorized=False),0o400)
        for n in NAMES:
            rename_no_replace(CUSTODY/n,STATE/n)
            after=I['identity'](STATE/n)
            assert all(after[k]==v for k,v in before[n].items() if k!='ctime_ns')
            assert I['ref'](STATE/n)['sha256']==rows[n]['sha256']
        fd=os.open(STATE,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        fd=os.open(CUSTODY,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        refs=checked(STATE)
        result=I['save'](STATE/'preflight-installation.json',dict(intent=intent,seal=seal,files=refs,
            same_inodes=True,existing_runtime_untouched=True,admission_issued=False,publication_authorized=False),0o400)
    return dict(installation=result,preflight=refs[NAMES[0]],
                required_compile_environment={'JETSTREAMER_EPOCH231_99958116_PREFLIGHT_SHA256':refs[NAMES[0]]['sha256']})

def main():
    a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest='action',required=True)
    p=s.add_parser('plan');p.add_argument('--stage',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    s.add_parser('install');args=a.parse_args();assert os.geteuid()==0 and __debug__
    result=plan(args.stage,args.output) if args.action=='plan' else install()
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
