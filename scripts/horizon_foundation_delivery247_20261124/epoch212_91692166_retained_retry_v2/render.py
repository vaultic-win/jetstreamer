"""Add the second E212 startup and E264 dispatcher without replacing prior routes."""
from pathlib import Path
import json
import runpy

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'retry.py'))
PRIOR=runpy.run_path(str(R['PRIOR']/'render.py'))
DONOR,RESTORED_DONOR,SHA,once=(R[k] for k in ('DONOR','RESTORED_DONOR','sha','once'))
git,block=PRIOR['git'],PRIOR['block']
NR='tools/singleton211-launch/src/native262/foundation_roster'
CMP='tools/horizon266-overlap-compare/src/'
FLEET='jetstreamer-r2/src/fleet/focused_foundation.rs'
MODULES=(NR+'/retained212_91692166_v2.rs',CMP+'terminal/hourly212_91692166_v2.rs')


def render212(values,pins):
    def shift(s):return R['shift'](s,R['bind_docs'](pins))
    def duplicate(s,needle,suffix='',prefix='',transform=shift):
        return PRIOR['duplicate'](s,needle,suffix,transform,prefix)
    def dup_line(s,needle):
        old,=[line for line in s.splitlines(True) if needle in line]
        return once(s,old,old+shift(old))
    def extend(s,needle,count):
        assert s.count(needle)==count,(needle,count,s.count(needle))
        return s.replace(needle,needle+', '+shift(needle))
    def append_block(s,first,until):
        start=s.index(first);end=s.index(until,start+len(first))
        value=s[start:end]
        return once(s,value,value+'\n'+shift(value))

    def roster(s):
        s=dup_line(s,'mod retained212_91692166;')
        for key,count in [('UNIT',3),('GUARD',1)]:
            needle='retained212_91692166::'+key+']'
            assert s.count(needle)==count
            s=s.replace(needle,needle[:-1]+', '+shift(needle))
        start=s.index('        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91692166::UNIT => (')
        old=s[start:s.index('\n        ),',start)+len('\n        ),')]
        s=once(s,old,old+'\n'+shift(old))
        old='''        } else if spec.unit == retained212_91692166::UNIT {
            (retained212_91692166::TREE, retained212_91692166::SAMPLING)'''
        s=once(s,old,old+'\n'+shift(old))
        needle='| retained212_91692166::FLAG |'
        assert s.count(needle)==2
        s=s.replace(needle,needle+shift(needle)[1:])
        return dup_line(s,'Some(retained212_91692166::FLAG) =>')

    def focused(s):
        s=duplicate(s,'    FirstHourly {\n        replay: &RETAINED_91692166_212,',',')
        s=duplicate(s,'pub(super) const RETAINED_91692166_212: Focused = Focused {',';')
        s=dup_line(s,'    &RETAINED_91692166_212,')
        needle='retained212_91692166::UNIT]'
        assert s.count(needle)==4
        s=s.replace(needle,needle[:-1]+', '+shift(needle))
        return s.replace('''        if self.unit == retained212_91692166::UNIT {
            return retained212_91692166::preflight();
        }''','''        if self.unit == retained212_91692166::UNIT {
            return retained212_91692166::preflight();
        }
        if self.unit == retained212_91692166_v2::UNIT {
            return retained212_91692166_v2::preflight();
        }''').replace('''        if self.unit == retained212_91692166::UNIT {
            return retained212_91692166::live(n);
        }''','''        if self.unit == retained212_91692166::UNIT {
            return retained212_91692166::live(n);
        }
        if self.unit == retained212_91692166_v2::UNIT {
            return retained212_91692166_v2::live(n);
        }''')

    def handoff(s):
        s=duplicate(s,'    Scope {\n        state: "horizon212-91692166-retained-private-verification-v1",',',')
        test='    fn retained_212_91692166_verifier_prices_the_exact_chain()'
        old=block(s,test)
        # V2 is now registered. Require V1 and V2 separately and reject V3.
        changed=once(old,'worker.replace("v1.", "v2.")','worker.replace("v1.", "v3.")')
        new=once(shift(changed),'worker.replace("91692166", "91685157")','worker.replace("v2.", "v1.")')
        new=once(new,'worker.replace("v1.", "v3.")','worker.replace("v2.", "v3.")')
        s=once(s,old,changed+'\n    #[test]\n'+new)
        return runpy.run_path(str(R['DISPATCH']/'render.py'))['apply'](s)

    def fleet(s):
        lines=''.join(x for x in s.splitlines(True) if x.startswith('const RETAINED_91692166_212_'))
        assert len(lines.splitlines())==7
        s=once(s,lines,lines+shift(lines))
        s=duplicate(s,'    Scope {\n        epoch: 212, unit: RETAINED_91692166_212_UNIT,',',')
        for tail in ('ROOT','STATE'):
            s=dup_line(s,'RETAINED_91692166_212_UNIT => Some('+('(' if tail=='ROOT' else '')+'RETAINED_91692166_212_'+tail)
        for line in list(s.splitlines(True)):
            if 'RETAINED_91692166_212_UNIT' in line and 'contains(' in line:
                token=('super::' if 'super::RETAINED_91692166' in line else '')+'RETAINED_91692166_212_UNIT'
                s=once(s,line,extend(line,token,1))
        a=s.index('    let retained_91692166_profile = key == "profile"')
        old=s[a:s.index(';',a)+1]
        s=once(s,old,old+'\n'+shift(old))
        token='|| retained_91692166_profile ||'
        s=once(s,token,token+shift(token)[2:])
        s=duplicate(s,'mod retained_proof_91692166 {')
        s=dup_line(s,'let retained212_91692166 =')
        s=duplicate(s,'    if retained212_91692166 {')
        for marker in ('(212, &quote["focused_212_quote"]','let proof='):
            s=append_block(s,'    } else if retained212_91692166 {\n        '+marker,'\n    } else if ')
        # Keep the negative for the next unregistered generation.
        s=once(s,'            "horizon-qualify-212-91692166-retained-disk-v2.service',
               '            "horizon-qualify-212-91692166-retained-disk-v3.service')
        s=duplicate(s,'    fn retained212_91692166_limits_bootstrap_to_new_unit()',prefix='    #[test]\n')
        return duplicate(s,'    fn retained_212_91692166_binds_both_namespace_phases_and_prefix()',prefix='    #[test]\n    #[ignore="requires sealed E212 retry V2 fixtures"]\n')

    def main(s):
        lines=s.splitlines(True);out=[];n=0
        for i,line in enumerate(lines):
            out.append(line)
            if '[command' in line and '91692166' in line:
                assert lines[i-1].strip().startswith('#[cfg(')
                out.extend([lines[i-1],shift(line)]);n+=1
        assert n==6
        return ''.join(out)

    def terminal(s):
        s=dup_line(s,'pub(super) use hourly::retained212_91692166_poh;')
        return duplicate(s,'pub(crate) fn monitor_hourly212_91692166_retained_disk_terminal(')

    def hourly(s):
        old='#[path = "hourly212_91692166.rs"]\npub(crate) mod retained212_91692166_poh;'
        s=once(s,old,old+'\n'+shift(old))
        s=duplicate(s,'pub(super) const EPOCH212_91692166_RETAINED_DISK: Hourly = Hourly {',';')
        for line in list(s.splitlines(True)):
            if 'EPOCH212_91692166_RETAINED_DISK.unit' in line and 'contains(' in line:
                s=once(s,line,extend(line,'EPOCH212_91692166_RETAINED_DISK.unit',1))
        return duplicate(s,'    fn retained_212_91692166_requires_the_complete_extent_and_eight_checkpoints()',prefix='    #[test]\n')

    changes={NR+'.rs':roster, NR+'/focused.rs':focused, NR+'/verification_handoff.rs':handoff,
             FLEET:fleet, CMP+'main_retained230_next.rs':main,
             CMP+'terminal_retained230_next.rs':terminal, CMP+'terminal/hourly_retained230_next.rs':hourly}
    for name,fn in changes.items():
        assert git('show',DONOR+':'+name).decode()==values[name],name
        values[name]=fn(values[name])
    for name,template in zip(MODULES,('native.rs.in','collector.rs.in')):
        assert name not in values
        values[name]=shift((R['PRIOR']/template).read_text())
    return sorted(changes)


def render():
    values,prior=PRIOR['render']()
    basis=json.loads((HERE/'basis.json').read_bytes())
    changed=render212(values,basis['metadata_pins'])
    aliases={n:r['compiled_copy'] for n,r in prior['paths'].items()}
    aliases.update({name:name[:-3]+'_retained212_91692166_dec13_v2.rs' for name in changed})
    aliases.update({n:n for n in MODULES})
    paths={n:dict(compiled_copy=aliases[n],compiled_sha256=SHA(s.encode())) for n,s in values.items()}
    return values,dict(schema='foundation-212-91692166-production-overlay-v2',donor=DONOR,
      restored_donor=RESTORED_DONOR, paths=paths,
      retained_aliases={r['compiled_copy']:r['compiled_sha256'] for r in prior['paths'].values()},changed=changed,
      selectors=json.loads((HERE/'selectors.json').read_bytes()),compiled=False,admission_issued=False)
