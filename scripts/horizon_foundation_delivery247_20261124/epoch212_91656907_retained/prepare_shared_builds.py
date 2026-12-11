"""Prepare one additive shared compiler kit; never seal, census, compile or start it.

Prepare native and collector first. Prepare fleet only after the new native has
an actual accepted-build receipt; its retained registry prerequisite is preserved.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
V = Path('/var/lib/jetstreamer')
RECIPE = HERE/'controls-build-recipe.json'

def ref(path):
    path=Path(path)
    with path.open('rb') as stream:
        return dict(path=str(path),sha256=hashlib.file_digest(stream,'sha256').hexdigest())

def bound(row):
    assert ref(row['path'])==row,row
    return Path(row['path'])

def function(text,name):
    return next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name)

def replace_function(text,name,replacement):
    old=ast.get_source_segment(text,function(text,name))
    assert old and text.count(old)==1
    return text.replace(old,replacement)

def replace_assignment(text,name,value):
    lines=text.splitlines(keepends=True);matches=[]
    for node in ast.walk(ast.parse(text)):
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in node.targets):matches.append(node)
    assert len(matches)==1,(name,len(matches))
    node=matches[0];indent=' '*node.col_offset
    lines[node.lineno-1:node.end_lineno]=[indent+name+' = '+value+'\n']
    return ''.join(lines)

def exact_tests(kind):
    label={'native':'roster','collector':'collector','fleet':'fleet'}[kind]
    return runpy.run_path(str(HERE/'seal_dispatch.py'))['REQUIRED_TESTS'][label]

def transform_build(kind,text,kit,tree,revision):
    old=ast.parse(text)
    names=('KIT','CHECKOUT','UNIT') if kind=='collector' else ('kit','tree','unit','revision')
    values=(f'Path({str(kit)!r})',f'Path({str(tree)!r})',repr('qa-foundation-212-91656907-retained-controls-'+kind+'-build-dec11-v1.service'))
    for name,value in zip(names,values+(repr(revision),)):
        text=replace_assignment(text,name,value)
    if kind=='collector':
        text,n=re.subn(r'assert rev == "[0-9a-f]{40}"',f'assert rev == "{revision}"',text)
        assert n==1
        pos=text.index('\ndef ref(')
        text=text[:pos]+'\nTESTS += '+repr(tuple(exact_tests(kind)))+'\n'+text[pos:]
        ignored=exact_tests(kind)[-1]
        marker='if name in ['
        assert text.count(marker)==1
        text=text.replace(marker,marker+repr(ignored)+', ',1)
    else:
        additional=[]
        for selector in exact_tests(kind):
            ignored='--ignored' if kind=='fleet' or selector.endswith('revalidates_the_observed_namespace_and_bank') else None
            args=['tests',*([repr(ignored)] if ignored else []),repr('--exact'),repr(selector),repr('--test-threads=1')]
            additional += ['output=run('+','.join(args)+')',f'assert "test {selector} ... ok" in output.splitlines() and "1 passed; 0 failed; 0 ignored" in output,output',f'additional_tests[{selector!r}]=output']
        marker='compiled={}';assert text.count(marker)==1
        text=text.replace(marker,'\n'.join(additional)+'\n\n'+marker,1)
    parsed=ast.parse(text)
    # Compiler commands, dependency readers, features and donor test bodies are
    # retained verbatim; transformations above are restricted to bindings/tests.
    assert len([n for n in ast.walk(parsed) if isinstance(n,ast.Call)])>=len([n for n in ast.walk(old) if isinstance(n,ast.Call)])
    return text

def transform_admit(text,kit,tree,revision,release,terminal_source,kind):
    text=replace_assignment(text,'KIT',f'Path({str(kit)!r})')
    text=replace_assignment(text,'UNIT',repr('qa-foundation-212-91656907-retained-controls-'+kind+'-build-dec11-v1.service'))
    text=replace_assignment(text,'RELEASE',f'Path({release["path"]!r})')
    has_source_gate=any(isinstance(node,ast.Name) and node.id=='source_tree' for node in ast.walk(ast.parse(text)))
    if has_source_gate:
        text=replace_assignment(text,'source_tree',f'Path({str(tree)!r})')
        text=replace_assignment(text,'source_revision',repr(revision))
    else:
        source_gate=("    source_tree=Path("+repr(str(tree))+")\n"
                     "    source_revision="+repr(revision)+"\n"
                     "    git_args=['git','-c','safe.directory='+str(source_tree),'-C',str(source_tree)]\n"
                     "    assert run(*git_args,'rev-parse','HEAD')==source_revision\n"
                     "    assert not run(*git_args,'status','--porcelain','--untracked-files=all')\n"
                     "    subprocess.run([*git_args,'merge-base','--is-ancestor',source_revision,'origin/account-updates'],check=True)\n")
        marker='def main():\n';assert text.count(marker)==1
        text=text.replace(marker,marker+source_gate,1)
    text,n=re.subn(r'assert ref\(RELEASE\)\["sha256"\]=="[0-9a-f]{64}"',f'assert ref(RELEASE)["sha256"]=="{release["sha256"]}"',text)
    assert n==1
    replacement=ast.get_source_segment(terminal_source,function(terminal_source,'live'))
    text=replace_function(text,'live',replacement)
    text=text.replace('horizon262-foundation-roster-231-retained-'+kind+'-compile-','horizon262-foundation-roster-212-next-'+kind+'-compile-')
    assert ast.dump(function(text,'live'))==ast.dump(function(terminal_source,'live'))
    env={};nodes=[]
    for node in ast.parse(text).body:
        if isinstance(node,(ast.Import,ast.ImportFrom,ast.Assign)):
            nodes.append(node)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<admitter-bindings>','exec'),env)
    assert env['KIT']==kit and env['RELEASE']==Path(release['path']) and env['CPUS']=={30,31}
    assert env['RAM']==6<<30 and env['DISK']==128<<20 and env['DURATION']==(240 if kind=='fleet' else 180)
    return text

def put(path,data):
    if not isinstance(data,bytes):data=(json.dumps(data,indent=2,sort_keys=True)+'\n').encode()
    with path.open('xb') as stream:
        os.fchmod(stream.fileno(),0o400);stream.write(data);stream.flush();os.fsync(stream.fileno())
    return ref(path)

def git(*args):
    return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],timeout=60)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('kind',choices=['native','collector','fleet'])
    cli.add_argument('--revision',required=True)
    cli.add_argument('--stage',required=True,type=Path)
    cli.add_argument('--native-acceptance',type=Path)
    args=cli.parse_args()
    assert os.geteuid()==0 and __debug__
    revision=git('rev-parse',args.revision).decode().strip()
    assert git('rev-parse','HEAD').decode().strip()==revision and not git('status','--porcelain','--untracked-files=all')
    git('merge-base','--is-ancestor',revision,'origin/account-updates')
    recipe=json.loads(RECIPE.read_bytes());donor=recipe['donors'][args.kind]
    for row in donor.values():bound(row)
    release=recipe['admission_native_release'];bound(release)
    # Always retain the old native plus exact supplemental terminal policy for
    # this serial build generation. Never combine it with the new flat owner.
    terminal=bound(recipe['terminal_aware_admit']).read_text()
    observer=bound(recipe['terminal_aware_observer'])
    kit=V/('horizon212-91656907-retained-controls-'+args.kind+'-build-dec11-v1')
    assert not kit.exists()
    stage=args.stage;assert stage.is_absolute() and stage.parent.resolve()==stage.parent and not stage.exists()
    build=transform_build(args.kind,bound(donor['build.py']).read_text(),kit,TREE,revision)
    admit=transform_admit(bound(donor['admit.py']).read_text(),kit,TREE,revision,release,terminal,args.kind)
    stage.mkdir(mode=0o700)
    members=[]
    def add(name,data):
        row=put(stage/name,data);members.append(dict(name=name,source=row['path'],sha256=row['sha256'],mode=0o444));return row
    add('build.py',build.encode());add('admit.py',admit.encode());add('terminal231.py',observer.read_bytes())
    for name in ['auxiliary.py','prepare-230.py']:add(name,bound(donor[name]).read_bytes())
    manifest=json.loads(subprocess.check_output(['/usr/bin/python3','-IB',str(stage/'build.py'),'--describe'],timeout=180))
    old=json.loads(bound(donor['sources.json']).read_bytes())
    # All 3/5/3 original compiler vectors survive; checkout paths are the only
    # argument change, with exact source/dependency union regenerated above.
    assert len(manifest['commands'])==len(old['commands'])==(5 if args.kind=='collector' else 3)
    assert manifest['dependency_hashes']==old['dependency_hashes']
    for before,after in zip(old['commands'],manifest['commands']):
        assert len(before)==len(after)
        for a,b in zip(before,after):
            if a!=b:assert str(TREE) in b and b.replace(str(TREE),'CHECKOUT')==re.sub(r'/home/ubuntu/\.jetstreamer-private/foundation[^/]+','CHECKOUT',a),(a,b)
    add('sources.json',manifest)
    registry=None
    if args.kind=='fleet':
        assert args.native_acceptance is not None
        accepted=json.loads(args.native_acceptance.read_bytes())
        assert accepted['tests_passed'] and accepted['pid1_success'] and accepted['source_revision']==revision
        registry=json.loads(bound(donor['native-registry-tests.json']).read_bytes())
        registry.update(source_revision=revision,native_source_revision=revision,native_acceptance=ref(args.native_acceptance),native_launch=accepted['launch'],compiled_input_count=len(accepted['source_hashes']))
        registry['native_release']=ref(args.native_acceptance.parent/'native-roster-release.json')
        registry['selectors']=list(dict.fromkeys([*registry['selectors'],*exact_tests('native')]))
        for selector in registry['selectors']:
            output=accepted['additional_exact_tests'][selector]
            assert 'test '+selector+' ... ok' in output and '1 passed; 0 failed' in output
        for path,digest in accepted['source_hashes'].items():assert ref(TREE/path)['sha256']==digest
        add('native-registry-tests.json',registry)
    plan=put(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=members))
    proof=put(stage/'prepared.json',dict(kind=args.kind,source_revision=revision,donor_acceptance=donor['accepted-build.json'],old_native_release=release,terminal_aware_live_ast_identical=True,retained_dependency_and_command_union=True,additional_tests=exact_tests(args.kind),native_registry_prerequisite=registry,plan=plan,compiler_started=False,census_started=False,sealed=False))
    print(json.dumps(proof))
if __name__=='__main__':main()
