"""Allocate the seventh parent compiler filesystem using its verified native price."""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import seventh143_provider as provider
import sixth143_workspace as workspace
from seventh143_inputs import BASE, git, need

if __name__=="__main__":
    need(os.geteuid()==0 and __debug__, "use the receipt owner")
    os.umask(0o077)
    repo=HERE.parents[1]
    name=str(Path(__file__).resolve().relative_to(repo))
    rev=git(repo,"log","-1","--format=%H","HEAD","--",name).decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    need(git(repo,"show",rev+":"+name)==Path(__file__).read_bytes(),"unpublished seventh allocator")
    scope, _ = provider.descriptor()
    result=workspace.provision(base=BASE,dest=provider.compiler.DEST,source=provider.compiler.SOURCE,
                               image=BASE/"parent-build-v1/compiler.ext4",operator=scope["operator"],ordinal="seventh")
    print(json.dumps(result),flush=True)
