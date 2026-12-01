"""Stage the guarded 169 reader for slots 73,320,934 through 73,327,837."""
import json
import os
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73314141 as predecessor
import prefetch169_after_73314141 as prefetch
from input169_after_73300335 import persist_json, rewrite
from following_prepare import git, need, read, reference, seal

prior = predecessor.prior
P = prior.PRIVATE / 'epoch169-after-73320933-20261130-v1'
ROOT = prior.RT / 'epoch169-from-73320933-20261130-v1'
PREV = predecessor.ROOT
FIRST, LAST = 73_320_934, 73_327_837
IID = '6e0ae861d1ef4042a404b407bf91a656'
PAIR_SHA = '7d93fb8f85aa8cbd0c6f1af97d56eea5060f961c42cf36959d5fea18c6285641'
META = dict(path=str(P / 'GENERATION_73327837.json'), sha256='69948e89d272ec85f202fe7979905a23c8ee72cab277bbf3b45e67e912ba8683')
OPERATOR = dict(path=str(PREV / 'input-operator-v1/deployment-seal-receipt.json'), sha256='2f70f1e3139c4119751e043594b89a1a0da9388a8c04f77dca7b5f02e76479e1')
GRANT = dict(path=str(PREV / 'split-v1/GRANT.json'), sha256='00dd99725e32afd3f4e93bad9b281ec8dd9bf834fe8ca1c72882ce21b2b21964')
BOOT_HASH = 'e1c8d3605d6a23a4b4f1a6cdbd5d0215e38c902b37531f1948b10b8d59d248a8'


def material():
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787433130418,2120896257,1634787437156938,2125038546))


def checkpoint_material(previous_dir, pair_sha, metadata_ref, runtime, boot_hash, first, last, identities, *,
                        stream_ref=None):
    previous = read(dict(path=str(previous_dir / 'CHECKPOINT_PAIR.json'), sha256=pair_sha))
    metadata = [previous['terminal_metadata'], metadata_ref]
    boot, terminal = (read(pin) for pin in metadata)
    if stream_ref is None:
        stream_ref = reference(runtime / 'STREAMED_TERMINAL_BANK.json')
    stream = read(stream_ref)
    complete, witness = read(stream['input_completion']), read(stream['witness'])
    need(complete['exit'] == stream['exit'] == 0 and complete['receipt'] == stream['witness']
         and stream['source'] == boot == witness['source'] and stream['raw_archive_readback'] == witness['raw_archive_readback']
         and witness['raw_archive_readback']['sha256'] == boot_hash and witness['bank']['slot'] == first-1,
         'different completed terminal Bank stream')
    catalog = read(previous['catalog'])
    names = []
    for item, slot in ((boot,first-1),(terminal,last)):
        name = Path(item['name']).name
        need(re.fullmatch(f'snapshot-{slot}-[1-9A-HJ-NP-Za-km-z]{{32,44}}\\.tar\\.zst', name)
             and item['storage_url'] == 'gs://mainnet-beta-ledger-us-ny5/'+item['name']+'#'+item['generation']
             and [(r['generation'],int(r['size']),r['md5Hash'],r['crc32c']) for r in catalog if r['name']==item['name']]
             == [(item['generation'],item['size'],item['md5_hash'],item['crc32c_hash'])], 'source differs from the hourly catalog')
        names.append(name)
    need((int(boot['generation']),boot['size'],int(terminal['generation']),terminal['size']) ==
         identities, 'unexpected checkpoint identities')
    return previous, metadata, boot, terminal, stream_ref, stream, names


def bind():
    return closed_inputs(sys.modules[__name__])


def closed_inputs(route, *, progress=None, readback_prefix=None, failed_attempt=None):
    previous, metadata, boot, terminal, stream_ref, stream, names = route.material()
    end_ref = reference(route.PREV / 'split-v1/TERMINAL.json')
    end, grant = read(end_ref), read(route.GRANT)
    held = read(grant['held'])
    tx = progress or reference(route.PREV / f"CHECKPOINT169_{route.predecessor.FIRST-1}_FIRST_PROTECTED_TRANSACTIONS.json")
    need(grant['iid'] == held['producer_invocation_id'] == route.IID and end['grant'] == route.GRANT
         and end['held'] == grant['held'] and read(tx)['grant'] == route.GRANT and read(tx)['cumulative_transactions']>0,
         'different guarded predecessor')
    track = dict(scope=reference(route.PREV/'SCOPE_48.json'), interface=reference(route.PREV/'INTERFACE_48.json'),
                 index_qualification=reference(route.PREV/'HELD_INDEX_ACCESS.json'), first_protected_transactions=tx,
                 invocation=route.IID, held=grant['held'], grant=route.GRANT, postguard=grant['postguard'], lease=reference(route.PREV/'split-v1/LEASE.json'))
    source = dict(bootstrap_full_read=stream['input_completion'],bootstrap_generation=boot['generation'],bootstrap_sha256=route.BOOT_HASH,
                  credential_binding=previous['credential_binding'],epoch=169,first=route.FIRST,last=route.LAST,positions=route.LAST-route.FIRST+1,
                  predecessor=end_ref,prior_native_bank=stream['witness'],terminal=route.META,terminal_bank_read=False)
    if failed_attempt:
        need(read(track["scope"])["retry_predecessors"]["failed_attempt"] == failed_attempt
             and read(failed_attempt)["no_grant"], "different failed attempt retained with the retry")
        source["retained_failed_attempt"] = failed_attempt
    source_ref = persist_json(route.P/'NEXT_CHECKPOINT_INPUTS.json',source)
    pair = dict(first=route.FIRST,last=route.LAST,positions=route.LAST-route.FIRST+1,bootstrap=boot,terminal=terminal,bootstrap_metadata=metadata[0],
                terminal_metadata=route.META,predecessor_stream=stream_ref,prior_native_bank=stream['witness'],running_predecessor=track,
                schema='horizon-169-hourly-input-pair-v1',catalog=previous['catalog'],credential_binding=previous['credential_binding'],
                source_metadata=source_ref)
    closed = prior.accepted(pair,end_ref,end,readback_prefix=readback_prefix)
    namefile = route.P/'checkpoints.txt'
    prior.persist(namefile, ('\n'.join(names)+'\n').encode(),0o444)
    pair_ref = persist_json(route.P/'CHECKPOINT_PAIR.json',pair,0o444)
    closed['checkpoint_pair'] = pair_ref
    return pair_ref,persist_json(route.P/'PREDECESSOR_CUSTODY.json',closed),reference(namefile),source_ref


def operator_members(pair, custody, names):
    common = {'73314141-20261130-v1':'73320933-20261130-v1',PAIR_SHA:pair['sha256'],
              predecessor.BOOT_HASH:BOOT_HASH}
    stage = common|{'73314141':'73320933',
        'checkpoint_169_73307237_accounting':'checkpoint_169_73314141_accounting',predecessor.IID:IID,
        '454a0c4eaaf1d1222564087725658f8124c7372dd73e773e5fc0845936c12c91':custody['sha256'],
        '832e4a6b278d460f69d675617c53cc77400b5480f07aed0f528d0552430fba01':names['sha256'],
        '1634787436801328,2122565026,1634787433130418,2120896257':'1634787433130418,2120896257,1634787437156938,2125038546'}
    stream = common|{'SLOT = 73_320_933':'SLOT = 73_327_837','1634787433130418':'1634787437156938',
                     '(73_314_142, SLOT, 6_792)':'(73_320_934, SLOT, 6_904)','2_120_896_257':'2_125_038_546',
                     'from-73314141-independent':'from-73320933-independent'}
    parent = Path(OPERATOR['path']).parent
    return {name: rewrite((parent/name).read_text(), changes)
            for name, changes in [('stage.py', stage), ('stream.py', stream)]}


def physical_members(files):
    """Use the qualified all-lane remaining-growth price for each serial input phase."""
    stage = files['stage.py'].decode()
    stage = prefetch.replace_section(stage, '    observed=q["held_guard_floor_comparisons"]', '    free=min(q["available_home"],free)', '''    source = R/'epoch143-fifth-hourly-20261129-v1/parent-operator-v6/compiler_funding.py'
    need(ref(source)['sha256']=='c8f3d27737acfeee31efbe35c1a71ce87808575a574cab677ad7461ff184134f',
         'different physical booking adapter')
    provider = Path(q['package']['path']).parent
    physical = runpy.run_path(str(source))['compiler_disk']({'ref':ref,'read':read}, provider, q)
    need(physical['writes']['background_drawdown']==draw
         and physical['writes']['audit_and_control']==64*M+audit['home_bytes']
         and q['available_ram']-q['required_ram']==q['ram_margin'], 'different retained controls or RAM accounting')
    floor=physical['required']+sub['home_evidence_bytes']
''')
    stage = stage.replace('simultaneous_runways=joint,drawdown=draw,fourth143_phase=fourth["phase"]',
                          'physical=physical,simultaneous_runways=joint,drawdown=draw,fourth143_phase=q["fourth_hourly_143_accounting"]["phase"]')
    # The original roster is retained intact. compiler_disk proves that its fit
    # contains only disk and RAM checks. This phase uses the physical disk bound
    # above and the same complete-roster RAM commitments.
    stage = stage.replace("need(roster['fits'] and p['within_limits']", "need(p['within_limits']")
    need('physical=physical' in stage and "need(p['within_limits']" in stage, 'unexpected input price gates')
    return dict(files, **{'stage.py':stage.encode()})


def prefetch_members(files):
    files = physical_members(files)
    stage = files['stage.py'].decode()
    begin = stage.index('    actors=[r for r in q["base_169"]')
    end = stage.index('    joint=q["fifth162_simultaneous_runways"]', begin)
    live = stage[begin:end]
    closed = '''    if lane["phase"] == "terminal":
        proof = read(ref(P/"PREDECESSOR_CUSTODY.json"))
        terminal = read(proof["terminal"])
        need(lane["writer_enrolled"] and lane["charged"] and owner["phase"]=="terminal"
             and owner["invocation_id"]==proof["producer_invocation"]==IID
             and owner["lease"]==proof["lease"]==custody["lease"]
             and owner["actor"]==proof["held"]==terminal["held"]==custody["held"]
             and proof["grant"]==terminal["grant"]==custody["grant"]
             and owner["terminal"]==terminal["pid1"] and terminal["private_checkpoint_matched"]
             and not owner["unit"]["ControlGroup"] and lane["resident_bytes"]==lane["additional_ram"]==0
             and not any(a["epoch"]==169 for a in q["base_169"]["native"]["observed_actors"]),
             "different closed predecessor, custody, or remaining 169 owner")
    else:
'''
    stage = stage[:begin] + closed + ''.join('    '+line for line in live.splitlines(True)) + stage[end:]
    old = "OP = ROOT/'input-prefetch-v2'"
    need(stage.count(old) == 1, 'different prefetch destination')
    stage = stage.replace(old, "OP = ROOT/'input-prefetch-v3'")
    return dict(files, **{'stage.py':stage.encode()})


def main():
    need(os.geteuid()==0 and __debug__, 'validated input owner required')
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',revision,'origin/account-updates')
    for path in map(Path,(__file__,predecessor.__file__,predecessor.predecessor.__file__,prior.__file__,prefetch.__file__)):
        need(git(repo,'show',revision+':'+str(path.relative_to(repo)))==path.read_bytes(), 'unpublished input operator')
    prior.package(OPERATOR)
    pair,custody,names,source = bind()
    ROOT.mkdir(mode=0o700,exist_ok=True)
    sources = ROOT/'input-source-v1'
    sources.mkdir(mode=0o700,exist_ok=True)
    members = {}
    for name,body in physical_members(operator_members(pair,custody,names)).items():
        path = sources/name
        prior.persist(path,body,0o444)
        members[name] = path,0o444
    installed = seal(ROOT/'input-operator-v1',members,ROOT/'INPUT_OPERATOR_V1_PLAN.json')
    return persist_json(ROOT/'INPUT_HANDOFF.json',dict(revision=revision,operator=installed,pair=pair,custody=custody,
                                        source=source,predecessor=read(source)['predecessor'],next=['fixture','terminal','bootstrap']))


if __name__=='__main__':
    if sys.argv[1:] == ['prefetch']:
        print(json.dumps(prefetch.main(sys.modules[__name__], prefetch_members, version=3)))
    elif sys.argv[1:] == ['close']:
        print(json.dumps(main()))
    else:
        raise SystemExit('choose prefetch or close')
