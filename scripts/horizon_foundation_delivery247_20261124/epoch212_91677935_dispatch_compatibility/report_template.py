"""Render narrowly scoped source changes in memory. No report is executed or written.

The caller supplies only actual installed receipts. A staged package needs no
report change. Never use these examples to repeat the v999 observation.
"""
import ast
from pathlib import Path
import hashlib
import re

A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
ROOT=A/'unused-verifier-to-retained212-v999-dec12-v1'
OP=ROOT/'operator/transition.py'
SHA='691aa1a9ef1698ebe9eefcfb91b01caf48522b38ea94e51685659a0ff516119c'


def once(source,before,after):
    assert source.count(before)==1,before
    return source.replace(before,after)


def render(custody,phases,pins,new_custody='custody-after-retained212.py'):
    """Use the returned custody body in both phases and configuration."""
    assert __debug__ and pins and set(pins)<={229,230}
    assert all(re.fullmatch('[a-f0-9]{64}',v) for v in pins.values())
    helper=f"""
def retained212_changes():
    import hashlib,runpy
    p=Path({str(OP)!r})
    assert p.resolve()==p and p.stat().st_uid==0 and not p.stat().st_mode&0o222
    assert hashlib.sha256(p.read_bytes()).hexdigest()=={SHA!r}
    adapter=runpy.run_path(str(p))['mapping']
    moves={{}};updates={{}}
    for epoch,digest in {pins!r}.items():
        receipt=dict(path=str(p.parent.parent/str(epoch)/'installed.json'),sha256=digest)
        fresh,rows=adapter(epoch,receipt)
        assert not set(moves).intersection(fresh)
        moves.update(fresh);updates[str(epoch)]=rows
    return moves,updates

"""
    custody=once(custody,'def mapping(ref,bound,registrations):',helper+'def mapping(ref,bound,registrations):')
    marker="    m,i=historical(ref,bound,original)"
    custody=once(custody,marker,marker+"""
    increments,evidence=retained212_changes()
    assert not set(m).intersection(increments)
    m.update(increments)
    for ep,refs in evidence.items():
        assert bound(refs[0])['registration']==registrations[ep]
""")
    if 230 in pins:
        custody=once(custody,"assert z['new_'+key]==y[key]==ref(y[key]['path'])",
            "assert z['new_'+key]==y[key] and remap(y[key],m)==ref(remap(y[key],m)['path'])")
        custody=once(custody,"assert bound(y['scope'])['roster_release']==y['release']",
            "assert bound(remap(y['scope'],m))['roster_release']==y['release']")
    custody=once(custody,'    return m,i','    i.update({e:items[0] for e,items in evidence.items()})\n    return m,i')
    before="    rt=V/'horizon230-99689371-retained-disk-dec12-v2';reg=ref(rt/'cadence-registration.json')"
    phases=once(phases,before,"    extra_custody=runpy.run_path(str(A/'v999-custody-root-v3.py'))\n"
                              "    extra_moves,extra_refs=extra_custody['retained212_changes']()\n"+before)
    if 229 in pins:
        phases=once(phases,";ins=ref(v/'installation.json')",";ins=extra_refs['229'][2]")
    if 230 in pins:
        phases=once(phases,"transition['installation']==ref(vv/'installation.json')",
                    "extra_custody['remap'](transition['installation'],extra_moves)==extra_refs['230'][2]")
    line='    for ep,r in inst.items():'
    phases=once(phases,line,'    for key,refs in extra_refs.items():\n        x["evidence_additions"][key].extend(refs)\n'+line)
    assert re.fullmatch('[a-zA-Z0-9_-]+[.]py',new_custody) and new_custody!='v999-custody-root-v3.py'
    assert phases.count('v999-custody-root-v3.py')==2
    phases=phases.replace('v999-custody-root-v3.py',new_custody)
    ast.parse(custody)
    ast.parse(phases)
    return custody,phases


def check():
    # Parse only data with the two original source hashes. The test pins can
    # never authorize execution and the in-memory results are discarded.
    def original(name,digest):
        raw=(A/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        return raw.decode()
    custody=original('v999-custody-root-v3.py','33ac4291fc1c79f9f9505390f6028c216262f42c2dae2226a482a75f00ede5b9')
    phases=original('run-v999-current-phases-v12.py','b0aee023499dc519a8fcff7c9e634c7c80dfcf091890cb12546000089e03d88f')
    for epochs in [(229,),(230,),(229,230)]:
        a,b=render(custody,phases,{e:'f'*64 for e in epochs})
        assert (";ins=extra_refs['229'][2]" in b)==(229 in epochs)
        assert ("bound(remap(y['scope'],m))" in a)==(230 in epochs)
        assert "bound(deny)" in b and "bound(failed)['full_poh']" in b
    print('Three reporting combinations parsed offline. No observations or writes.')


if __name__=='__main__':
    check()
