"""Deterministic derivation from the two actual 115167580 guarded fixtures."""
from pathlib import Path
import ast,hashlib,json
HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('epoch266_115167580_namespace')
C=json.loads((HERE/'contract.json').read_bytes())
def render(phase):
    assert phase in ('workerless','eof')
    raw=(OLD/('fixture_'+phase+'.py')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==C['donor_fixtures'][phase]
    s=raw.decode()
    for old,new in C['helper_scope_substitutions']:
        s=s.replace(old,new)
    s=s.replace('snapshot verification: 7 snapshot hash(es)','snapshot verification: 8 snapshot hash(es)').replace('6 post-bootstrap checkpoint(s)','7 post-bootstrap checkpoint(s)')
    s=s[:s.index('RELEASE=BASE')]+s[s.index('def inputs()'):]
    s=s[:s.index('def mask(s):')]+'''def closed(name,iid,gate):
    rows=[json.loads(line) for line in cmd(['journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+name,'INVOCATION_ID='+iid]).splitlines() if line]
    event,=[row for row in rows if row.get('MESSAGE')==name+': Deactivated successfully.']
    cursor=event['__CURSOR']
    gate['ops']()['success'](name,iid,cursor,Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    return cursor

'''+s[s.index('def profile():'):]
    s=s.replace("    controls=check['authenticate_controls'](binding)","    gate=check['GATE']\n    assert gate['CPUS']=={CPU,GUARD_CPU} and gate['RAM']==3<<30 and gate['DISK']==144<<20\n    controls=gate['authenticate'](binding)")
    s=s.replace('    quote_args=native_quote()', "    proof,basis=gate['native_quote'](controls)")
    s=s[:s.index("        assert check['authenticate_controls']")]+"""        assert profile()==d and gate['authenticate'](binding)==controls
        if PHASE=='eof':assert check['negative_receipt'](negative_sha,binding)==negative
        for name in (UNIT,GUARD):
            assert props(name,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        quote=gate['fit'](controls,proof,basis)
"""+s[s.index("        admission=save(KIT/'fit.json'"):]
    s=s.replace("        try:\n            systemd(UNIT", "        gate['prestart'](controls,basis)\n        try:\n            systemd(UNIT")
    s=s.replace("            plan=save(KIT/'guard-plan.json'", """            assert owner['AllowedCPUs']==str(CPU) and owner['MemoryMax']==str(2<<30) and owner['MemorySwapMax']=='0'
            assert owner['ControlGroup']=='/system.slice/'+UNIT
            plan=save(KIT/'guard-plan.json'""")
    s=s[:s.index('        pid1=[')]+"""        producer_cursor=closed(UNIT,owner['InvocationID'],gate)
        guard_cursor=closed(GUARD,sample['guard_invocation_id'],gate)
"""+s[s.index("        transport['recheck']"):]
    s=s.replace("pid1_success_cursor=success[0]['__CURSOR']", "pid1_success_cursor=producer_cursor,guard_invocation=sample['guard_invocation_id'],guard_success_cursor=guard_cursor")
    ast.parse(s)
    return s.encode()
