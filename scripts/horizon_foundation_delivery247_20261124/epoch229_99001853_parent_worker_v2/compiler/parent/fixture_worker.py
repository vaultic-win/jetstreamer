import copy,runpy,stat
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent.parent/'artifact_custody.py'))
def fixture_receipt(recipe):
    """Clearly synthetic nonzero metadata for testing the production predicate."""
    def record(path,sha,inode,mode):
        return dict(path=path,sha256=sha,bytes=16,identity=dict(st_dev=1,st_ino=inode,st_size=16,st_mtime_ns=10,st_ctime_ns=10,st_mode=stat.S_IFREG|mode,st_uid=1000,st_gid=1000,st_nlink=1))
    retained=record(M['RETAINED'],'3'*64,2,0o500)
    original=record(M['COMPANION'],'3'*64,1,0o755)
    companion=record(M['COMPANION'],'4'*64,3,0o755)
    return dict(schema='foundation-epoch229-99001853-retained-historical-worker-build-v1',production_artifact=dict(source_command_index=8,copied_from=original,retained=retained),stdio_artifact=dict(command_index=26,environment_key=M['ENV_KEY'],environment_value=M['RETAINED'],before=copy.deepcopy(retained),after=copy.deepcopy(retained),exit_code=0),cargo_companion=companion,cargo_companion_same_as_production=False,candidate_build_sha256='3'*64,worker_sha256='3'*64,worker_bytes=16,retained_production_binary_unchanged=True,production_source_restored=True,command_results=[dict(index=i,argv=a,scope=recipe['command_scopes'][i],exit_code=0,stdio_environment={M['ENV_KEY']:M['RETAINED']} if i==26 else {}) for i,a in enumerate(recipe['argv'])])
