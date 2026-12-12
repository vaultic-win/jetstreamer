"""Render the exact 114149276 replay and verification enrollment after the workerless fixture."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
NEW = HERE.relative_to(TREE)
OLD = NEW.with_name('epoch264_114141852_retained')
N = Path('tools/singleton211-launch/src/native262')
C = Path('tools/horizon266-overlap-compare/src')
F = Path('jetstreamer-r2/src/fleet/focused_foundation.rs')
V = Path('/var/lib/jetstreamer')
NS = V/'horizon264-114149276-retained-workerless-dec12-v1'
OLD_VERIFY = V/'horizon264-114141852-retained-private-verification-v1'
OLD_STATE = V/'horizon264-114141852-retained-disk-v1'
PACKET = '848948413181f86b415a7c0b9a35041cc2d363bfecd9a684f4daa4254891da35'
BANK = '11ce6c2e0520f323b019766c2ea0ae2f65e27cb681ec02a3a49fe40271b11253'
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def add(s,pattern,convert):
    match=re.search(pattern,s,re.MULTILINE|re.DOTALL)
    assert match,pattern
    return s[:match.start()]+convert(match[0])+s[match.start():]
def block(s,left,right,body):
    a=s.index(left); b=s.index(right,a)
    return s[:a]+body+s[b:]
def substitutions(s,table):
    # Keep a digest or base58 chain hash atomic even if it contains a slot or count.
    keep=r'(?<![A-Za-z0-9])[A-Za-z0-9]{32,88}(?![A-Za-z0-9])'
    tokens = [r'(?<![0-9])' + re.escape(key) + r'(?![0-9])' if key.isdecimal() else re.escape(key)
              for key in sorted(table, key=len, reverse=True)]
    rx = keep + '|' + '|'.join(tokens)
    return re.sub(rx,lambda m:table.get(m[0],m[0]),s)

def enroll(hashes):
    change_table={
        '114141852':'114149276','114_141_852':'114_149_276','114141851':'114149275','114141850':'114149274',
        '114135306-standalone':'114141852-retained','EPOCH264_114135306_STANDALONE_DISK':'EPOCH264_114141852_RETAINED_DISK',
        'standalone264_114135306::UNIT':'retained264_114141852::UNIT','DISK_114135306_264_UNIT':'DISK_114141852_264_UNIT',
        'DISK_114135306_264_PROFILE':'DISK_114141852_264_PROFILE','114_135_306':'114_141_852',
        '13316':'20740','13,316':'20,740','12600':'19700','12,600':'19,700','716':'1040','6770':'13316','6,770':'13,316',
        '6300':'12600','470':'716','6546':'7424','14_630_977_057':'22_880_728_035',
        '182_977_348_015':'183_010_474_163','1533':'1576',
        'A9crjHUQ842Aw4P6vVszhxtE6hUwZJdRVM7fejiGKkgM':'E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q',
        'LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd':'3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD',
        '2cyhBkKjd2PQkih6wqxd8TzTP7WFB9KNjSstqoitHP3t':'EbEjFTez7kFFZEpACSV7yCKyCZx2LoNwXHYhbYzj562J',
        'd0e62b8e4f134aa8bed8fe99b4ca70af':'a19ee20ad6fc461dbcc4600240daf368',
        '2f6bd3019e7b4be6b687dc9384fc6d14':'08fc3828f5894a32939a8d3d9162ce7d',
        'b3eb2f08394cca24796c233f348e3dac25ce916f7e802474c47858c3bcc84128':sha(OLD_STATE/'terminal.json'),
        '831730b0b5082f757c62fa4d652936eeedc2a86f2211d877f4222016110fb6f8':sha(OLD_VERIFY/'completion.json'),
        '72aba5628f65c4701c8fa23e01f39aa1baa19ad07d5553a45ce3dc2439d9776a':sha(OLD_VERIFY/'verified-drain.json'),
        **hashes
    }
    def change(s):
        return substitutions(s,change_table).replace('114149276-retained-source-build-dec11','114149276-retained-source-build-dec12').replace('114149276-retained-workerless-dec11','114149276-retained-workerless-dec12')
    out={}
    def read(p):
        return (TREE/p).read_text()
    for name in ('disk_startup.py','account_controller.py','launch.py','prepare_deployment.py','prepare_verification.py','verify_private.py','seal_dispatch.py','finish_controls.py'):
        s=change(read(OLD/name))
        if name=='account_controller.py':
            change_table[sha(TREE/OLD/name)]=sha(HERE/name)
            continue
        if name=='disk_startup.py':
            change_table[sha(TREE/OLD/name)]=hashlib.sha256(s.encode()).hexdigest()
        if name=='launch.py':
            s=s.replace('    completion = bound(poh["completion"])','''    completion = bound(poh["completion"])
    assert completion["strict_overlap_verified"] and completion["overlap_positions"] == 6770
    assert bound(completion["strict_overlap"])["strict_overlap_accepted"]''')
        out[NEW/name]=s
    p=N/'foundation_roster/retained264_114141852.rs'
    s=change(read(p)).replace('assert!(!six_cpu_hourly_producer(retained264_114141852::UNIT));','assert!(six_cpu_hourly_producer(retained264_114141852::UNIT));')
    s=s.replace('&& completion["full_poh_verified"] == true','&& completion["strict_overlap_verified"] == true && completion["overlap_positions"] == 6770\n            && completion["full_poh_verified"] == true')
    out[p.with_name('retained264_114149276.rs')]=s
    def copy(p,patterns,tokens=(),transform=change):
        data=read(p)
        # First extend single-line lists/alternations. The standalone block copies follow.
        for token,separator in tokens:
            lines=data.splitlines(True)
            count=0
            for i,line in enumerate(lines):
                if token in line and (len(line)>220 or token.startswith('||')):
                    lines[i]=line.replace(token,transform(token)+separator+token)
                    count+=1
            assert count,token
            data=''.join(lines)
        for pattern in patterns:
            data=add(data,pattern,transform)
        out[p]=data
    copy(N/'foundation_roster.rs',[
        r'^mod retained264_114141852;\n',r'^        retained264_114141852::UNIT,\n',
        r'^        Some\(Quote::Focused\(spec, _\)\) if spec.unit == retained264_114141852::UNIT => \(.*?^        \),\n',
        r'^                Some\(retained264_114141852::FLAG\) => [^\n]+\n'],
        [('retained264_114141852::UNIT,',' '),('retained264_114141852::GUARD,',' '),('retained264_114141852::FLAG',' | ')])
    copy(N/'foundation_roster/focused.rs',[
        r'^    FirstHourly \{\n        replay: &RETAINED_114141852_264.*?^    },\n',r'^pub\(super\) const RETAINED_114141852_264:.*?^};\n',
        r'^    &RETAINED_114141852_264,\n',
        r'^        if self.unit == retained264_114141852::UNIT \{\n            return retained264_114141852::preflight\(\);\n        }\n',
        r'^        if self.unit == retained264_114141852::UNIT \{\n            return retained264_114141852::live\(n\);\n        }\n',
        r'^            } else if scope.unit == retained264_114141852::UNIT \{\n[^\n]+terminal[^\n]+\n',
        r'^            } else if scope.unit == retained264_114141852::UNIT \{\n[^\n]+pid1-exit[^\n]+\n'],
        [('retained264_114141852::UNIT,',' ')])
    copy(N/'foundation_roster/verification_handoff.rs',[r'^    Scope \{\n        state: "horizon264-114141852-retained-private-verification-v1".*?^    },\n'])
    return out|collector(change)|fleet(change)

def collector(change):
    out={}
    p=C/'main.rs'
    out[p]=''.join((change(line) if 'retained264-114141852' in line or 'hourly264-114141852-retained' in line else '')+line for line in (TREE/p).read_text().splitlines(True))
    p=C/'terminal.rs'
    s=add((TREE/p).read_text(),r'^pub\(crate\) fn monitor_hourly264_114141852_retained_disk_terminal.*?^}\n',change)
    out[p]=add(s,r'^pub\(super\) use hourly::retained264_114141852_poh;\n',change)
    p=C/'terminal/hourly.rs'
    s=(TREE/p).read_text().replace('EPOCH264_114141852_RETAINED_DISK.unit,','EPOCH264_114149276_RETAINED_DISK.unit, EPOCH264_114141852_RETAINED_DISK.unit,')
    s=add(s,r'^#\[path = "hourly264_114141852.rs"\]\npub\(crate\) mod retained264_114141852_poh;\n',change)
    seam=json.loads((OLD_STATE/'terminal.json').read_bytes())['private_output']['terminal_checkpoint']
    message=('historical checkpoint slot={slot} bank_hash={bank_hash} accounts_hash={accounts_hash} last_blockhash={last_blockhash} '
        'capitalization={capitalization} transactions={transaction_count} tick_height={tick_height} complete=true writes={write_count} next_write_version={next_write_version}').format(**seam)
    assert seam['slot']==114141852 and seam['slot_complete'] is True and seam['next_write_version']==183010474163
    def hourly(txt):
        return re.sub(r'    intermediate: &\[.*?\],\n','    intermediate: &[EPOCH264_114141852_RETAINED_DISK.intermediate[0], (114_141_852, '+json.dumps(message)+')],\n',change(txt))
    s=add(s,r'^pub\(super\) const EPOCH264_114141852_RETAINED_DISK:.*?^};\n',hourly)
    def test(txt):
        return change(txt).replace('scope.intermediate.len(), 1','scope.intermediate.len(), 2').replace('scope.intermediate[0].0, EPOCH264_114141852_RETAINED_DISK.last','scope.intermediate[0], EPOCH264_114141852_RETAINED_DISK.intermediate[0]').replace('assert_eq!(scope.cap','assert_eq!(scope.intermediate[1].0, EPOCH264_114141852_RETAINED_DISK.last);\n        assert_eq!(scope.cap')
    out[p]=add(s,r'^    #\[test\]\n    fn retained_264_114141852_requires_exact_warm_seam_and_full_extent.*?^    }\n',test)
    p=C/'terminal/hourly264_114141852.rs'
    s=change((TREE/p).read_text())
    policy=(HERE/'collector_source.rs.in').read_text().replace('__PACKET__',PACKET).replace('__COLD_BANK__',BANK)
    s=block(s,'fn source_policy','fn terminal_policy',policy+'\n')
    s=s.replace('poh["schema"] == "foundation-epoch264-114135306-independent-private-poh-v1"', '''poh["schema"] == "foundation-epoch264-114141852-independent-private-full-and-overlap-v1"
            && poh["full_poh"]["sha256"] == "18ea555f390099315ae0c9f65028c0c8a5f025cebca7011a392d8025a43cb8d5"
            && poh["strict_overlap"]["sha256"] == "db811f0007845b7c3d68303e12e6663bddd7b93d24720ffa889ba2193186af82"
            && poh["strict_overlap_verified"] == true && poh["overlap_positions"] == 6770''')
    s=s.replace('    let poh = p.read()?;','''    let poh = p.read()?;
    let full=evidence(&poh["full_poh"],true)?;
    let strict=evidence(&poh["strict_overlap"],true)?;
    ensure!(full["archive"] == poh["archive"] && full["manifest"] == poh["manifest"]
        && full["producer_invocation"] == poh["producer_invocation"]
        && full["verifier_invocation"] == poh["verifier_invocation"]
        && strict["strict_overlap_accepted"] == true && strict["successor_full_poh"] == poh["full_poh"]
        && strict["successor"] == json!(t),"prior independent overlap proof");
    poh_policy(&t,&terminal,&full,13316,12600,716)?;''')
    s=s.replace('src["bootstrap_checkpoint"]','src["cold"]').replace('src["overlap"]["checkpoint"]','src["seam"]')
    s=s.replace('successor.intermediate.len() == 1','''successor.intermediate.len() == 2
            && successor.intermediate[0] == prior.intermediate[0]
            && successor.intermediate[0].1 == checkpoint_message(&serde_json::from_value::<SegmentCheckpointSummary>(src["intermediate"].clone())?)''').replace('successor.intermediate[0].0 == OVERLAP_END','successor.intermediate[1].0 == OVERLAP_END').replace('successor.intermediate[0].1 == message','successor.intermediate[1].1 == message')
    out[p.with_name('hourly264_114149276.rs')]=s.replace('114135306 exact overlap','114141852 exact overlap')
    return out

def fleet(change):
    s=(TREE/F).read_text().replace('|| retained_114141852_profile ||','|| retained_114149276_profile || retained_114141852_profile ||')
    s=''.join(line.replace('DISK_114141852_264_UNIT,','DISK_114149276_264_UNIT, DISK_114141852_264_UNIT,') if 'else if [' in line else line for line in s.splitlines(True))
    for pattern in [
        r'^const DISK_114141852_264_UNIT:.*?^const DISK_114141852_264_COLD_CURSOR:[^\n]+\n',
        r'^    Scope \{\n        epoch: 264, unit: DISK_114141852_264_UNIT.*?^    },\n',
        r'^    } else if scope.unit == DISK_114141852_264_UNIT \{\n[^\n]+\n',
        r'^        DISK_114141852_264_UNIT => Some\(\(.*?\n',
        r'^    let retained_114141852_profile = .*?;\n',r'^    let retained_114141852 = [^\n]+\n',
        r'^    } else if retained_114141852 \{\n        \(264, [^\n]+\n',
        r'^    } else if retained_114141852 \{\n        let predecessor.*?(?=^    } else if standalone_114135306)',
        r'^        DISK_114141852_264_UNIT => Some\(DISK_114141852_264_STATE\),\n',
        r'^            \(DISK_114141852_264_UNIT, [^\n]+\n',
        r'^    #\[test\]\n    #\[ignore = "requires the sealed Foundation 114141852.*?^    }\n',
    ]:
        def branch(txt):
            return change(txt).replace('&& completion["full_poh_verified"] == true','&& completion["strict_overlap_verified"] == true && completion["overlap_positions"] == 6770\n            && completion["full_poh_verified"] == true')
        s=add(s,pattern,branch)
    return {F:s}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--revision',required=True)
    cli.add_argument('--namespace',required=True)
    cli.add_argument('--profile-dir',type=Path,required=True)
    cli.add_argument('--stage',type=Path,required=True)
    args=cli.parse_args()
    git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
    assert subprocess.check_output(git+['rev-parse','HEAD'],text=True).strip()==args.revision
    assert not subprocess.check_output(git+['status','--porcelain'])
    subprocess.run(git+['merge-base','--is-ancestor',args.revision,'origin/account-updates'],check=True)
    assert args.stage.is_absolute() and args.profile_dir.is_absolute()
    ns=NS/'verified-drain.json'
    assert sha(ns)==args.namespace
    args.profile_dir.mkdir(mode=0o700,exist_ok=True)
    renderer=runpy.run_path(str(HERE/'render_profile.py'))
    refs=renderer['render'](args.profile_dir,sha(NS/'prospective-inputs.json'),args.namespace,BANK)
    profile=json.loads((args.profile_dir/'profile.json').read_bytes())
    preflight=json.loads((args.profile_dir/'preflight.json').read_bytes())
    source=Path(profile['source']['path'])
    assert sha(source)==profile['source']['sha256']
    hashes={
        '7070a6f9de0d6177fc30bd5d4078e6e0506f7e5d2759a7681b367d92290383f8':refs['profile']['sha256'],
        '8e241bf714c3f35ff616d062bb1015053e7b9a4a78bc5389df9fd97c34597cb3':refs['preflight']['sha256'],
        '6bcb8408bb93030c7c209cba0c81a9d14e91ff1e40a01ab88fa71922fc623dd1':refs['extent']['sha256'],
        'eeb986f6b1ef6b29bd132a1d9f1468f1363f78050247580c6feba62f2d00d733':sha(source),
        'ffae560504b4a11fe5ee9d6f8a2c40b6b216d831e7661b3ee4dbc6fad648142f':profile['slot_ranges']['sha256'],
        '6ef919290409b93e7f41d0cd685effbf82201a0073b76ae38a49b8e4775b24c6':preflight['fixture_slot_ranges']['sha256'],
    }
    files=enroll(hashes)
    args.stage.mkdir(mode=0o700)
    members={}
    for name,body in files.items():
        path=args.stage/name;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        if path.suffix=='.py':ast.parse(body)
        path.write_text(body);members[str(name)]=sha(path)
    receipt={'members':members,'metadata':refs,'fixture':{'path':str(ns),'sha256':args.namespace},
        'source':profile['source'],'base_revision':args.revision,'production_admitted':False,'publication_authorized':False}
    print(json.dumps(renderer['save'](args.stage/'overlay.json',receipt)))
if __name__=='__main__':
    main()
