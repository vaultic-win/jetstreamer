"""Offline rendering of the E256 helper, native roster and fleet compiler recipes.

The source-only path reads pinned small controls and local Git blobs. It never
imports a build driver and cannot issue an admission.
"""
from pathlib import Path
import ast,hashlib,json,os,re,runpy,stat,subprocess

HERE=Path(__file__).resolve().parent
TOP=HERE.parents[2]
PROD=HERE.with_name('epoch256_delivery_recovery_v1')
CURRENT=HERE.with_name('epoch227_98265248_startup_v5_aftereof5_post264failure')
CUR_REV='86dd920fd1167a10b3546a801f35eb10e43dca08'
CLOSED_REV='c7d74928e0ef566194cae82c8556d0aed27eda16'
CLOSED_PATH=HERE.with_name('epoch231_closed264_v1046')/'current266.py'
CLOSED_SHA='9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b'
PREV=HERE.with_name('epoch266_115174703_joint_compilers_v2')
PROBE=HERE.with_name('epoch253_delivery_controls')
K=runpy.run_path(str(PREV/'compiler_plan.py'))
M=runpy.run_path(str(PREV.with_name('epoch266_115174703_source_inhibited_v3')/'metadata.py'))
R=runpy.run_path(str(PROD/'render.py'))
S=runpy.run_path(str(PROD/'source_gate.py'))
A=runpy.run_path(str(PROBE/'review.py'))
for key in ('BASE','DONOR','PRIVATE','RESTORED','HREV','MANIFEST','MANIFEST_SHA','PRIOR_REF',
            'PRIOR_RELEASE','PRIOR_HELPER','PRIOR_POLICY','CPUS','SIBLINGS','RAM','ROLES','BASE_DIR',
            'kit','unit','checkout','revision','evidence','seconds','NAMES','digest','merge','pin',
            'ADDED','CHANGED','ALIAS'):
    globals()[key]=S[key]
sha,encode,once=(K[k] for k in ('sha','encode','once'))
read=M['bound']
git=R['git']
HELPER_MANIFEST=R['git']('show',HREV+':'+MANIFEST)
assert sha(HELPER_MANIFEST)==MANIFEST_SHA
HELPER_RECORD=json.loads(HELPER_MANIFEST)
assert HELPER_RECORD['donor_acceptance']==PRIOR_HELPER
assert HELPER_RECORD['publication_authorized'] is HELPER_RECORD['eligible_for_admission'] is False
ROOTS=['tools/horizon257-source-profile','tools/singleton211-launch','jetstreamer-r2/src',
       'jetstreamer-horizon-observe/src','scripts/horizon_foundation_delivery247_20261124']
ACTORS={'native':'b8f822b4d21f9b4ff1d3319b014b54aaadd61a2710bdf5963ce94b8932169e35',
        'fleet':'f23ecdb6d799ec5b89196728c063507a53e3e46bdba45a6c76841ef54ec557e3'}
SUPPORT=set(K['HELPERS'])-{'metadata.py','phase264.py'}|{'post264.py','current266.py','current266_gate.py'}
EXTRAS={'metadata.py','account_controller_v1.py'}
FILES=SUPPORT|EXTRAS|{'admit.py','build.py','sources.json'}


def blobs(rev,names):
    """Verify each Git object as a blob, reject aliases, invalid paths and truncation."""
    S['hex_id'](rev,40)
    out={}
    names=sorted(names)
    assert names and len(set(names))==len(names)
    for offset in range(0,len(names),80):
        batch=names[offset:offset+80]
        assert all(n and not Path(n).is_absolute() and str(Path(n))==n and '..' not in Path(n).parts
                   and not any(c in n for c in '\r\n:\0') for n in batch)
        raw=''.join(rev+':'+n+'\n' for n in batch).encode()
        data=subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects',
            '-c','safe.directory='+str(TOP),'-C',str(TOP),'cat-file','--batch'],input=raw,timeout=90)
        pos=0
        for n in batch:
            stop=data.index(b'\n',pos)
            oid,kind,count=data[pos:stop].split()
            assert kind==b'blob' and count.isdigit() and re.fullmatch(b'[a-f0-9]{40}',oid)
            start=stop+1;stop=start+int(count)
            assert data[stop:stop+1]==b'\n'
            blob=data[start:stop]
            assert hashlib.sha1(b'blob '+count+b'\0'+blob,usedforsecurity=False).hexdigest().encode()==oid
            out[n]=sha(blob)
            pos=stop+1
        assert pos==len(data)
    return out


def helper_description():
    donor=read(PRIOR_HELPER)
    assert donor['source_revision']==HELPER_RECORD['donor'] and donor['tests_passed'] is True
    assert donor['publication_authorized'] is False and len(donor['additional_exact_tests'])==14
    for name,out in donor['additional_exact_tests'].items():S['passed'](out,name)
    assert len(HELPER_RECORD['tests'])==len(set(HELPER_RECORD['tests']))==16
    recipe=read(pin(A['PRIOR_RECIPE'],A['RECIPE_SHA']))
    upload=pin(A['UPLOADER'],A['UPLOADER_SHA'])
    source=HELPER_RECORD['source_hashes']
    assert len(source)==3 and blobs(HREV,source)==source and blobs(PRIVATE,source)==source
    assert donor['source_hashes']['tools/epoch253-r2-write-preflight/engine.rs']==source['tools/epoch256-guarded-write-preflight/engine.rs']
    vector=read(upload)['commands']['publisher']
    assert vector[0]==recipe['rustc']['path'] and vector[-2:]==['-o','/tmp/jetstreamer-r2']
    argv=vector[:vector.index('--extern')];i=len(argv)
    argv[argv.index('--crate-name')+1]='epoch256_r2_write_preflight'
    assert 'dependency=/home/ubuntu/workspace/jetstreamer/target/release/deps' in argv and '--emit=link,dep-info' in argv
    deps={};needed=set(HELPER_RECORD['extern_names'])
    while vector[i]=='--extern':
        name,path=vector[i+1].split('=',1)
        if name in needed:
            argv.extend(vector[i:i+2]);deps[path]=recipe['dependency_hashes'][path];needed.remove(name)
        i+=2
    assert not needed and len(deps)==9 and i==len(vector)-3
    root=checkout('helper')/Path(MANIFEST).parent
    commands=[argv+extra+[str(root/'main.rs'),'-o','/tmp/'+name] for extra,name in (
              ([],NAMES['helper']),(['--test'],'epoch256-write-tests'))]
    return dict(schema='foundation-epoch256-offline-aws-recipe-v1',compiler=recipe['rustc'],
        dependency_hashes=deps,source_revision=HREV,manifest=pin(checkout('helper')/MANIFEST,MANIFEST_SHA),
        sources=source,commands=commands,donor=upload,recipe=pin(A['PRIOR_RECIPE'],A['RECIPE_SHA']))


def helper():
    role='helper'
    code=(PROBE/'helper-build.py.in').read_text()
    for key,val in (('KIT',str(kit(role))),('TREE',str(checkout(role))),('REV',HREV),('UNIT',unit(role))):
        code=once(code,'@'+key+'@',repr(val))
    for a,b in (('E253','E256'),('{48,49,50,51}','{52,53,54,55}'),('==14','==16'),
                ('14 passed;','16 passed;'),
                ('00fdce1bb4114e1aa727d6a26fbb964466317ec5ea648f92d3b9b1f42a5fa7a3',MANIFEST_SHA)):
        code=once(code,a,b)
    code=code.replace('epoch253','epoch256')
    assert '253' not in code
    ast.parse(code)
    doc=helper_description()
    tests=[dict(name=x,ignored=False) for x in HELPER_RECORD['tests']]
    expected={k+'.d':doc['sources'] for k in (NAMES['helper'],'epoch256-write-tests')}
    return code.encode(),encode(doc),expected,tests


def compiler(role,body,tracked,current,extra,selectors):
    assert role in ('native','fleet')
    oldkit=K['kit'](role)
    spec=read(S['exact'](body['inputs'],oldkit/'sources.json'))
    assert spec['source_revision']==DONOR and spec['sources'].items()>=body['source_hashes'].items()
    admission=read(body['admission'])
    assert admission['source']==body['inputs'] and admission['actor']==pin(oldkit/'build.py',ACTORS[role])
    original=(oldkit/'build.py').read_bytes()
    assert sha(original)==ACTORS[role]
    previous=spec['sources']
    assert len(previous)=={'native':5589,'fleet':5599}[role]
    assert {n for n,v in previous.items() if current[n]!=v}==CHANGED|{K['GATE'].relative_to(TOP).as_posix()+'/source_gate.py'}
    new={n:current[n] for n in sorted(tracked|previous.keys())}
    assert ADDED.isdisjoint(previous) and ADDED<=new.keys()
    assert len(spec['dependency_hashes'])==34 and len(spec['commands'])==3
    oldtree,newtree=str(K['TREE']),str(checkout(role))
    assert [sum(p.count(oldtree) for p in cmd) for cmd in spec['commands']]==[1,1,1]
    commands=[[arg.replace(oldtree,newtree) for arg in cmd] for cmd in spec['commands']]
    assert [[p.replace(newtree,oldtree) for p in cmd] for cmd in commands]==spec['commands']
    doc=dict(spec,sources=new,commands=commands,source_revision=PRIVATE)
    before=body['per_depfile_source_hashes']
    expected={name:dict(group,**(extra if CHANGED.intersection(group) else {})) for name,group in before.items()}
    S['compare'](role,expected,body,extra)
    tests=selectors if role=='native' else []
    assert not body['additional_exact_tests'].keys()&{r['name'] for r in tests}
    src=original.decode()
    changes=[(str(oldkit),str(kit(role))),(K['unit'](role),unit(role)),(oldtree,newtree),(DONOR,PRIVATE),
             ('{8,9,10,11}','{52,53,54,55}'),
             (K['coverage'](previous),K['coverage'](new)),
             (K['dep_line'](role,before),K['dep_line'](role,expected))]
    if tests:changes.append(('\ncompiled={}\n','\n'+K['additional'](tests)+'compiled={}\n'))
    for a,b in changes:src=once(src,a,b)
    check=src
    for a,b in reversed(changes):check=once(check,b,a)
    assert check.encode()==original
    ast.parse(src)
    return src.encode(),encode(doc),expected,tests


def helpers():
    files={name:git('show',CUR_REV+':'+str(CURRENT.relative_to(TOP)/name)) for name in sorted(SUPPORT)}
    # The verifier's census reference is its admission. Independently retain
    # the owner's actual launch → admission binding from the published V5b.
    path=CURRENT.with_name(CURRENT.name.replace('_v5_','_v5b_'))/'current266.py'
    fixed=git('show','0b375774fa5d00826619b18d6c5d859b1a6565b0:'+str(path.relative_to(TOP)))
    check="assert census['verification_handoffs'][H['VERIFIER']]=="
    assert fixed==once(files['current266.py'].decode(),check+'LAUNCH264',
                      check+"ADMISSION264\n assert read(LAUNCH264)['admission']==ADMISSION264").encode()
    # V5b documents the previous active owner. Every new admission uses
    # the closed-owner routine with both E264 drains and the V1046 lineage.
    closed=git('show',CLOSED_REV+':'+str(CLOSED_PATH.relative_to(TOP)))
    assert closed!=fixed and sha(closed)==CLOSED_SHA
    files['current266.py']=closed
    files['metadata.py']=K['helpers']()['metadata.py']
    assert files['account_controller.py']==(PROD/'account_controller_v1.py').read_bytes()
    files['account_controller_v1.py']=files['account_controller.py']
    files['account_controller.py']=(PROD/'account_controller.py').read_bytes()
    assert files['account_controller.py']==files['retry_account_controller.py']
    # Original compiler policy and capacity equations retain the absence-safe
    # projector. The registered publication actor has its own current projector.
    for name,old,new in (
        ('epoch227.py','    return HERE/name',"    return HERE/('account_controller_v1.py' if name=='account_controller.py' else name)"),
        ('fit.py',"HERE/'account_controller.py'","HERE/'account_controller_v1.py'"),
        ('pricing.py','CPUS={38,44}','CPUS={52,53,54,55}')):
        files[name]=once(files[name].decode(),old,new).encode()
    assert files.keys()==SUPPORT|EXTRAS
    return files


def admission(role):
    text=(HERE/'admit.py.in').read_text()
    for token,value in (('@KIT@',str(kit(role))),('@UNIT@',unit(role)),('@ROLE@',role),
                        ('@DURATION@',str(seconds(role))),('@TREE@',str(checkout(role))),
                        ('@MEMBERS@',repr(sorted(FILES))),('@PRIVATE@',revision(role)),
                        ('@RESTORED@',RESTORED),('@PERSISTENT@',str(evidence(role))),
                        ('@PLANDIR@',str(BASE_DIR)),('@BUILD@',PRIVATE)):
        text=once(text,token,value)
    ast.parse(text)
    return text.encode()


def review(tip):
    overlay=R['source'](BASE,PRIVATE,RESTORED,tip)
    sels=[dict(name=r['selector'],ignored=r['ignored']) for r in overlay['selectors']]
    assert len(sels)==23 and sum(r['ignored'] for r in sels)==1
    donor=S['previous'](read)
    old=read(PRIOR_POLICY)
    bodies={role:read(donor[role]) for role in ('native','collector','fleet')}
    before=merge({k:b['source_hashes'] for k,b in bodies.items()})
    assert len(before)==926 and len(old['published'])==1022 and len(old['aliases'])==18
    assert blobs(DONOR,before)==before
    tracked=set(git('ls-tree','-r','--name-only',PRIVATE,'--',*ROOTS).decode().splitlines())
    assert ADDED<=tracked
    keys=tracked|set().union(*(read(bodies[k]['inputs'])['sources'].keys() for k in ('native','fleet')))
    current=blobs(PRIVATE,keys)
    extra={n:current[n] for n in ADDED|CHANGED}
    rows={};files={};common=helpers()
    for role in ROLES:
        code,doc,expected,tests=helper() if role=='helper' else compiler(role,bodies[role],tracked,current,extra,sels)
        kitfiles={'build.py':code,'sources.json':doc,'admit.py':admission(role),**common}
        assert set(kitfiles)==FILES
        values={k:sha(v) for k,v in sorted(kitfiles.items())}
        plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit(role)),
            members=[dict(name=k,source=str(BASE_DIR/role/k),sha256=v,mode=0o444) for k,v in values.items()])
        kitfiles['deployment-plan.json']=encode(plan)
        files.update({role+'/'+k:v for k,v in kitfiles.items()})
        rows[role]=dict(kit=str(kit(role)),unit=unit(role),worktree=str(checkout(role)),
            source_revision=revision(role),published_revision=RESTORED,admission_release=PRIOR_RELEASE,
            donor_acceptance=PRIOR_HELPER if role=='helper' else donor[role],additional_tests=tests,
            cpus=CPUS,siblings=SIBLINGS,memory_bytes=RAM,evidence_bytes=evidence(role),
            maximum_seconds=seconds(role),members=values,
            plan=pin(BASE_DIR/role/'deployment-plan.json',digest(plan)),compiled_depfiles=expected)
    compiled=merge(dict(collector=bodies['collector']['source_hashes'],
        native=merge(rows['native']['compiled_depfiles']),fleet=merge(rows['fleet']['compiled_depfiles'])))
    assert len(compiled)==929 and set(compiled)-set(before)==ADDED
    assert {n for n,v in before.items() if compiled[n]!=v}==CHANGED
    aliases=dict(old['aliases'],**ALIAS)
    published=merge({'previous':old['published'],'candidate':{aliases.get(n,n):v for n,v in compiled.items()}})
    assert len(published)==1027 and len(aliases)==18
    assert blobs(PRIVATE,compiled)==compiled and blobs(RESTORED,published)==blobs(tip,published)==published
    policy=dict(schema='foundation-256-delivery-recovery-policy-v1',base=BASE,private=PRIVATE,restored=RESTORED,
        compiled_unique=len(compiled),aliases=aliases,published=published,static_rows_sha256=digest(rows),
        donor=PRIOR_REF,admission_issued=False,publication_authorized=False)
    assert sha(git('show',tip+':'+MANIFEST))==MANIFEST_SHA
    files['source-policy.json']=encode(policy)
    files['prepared-kits.json']=encode(rows)
    for name,data in files.items():
        if name.endswith('.py'):ast.parse(data.decode())
    return rows,files,policy
