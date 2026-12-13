"""Derive a separate post-E227 fit without changing any deployed module."""
from pathlib import Path
from hashlib import sha256
import ast

HERE=Path(__file__).resolve().parent
PLACEMENT=HERE.with_name('epoch229_99001853_operator_after227_v5b')/'placement.py'
PEER=HERE.with_name('epoch231_99958116_production_dec13')/'peer227.py'
BASE_FIT='5f942e18bbc5256e866f3ee73d1767bb0eb02c0755906937a5ad234c86b0795a'
ROLE='d0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60'
PL='55eb299fff1d8304dfb5ce20b06a0cfc045235e55c59446b093ae7ae30facc3a'
LINK='b862b5b33c9b57253c4ebac1b1a941eb2a3e13453066b1b23be4d8b439e24a26'


def checked(raw,digest):
    assert sha256(raw).hexdigest()==digest
    return raw.decode()


def swap(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)


def extract(s,name):
    fn,=[x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name==name]
    return ast.get_source_segment(s,fn)


def placement(baseline,links):
    """Reuse the installed V5b source verifier, E231 projection and E256 closure unmodified."""
    p=checked(baseline,PL)
    v=checked(links,LINK)
    # All four symlinks, original members, current root owners, exact ExecStart
    # and physical drain are still proved. Admission now requires its own chain.
    v=swap(v,"row['ActiveState']=='inactive'","row['ActiveState'] in ('inactive','failed')")
    v=swap(v,"        assert not os.path.lexists(PRIOR(stem)/'admission.json')",
           "        assert doc['old_installation']==PHASE['OLD'] and reference==PHASE['SWITCH']")
    v=swap(v,'def installed(io,qualified,controls,native,gate,cache):',
           'def installed(io,qualified,controls,native,gate,cache,PHASE):')
    # Use separate bindings for the two exact post-terminal assertions.
    a=extract(p,'old_dispatch')
    a=swap(a,'def old_dispatch(I,release):','def old_dispatch(I,release,P,PHASE):')
    a=swap(a,"verifier=verified_module(I,STATE,'peer227.py',release['peer227']['sha256'])",
        """assert release['peer227']['sha256']=='"""+LINK+"""'
    verifier=P['verified_module'](I,P['STATE'],'peer227.py',release['peer227']['sha256'])""")
    a=swap(a,"verifier['INSTALL']==DISPATCH227/'installation.json' and verifier['SOURCE']==ACTOR227",
        "verifier['INSTALL']==P['DISPATCH227']/'installation.json' and verifier['SOURCE']==P['ACTOR227']")
    a=swap(a,"return verifier['installed'](","return installed(")
    a=swap(a,"release['source_cache']['sha256'])","release['source_cache']['sha256'],PHASE)")
    b=extract(p,'previous')
    b=swap(b,'def previous(I,census,pair,controls,peer):','def previous(I,census,pair,controls,peer,PHASE):')
    b=swap(b,"    controls['recorded'](b)","    assert b['activation']['registration']==PHASE['REG']")
    b=swap(b,"    assert census['active_diagnostic_227_registration']==active",
           "    assert not census.get('active_diagnostic_227_registration')")
    b=swap(b,"    controls['census_active'](view,claim,active)","    PHASE['historical'](view,controls,b,claim)")
    b=swap(b,"    # The controller inputs and E256 launch are irreducible. No post-install\n"+
             "    # transition may silently remove either charge from this generation.",
           "    # Preserve the E256 launch, every owner and the actual native capacity.")
    return (v+'\n\n'+a+'\n\n\n'+b+'\n').encode()


def fit(source):
    s=checked(source,BASE_FIT)
    s=swap(s,"ROLE=runpy.run_path(str(HERE/'role229.py'))","""ROLE=runpy.run_path(str(HERE/'role229.py'))
POST=runpy.run_path(str(HERE/'phase227.py'))
LINKS=runpy.run_path(str(HERE/'links227.py'))""")
    s=swap(s,'assert int(n)>=1059','assert int(n)>=1065')
    s=swap(s,"    assert set(active) in (set(REGS)|{'256'},(set(REGS)-{'229'})|{'256'})",
    """    assert set(active) in ({'227','231','256'},{'231','256'})
    sampled227=POST['report'](cfg,plan,obs,fleet,read(REGS['227']))""")
    s=swap(s,"        a=active[e]","""        if e=='227' and not sampled227['live']:
            assert e not in active
            continue
        a=active[e]""")
    s=swap(s,"pinned=pinned,e229=cut,","pinned=pinned,e229=cut,e227=sampled227,")
    s=swap(s,"    pair=P['current'](I,release)","""    original=P
    def dispatch(io,record):
        return LINKS['old_dispatch'](io,record,original,POST)
    P=controls['scoped'](original,old_dispatch=dispatch)
    pair=P['current'](I,release)
    assert POST['REG']==REGS['227'] and POST['CTRL']==CTRL and POST['BOOT']==BOOT""")
    s=swap(s,"    pinned=ROLE['pins'](census,report,fit['e229'])","""    pinned=ROLE['pins'](census,report,fit['e229'])
    pinned=POST['pins'](census,report,fit['e227'],pinned)""")
    start=s.index("    assert cap['checkpoint_227_controller_memory_bytes']==512<<20")
    end=s.index("    assert fit['guards']",start)
    s=s[:start]+"""    assert cap['active_delivery_256_evidence_bytes']==1<<30
    assert cap['checkpoint_227_controller_memory_bytes']==0
    assert census['checkpoint_227_controllers']==[] and CTRL not in owners
    assert fit['registered_controller_227'] is None and fit['owners']==sorted(owners)
"""+s[end:]
    s=swap(s,'owners.values()],controller,*fit','owners.values()],*fit')
    s=swap(s,'    return reconcile(census,fit,evidence)',"""    proof=fit['e227']
    assert POST['capture'](I,census,evidence['e227'],proof if saved else None)==proof
    POST['issuable'](proof)
    return reconcile(census,fit,evidence)""")
    s=swap(s,"    prior,claim,delivery=P['previous'](I,historical,pair,controls,peer)","""    assert historical is census
    prior,claim,delivery=LINKS['previous'](I,historical,pair,controls,peer,POST)
    phase=POST['capture'](I,census,evidence['e227'])""")
    s=swap(s,"    fit['e229']=role","""    fit['e229']=role
    assert 'e227' not in fit
    fit['e227']=phase""")
    s=swap(s,"    P['controller_check'](census,projected,witness,claim,read)","""    assert witness is None and census==projected and CTRL not in projected['owners']
    assert claim['invocation_id']==POST['IID'] and claim['controller_launch']==POST['CONTROLLER']
    assert POST['capture'](I,census,evidence['e227'])==phase
    POST['issuable'](phase)""")
    return s.encode()


def prior_role(raw):
    s=checked(raw,ROLE)
    s=swap(s,"set(census['periodic_guards'])=={'227','231'}","set(census['periodic_guards'])=={'231'}")
    s=swap(s,"assert len(pinned)==3 and not pinned.keys() & CLOSED",
           "assert len(pinned)==2+int(report['e227']['live']) and not pinned.keys() & CLOSED")
    return s.encode()


def pricing(kit,baseline,links,phase):
    return {'fit.py':fit(kit['fit.py']),'role229.py':prior_role(kit['role229.py']),
            'links227.py':placement(baseline,links),'phase227.py':phase}
