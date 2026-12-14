"""One reproducible V4 compiler/readback pair or the V4R reader of a V3 compiler."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'pricing.py'))
B=runpy.run_path(str(HERE/'bridge.py'))
swap=P['swap']


def contract(s,series):
    assert series in B['CATALOG']
    s=swap(s,"H=runpy.run_path(str(HERE/'lineage.py'))",
           "H=runpy.run_path(str((HERE.with_name('epoch230_99695961_stock_parent_after_v3') if "+
           "HERE.name=='epoch230_99695961_stock_after227_v1066' else HERE)/'lineage.py'))")
    s=swap(s,"SERIES=H['NEW']" ,"BR=runpy.run_path(str(HERE/'bridge.py'))\nSERIES="+repr(series))
    s=swap(s,"EXPECTED=H['NEW_CATALOG']","EXPECTED=BR['CATALOG'][SERIES]")
    s=swap(s,"b['schema']=='foundation-e230-parent-after-worker-v3'",
        "b['schema']=='foundation-e230-stock-parent-after227-v4' and b['series']==SERIES")
    if series==B['READ']:
        s=swap(s,"ROLES=('compiler','readback')","ROLES=('readback',)")
        s=swap(s,"def state(role):","def state(role):\n    if role=='compiler':return BR['SIDES'][BR['OLD']]/role")
        s=swap(s,"units={'clone':H['old_unit']('clone')}",
               "units={'clone':H['old_unit']('clone'),'compiler':BR['unit'](BR['OLD'],'compiler')}")
    return s


def admit(s,series):
    assert series in B['CATALOG']
    s=swap(s,"H=C['H']","H=C['H']\nBR=C['BR']")
    s=swap(s,"    controller,=census['checkpoint_227_controllers']\n"+
           "    owners[P['CTRL']]=dict(systemd=controller,process_start_ticks=fit['registered_controller_227']['process_start_ticks'])",
           """    assert census['checkpoint_227_controllers']==[] and P['CTRL'] not in owners
    assert fit['registered_controller_227'] is None
    assert census['capacity']['checkpoint_227_controller_memory_bytes']==0""")
    s=swap(s,"    assert b['donor']==A['metadata'](I['read'])","""    assert b['donor']==A['metadata'](I['read'])
    assert b['previous_compiler']==BR['previous'](I,C,b['previous_compiler'])""")
    s=swap(s,"    original=C['pin'](H['CLONE'],clone_sha)","""    original=C['pin'](H['CLONE'],clone_sha)
    BR['check_clone'](I,C,original)""")
    s=swap(s,"    historical=H['clone'](I,C,a['clone'],b['donor'])","""    BR['check_clone'](I,C,a['clone'])
    historical=H['clone'](I,C,a['clone'],b['donor'])""")
    s=swap(s,"            H['unissued'](I)","""            H['unissued'](I)
            BR['absent'](I,C['SERIES'])""")
    if series==B['READ']:
        s=swap(s,"        result['compiler']=receipt('compiler',kit)",
               "        result['compiler']=BR['original'](I,C,kit[0]['previous_compiler'])")
        s=swap(s,"        assert a['compiler']==ref(C['state']('compiler')/'accepted.json')==result['compiler']",
               """        assert a['compiler']==b['previous_compiler']
        assert a['compiler']==ref(C['state']('compiler')/'accepted.json')==result['compiler']""")
    assert s.count('foundation-e230-parent-admission-v3')==2
    s=s.replace('foundation-e230-parent-admission-v3','foundation-e230-parent-after227-admission-v4')
    s=swap(s,'foundation-e230-stock-parent-accepted-v3','foundation-e230-stock-parent-after227-accepted-v4')
    return s


def variant(Q,original,series):
    assert Q['H']['digest']({k:Q['digest'](v) for k,v in original.items()})==B['OLD_MEMBERS']
    out=dict(original)
    out.update(P['pricing'](original,P['PLACEMENT'].read_bytes(),P['PEER'].read_bytes(),(HERE/'phase227.py').read_bytes()))
    out['bridge.py']=(HERE/'bridge.py').read_bytes()
    out['contract.py']=contract(out['contract.py'].decode(),series).encode()
    out['admit.py']=admit(out['admit.py'].decode(),series).encode()
    for name,data in out.items():
        if name.endswith('.py'):compile(data,name,'exec')
    return out
