"""Qualify the booked compiler and its provider privately before sealing the operator on the host."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'horizon_epoch170_checkpoint_suffix')]
import compiler143_provider as provider
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal
from qualify_adjacent_hourly170 import overlay

BASE = provider.BASE
PARENT = BASE / 'parent-operator-v6'
DEST = BASE / 'parent-operator-v7'
PARENT_SHA = '05295c7f6e1e5531c73d093587eb58905a3629c78ed5a8993084870339347e48'
FILES = ('book.py', 'build.sh', 'compiler_funding.py', 'stage_compiler.py','test_compiler143_native.py')


def inputs():
    repo = HERE.parents[1]
    paths = [str((HERE / n).relative_to(repo)) for n in FILES]
    revision = git(repo, 'log', '-1', '--format=%H', 'HEAD', '--', *paths).decode().strip()
    git(repo, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    for path,name in zip(paths,FILES,strict=True):
        need(git(repo,'show',revision+':'+path)==(HERE/name).read_bytes(),'unpublished compiler source '+name)
    parent = reference(PARENT / 'deployment-seal-receipt.json')
    need(parent['sha256']==PARENT_SHA,'unexpected parent compiler')
    old = {m['name']:m for m in read(parent)['members']}
    need(set(old)==set(FILES[:3]),'unexpected parent members')
    return revision,{n:((HERE/n).read_bytes(),int(old[n]['mode'],8)) for n in FILES[:3]}


def stage(files):
    source = BASE/'parent-operator-v7-source'
    source.mkdir(mode=0o700,exist_ok=True)
    members = {}
    for name,(data,mode) in files.items():
        path=source/name
        persist(path,data)
        members[name]=path,mode
    return seal(DEST,members,BASE/'PARENT_OPERATOR_V7_PLAN.json')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('qualify','stage'))
    parser.add_argument('--proof',nargs=2,metavar=('PATH','SHA256'))
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__,'requires privileged sealed evidence access')
    os.umask(0o077)
    rev,files=inputs()
    source=provider.source()
    if args.action=='qualify':
        need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'requires a private mount namespace')
        scratch=Path('/tmp')
        subprocess.run(['mount','--make-rprivate','/'],check=True)
        subprocess.run(['mount','-t','tmpfs','-o','size=96M,noswap,nodev,nosuid,mode=0700','tmpfs',str(scratch)],check=True)
        _,pdir,parent,_,owner,_,_=provider.shared.current()
        overlay(scratch,BASE)
        overlay(scratch,pdir.parent)
        operator=stage(files)
        subprocess.run(['/bin/bash','-n',str(DEST/'build.sh')],check=True)
        scope=provider.descriptor(operator)
        fixture=runpy.run_path(str(HERE/'test_compiler143_native.py'))['exercise'](scope)
        q=provider.exercise(parent,scope,source,scratch,owner)
        report=dict(operator_source=rev,provider_source=source,parent=parent,writer=owner,
                    fixture_operator=operator,operator_members=provider.signature(files),native_fixture=fixture,
                    provider_checks=q['checks'],fleet=q['fleet'],room=q['room'],operator_deployed=False,
                    provider_issued=False,production_started=False)
        path=BASE/f'COMPILER_V7_OFFLINE_{time.time_ns()}.json'
        # The lower directory is the original evidence directory. Both candidate
        # packages and every fixture mutation stayed in the private namespace.
        original=scratch/(BASE.name+'-lower')/path.name
        receipt=save(original,report)
        return dict(path=str(path),sha256=receipt['sha256'])
    need(args.proof,'staging requires the immutable isolated qualification')
    pin=dict(zip(('path','sha256'),args.proof,strict=True))
    path=Path(pin['path'])
    need(path.parent==BASE and re.fullmatch(r'COMPILER_V7_OFFLINE_[0-9]+\.json',path.name)
         and provider.frozen(path)==pin,'wrong qualification path or bytes')
    proof=read(pin)
    need(proof['operator_source']==rev and proof['provider_source']==source
         and proof['operator_members']==provider.signature(files)
         and all(proof['provider_checks'].values()) and proof['native_fixture']['passed']
         and not any(proof[k] for k in ('production_started','provider_issued','operator_deployed')),
         'candidate was not qualified')
    with provider.LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return stage(files)


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True),flush=True)
