"""Render the joint E231 and E229 compiler plan without writes, admissions or service queries."""
from pathlib import Path
import ast
import json
import runpy

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE.with_name('epoch227_98265248_combined_controls_v1')/'prepare_contract.py'))
K=P['K']
R=runpy.run_path(str(HERE/'joint.py'))
CURRENT=HERE.with_name('epoch231_99958116_after227_dec13')
C=runpy.run_path(str(CURRENT/'current227.py'))
INVERSE=runpy.run_path(str(HERE/'inverse.py'))
Q=runpy.run_path(str(HERE/'joint_qualification.py'))
SOURCE=runpy.run_path(str(HERE.with_name('epoch231_99958116_controls_dec13')/'manifest.py'))
TREE,BASE,ROLES,sha,encode,kit,pin=(Q[k] for k in ('TREE','BASE','ROLES','sha','encode','kit','PIN'))
assert Q['PREVIOUS']==C['REVISIONS'] and Q['COUNTS']==R['COUNTS']
assert str(BASE).endswith(Q['PREFIX'][len('horizon'):-1])


def once(raw,before,after):
    assert raw.count(before)==1,before
    return raw.replace(before,after)


def helpers():
    controller=(C['PARENT']/'epoch229_after256_v1049/current256.py').read_bytes()
    lifecycle=(C['PARENT']/'epoch256_peer_lifecycle_v1/lifecycle256.py').read_bytes()
    out=P['helpers'](controller,lifecycle)
    # Preserve the V1 absence helper and add the active V7 path separately.
    v7={
        'current227.py':CURRENT/'current227.py',
        'pricing227.py':CURRENT/'pricing227.py',
        'report227.py':C['PARENT']/'epoch227_98265248_reporting_v7/report.py',
        'account_controller_227.py':HERE.with_name('epoch227_98265248_after256_owner_v1')/'account_controller.py',
        'account_controller_previous.py':P['PEERS']/'account_controller_previous.py',
        'account_controller_v1.py':P['PEERS']/'account_controller_v1.py',
    }
    assert set(out).isdisjoint(v7)
    out.update({name:path.read_bytes() for name,path in v7.items()})
    assert sha(out['fit.py'])=='35ee257329e087bcf160bde6f31ccf048aa1558bc41ee6ea2dcdfaa0207e444d'
    fit=out['fit.py'].decode().split('def guarded(')[0]
    fit=once(fit,"HERE/'account_controller.py'","HERE/'account_controller_227.py'")
    fit=once(fit,sha(out['account_controller.py']),sha(out['account_controller_227.py']))
    out['fit227.py']=fit.encode()
    assert len(out)==32
    return out


def prior_units(role):
    return K['unit'](role),'qa-foundation-'+P['Q']['kit'](role).name.removeprefix('horizon')+'.service'


def child(role,raw,members):
    # The amended parent injects the effective compiler environment here.
    # Keep the parent call on its original unit and accept one transition only.
    text=P['child'](role,raw,{n:sha(b) for n,b in members.items()}).decode()
    old,combined=prior_units(role)
    if 'bind_build' in P:
        assert old not in text
        text=once(text,combined,unit(role))
    else:
        assert combined not in text
        text=once(text,old,unit(role))
        if role=='collector':
            text=once(text,'additional_exact_tests=additional_tests,commands=commands))',
                "additional_exact_tests=additional_tests,commands=commands,additional_env={name:env[name] for name in inputs['additional_env']}))")
        else:
            text=once(text,"result={'source_revision':revision,",
                "result={'additional_env':{name:env[name] for name in bound['additional_env']},'source_revision':revision,")
    var='inputs' if role=='collector' else 'bound'
    assert text.count("{name:env[name] for name in "+var+"['additional_env']}")==1
    assert text.count("{name:env[name] for name in ")==1
    return once(text,"_kit/'lifecycle256.py'","_kit/'current227.py'").encode()


def unit(role):
    return 'qa-foundation-'+kit(role).name.removeprefix('horizon')+'.service'


def admit(role,private,restored,members):
    text=P['actor'](role,private,restored,set(members)|{'admit.py'}).decode()
    text=text.replace(str(P['Q']['BASE']),str(BASE)).replace(P['Q']['PREFIX'],Q['PREFIX'])
    text=text.replace(str(P['TREE']),str(TREE))
    before=prior_units(role)
    prior,=[n for n in before if n in text]
    text=once(text,prior,unit(role))
    text=once(text,"with_name('lifecycle256.py')","with_name('current227.py')")
    text=once(text,"with_name('fit.py')","with_name('fit227.py')")
    text=once(text,'horizon262-foundation-roster-227-98265248-joint-after256-v1-',
                'horizon262-foundation-roster-229-99001853-joint-after227-v5b-')
    text=once(text,"dict(staged253=refs['prior']['activation']['staged'],recovery256=refs['qualified'],shipment256=refs['claim'])",
              "dict(staged253=refs['prior']['prior']['activation']['staged'],recovery256=refs['prior']['qualified'],"
              "shipment256=refs['prior']['claim'],retained227=refs['activation']['qualified'],"
              "registration227=refs['activation']['registration'],installation227=refs['activation']['installation'])")
    assert str(kit(role)) in text and str(TREE) in text and str(BASE) in text
    assert P['Q']['PREFIX'] not in text and str(P['TREE']) not in text
    assert 'len(FILES)==36' in text
    ast.parse(text)
    return text.encode()


def literal_checks(name,text,role,revision,rows,manifest,maps):
    # String membership alone never establishes the actual KIT or UNIT.
    tree=ast.parse(text)
    strings=[v.value for v in ast.walk(tree) if isinstance(v,ast.Constant) and isinstance(v.value,str)]
    assigned={}
    for statement in tree.body:
        if not isinstance(statement,ast.Assign):continue
        for target in statement.targets:
            if not isinstance(target,ast.Name) or target.id.lower() not in ('kit','unit'):continue
            key=target.id.lower()
            assert key not in assigned
            node=statement.value
            if key=='kit' and isinstance(node,ast.Call):
                assert isinstance(node.func,ast.Name) and node.func.id=='Path'
                assert len(node.args)==1 and not node.keywords
                node=node.args[0]
            assigned[key]=ast.literal_eval(node)
    assert assigned==dict(kit=str(kit(role)),unit=unit(role))
    assert strings.count(unit(role))==1 and str(kit(role)) in text
    assert not any(s for s in strings if s.startswith('qa-foundation-') and
                   s.endswith('.service') and 'joint-controls-' in s and s!=unit(role))
    if name=='admit.py':
        assert str(BASE) in text and str(TREE) in text and revision['restored'] in text
        assert 'AllowedCPUs=8-11' in text and 'DURATION+90' in text
    else:
        assert revision['private'] in text
        assert all(manifest['additional_env'][k] for k in K['ENV_KEYS'])
        assert text.count('additional_env')>=2
        for item in rows:
            cmd=['--exact',item['name'],'--test-threads=1']+(['--ignored'] if item['ignored'] else [])
            assert text.count(repr(cmd))==1
        assert K['OLD']['dep_line'](role,maps).strip() in text


def role_material(role,members,revision,rows,maps,build,source,donor_ref,release_ref):
    assert len(members)==32 and len(rows)+K['OLD_COUNTS'][role][1]==Q['COUNTS'][role][1]
    total=K['merge'](maps)
    assert len(total)==Q['COUNTS'][role][0]
    manifest=json.loads(build['manifest'])
    original=json.loads(source['sources.json'])
    assert manifest['dependency_hashes']==original['dependency_hashes']
    assert [[a.replace(str(TREE),str(K['OLD']['TREE'])) for a in cmd] for cmd in manifest['commands']]==original['commands']
    assert total.items()<=manifest['source_paths' if role=='collector' else 'sources'].items()
    assert manifest['revision' if role=='collector' else 'source_revision']==revision['private']
    kit_members=dict(members,**{'sources.json':build['manifest'],'controls-binding.json':encode(revision['controller'])})
    kit_members['build.py']=child(role,build['build'],kit_members)
    kit_members['admit.py']=admit(role,revision['private'],revision['restored'],kit_members)
    assert len(kit_members)==36
    for n in ('build.py','admit.py'):
        text=kit_members[n].decode()
        assert text.count(unit(role))==1 and all(t not in text for t in prior_units(role))
        assert str(kit(role)) in text and str(TREE) in text
        literal_checks(n,text,role,revision,rows,manifest,maps)
    for n,value in kit_members.items():
        if n.endswith('.py'):ast.parse(value,n)
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit(role)),
              members=[dict(name=n,source=str(BASE/role/n),sha256=sha(b),mode=0o444) for n,b in sorted(kit_members.items())])
    row=dict(source_revision=revision['private'],kit=str(kit(role)),unit=unit(role),
             plan=pin(BASE/role/'deployment-plan.json',sha(encode(plan))),member_hashes={n:sha(b) for n,b in kit_members.items()},
             compiled_depfiles=maps,required_tests=[[r['name'],r['ignored']] for r in rows],source_manifest=manifest,
             donor_acceptance=donor_ref,admission_release=release_ref)
    return row,dict(kit_members,**{'deployment-plan.json':encode(plan)})


def render_role(role,donor,mapping,revision,rows,maps,env,release_ref,out):
    source=donor['files'][role]
    assert set(mapping)>=K['merge'](maps).keys()
    build=K['compiler'](role,source,revision['private'],mapping,rows,maps,env)
    build={k:v.replace(str(K['TREE']).encode(),str(TREE).encode()).replace(K['PREFIX'].encode(),Q['PREFIX'].encode()) for k,v in build.items()}
    assert K['unit'](role).encode() in build['build'] and str(kit(role)).encode() in build['build']
    return role_material(role,out,revision,rows,maps,build,source,donor['scope'][role],release_ref)


def prepare(donor,mapping,read,base,private,restored,current_controls,accepted231_sha):
    R=runpy.run_path(str(HERE/'joint_union.py'))
    b=C['checked'](current_controls)
    activation=b['activation']
    prior,past,policy=Q['previous'](activation['qualified'],read)
    actual=SOURCE['mapping'](TREE,private,past)
    if mapping is None:mapping=actual
    assert mapping==actual
    assert prior['delivery256_controls']==b['prior']['qualified'] and prior['donor_controls']==K['M']['QUAL']
    plan=read(activation['plan'])
    assert plan['scope_bindings']==prior and plan['delivery256_claim']==b['prior']['claim']
    assert plan['peer_bindings']==activation['peers'] and plan['native_release']==prior['roster_release']
    assert read(activation['registration'])['launch_plan']==activation['plan']
    assert read(read(activation['installation'])['verification_release'])['launch']==activation['registration']
    assert donor['scope']==read(prior['donor_controls'])['scope_bindings']
    assert accepted231_sha==Q['ACTOR']['sha256']
    values,rendered,pre=R['from_actual'](accepted231_sha)
    assert pre==Q['PREFLIGHT'] and read(pre)['production_namespace_qualification']==Q['ACTOR']
    assert all(mapping[p]==sha(text.encode()) for p,text in values.items())
    assert read(Q['PREFLIGHT229'])['parent_rehearsal']==Q['PARENT229']
    assert read(Q['PROFILE229'])['parent_rehearsal']==Q['PARENT229']
    assert read(Q['PREFLIGHT229'])['profile']==Q['PROFILE229']
    assert read(Q['PREFLIGHT229'])['replay_admitted'] is False
    builds={role:read(prior[role]) for role in ROLES}
    maps,overlay=R['extend_maps'](builds,pre['sha256'])
    assert overlay==rendered
    current=R['public_inputs'](maps,overlay,policy,base,private,restored)
    # The two private revisions and the actual published tip must agree with the
    # canonical and restored object graph before any compiler is prepared.
    R['check_tree'](mapping,current,None)
    Q['control_union'](current,overlay,policy,read)
    policy_ref=pin(BASE/'source-policy.json',sha(encode(current)))
    inputs=past['qualification_inputs']
    env=K['environment'](inputs,read)
    assert env==past['new_compiler_environment']
    out=helpers()
    roles,files,inverse={},{},{}
    revision=dict(base=base,private=private,restored=restored,controller=b)
    for role in ROLES:
        rows=overlay['selectors'][role]
        earlier=past['roles'][role]['required_tests']
        assert [[x['name'],x['ignored']] for x in rows[:len(earlier)]]==earlier
        assert set(builds[role]['additional_exact_tests'])==set(donor['builds'][role]['additional_exact_tests'])|set(dict(earlier))
        assert builds[role]['source_revision']==Q['PREVIOUS'][1]
        roles[role],files[role]=render_role(role,donor,mapping,revision,rows,maps[role],env,prior['roster_release'],out)
        original=INVERSE['read_previous'](past,role,globals())
        inverse[role]=INVERSE['verify'](globals(),role,original,past,roles[role],files[role]['build.py'])
    prepared=encode(roles)
    contract=dict(schema=Q['KIT_SCHEMA'],base=base,private=private,restored=restored,roles=roles,compiler_inverse=inverse,
                  source_policy=policy_ref,prepared=pin(BASE/'prepared-kits.json',sha(prepared)),overlay=overlay,
                  changed_after227=sorted(R['CHANGED']),
                  parent229=Q['PARENT229'],preflight229=Q['PREFLIGHT229'],profile229=Q['PROFILE229'],production_actor_qualification=Q['ACTOR'],preflight=pre,
                  donor_controls=K['M']['QUAL'],delivery256_controls=prior['delivery256_controls'],
                  retained227_controls=activation['qualified'],previous_scope_bindings=prior,
                  admission_release=prior['roster_release'],compiler_controls=b,qualification_inputs=inputs,
                  new_compiler_environment=env,controller_module='current227.py',controller_sources={n:sha(v) for n,v in out.items()},
                  production_admitted=False,publication_authorized=False)
    metadata={'contract.json':encode(contract),'source-policy.json':encode(current),'prepared-kits.json':prepared}
    return dict(metadata=metadata,roles=files,contract=pin(BASE/'contract.json',sha(metadata['contract.json'])),
                native_compiled=False,production_admitted=False,publication_authorized=False)
