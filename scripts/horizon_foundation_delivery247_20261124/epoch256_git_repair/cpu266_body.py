# Appended to the authenticated reporting helper by cpu266.py.
CPU_BUILD='89edde9223b8ed44ae03bbde8abeebc907d99fcf'
CPU_HEAD='b47db3371b050db77234799b50048669f68208fb'
CPU_STATE=V/'horizon266-115161723-retained-disk-dec12-v1'
CPU_VERIFY=V/'horizon266-115161723-retained-private-verification-v1'
CPU_PROFILE=pin(CPU_STATE/'profile.json','e67d673d1c7ad2025b4879115788f62a7313ad7f5172ba781ec3dcc786de17b8')
CPU_PREFLIGHT=pin(CPU_STATE/'preflight.json','7cd5a378dba80ce825cc9f6d92760170e93f4f8ba1211d466e142314c7144e08')
CPU_PRIOR='017761da077d55ad8932f78577e0092a41079ea19be4fe238794d125a30bb169'
CPU_PREFIX='tools/singleton211-launch/src/native262/foundation_roster'
CPU_DELTA={CPU_PREFIX+'.rs':'20476dae3a1e58f7a6db5498c931e2f1642ad8848c431da57f7d46367162a9bb',
           CPU_PREFIX+'/disk230.rs':'334ce44f105142cec11de45ef3b22e14108510796884a96a09a43286e03531b5'}
CPU_TESTS={'native262::foundation_roster::roster_tests::retained_266_115161723_production_cpu_quote_and_guard_route_are_exact',
           'native262::foundation_roster::disk230::tests::retained_266_115161723_active_service_affinity_preserves_the_exact_six_cores'}


def cpu_relocation(previous):
    copies=dict(previous['exact_copies'])
    assert len(copies)==5 and CPU_DELTA.keys()<=copies.keys()
    for path,h in CPU_DELTA.items():
        copies[path]=dict(copies[path],compiled=h,published=path[:-3]+'_cpuquote266_115161723_v2.rs')
    return dict(previous_source_map=previous,exact_copies=copies,build_revision=CPU_BUILD,restoration_revision=CPU_HEAD)


def cpu_checks(old,new,drain,kind):
    assert new['source_revision']==CPU_BUILD and new['tests_passed'] is True
    assert new['publication_authorized'] is drain['publication_authorized'] is False
    assert drain['physically_drained'] is True and new['pid1_success']
    digest(new['invocation_id'],32)
    assert all(drain[k]==new[k] for k in ('invocation_id','launch','pid1_success'))
    assert drain['build']==new['native_build']
    assert CPU_DELTA.keys()<=old['source_hashes'].keys()
    def adjusted(row):return {k:CPU_DELTA.get(k,h) for k,h in row.items()}
    assert new['source_hashes']==adjusted(old['source_hashes'])
    assert new['per_depfile_source_hashes']=={k:adjusted(row) for k,row in old['per_depfile_source_hashes'].items()}
    tests=new['additional_exact_tests']
    assert set(tests)==set(old['additional_exact_tests'])|(CPU_TESTS if kind=='native' else set())
    for k,t in tests.items():
        assert t.splitlines().count('test '+k+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in t


def cpu_pair(bound,ref):
    evidence=[]
    old={};new={}
    for k,item in CPU_PAIR.items():
        old[k]=bound(CPU_OLD[k]);new[k]=bound(item)
        dr=ref(Path(item['path']).with_name('verified-drain.json'))
        cpu_checks(old[k],new[k],bound(dr),k)
        evidence.extend([CPU_OLD[k],item,dr])
    rr=ref(Path(CPU_PAIR['native']['path']).with_name('native-roster-release.json'))
    n=new['native'];r=bound(rr)
    assert r['source_revision']==CPU_BUILD and r['build']==CPU_PAIR['native'] and r['roster']==n['artifact']
    assert r['publication_authorized'] is r['producer_admitted'] is False
    before=old['fleet']['native_registry_test_prerequisite'];after=new['fleet']['native_registry_test_prerequisite']
    assert after['path']==str(Path(CPU_PAIR['fleet']['path']).with_name('native-registry-tests.json'))
    prior=bound(before)
    assert bound(after)==dict(prior,native_release=rr,native_acceptance=r['build'],native_launch=n['launch'],
                              native_source_revision=CPU_BUILD,source_revision=CPU_BUILD,compiled_input_count=len(n['source_hashes']),
                              selectors=sorted(set(prior['selectors'])|CPU_TESTS),fleet_test_execution_claimed=False)
    return evidence+[rr,before,after]


def cpu_claim(c):
    assert c['profile']==CPU_PROFILE and c['epoch']==266 and c['launched'] is True
    assert (c['bootstrap_slot'],c['first_replay_slot'],c['target_slot'],c['terminal_slot'])==(115133733,115133734,115161723,115161723)
    assert c['unit']=='horizon-qualify-266-115161723-retained-disk-v1.service'
    assert c['run_root']=='/home/ubuntu/.jetstreamer-private/qualification-266-115161723-retained-v2'
    assert digest(c['invocation_id'],32)!='029ab32f15624c3ebaf9ef61d508ee45'
    assert c['main_pid']>1 and c['process_start_ticks']>0
    assert c['entry_replay_requested'] is True and c['canonical_epoch_publication_authorized'] is False
    u,=c['evidence']['units']
    assert all(u[k]==c[k] for k in ('unit','main_pid','invocation_id'))


def cpu_evidence(bound,ref):
    items=cpu_pair(bound,ref)
    if CPU_REG is None:return items
    c=bound(CPU_REG);cpu_claim(c)
    assert ref(CPU_STATE/'profile.json')==CPU_PROFILE and ref(CPU_STATE/'preflight.json')==CPU_PREFLIGHT
    assert c['admission']==ref(CPU_STATE/'admission.json')
    a=bound(c['admission']);wr=ref(CPU_STATE/'terminal-watcher.json');w=bound(wr)
    assert a['admitted'] is True and a['profile']==CPU_PROFILE and a['preflight']==CPU_PREFLIGHT
    assert w['registration']==CPU_REG and w['unit']=='epoch266-115161723-retained-disk-terminal-v1.service'
    assert w['private_verification_installed']==ref(CPU_VERIFY/'dispatch-scope.json')
    assert w['watcher']['OnSuccess']=='foundation-266-115161723-retained-verification-dispatch-v1.service'
    assert w['publication_authorized'] is a['publication_authorized'] is False
    refs=[c[k] for k in ('admission','active_guard','guard_release_fit')]
    for item in refs:assert ref(Path(item['path']))==item
    return items+[CPU_PROFILE,CPU_PREFLIGHT,CPU_REG,wr,w['private_verification_installed'],*refs]


def cpu_options(x,bound,ref):
    assert {k:x[k+'_acceptance'] for k in CPU_OLD}==CPU_OLD
    assert x['registrations']['266']['sha256']==CPU_PRIOR
    x['evidence_additions']['266'].extend(cpu_evidence(bound,ref))
    x.update({k+'_acceptance':v for k,v in CPU_PAIR.items()})
    if CPU_REG:
        x['registrations']['266']=CPU_REG
        x['verification_states']['266']=str(CPU_VERIFY)
        for k in ('phase_notes','closed_progress'):x.get(k,{}).pop('266',None)


def controls266(cfg,bound,ref):
    assert {k:cfg[k+'_acceptance'] for k in CPU_OLD}==CPU_PAIR
    assert all(r in cfg['evidence_additions']['266'] for r in cpu_evidence(bound,ref))
    if CPU_REG:
        assert cfg['live_diagnostics']['266']==CPU_REG and cfg['verification_states']['266']==str(CPU_VERIFY)
        assert '266' not in cfg['phase_notes'] and '266' not in cfg.get('closed_progress',{})
    else:assert cfg['live_diagnostics']['266']['sha256']==CPU_PRIOR
