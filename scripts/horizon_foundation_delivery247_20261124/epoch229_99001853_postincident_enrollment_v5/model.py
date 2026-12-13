"""Pure additive transforms for the exact 809e32b37 E231 over c876f6fbe E227 donor."""
from pathlib import Path
import ast
import json
import re
import runpy

if not __debug__: raise RuntimeError('assertions required')
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'preflight.py'))
E=runpy.run_path(str(HERE.with_name('epoch231_99958116_enrollment_dec13')/'render.py'))
K=E['K']
TREE=P['TREE']
SHA=P['SHA']
S=P['S']
PRIOR='65fb085f2bc9eae936fa420fc0b9d6be322392e548bdc3c151d4de870bc64e2f'
PROFILE='19c7f6f5d6b8cab3aecf8ec1f3e3910b1d0789d9addd7fbabdb41d5afcae86c1'
PREFLIGHT='4e8dc9038c1e041eb8747d8d68f5a86b9ad956069ac736a76e7c7ce6b330aff4'
PIN=json.loads((HERE/'donor-inputs.json').read_bytes())
ACTIVE=('ro','fo','di','ve','me','te','ho','fl')
ADDITIONAL=('old','st','po','ca','sr','vv')
D={k:r['path'] for k,r in PIN.items()}
N={k:D[k].removesuffix('.rs')+'_v5.rs' for k in ADDITIONAL if k!='vv'}
N['vv']=str(HERE.relative_to(TREE)/'verify_private.py')


def inputs():
    original,basis=E['render'](PRIOR)
    assert basis['expected_counts']=={'native':[383,328],'collector':[176,423],'fleet':[752,88]}
    assert basis['expected_unique_compiled']==940 and basis['expected_unique_published']==1054
    assert not set(N.values()) & original.keys()
    sources={}
    for k,path in D.items():
        src=original[path] if k in ACTIVE else (TREE/path).read_text()
        assert SHA(src.encode())==PIN[k]['sha256'],path
        sources[k]=src
    for name,digest in (('profile',PROFILE),('preflight',PREFLIGHT)):
        assert SHA((HERE/(name+'-contract.json')).read_bytes())==digest
    return original,basis,sources


def once(text,before,after,count=1):
    assert text.count(before)==count,(before,text.count(before),count)
    return text.replace(before,after)


def retry(text):
    """Change only this attempt's names. Retain source, evidence and binary lineage."""
    pairs=[
      (P['V1_PROFILE'],PROFILE),(P['V1_PROOF'],PREFLIGHT),
      ('epoch229_99001853_retained/verify_private.py',HERE.name+'/verify_private.py'),
      ('RETAINED_99001853_DISK_229','POSTINCIDENT_99001853_DISK_229'),
      ('EPOCH229_99001853_RETAINED_DISK','EPOCH229_99001853_POSTINCIDENT_DISK'),
      ('RETAINED_99001853_229_','POSTINCIDENT_99001853_229_'),
      ('RETAINED229_99001853_SHARED','POSTINCIDENT229_99001853_SHARED'),
      ('retained99001853_','postincident99001853_'),
      ('retained_229_99001853_production','postincident_229_99001853_production'),
      ('monitor_hourly229_99001853_retained_disk_terminal','monitor_hourly229_99001853_postincident_disk_terminal'),
      ('compare_99001853_229_prefix','compare_99001853_229_v5_prefix'),
      ('epoch229-private-99001853-retained-disk-window','epoch229-private-99001853-postincident-disk-window'),
      ('--retained229-99001853-disk-quote','--retained229-99001853-v5-disk-quote'),
      ('monitor-hourly229-99001853-retained-disk-terminal','monitor-hourly229-99001853-retained-v5-disk-terminal'),
      ('retained229-99001853-poh-','retained229-99001853-v5-poh-'),
      ('compare-retained229-99001853-retained-strict-prefix','compare-retained229-99001853-v5-retained-strict-prefix'),
      ('foundation-epoch229-retained-99001853-verification-release-v1','foundation-epoch229-retained-99001853-verification-release-v5'),
      ('foundation-epoch229-99001853-private-verification-scope-v1','foundation-epoch229-99001853-private-verification-scope-v5'),
    ]
    pairs.extend((name,name+'_v5') for name in (
        'retained229_99001853','strict229_99001853','hourly229_99001853_retained',
        'hourly229_99001853_causal','causal229_99001853_poh'))
    for key in ('disk','disk-terminal','disk-protective','disk-pid1-exit','disk-roster',
                'disk-preflight','disk-runtime-profile','private-verification','evidence',
                'verification-dispatch','verification-collect','independent-private-poh',
                'strict-prefix','strict-prefix-plan','strict-prefix-completion'):
        name='99001853-retained-'+key+'-'
        pairs.append((name+'v1',name+'v5'))
    for before,after in pairs:
        text=text.replace(before,after)
    return text


class Edit:
    """Line coordinates apply only after a full donor SHA match in inputs()."""
    def __init__(self,src):
        self.src=src.splitlines(keepends=True)
        self.edits={}
    def select(self,start,end):
        assert 0<start<=end<=len(self.src)
        return ''.join(self.src[start-1:end])
    def change(self,start,end,transform):
        old=self.select(start,end)
        new=transform(old)
        assert old!=new,(start,old[:130])
        assert not self.edits.keys() & set(range(start,end+1))
        self.edits.update({line:'' for line in range(start,end+1)})
        self.edits[start]=new
    def copy(self,start,end=None,transform=retry):
        def extend(s):
            val=transform(s)
            assert val!=s,(start,s)
            return s+val
        self.change(start,end or start,extend)
    def line(self,index,before,after,n=1):
        self.change(index,index,lambda s:once(s,before,after,n))
    def add(self,index,token,sep=', '):
        self.line(index,token,token+sep+retry(token))
    def finish(self):
        return ''.join(self.edits.get(i,line) for i,line in enumerate(self.src,1))


def native(s):
    out={}
    e=Edit(s['ro'])
    for first,last in ((14,14),(133,133),(2263,2298),(2676,2676),(3771,3773),(6040,6043),
                       (7450,7451),(7960,7960)):
        e.copy(first,last)
    e.add(2792,'retained229_99001853::GUARD')
    e.add(7375,'retained229_99001853::UNIT')
    for i in (7744,7800):e.add(i,'retained229_99001853::FLAG',' | ')
    e.change(2955,2961,lambda old:old+'''    let expected = if guard == retained229_99001853_v5::GUARD {
        retained229_99001853_v5::guard_command(&sample, &plan, &guard_pin)?
    } else { expected };
''')
    out['ro']=e.finish()
    e=Edit(s['fo'])
    for first,last in ((736,741),(2109,2115),(3607,3607),(5264,5274),(8982,8984),(9785,9787)):
        e.copy(first,last)
    for first,key in ((4822,'pid1-exit'),(4906,'terminal')):
        e.copy(first,first+1,lambda s:once(retry(s),key+'-v1',key+'-v5'))
    for i in (4759,5100,6847):e.add(i,'retained229_99001853::UNIT')
    out['fo']=e.finish()
    e=Edit(s['di'])
    e.change(359,359,lambda old:'''    let guard=if scope.unit==retained229_99001853_v5::UNIT {
        let value=active.json()?;
        let id=text(&value,"guard_invocation_id")?;
        ensure!(hex(id,32) && active.path==state.join(format!("guard-receipts/sample-{id}.json")),
            "V5 guard evidence path changed");
        value
    } else { active.sealed()? };
''')
    e.line(430,'scope.root','(if scope.unit == retained229_99001853_v5::UNIT { retained229_99001853_v5::VISIBLE } else { scope.root })')
    e.change(479,479,lambda old:'''    if scope.unit == retained229_99001853_v5::UNIT {
        retained229_99001853_v5::live_startup(&launch, &startup, &profile, invocation, pid, mount_ns)?;
    }
'''+old)
    out['di']=e.finish()
    e=Edit(s['ve'])
    e.copy(295,309)
    e.copy(2958,2974)
    out['ve']=e.finish()
    out['st']=once(retry(s['st']),'format!("dispatch-release-{}.json",release.sha256)','"release.json"')
    x=s['old']
    x=retry(x[:x.index('pub(super) fn preflight()')])+(HERE/'admission.rs.in').read_text()+retry(x[x.index('pub(super) fn live('):])
    x=once(x,'format!("{ROOT}/ledger/historical-worker")','format!("{VISIBLE}/ledger/historical-worker")',2)
    out['old']=x
    return out


def collector(s):
    out={}
    e=Edit(s['me'])
    for start,end in ((702,702),(714,714),(726,726),(991,991),(1004,1006)):
        e.copy(start,end)
    out['me']=e.finish()
    e=Edit(s['te'])
    for start,end in ((16,17),(2058,2060),(2078,2078)):
        e.copy(start,end)
    out['te']=e.finish()
    e=Edit(s['ho'])
    for start,end in ((18,19),(26,27),(1912,1944),(3505,3507),(5620,5623)):
        e.copy(start,end)
    for i in (3228,3413,4468):
        e.add(i,'EPOCH229_99001853_RETAINED_DISK.unit')
    e.line(3051,'"admission.json"',
           'if scope.unit == EPOCH229_99001853_POSTINCIDENT_DISK.unit {"focused-admission.json"} else {"admission.json"}')
    e.line(3086,'scope.root','(if scope.unit == EPOCH229_99001853_POSTINCIDENT_DISK.unit { EPOCH229_99001853_RETAINED_DISK.root } else { scope.root })')
    e.change(3251,3251,lambda old:old+'''        if scope.unit==EPOCH229_99001853_POSTINCIDENT_DISK.unit {
            let scope_ref:Reference=serde_json::from_value(row["runner_plan"].clone())?;
            let s=scope_ref.read()?;
            let attempt_ref:Reference=serde_json::from_value(startup["attempt"].clone())?;
            let attempt=attempt_ref.read()?;
            let guard_token:Reference=serde_json::from_value(startup["guard_admission"].clone())?;
            let accepted=guard_token.read()?;
            let first:Reference=serde_json::from_value(accepted["alias"].clone())?;
            let alias=first.read()?;
            ensure!(scope_ref.path==state.join("scope.json") && startup["scope"]==row["runner_plan"]
                && s["phase"]=="production" && s["runtime_profile"]==row["profile"]
                && s["release"]==row["release"] && s["argv"]==profile["argv"]
                && s["replay_admitted"]==true && s["parent_rehearsal"]==profile["parent_rehearsal"]
                && s["host_identity"]==alias["view"]["host_identity"]
                && alias["view"]["root"]["target"]==plan["worker_root"]
                && alias["view"]["root"]["root"]==scope.root
                && alias["invocation"]==held["guard_invocation_id"]
                && alias["scope_sha256"]==scope_ref.sha256
                && guard_token.path==state.join("guard-admission.json")
                && accepted["timer"]["InvocationID"]==token["guard_timer_invocation"]
                && accepted["sample"]["sha256"]==held_ref.sha256 && accepted["plan"]==row["guard_plan"]
                && accepted["admission"]==startup["cold_admission"] && accepted["admission"]==s["admission"]
                && attempt_ref.path==state.join("attempt-attested.json")
                && attempt["invocation"]==invocation && attempt["pid"]==row["main_pid"]
                && attempt["ticks"]==row["process_start_ticks"] && attempt["argv"]==profile["argv"]
                && attempt["scope_sha256"]==scope_ref.sha256 && attempt["release"]==startup["guard_admission"],
                "V5 alias, production decision or invocation differs");
        }
''')
    out['ho']=e.finish()
    out['sr']=retry(s['sr'])
    out['po']=retry(s['po'])
    # A journal worker executable remains in the parent's namespace. Only
    # settled traces and the host archive move to the new physical root.
    e=Edit(s['ca'])
    e.copy(6,7,lambda old:old.replace('const ROOT:','const VISIBLE:'))
    e.change(423,423,lambda old:once(old,'{ROOT}/scratch','{VISIBLE}/scratch'))
    text=retry(e.finish())
    oldpath=str(P['VISIBLE'])
    newpath=str(P['HOST'])
    text=once(text,'const VISIBLE: &str =\n    "'+newpath,'const VISIBLE: &str =\n    "'+oldpath)
    out['ca']=once(text,newpath+'/scratch/.historical-runtime/',oldpath+'/scratch/.historical-runtime/')
    return out


def fleet(s):
    e=Edit(s['fl'])
    unit='RETAINED_99001853_229_UNIT'
    for first,last in ((439,445),(3130,3133),(3214,3215),(3648,3653),(4170,4170),(7067,7067),
                       (7207,7229),(8217,8221),(10545,10558),(11189,11196)):
        e.copy(first,last)
    e.copy(3428,transform=lambda old:once(retry(old),'POSTINCIDENT_99001853_229_ROOT','RETAINED_99001853_229_ROOT'))
    for i in (4217,8353):e.add(i,unit)
    e.add(6940,unit,' | ')
    # Preserve all old readers. Only these exact new, non-secret group-readable
    # receipts and paths are admitted along with the original private members.
    e.copy(3595,3605,lambda old:retry(old).removesuffix('];\n')+'''    ("previous_runtime", RETAINED_99001853_229_PROFILE, RETAINED_99001853_229_PROFILE_SHA, 0o444, 0),
    ("parent_rehearsal","/var/lib/jetstreamer/horizon229-99001853-parent-rehearsal-dec13-v5/verified-drain.json",
     "72fe87e62f71f024260a3975f8c1a6c4b2a484ff7b8848cd58563751671aa2d9",0o440,1000),
];
''')
    e.change(4171,4171,lambda old:'''                || (key=="guard_plan" && registration["unit"]==POSTINCIDENT_99001853_229_UNIT
                    && registration["profile"]["sha256"]==POSTINCIDENT_99001853_229_PROFILE_SHA
                    && bound.path==Path::new(POSTINCIDENT_99001853_229_PROFILE).with_file_name("guard-plan.json")
                    && meta.mode() & 0o7777==0o440 && meta.gid()==1000)
'''+old)
    e.line(4206,'launch["run_root"]','(if claim.unit==POSTINCIDENT_99001853_229_UNIT {json!(RETAINED_99001853_229_ROOT)} else {launch["run_root"].clone()})')
    def profile(block):
        body=once(retry(block),'{POSTINCIDENT_99001853_229_ROOT}/ledger/','{RETAINED_99001853_229_ROOT}/ledger/')
        return once(body,'&& profile["epoch"] == 229','''&& profile["epoch"] == 229
            && profile["compiled_run_root"] == RETAINED_99001853_229_ROOT
            && profile["guard_alias_required"] == true && profile["identity_translation_allowed"] == false
            && profile["previous_verified_drain"]["sha256"] == "a3c09166343b16e7abda188720b8fc2d3c86f8c21be56c20526fa6200baacde8"
            && profile["parent_rehearsal"]["sha256"] == "72fe87e62f71f024260a3975f8c1a6c4b2a484ff7b8848cd58563751671aa2d9"''')
    e.copy(5090,5135,profile)
    e.change(6306,6306,lambda old:old+(HERE/'fleet_evidence.rs.in').read_text())
    name='retained99001853_causal229'
    e.add(7069,name,' || ')
    e.copy(7077,transform=lambda old:retry(old).replace('profile)?; }','profile)?; check_v5_startup(launch,profile,&startup)?; }'))
    e.line(7085,'if '+name,'if '+retry(name)+' { POSTINCIDENT_99001853_229_CAP } else if '+name)
    e.line(7086,name,name+' || '+retry(name),3)
    e.line(8000,'if recorder {','''if postincident99001853_causal229 {
        ("foundation-epoch229-99001853-retained-disk-runtime-profile-v5".to_owned(),
         "foundation-epoch229-focused-admission-v1".to_owned(),
         "foundation-epoch229-99001853-disk-guard-release-fit-v1".to_owned())
    } else if recorder {''')
    e.line(8029,'format!("foundation-epoch{epoch}-{last}-{suffix}-roster-v1")',
           '(if postincident99001853_causal229 {"foundation-epoch229-99001853-retained-disk-roster-v5".to_owned()} else {format!("foundation-epoch{epoch}-{last}-{suffix}-roster-v1")})')
    e.line(8299,'if claim.unit == RETAINED_99958116_RETRY_231.unit {',
           '''if claim.unit == POSTINCIDENT_99001853_229_UNIT {
        check_v5_producer_command(&launch,&profile,&fs::read(format!("/proc/{pid}/cmdline"))?)?
    } else if claim.unit == RETAINED_99958116_RETRY_231.unit {''')
    def negatives(block):
        p=json.loads((HERE/'profile-contract.json').read_text())
        keys=set(json.loads(block[block.index('{',block.index('json!(')):block.index(');',block.index('json!('))].replace('u64','')))
        keys.update(('compiled_run_root','guard_alias_required','identity_translation_allowed','previous_verified_drain','parent_rehearsal'))
        literal=json.dumps({k:p[k] for k in sorted(keys)},indent=4,sort_keys=True)
        tests=retry(block[:block.index('json!(')])+'serde_json::from_str::<Value>(r#"'+literal+'"#'+retry(block[block.index(');',block.index('json!(')):])
        tests=once(tests,'"#);','"#).unwrap();')
        return once(tests,'for (pointer, value) in [','''for (pointer, value) in [
            ("/compiled_run_root",json!(POSTINCIDENT_99001853_229_ROOT)),
            ("/guard_alias_required",json!(false)),
            ("/identity_translation_allowed",json!(true)),
            ("/parent_rehearsal/sha256",json!("0".repeat(64))),''')
    e.copy(11019,11155,negatives)
    e.change(11197,11197,lambda old:old+(HERE/'fleet_tests.rs.in').read_text())
    return dict(fl=e.finish())
