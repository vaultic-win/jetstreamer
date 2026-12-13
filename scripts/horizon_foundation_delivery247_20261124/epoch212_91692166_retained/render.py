"""Additive E212 production overlay over the E264/E253 joint generation.
Only local source bytes are read. No fits, locks, services or publication.
"""
from pathlib import Path
import hashlib,json,re,runpy,subprocess
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
DONOR='14a09b4da38fbcfcb41b207c401e09756ddd914a'
RESTORED_DONOR='90a224a26295b601eac539326500838a7d9b54b1'
PREFIX='scripts/horizon_foundation_delivery247_20261124/'
PRIOR=runpy.run_path(str(HERE.with_name('epoch264_114156709_after253_dispatch_v1')/'render.py'))
BASIS=json.loads((HERE/'basis.json').read_text())
PROFILE=BASIS['documents']['profile.json']
PINS=BASIS['metadata_pins']
SHA=lambda b:hashlib.sha256(b).hexdigest()
def git(*args):return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(REPO),'-C',str(REPO),*args],timeout=60)
def once(s,old,new):
 assert s.count(old)==1,(old,s.count(old))
 return s.replace(old,new)
def shift(s):
 d={'91685157':'91692166','91_685_157':'91_692_166','retained-disk-dec12-v1':'retained-disk-dec13-v1','workerless-joint-dec12-v1':'workerless-joint-dec13-v1',
 '489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40':PINS['profile.json'],
 '13de8a6e226fd44e356589c4880050cebc51ea7a0e12f04db371ad659edcb27d':PINS['preflight.json'],
 '5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS':PROFILE['expected_terminal_blockhash'],
 'GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG':PROFILE['expected_terminal_accounts_hash']}
 return re.sub('|'.join(map(re.escape,d)),lambda m:d[m[0]],s)
def span(s,needle,suffix=''):
 assert s.count(needle)==1,(needle,s.count(needle))
 a=s.index(needle);start=s.index('{',a)
 masked=re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/',lambda m:' '*len(m[0]),s)
 n=0
 for z in range(start,len(s)):
  n += (masked[z]=='{')-(masked[z]=='}')
  if not n:
   end=z+1
   assert s[end:end+len(suffix)]==suffix,(needle,suffix,s[end:end+10])
   return a,end+len(suffix)
 raise AssertionError(needle)
def block(s,needle,suffix=''):
 a,z=span(s,needle,suffix);return s[a:z]
def duplicate(s,needle,suffix='',transform=shift,prefix=''):
 a,z=span(s,needle,suffix);return s[:z]+'\n'+prefix+transform(s[a:z])+s[z:]
def dup_line(s,needle):
 lines=[line for line in s.splitlines(True) if needle in line];assert len(lines)==1,(needle,len(lines))
 return once(s,lines[0],lines[0]+shift(lines[0]))

def roster(s):
 s=once(s,'mod retained212_91685157;','mod retained212_91685157;\nmod retained212_91692166;')
 s=s.replace('retained212_91685157::UNIT]','retained212_91685157::UNIT, retained212_91692166::UNIT]')
 s=s.replace('retained212_91685157::GUARD]','retained212_91685157::GUARD, retained212_91692166::GUARD]')
 old='''        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91685157::UNIT => (
            retained212_91685157::TREE + retained212_91685157::SAMPLING + disk230::RECEIPTS,
            retained212_91685157::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),'''
 s=once(s,old,old+'\n'+shift(old))
 old='''        } else if spec.unit == retained212_91685157::UNIT {
            (retained212_91685157::TREE, retained212_91685157::SAMPLING)'''
 s=once(s,old,old+'\n'+shift(old))
 s=s.replace('| retained212_91685157::FLAG |','| retained212_91685157::FLAG | retained212_91692166::FLAG |')
 return dup_line(s,'Some(retained212_91685157::FLAG) =>')

def focused(s):
 s=duplicate(s,'    FirstHourly {\n        replay: &RETAINED_91685157_212,',',')
 s=duplicate(s,'pub(super) const RETAINED_91685157_212: Focused = Focused {',';')
 s=once(s,'    &RETAINED_91685157_212,','    &RETAINED_91685157_212,\n    &RETAINED_91692166_212,')
 s=s.replace('retained212_91685157::UNIT]','retained212_91685157::UNIT, retained212_91692166::UNIT]')
 for command in ('preflight()','live(n)'):
  old='        if self.unit == retained212_91685157::UNIT {\n            return retained212_91685157::'+command+';\n        }'
  s=once(s,old,old+'\n'+shift(old))
 return s

def handoff(s):
 s=duplicate(s,'    Scope {\n        state: "horizon212-91685157-retained-private-verification-v1",',',')
 s=duplicate(s,'    fn retained_212_91685157_verifier_prices_the_exact_chain()',transform=lambda x:shift(x).replace('"91677935"','"91685157"').replace('timeout=4500','timeout=5400').replace('RuntimeMaxSec=8100','RuntimeMaxSec=9000'),prefix='    #[test]\n')
 return runpy.run_path(str(HERE.with_name('epoch264_114156709_after212_dispatch_v1')/'render.py'))['apply'](s)

def fleet(s):
 lines=''.join(x for x in s.splitlines(True) if x.startswith('const RETAINED_91685157_212_'));assert len(lines.splitlines())==7
 s=once(s,lines,lines+shift(lines))
 s=duplicate(s,'    Scope {\n        epoch: 212, unit: RETAINED_91685157_212_UNIT,',',')
 # Add exact new entry to root/ext4/state branches without changing existing arms.
 for token in ('UNIT => Some((RETAINED_91685157_212_ROOT','UNIT => Some(RETAINED_91685157_212_STATE'):
  s=dup_line(s,'RETAINED_91685157_212_'+token)
 # Root case may use a direct expression rather than the same tuple.
 for line in list(s.splitlines(True)):
  if 'RETAINED_91685157_212_UNIT' in line and ('contains(' in line):
   assert 'RETAINED_91692166_212_UNIT' not in line
   s=once(s,line,line.replace('RETAINED_91685157_212_UNIT','RETAINED_91685157_212_UNIT, '+('super::' if 'super::RETAINED_91685157_212_UNIT' in line else '')+'RETAINED_91692166_212_UNIT'))
 old='''    let retained_91685157_profile = key == "profile"
        && registration["unit"] == RETAINED_91685157_212_UNIT
        && bound.path == Path::new(RETAINED_91685157_212_PROFILE)
        && bound.sha256 == RETAINED_91685157_212_PROFILE_SHA
        && meta.mode() & 0o777 == 0o444
        && meta.gid() == 0;'''
 s=once(s,old,old+'\n'+shift(old))
 s=once(s,'|| retained_91685157_profile ||','|| retained_91685157_profile || retained_91692166_profile ||')
 s=duplicate(s,'mod retained_proof_91685157 {')
 s=dup_line(s,'let retained212_91685157 =')
 s=duplicate(s,'    if retained212_91685157 {')
 old='''    } else if retained212_91685157 {
        (212, &quote["focused_212_quote"], RETAINED_91685157_212_CAP, 24, 25, "retained-disk")'''
 s=once(s,old,old+'\n'+shift(old))
 a=s.index('    } else if retained212_91685157 {\n        let proof=');z=s.index('\n    } else if ',a+10);old=s[a:z];s=once(s,old,old+'\n'+shift(old))
 s=duplicate(s,'    fn retained212_91685157_limits_bootstrap_to_new_unit()',prefix='    #[test]\n',transform=lambda x:shift(x))
 s=duplicate(s,'    fn retained_212_91685157_binds_both_namespace_phases_and_prefix()',prefix='    #[test]\n    #[ignore="requires exact sealed E212 91692166 inputs"]\n')
 return s

def main_collector(s):
 lines=s.splitlines(True);out=[];n=0
 for i,line in enumerate(lines):
  out.append(line)
  if '[command' in line and '91685157' in line:
   assert lines[i-1].strip().startswith('#[cfg('),lines[i-1]
   out.extend([lines[i-1],shift(line)]);n+=1
 assert n==6,n
 return ''.join(out)

def terminal(s):
 s=dup_line(s,'pub(super) use hourly::retained212_91685157_poh;')
 return duplicate(s,'pub(crate) fn monitor_hourly212_91685157_retained_disk_terminal(')

def hourly(s):
 old='#[path = "hourly212_91685157.rs"]\npub(crate) mod retained212_91685157_poh;'
 s=once(s,old,old+'\n'+shift(old))
 old=block(s,'pub(super) const EPOCH212_91685157_RETAINED_DISK: Hourly = Hourly {',';');new=shift(old)
 cp=PROFILE['checkpoint_obligations']['91685157']
 message='historical checkpoint slot=91685157 bank_hash={bank_hash} accounts_hash={accounts_hash} last_blockhash={last_blockhash} capitalization={capitalization} transactions={transaction_count} tick_height={tick_height} complete=true writes={write_count} next_write_version={next_write_version}'.format(**cp)
 a=new.index('    intermediate: &[');z=new.index('\n    ],',a)+len('\n    ],')
 new=new[:a]+'    intermediate: &[\n'+''.join(f'        EPOCH212_91685157_RETAINED_DISK.intermediate[{i}],\n' for i in range(6))+f'        (91_685_157, "{message}"),\n    ],'+new[z:]
 s=once(s,old,old+'\n'+new)
 for line in list(s.splitlines(True)):
  if 'EPOCH212_91685157_RETAINED_DISK.unit' in line and 'contains(' in line:
   s=once(s,line,line.replace('EPOCH212_91685157_RETAINED_DISK.unit','EPOCH212_91685157_RETAINED_DISK.unit, EPOCH212_91692166_RETAINED_DISK.unit'))
 old=block(s,'    fn retained_212_91685157_requires_the_complete_extent_and_eight_checkpoints()')
 new=shift(old).replace('49_616','56_625').replace('scope.intermediate.len(), 6','scope.intermediate.len(), 7').replace('&scope.intermediate[..5], EPOCH212_91677935_RETAINED_DISK.intermediate','&scope.intermediate[..6], EPOCH212_91685157_RETAINED_DISK.intermediate').replace('scope.intermediate[5]','scope.intermediate[6]').replace('91_677_935','91_685_157').replace('92118811955','92134885252')
 new=new.replace('epoch212_91692166_source/source-prospect.json','epoch212_91692166_retained/basis.json').replace('example["obligations"]','example["documents"]["profile.json"]["checkpoint_obligations"]')
 return once(s,old,old+'\n    #[test]\n'+new)

def render():
 values,prior=PRIOR['render']()
 changes={
 'tools/singleton211-launch/src/native262/foundation_roster.rs':roster,
 'tools/singleton211-launch/src/native262/foundation_roster/focused.rs':focused,
 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs':handoff,
 'jetstreamer-r2/src/fleet/focused_foundation.rs':fleet,
 'tools/horizon266-overlap-compare/src/main_retained230_next.rs':main_collector,
 'tools/horizon266-overlap-compare/src/terminal_retained230_next.rs':terminal,
 'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs':hourly}
 aliases={n:r['compiled_copy'] for n,r in prior['paths'].items()}
 for name,fn in changes.items():
  assert git('show',DONOR+':'+name).decode()==values[name],name
  values[name]=fn(values[name]);aliases[name]=name[:-3]+'_retained212_91692166_dec13_v1.rs'
 for name,template in [('tools/singleton211-launch/src/native262/foundation_roster/retained212_91692166.rs','native.rs.in'),('tools/horizon266-overlap-compare/src/terminal/hourly212_91692166.rs','collector.rs.in')]:
  values[name]=(HERE/template).read_text();aliases[name]=name
 return values,dict(schema='foundation-212-91692166-production-overlay-v1',donor=DONOR,restored_donor=RESTORED_DONOR,
  paths={name:dict(compiled_copy=aliases[name],compiled_sha256=SHA(text.encode())) for name,text in values.items()},
  retained_aliases={r['compiled_copy']:r['compiled_sha256'] for r in prior['paths'].values()},changed=sorted(changes),
  selectors=json.loads((HERE/'selectors.json').read_text()),compiled=False,admission_issued=False)

def source(base,private,restored,tip):
    for revision in (base,private,restored,tip):assert re.fullmatch('[0-9a-f]{40}',revision)
    for a,b in ((RESTORED_DONOR,base),(base,private),(private,restored),(restored,tip)):
        git('merge-base','--is-ancestor',a,b)
    assert git('show','-s','--format=%P',private).decode().strip()==base
    assert git('show','-s','--format=%P',restored).decode().strip()==private
    values,overlay=render()
    policy=json.loads((HERE/'source-policy.json').read_text())
    assert policy['paths']==overlay['paths']
    for name,text in values.items():
        data=text.encode();alias=overlay['paths'][name]['compiled_copy']
        assert git('show',private+':'+name)==data,name
        for revision in (base,restored,tip):assert git('show',revision+':'+alias)==data,alias
        if alias!=name:
            for revision in (restored,tip):assert git('show',revision+':'+name)==git('show',base+':'+name),name
    for name,digest in policy['retained'].items():
        for revision in (base,restored,tip):assert SHA(git('show',revision+':'+name))==digest,name
    assert not git('diff','--name-only',base,restored)
    return dict(overlay,base=base,private=private,restored=restored,checked_tip=tip,
                retained=policy['retained'],metadata_pins=PINS,publication_authorized=False)
