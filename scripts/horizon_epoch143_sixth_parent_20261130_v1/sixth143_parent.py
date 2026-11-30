"""Derive the bounded sixth epoch 143 parent build from the qualified fifth recipe."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sixth143_inputs import BASE, HERE, IID, PAIR, RT, git, need, read, reference, save, seal, sources
from closed_successor import persist

REVISION='f5cd96d18a72c4ab5f8760a3904e5ffc38ebd31a'
PREVIOUS='f102442c36d16d8b828aacf0544bf391bb678acd'
MODULE='jetstreamer-node/src/epoch143_hourly_continuation.rs'
MODULE_SHA='19d025e6b02cf5a38b9272ea5a724298348f7375056cd3dc1804cdf281013a9b'
PRIOR=RT/'epoch143-fifth-hourly-20261129-v1/parent-operator-v7'
PRIOR_SEAL='6c04cd57d8cc7540fddcf5f3800fd596cc3f6c316f756a9d3dd5005712be1fd9'
SCRIPT_SHA='1488e9eccf3771886a1a09ec85c62e49daff6ee136c84c4b2f0a6c0391fa3e16'
DEST=BASE/'parent-build-recipe-v1'


def one(text,old,new):
    need(text.count(old)==1,'different prior build recipe '+old)
    return text.replace(old,new)


def render():
    repo=HERE.parents[1]
    git(repo,'merge-base','--is-ancestor',REVISION,'origin/account-updates')
    content=git(repo,'show',REVISION+':'+MODULE)
    need(sha256(content).hexdigest()==MODULE_SHA and b'fn sixth_interval_binds_its_own_plan_and_the_fifth_terminal()' in content,
         'different sixth parser or its fixture')
    pair,boot=sources()
    need(pair['preceding_invocation']==IID and str(pair['last']).encode() in content and
         Path(boot['name']).name.encode() in content,'compiled route differs from the accepted input packet')
    seal_ref=reference(PRIOR/'deployment-seal-receipt.json')
    manifest=read(seal_ref)
    script=PRIOR/'build.sh'; row,=[m for m in manifest['members'] if m['name']=='build.sh']
    need(seal_ref['sha256']==PRIOR_SEAL and row['sha256']==reference(script)['sha256']==SCRIPT_SHA,
         'different sealed fifth parent compiler')
    text=script.read_text()
    text=one(text,PREVIOUS,REVISION)
    text=one(text,'horizon-143-fifth-parent-', 'horizon-143-sixth-parent-')
    text=one(text,"'^test result: ok\\. 4 passed; 0 failed;'", "'^test result: ok\\. 5 passed; 0 failed;'")
    before="rg -q 'fifth_interval_binds_its_own_plan_and_the_fourth_terminal \\.\\.\\. ok' \"$evidence/route-tests.log\""
    text=one(text,before,before+'\n'+before.replace('fifth_interval_binds_its_own_plan_and_the_fourth_terminal','sixth_interval_binds_its_own_plan_and_the_fifth_terminal'))
    text=one(text,'fifth=/home/sol/.jetstreamer-private/epoch143-fifth-hourly-20261129-v1',
             'sixth=/home/sol/.jetstreamer-private/epoch143-sixth-hourly-20261130-v1')
    text=one(text,'"$fifth"','"$sixth"').replace('--epoch143-fifth-hourly-plan','--epoch143-sixth-hourly-plan').replace('FIFTH_RECOGNIZED','SIXTH_RECOGNIZED')
    subprocess.run(['/bin/bash','-n'],input=text,text=True,check=True)
    return text.encode(),dict(schema='horizon-143-sixth-parent-build-recipe-v1',source_revision=REVISION,
        compiled_parser=dict(path=MODULE,sha256=MODULE_SHA),source_pair=PAIR,prior_operator=seal_ref,
        prior_script=reference(script),feature='epoch143-hourly-continuation-diagnostic',ordinary_features=['default'],
        controls=dict(cpu_micros_per_second=1_000_000,memory_max=6<<30,swap_max=0,tasks_max=256,
                      exclusive_native_compiler=True,private_mounts=True,private_network=True),
        expected_route_tests=5,requires_scoped_compiler_booking=True,compiler_started=False)


def stage_recipe(base, body, scope):
    source=base/'parent-build-recipe-source-v1'
    source.mkdir(mode=0o700,exist_ok=True)
    p=source/'build.sh'; persist(p,body)
    spec=save(source/'RECIPE.json',scope|dict(script_sha256=sha256(body).hexdigest()))
    return seal(base/'parent-build-recipe-v1',{'build.sh':(p,0o555),'RECIPE.json':(Path(spec['path']),0o444)},base/'PARENT_BUILD_RECIPE_PLAN.json')


def stage():
    return stage_recipe(BASE, *render())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('check','stage'))
    mode=parser.parse_args().mode; os.umask(0o077)
    if mode=='check':
        body,scope=render(); print(json.dumps(dict(revision=scope['source_revision'],sha256=sha256(body).hexdigest())))
    else:
        print(json.dumps(stage(),sort_keys=True))
