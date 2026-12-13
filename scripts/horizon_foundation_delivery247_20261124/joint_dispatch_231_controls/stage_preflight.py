"""Render the two preflight files from a real V2 rehearsal and the frozen qualifier."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import runpy

HERE=Path(__file__).resolve().parent
REVIEW_SHA="98c2af2374cb10cd7f5bd5c9085e996add38c05066f56ff9b71f3f50d47a094d"

def main():
    assert __debug__ and os.geteuid()==0
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor-acceptance",nargs=2,required=True,metavar=("PATH","SHA256"))
    parser.add_argument("--source-revision",required=True)
    parser.add_argument("--stage",type=Path,required=True)
    args=parser.parse_args()
    assert re.fullmatch("[a-f0-9]{64}",args.actor_acceptance[1])
    assert re.fullmatch("[a-f0-9]{40}",args.source_revision)
    source=HERE/"review.py"
    assert hashlib.sha256(source.read_bytes()).hexdigest()==REVIEW_SHA
    r=runpy.run_path(str(source))
    assert HERE==r["OP_TREE"]/r["KITS"] and not r["git"](r["OP_TREE"],"status","--porcelain")
    git=lambda *a:r["git"](r["TREE"],*a)
    tip=git("rev-parse","origin/account-updates").decode().strip()
    git("merge-base","--is-ancestor",args.source_revision,tip)
    for name in ("review.py","stage_preflight.py","recovery_reader.py"):
        assert git("show",tip+":"+r["KITS"]+"/"+name)==(HERE/name).read_bytes()
    assert git("show",tip+":"+r["PROJECTION"])==(HERE/"recovery_reader.py").read_bytes()
    acceptance=r["ref"](Path(args.actor_acceptance[0]),args.actor_acceptance[1])
    raw,fresh,proof=r["actor_preflight"](acceptance)
    for name in r["REHEARSAL"]:
        link=proof["production_sources"][name]
        original=git("show",args.source_revision+":"+r["PRODUCTION"]+name)
        assert original==git("show",tip+":"+r["PRODUCTION"]+name)
        assert r["sha"](original)==link["sha256"]
    stage=args.stage
    assert stage.is_absolute() and stage.resolve()==stage and not stage.exists()
    assert not stage.is_relative_to(r["V"]) and not stage.is_relative_to(r["TREE"])
    stage.mkdir(mode=0o700)
    for name,body in (("production-preflight.json",raw),("fresh-terminal-metadata.json",fresh)):
        fd=os.open(stage/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
        with os.fdopen(fd,"wb") as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
    directory=os.open(stage,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(directory)
    finally:os.close(directory)
    digest=r["sha"](raw)
    print(json.dumps(dict(preflight=r["ref"](stage/"production-preflight.json",digest),
                          required_compile_environment={r["ENV_KEY"]:digest},
                          production_qualification=acceptance,
                          install_performed=False,build_performed=False,replay_admitted=False),sort_keys=True))

if __name__=="__main__":main()
