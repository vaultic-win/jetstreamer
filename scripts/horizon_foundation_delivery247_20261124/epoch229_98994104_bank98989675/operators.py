"""Generate scoped startup, release, verification and strict-prefix operators."""
from pathlib import Path
import ast
import json
import re
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
R=SimpleNamespace(**runpy.run_path(str(HERE/'routes.py')))
E=R.E
OP=HERE.relative_to(E.TREE).as_posix()+'/'
E230='scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/'
SOURCE_GATE=E230+'source_gate.py'
LAUNCH='e686eaeaaa10066f48ec4a96bb3aed8e4f08d70b8f42785112b3aa3afdd83803'
STARTUP='5c16627914f5fe90cb933b0338d3c70560c0a399190500e64140283475835e81'
PROJECTION='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
sha=lambda s:E.digest(s.encode())
source=lambda name:(E.PRIOR/name).read_text()
one=R.replace


def collector_roots(text):
    for name in ('main','terminal','terminal/hourly'):
        text=text.replace('/src/'+name+'_sixth229.rs','/src/'+name+'_retained230_next.rs')
    return text


def launch(body):
    result=one(body,'{*range(0, 6), *range(64, 70)}','{*range(0, 8), *range(64, 72)}')
    result=one(result,'(147 << 30) + (512 << 20)','(195 << 30) + (512 << 20)')
    for key in ('AllowedCPUs','CPUAffinity'):
        for old,new in ((4,6),(5,7)):
            result=one(result,f'{key}={old}"',f'{key}={new}"')
    result=one(result,'owner["AllowedCPUs"] == "5"','owner["AllowedCPUs"] == "7"')
    result=one(result,'    source = bind(','''    latest = bind('''+repr(E.RES.FAILED)+''')
    assert latest["state"] == "failed-needs-repair" and latest["private_output"] is None
    assert latest["producer_drained"] and latest["guard_drained"] and not latest["publication_authorized"]
    last_launch = bind(latest["launch"])
    assert latest["launch"] == '''+repr(E.read(HERE/'projection.json')['registration'])+'''
    assert latest["invocation_id"] == last_launch["invocation_id"] == "'''+E.RES.IID+'''"
    assert latest["unit"] == last_launch["unit"] == "'''+R.OLD['unit']+'''"
    for unit in (latest["unit"], "'''+R.OLD['guard_unit']+'''.service", "'''+R.OLD['terminal_unit']+'''"):
        ops["drained"](unit)
    assert ops["props"]("'''+R.OLD['guard_timer']+'''","ActiveState,Job")=={"ActiveState":"inactive","Job":""}
    source = bind(''')
    marker='    fixture = bound(profile["exact_disk_namespace_fixture"])'
    return one(result,marker,marker+'''
    assert profile["guard_cpu"] == 6 and profile["terminal_cpu"] == 7
    assert set(profile["exclusive_cpus"]) == PHYSICAL
    assert profile["producer_ram_bytes"] == 192 << 30
    assert profile["copied_worker_eof_qualified"] is profile["namespace_qualified"] is True
    assert profile["copied_worker_eof_drain"] == preflight["copied_worker_eof_drain"]
    assert profile["parent_confirmation"] == preflight["parent_confirmation"]
    readback = bound(profile["parent_confirmation"])
    eof = bound(profile["copied_worker_eof_drain"])
    assert eof["negative_fixture"] == profile["exact_disk_namespace_fixture"]
    assert eof["parent_drain"] == profile["compiler_drain"] == readback["verified_drain"]
    assert eof["confirmation"] == profile["parent_confirmation"]
    assert eof["parent"] == readback["parent"] and readback["parent"]["sha256"] == profile["node"]["sha256"]
    assert eof["worker"] == readback["worker"] == profile["worker"]
    assert readback["readback_physically_drained"] and readback["readback_pid1_success_cursor"]
    assert eof["fixture_drained"] and eof["producer_drained"] and eof["guard_drained"]
    assert eof["copied_worker_eof_qualified"] and eof["worker_started"] and eof["stdin_bytes_sent"] == 0
    assert eof["initialize_request_sent"] is eof["replay_requested"] is eof["publication_authorized"] is False
    assert eof["pid1_success_cursor"] and eof["guard_pid1_success_cursor"]
    assert fixture["worker_started"] is False and fixture["mount_drained"] is True
    assert profile["failed_retained_attempt"] == '''+repr(E.RES.FAILED))


def actor(body):
    text=collector_roots(body)
    text=one(text,'verify_owner"](DISPATCH,"5",','verify_owner"](DISPATCH,"7",')
    marker='        "scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/sixth_closure.rs",'
    text=one(text,marker,'''        "scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/fifth_closure.rs",
        "scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/fifth_discriminator.rs",
        "scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/sixth_closure.rs",''')
    text=one(text,'epoch229_98989414_candidate/sixth_discriminator.rs','epoch229_98989676_candidate/sixth_discriminator.rs')
    marker='    git("merge-base", "--is-ancestor", build["source_revision"], tip)'
    return one(text,marker,marker+'''
    supplement = native_source[:-3]+"_retained230_99698428.rs"
    assert git("show",f"{tip}:{supplement}") == registered
    assert git("show",f"{tip}:{native_source}") == git("show",f"54949a8a15f9fcee45e09a246a62f35916f10f15:{native_source}")''')


def joined_sources(body,gate,selectors):
    tests={('roster' if k=='native' else k):[r['selector'] for r in selectors[k]] for k in ('native','collector','fleet')}
    text=collector_roots(body)
    if 'REQUIRED_TESTS = ' in text:
        text=text[:text.index('REQUIRED_TESTS = ')]+'REQUIRED_TESTS = '+repr(tests)+'\n\n'+text[text.index('def main():'):]
        text=one(text,'epoch229_98989414_candidate/\' + source','epoch229_98989676_candidate/\' + source')
        marker='    assert not v[\'ROOT\'].exists()'
        text=one(text,marker,"    assert h['git']('show',tip+':"+OP+"seal_dispatch.py')==Path(__file__).read_bytes()\n"+marker)
    marker="""        for name,digest in b['source_hashes'].items():
            assert hashlib.sha256(h['git']('show',f'{tip}:{name}')).hexdigest()==digest,name"""
    helper="""        gate_path=Path(__file__).resolve().parent.parent/'epoch230_99698428_retained_v3/source_gate.py'
        assert hashlib.sha256(gate_path.read_bytes()).hexdigest()=='"""+sha(gate)+"""'
        assert gate_path.read_bytes()==h['git']('show',tip+':"""+SOURCE_GATE+"""')
        assert gate_path.read_bytes()==h['git']('show',args.revision+':"""+SOURCE_GATE+"""')
        registered=runpy.run_path(str(gate_path))['verify'](label,b,args.revision,tip)
        assert registered==b['source_revision']
        if label=='collector':
            module='scripts/horizon_foundation_delivery247_20261124/epoch229_'
            for number,ordinal in (('98989414','fifth'),('98989676','sixth')):
                for suffix in ('_closure.rs','_discriminator.rs','-source-fixture.json'):
                    assert module+number+'_candidate/'+ordinal+suffix in b['source_hashes']
                assert 'tools/horizon266-overlap-compare/src/terminal/'+ordinal+'-terminal-policy-fixture.json' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_sixth_causal.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_98994104_sixth.rs' in b['source_hashes']
        else:
            for key in ('"""+R.ACTOR+"""','"""+R.N+"""/sixth229_98994104.rs','"""+R.N+"""/strict229_sixth.rs'):
                assert key in b['source_hashes'],key"""
    text=one(text,marker,helper)
    text=one(text,'    for label in (' if '    for label in (' in text else '    for label,path in [',
             '    revisions=set()\n'+('    for label in (' if '    for label in (' in text else '    for label,path in ['))
    text=one(text,"        receipts[label]=proof;images[label]=b['artifact']",
             "        receipts[label]=proof;images[label]=b['artifact'];revisions.add(registered)\n    assert len(revisions)==1")
    return text


def operators(profile,preflight,gate):
    selectors=R.selectors()
    pins={R.PRE['profile']['sha256']:preflight['profile']['sha256'],R.RAW:sha(E.render(preflight))}
    def new(name):
        return R.rewrite(R.names(source(name)),pins)
    files={'disk_layout.py':source('disk_layout.py'),'project_controller.py':source('project_controller.py')}
    assert sha(files['project_controller.py'])==PROJECTION and sha(files['disk_layout.py'])==profile['ext4_layout_helper']['sha256']
    files['disk_startup.py']=one(new('disk_startup.py'),'set(range(0, 4))','set(range(0, 6))',2)
    pins[STARTUP]=sha(files['disk_startup.py'])
    files['launch.py']=launch(new('launch.py')).replace('stock epoch 229 private successor','sixth epoch 229 private replay')
    pins[LAUNCH]=sha(files['launch.py'])
    for name in ('strict_prefix.py','first_progress.py','stage_deployment.py'):
        files[name]=new(name)
    files['verify_private.py']=actor(new('verify_private.py'))
    files['install_verification.py']=(new('install_verification.py').replace("=='5'","=='7'")
        .replace('{5,69}','{7,71}').replace('admin_cpus=[5],admin_siblings=[69]','admin_cpus=[7],admin_siblings=[71]'))
    for name in ('prepare_verification.py','seal_dispatch.py'):
        files[name]=joined_sources(new(name),gate,selectors).replace('AllowedCPUs=5','AllowedCPUs=7').replace(
            'CPUAffinity=5','CPUAffinity=7').replace('the new stock checkpoint','the sixth repaired replay')
    for path,content in files.items():
        ast.parse(content,filename=path)
    files['prepared/profile.json']=E.render(profile)
    files['prepared/preflight.json']=E.render(preflight)
    files['prepared/control-selectors.json']=E.render(selectors)
    for label in ('runtime','assets'):
        name='prepared/'+label+'-deployment-plan.json'
        plan=json.loads(source(name))
        plan['destination']=R.names(plan['destination'])
        for member in plan['members']:
            src=member['source']
            if src in files:
                member['sha256']=sha(files[src])
            else:
                assert Path(src).is_absolute() and member['mode']==0o444
                member['source']=str(E.RES.STATE/('assets' if label=='assets' else '')/member['name'])
        if label=='runtime':
            for key,suffix in [('discriminator','signed-divergence.json'),('wire','token-signed-wire.bin'),
                               ('vote_wire','vote-signed-wire.bin')]:
                row=profile['sixth_causal_'+key]
                plan['members'].append(dict(name='sixth-'+suffix,mode=0o444,source=row['path'],sha256=row['sha256']))
        members=plan['members']
        assert len({row['name'] for row in members})==len(members)
        assert all(row['mode']==0o444 for row in members)
        files[name]=E.render(plan)
    return {OP+name:data for name,data in files.items()}
