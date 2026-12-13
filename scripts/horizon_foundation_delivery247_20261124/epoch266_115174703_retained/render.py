"""Apply the E266 additions to an authenticated private E212 v2 source map."""
from pathlib import Path
import hashlib,json,re,subprocess,runpy
HERE=Path(__file__).resolve().parent
DONOR='179b28a3591c21442e273c7aae15e14e0b5d82cb'
CORRECTED_FLEET='f5f2aeae7646c3d039f0957330253f5f287e7519'
CORRECTED_FLEET_SHA='876a6cf58fc4326e2bbbb6218c7edd28f8774967b404b116870d281a78134ecb'
TEMPLATE=HERE.with_name('epoch212_91692166_retained')
PRIOR=runpy.run_path(str(TEMPLATE/'render.py'))
NR='tools/singleton211-launch/src/native262/foundation_roster'
CMP='tools/horizon266-overlap-compare/src/'
FLEET='jetstreamer-r2/src/fleet/focused_foundation.rs'
MODULES=(NR+'/retained266_115174703.rs',CMP+'terminal/hourly266_115174703.rs')
git,once,block=map(PRIOR.__getitem__,('git','once','block'))
G=HERE.with_name('epoch266_115167580_retained')
B=HERE
d=json.loads((G/'profile-digests.json').read_bytes())

prev=json.loads((G/'production-contract.json').read_bytes())
cur=json.loads((B/'production-contract.json').read_bytes())
pin=json.loads((B/'profile-digests.json').read_bytes())
def shift(text):
 x={'115167580-retained-disk-dec12-v1':'115174703-retained-disk-dec13-v1',
 '115167580-retained-workerless-dec12-v1':'115174703-retained-workerless-dec13-v1',
 '115167580-retained-worker-eof-dec12-v1':'115174703-retained-worker-eof-dec13-v1',
 '115167580-retained-source-build-dec12-v1':'115174703-retained-source-build-dec13-v3',
 '115167580':'115174703','115161723':'115167580','115_167_580':'115_174_703','115_161_723':'115_167_580',
 '115161724':'115167581','115167579':'115174702','115167578':'115174701',
 'DyJyZj7q3YuLqraE5xdh1gnWizo5CdHZEndkVmUN7EZX':'FYcz7Wb7zSGShB4uQj7Gg7SrqC4UjKBomA2Vksq2kTz9',
 '188292340613':'188318781042','188269652132':'188292340613','188_292_340_613':'188_318_781_042','188_269_652_132':'188_292_340_613',
 '188292340614':'188318781043','1558':'1611',
 '208 << 30':'272 << 30','192 << 30':'224 << 30','208_u64 << 30':'272_u64 << 30','192_u64 << 30':'224_u64 << 30',
 '160_u64 << 30':'208_u64 << 30',
 '209_916_526_592_u64':format((227<<30)+(512<<20),'_')+'_u64',
 '158_376_919_040_u64':'209_916_526_592_u64',
 **{d[k]:v for k,v in pin.items()},
 **{prev[k]['sha256']:cur[k]['sha256'] for k in ('source','source_acceptance','negative','positive')},
 **{prev['closed_predecessor'][k]['sha256']:cur['closed_predecessor'][k]['sha256'] for k in ('terminal','full_poh','completion','drain','strict_overlap')},
 **{prev[k]:cur[k] for k in ('terminal_accounts_hash','terminal_blockhash')}}
 for old,new in ((33847,40970),(27600,34000),(6247,6970),(27990,33847),(22400,27600),(5590,6247),(21683,27990),(17200,22400),(4483,5590),(5857,7123),(5200,6400)):
  for fmt in ('','_',','):x[format(old,fmt)]=format(new,fmt)
 # Preserve literal hashes and common identifiers containing decimal strings.
 pattern='|'.join([*map(re.escape,sorted(x,key=len,reverse=True)),r'[A-Za-z0-9]{28,}'])
 return re.sub(pattern,lambda m:x.get(m[0],m[0]),text)

def duplicate(s,needle,suffix='',prefix='',transform=shift):
 return PRIOR['duplicate'](s,needle,suffix,transform,prefix)

def add(s,old,transform=shift):
 return once(s,old,old+'\n'+transform(old))

def dup_line(s,needle):
 old,=[line for line in s.splitlines() if needle in line]
 return add(s,old)

def include(s,needle,count,sep=', '):
 assert s.count(needle)==count,(needle,s.count(needle))
 return s.replace(needle,needle+sep+shift(needle))

def test(s,start,ignored=False,transform=shift):
 prefix='    #[test]\n'
 if ignored:prefix+='    #[ignore="requires the sealed 115174703 profile and its authentic predecessor"]\n'
 return duplicate(s,'    fn '+start,prefix=prefix,transform=transform)

def roster(s):
 old='''#[path = "foundation_roster/retained266_115167580.rs"]
mod retained266_115167580;
#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/contract.rs"]
mod contract266_115167580;'''
 s=add(s,old)
 s=dup_line(s,'retained266_115167580::UNIT => Some(')
 s=dup_line(s,'        retained266_115167580::UNIT,')
 for field in ('GUARD','UNIT'):
  s=include(s,'retained266_115167580::'+field+', ',1,sep='')
 old='''        Some(Quote::Focused(spec, _)) if spec.unit == retained266_115167580::UNIT => (
            retained266_115167580::TREE + retained266_115167580::SAMPLING + disk266::RECEIPTS,
            retained266_115167580::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),'''
 s=add(s,old)
 s=add(s,'''        } else if spec.unit == retained266_115167580::UNIT {
            (retained266_115167580::TREE, retained266_115167580::SAMPLING)''')
 s=include(s,'| retained266_115167580::FLAG ',2,sep='')
 s=dup_line(s,'Some(retained266_115167580::FLAG) =>')
 return test(s,'retained_266_115167580_production_cpu_quote_and_guard_route_are_exact()')

def disk(s):
 s=add(s,'''    } else if scope.unit == retained266_115167580::UNIT {
        (retained266_115167580::ADMISSION_SCHEMA.to_owned(), retained266_115167580::RELEASE_SCHEMA.to_owned())''')
 s=duplicate(s,'    if scope.unit == retained266_115167580::UNIT {')
 return test(s,'retained_266_115167580_active_service_affinity_preserves_the_exact_six_cores()')

def focused(s):
 s=duplicate(s,'    FirstHourly {\n        replay: &RETAINED_115167580_266,',',')
 s=duplicate(s,'pub(super) const RETAINED_115167580_266: Focused = Focused {',';')
 s=dup_line(s,'    &RETAINED_115167580_266,')
 count=0
 for line in list(s.splitlines()):
  if 'retained266_115167580::UNIT' in line and 'contains(' in line:
   s=s.replace(line,include(line,'retained266_115167580::UNIT',1),1);count+=1
 assert count==4,count
 # The 114156709 collector emitted V1. Only the older startup3 route emits V3.
 branch='''            } else if scope.unit == retained264_114156709::UNIT {
                format!("foundation-epoch264-{}-retained-disk-terminal-v3", scope.last)'''
 s=once(s,branch,branch.replace('terminal-v3','terminal-v1'))
 assert '''} else if scope.unit == retained264_114149276_startup3::UNIT {
                format!("foundation-epoch264-{}-retained-disk-terminal-v3", scope.last)''' in s
 test='''    #[test]
    #[ignore = "requires the original v1043 E264 sample and its sealed checkpoint terminal"]
    fn retained264_114156709_closes_exact_v1043_actor_and_rejects_startup3() {
        let path = Path::new("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1043/fleet.json");
        let fleet = Bound::new(path, "cf3f97a817990f020da6f57679a81b7bdf3bb4f97082b38cd737038a3d7cc492").json().unwrap();
        let rows: Vec<_> = fleet["active"].as_array().unwrap().iter()
            .filter(|v| v["producer"]["Id"] == retained264_114156709::UNIT).collect();
        assert_eq!(rows.len(), 1);
        let row = rows[0];
        let hourly = first_hourly(retained264_114156709::UNIT).unwrap();
        let reference = Bound::new(Path::new(hourly.replay.state).join("terminal.json"),
            "0e91a50b6a5d26163c4fbf0113d17c5e85e2c2685fcb925bfe47c8c8c9b11a60");
        let terminal = reference.sealed().unwrap();
        let boot = text(&terminal, "boot_id").unwrap();
        assert_eq!(terminal["schema"], "foundation-epoch264-114156709-retained-disk-terminal-v1");
        assert_eq!(terminal["state"], "checkpoint-verified");
        assert_eq!(terminal["pid1_exit"]["sha256"], "cbb41fe6da985e1bfa101bb71065467a5cb5aaf54434f5d3146246b70a704633");
        assert_eq!(row["launch_receipt_sha256"], "0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536");
        first_hourly_terminal_policy(hourly, row, &terminal, boot).unwrap();
        for (key, value) in [
            ("schema", json!("foundation-epoch264-114156709-retained-disk-terminal-v3")),
            ("schema", json!("foundation-epoch264-114149276-retained-disk-terminal-v3")),
            ("guard_drained", json!(false)), ("producer_drained", json!(false)),
            ("publication_authorized", json!(true)), ("last_slot", json!(114149276)),
        ] {
            let mut bad = terminal.clone();
            bad[key] = value;
            assert!(first_hourly_terminal_policy(hourly, row, &bad, boot).is_err());
        }
        for pointer in ["/producer/InvocationID", "/producer/MainPID", "/launch_receipt_sha256"] {
            let mut bad = row.clone();
            *bad.pointer_mut(pointer).unwrap() = json!("0");
            assert!(first_hourly_terminal_policy(hourly, &bad, &terminal, boot).is_err());
        }
    }

'''
 marker="    #[test]\n    fn startup264_control_memory_matches_the_exact_launch_and_retry() {"
 s=once(s,marker,test+marker)
 # This scope has 224 GiB, while the five older owners still have 192 GiB.
 # Preserve the donor test and independently validate the new registration.
 marker="                209_916_526_592_u64);\n        }"
 s=once(s,marker,marker+'''
        let scope = by_unit(retained266_115174703::UNIT).expect("registered 224 GiB producer");
        let hourly = first_hourly(scope.unit).expect("registered E266 terminal watcher");
        assert_eq!(scope.producer_memory, 224_u64 << 30);
        assert_eq!(scope.control_memory(), 2_u64 << 30);
        assert_eq!(hourly.replay.control_memory(), disk230::TERMINAL_MEMORY);
        let charged = scope.producer_memory + (1_u64 << 30)
            + scope.control_memory() + disk230::CONTROLLER_MEMORY;
        assert_eq!(charged, 244_276_264_960_u64);
        assert_ne!(charged, 209_916_526_592_u64);''')
 for op in ('preflight()','live(n)'):
  s=add(s,f'''        if self.unit == retained266_115167580::UNIT {{
            return retained266_115167580::{op};
        }}''')
 return s

def handoff(s):
 s=duplicate(s,'    Scope {\n        state: "horizon266-115167580-retained-private-verification-v1",',',')
 def check(old):
  x=shift(old)
  x=once(x,'qa-foundation-212-91685157-retained-private-verification-v1.service','qa-foundation-212-91692166-retained-private-verification-v2.service')
  x=once(x,'qa-foundation-264-114149276-retained-private-verification-v3.service','qa-foundation-264-114156709-retained-private-verification-v1.service')
  return x.replace('timeout=2700','timeout=3600').replace('timeout=1420','timeout=1800').replace('RuntimeMaxSec=4800','RuntimeMaxSec=6300')
 return test(s,'retained266_115167580_preserves_after212_dispatch_and_active_verifiers()',transform=check)

def main(s):
 lines=s.splitlines(True);out=[];n=0
 for i,line in enumerate(lines):
  out.append(line)
  if '[command' in line and '115167580' in line:
   assert not lines[i-1].strip().startswith('#[cfg(')
   out.append(shift(line));n+=1
 assert n==6
 return ''.join(out)

def terminal(s):
 s=dup_line(s,'pub(super) use hourly::retained266_115167580_poh;')
 return duplicate(s,'pub(crate) fn monitor_hourly266_115167580_retained_disk_terminal(')

def checkpoint(row):
 assert row['slot_complete'] is True
 msg='historical checkpoint slot={slot} bank_hash={bank_hash} accounts_hash={accounts_hash} last_blockhash={last_blockhash} capitalization={capitalization} transactions={transaction_count} tick_height={tick_height} complete=true writes={write_count} next_write_version={next_write_version}'.format(**row)
 return '('+format(row['slot'],'_')+', '+json.dumps(msg)+')'

def hourly(s):
 old='#[path = "hourly266_115167580.rs"]\npub(crate) mod retained266_115167580_poh;'
 s=add(s,old)
 def update(old):
  start=old.index('    intermediate: &[');end=old.index('    ..EPOCH266_',start)
  rows=cur['checkpoint_chain'][1:]
  assert len(rows)==6 and all(checkpoint(x) in old[start:end] for x in rows[:-1])
  return shift(old[:start])+'    intermediate: &[\n        '+',\n        '.join(map(checkpoint,rows))+'\n    ],\n'+shift(old[end:])
 s=duplicate(s,'pub(super) const EPOCH266_115167580_RETAINED_DISK: Hourly = Hourly {',';',transform=update)
 s=include(s,'EPOCH266_115167580_RETAINED_DISK.unit',3)
 def check(old):
  return shift(old).replace('scope.intermediate.len(), 5','scope.intermediate.len(), 6').replace('scope.intermediate[4]','scope.intermediate[5]').replace('scope.intermediate[..4]','scope.intermediate[..5]')
 return test(s,'retained_266_115167580_requires_exact_warm_seam_and_full_extent()',transform=check)

def expand(s):
 return shift(s).replace('"coldest_intermediate_checkpoint",','"coldest_intermediate_checkpoint","earlier_intermediate_checkpoint",')

def fleet(s):
 def segment(start,end):
  a=s.index(start);b=s.index(end,a+len(start))
  old=s[a:b]
  return once(s,old,old+shift(old))
 s=add(s,'''#[path="../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/contract.rs"]
mod contract266_115167580;''')
 s=segment('const RETAINED_115167580_266_CAP','const RETAINED_115150480_266_CAP')
 s=duplicate(s,'    Scope {\n        epoch: 266, unit: RETAINED_115167580_266_UNIT,',',')
 s=add(s,'''    } else if scope.unit == RETAINED_115167580_266_UNIT {
        RETAINED_115167580_266_ROOT.into()''')
 s=dup_line(s,'RETAINED_115167580_266_UNIT => Some((')
 s=dup_line(s,'RETAINED_115167580_266_UNIT => Some(RETAINED_')
 s=segment('    let retained_115167580_266_sealed =','    let next_retained_266_sealed =')
 s=include(s,' || retained_115167580_266_sealed',1,'')
 n=0
 for line in list(s.splitlines()):
  if 'RETAINED_115167580_266_UNIT' in line and '].contains(' in line:
   field=('super::' if 'super::RETAINED_115167580_266_UNIT' in line else '')+'RETAINED_115167580_266_UNIT'
   s=once(s,line,include(line,field,1));n+=1
 assert n==4,n
 s=duplicate(s,'fn check_retained_115167580_266_recorder(',transform=expand)
 old='RETAINED_115167580_266_UNIT => 192_u64,'
 s=once(s,old,old+'\n        RETAINED_115174703_266_UNIT => 224_u64,')
 s=dup_line(s,'    let retained_115167580_recorder =')
 s=include(s,' || retained_115167580_recorder',4,'')
 for start in ['if retained_115167580_recorder {"foundation-266-115167580-guarded-worker-copy-exec-v1"}',
               'if retained_115167580_recorder { RETAINED_115167580_266_CAP }']:
  s=once(s,start,shift(start)+' else '+start)
 s=segment('        } else if retained_115167580_recorder {','        } else if ')
 s=dup_line(s,'        assert_eq!(super::disk_startup_mode(super::RETAINED_115167580_266_UNIT)')
 s=test(s,'retained_115167580_recorder_266_binds_the_measured_bank_and_rejects_foreign_profile_and_cold_cursor()',True,expand)
 return test(s,'retained_266_115167580_exact_cap_and_old_producer_routes()')

def native(s):
 s=shift(s)
 s=once(s,'            && drain["verifier_invocation"] == completion["verifier_invocation"]',
  '''            && drain["verifier_invocation"] == completion["verifier_invocation"]
            && drain["verifier_invocation"].as_str().is_some_and(|v| v.len()==32 && v.bytes().any(|b| b!=b'0')
                && v.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)))
            && completion["full_poh"] == source["closed_predecessor"]["full_poh"]''')
 return once(s,'mod tests {\n    use super::*;', '''mod tests {
    use super::*;
    #[test]
    fn retained_266_115174703_complete_memory_and_tree_reservation() {
        let spec = &focused::RETAINED_115174703_266;
        assert_eq!(spec.producer_memory, RAM);
        assert_eq!(RAM, 224_u64 << 30);
        assert_eq!(spec.control_memory(), 2_u64 << 30);
        assert_eq!(RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
                   (227_u64 << 30) + (512_u64 << 20));
        assert_eq!(TREE, 272_u64 << 30);
        assert_eq!(TREE + SAMPLING + disk266::RECEIPTS, (282_u64 << 30) + (128_u64 << 20));
        assert_eq!(EXCLUSIVE,"56-63,120-127");
    }''')

def collector(s):
 s=expand(s)
 for a,b in [('chain.len()==6','chain.len()==7'),('successor.intermediate.len()==5','successor.intermediate.len()==6'),
           ('successor.intermediate.len() == 5','successor.intermediate.len() == 6'),
           ('successor.intermediate[..4]','successor.intermediate[..5]')]:
  s=once(s,a,b)
 s=s.replace('successor.intermediate[4]','successor.intermediate[5]')
 s=once(s,'    let strict=evidence(&closed["strict_overlap"],true)?;', '''    ensure!(valid_iid(&poh["verifier_invocation"]) && full["verifier_invocation"]==poh["verifier_invocation"]
        && full["launch"]==poh["launch"], "prior verification ownership");
    let strict=evidence(&closed["strict_overlap"],true)?;''')
 return once(s,'mod tests {\n    use super::*;', '''mod tests {
    use super::*;
    #[test]
    fn exact_266_115174703_counts_and_raw_range_reject_prior_generation() {
        let c=contract266::contract();
        assert_eq!(END-FIRST+1, 40_970);
        assert_eq!(OVERLAP_END-FIRST+1, 33_847);
        assert_eq!(END-OVERLAP_END,7_123);
        assert_eq!(c["blocks"],34000);
        assert_eq!(c["skips"],6970);
        assert_eq!(c["new_segment"]["blocks"],6400);
        assert_eq!(c["overlap"]["checkpoint"]["next_write_version"],RAW_OVERLAP_END);
        let mut chain=c["checkpoint_chain"].clone();
        contract266::chain(&chain).unwrap();
        chain[6]["next_write_version"]=json!(188_292_340_613u64);
        assert!(contract266::chain(&chain).is_err());
        chain=c["checkpoint_chain"].clone();
        chain.as_array_mut().unwrap().pop();
        assert!(contract266::chain(&chain).is_err());
    }''')

def render266(values):
 changes={NR+'.rs':roster,NR+'/disk230.rs':disk,NR+'/focused.rs':focused,NR+'/verification_handoff.rs':handoff,
          FLEET:fleet,CMP+'main_retained230_next.rs':main,
          CMP+'terminal_retained230_next.rs':terminal,CMP+'terminal/hourly_retained230_next.rs':hourly}
 for name,fn in changes.items():
  expected=git('show',DONOR+':'+name)
  if name==FLEET and values[name].encode()!=expected:
   expected=git('show',CORRECTED_FLEET+':'+name)
   assert hashlib.sha256(expected).hexdigest()==CORRECTED_FLEET_SHA
  assert expected==values[name].encode(),name
  values[name]=fn(values[name])
 for name,fn in zip(MODULES,(native,collector),strict=True):
  assert name not in values
  old=git('show',DONOR+':'+name.replace('115174703','115167580')).decode()
  values[name]=fn(old)
 return sorted(changes),sorted(MODULES)
