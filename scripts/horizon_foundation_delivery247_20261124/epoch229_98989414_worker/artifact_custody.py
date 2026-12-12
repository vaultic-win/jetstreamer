"""Retain and bind the production worker independently of Cargo's test companion."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat

ENV_KEY='JETSTREAMER_WORKER_TEST_EXECUTABLE'
BASENAME='jetstreamer-historical-worker-v1-6-20'
RETAINED='/work/candidate/'+BASENAME
COMPANION='/work/target/release/'+BASENAME
FIELDS=('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_mode','st_uid','st_gid','st_nlink')

def identity(s):return {k:getattr(s,k) for k in FIELDS}

def file_record(path):
    path=Path(path)
    assert path.is_absolute() and path.resolve(strict=True)==path and not path.is_symlink()
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),'rb') as f:
        before=os.fstat(f.fileno());assert stat.S_ISREG(before.st_mode)
        digest=hashlib.file_digest(f,'sha256').hexdigest();after=os.fstat(f.fileno())
    assert identity(before)==identity(after)==identity(path.lstat()),path
    assert 0<before.st_size<32<<20
    return dict(path=str(path),sha256=digest,bytes=before.st_size,identity=identity(before))

def retain_production(source,destination):
    source,destination=Path(source),Path(destination)
    before=file_record(source)
    assert destination.parent.is_dir() and destination.parent.resolve()==destination.parent
    assert source!=destination and not os.path.lexists(destination)
    with os.fdopen(os.open(source,os.O_RDONLY|os.O_NOFOLLOW),'rb') as inp:
        assert identity(os.fstat(inp.fileno()))==before['identity']
        with os.fdopen(os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o500),'wb') as out:
            os.fchmod(out.fileno(),0o500);shutil.copyfileobj(inp,out);out.flush();os.fsync(out.fileno())
        assert identity(os.fstat(inp.fileno()))==before['identity']
    fd=os.open(destination.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    assert file_record(source)==before
    retained=file_record(destination)
    assert retained['sha256']==before['sha256'] and retained['bytes']==before['bytes']
    assert retained['identity']['st_nlink']==1 and stat.S_IMODE(retained['identity']['st_mode'])==0o500
    assert (retained['identity']['st_dev'],retained['identity']['st_ino'])!=(before['identity']['st_dev'],before['identity']['st_ino'])
    return dict(source_command_index=6,copied_from=before,retained=retained)

def check_retained(production,path):
    record=file_record(path)
    assert record==production['retained']
    assert record['sha256']==production['copied_from']['sha256']
    assert record['identity']['st_nlink']==1 and stat.S_IMODE(record['identity']['st_mode'])==0o500
    return record

def observe_stdio(production,environment,path):
    assert environment.get(ENV_KEY)==str(path),'stdio must explicitly use the retained production worker'
    return check_retained(production,path)

def validate_record(record,path,retained=False):
    assert record['path']==path and re.fullmatch('[0-9a-f]{64}',record['sha256']) and record['sha256']!='0'*64
    assert 0<record['bytes']<32<<20
    ident=record['identity'];assert set(ident)==set(FIELDS)
    assert all(isinstance(ident[k],int) and not isinstance(ident[k],bool) for k in FIELDS)
    assert ident['st_size']==record['bytes'] and ident['st_dev']>0 and ident['st_ino']>0
    assert ident['st_mtime_ns']>0 and ident['st_ctime_ns']>0 and stat.S_ISREG(ident['st_mode'])
    assert ident['st_uid']==ident['st_gid']==1000 and ident['st_nlink']>0
    if retained:assert ident['st_nlink']==1 and stat.S_IMODE(ident['st_mode'])==0o500

def validate_worker_receipt(receipt,recipe):
    assert receipt['schema']=='foundation-epoch229-98994104-bank98989414-historical-worker-build-v1'
    assert recipe['artifact_contract']==dict(retained_path=RETAINED,cargo_companion_path=COMPANION,stdio_environment_key=ENV_KEY,candidate_command_index=6,stdio_command_index=20)
    production=receipt['production_artifact'];assert production['source_command_index']==6
    retained=production['retained'];original=production['copied_from'];companion=receipt['cargo_companion']
    validate_record(retained,RETAINED,True);validate_record(original,COMPANION);validate_record(companion,COMPANION)
    assert (retained['identity']['st_dev'],retained['identity']['st_ino'])!=(original['identity']['st_dev'],original['identity']['st_ino'])
    assert retained['sha256']==original['sha256']==receipt['candidate_build_sha256']==receipt['worker_sha256']
    assert retained['bytes']==original['bytes']==receipt['worker_bytes']
    assert receipt['retained_production_binary_unchanged'] is True and receipt['production_source_restored'] is True
    assert receipt['cargo_companion_same_as_production'] is (companion['sha256']==retained['sha256'])
    stdio=receipt['stdio_artifact']
    assert stdio['command_index']==20 and stdio['environment_key']==ENV_KEY and stdio['environment_value']==RETAINED
    assert stdio['before']==stdio['after']==retained and stdio['exit_code']==0
    results=receipt['command_results'];assert len(results)==len(recipe['argv'])==21
    for i,(result,argv) in enumerate(zip(results,recipe['argv'],strict=True)):
        assert result['index']==i and result['argv']==argv and result['scope']==recipe['command_scopes'][i] and result['exit_code']==0
        assert result['stdio_environment']==({ENV_KEY:RETAINED} if i==20 else {})
    assert results[6]['argv'][1]=='build' and 'worker_remains_alive_across_framed_requests' in results[20]['argv']
    return True
