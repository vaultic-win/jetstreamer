"""Stage the guarded 169 reader for slots 73,307,238 through 73,314,141."""
import json
import os
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73300335 as predecessor
from following_prepare import git, need, read, reference, seal

prior = predecessor.prior
P = prior.PRIVATE / 'epoch169-after-73307237-20261130-v1'
ROOT = prior.RT / 'epoch169-from-73307237-20261130-v1'
PREV = predecessor.ROOT
FIRST, LAST = 73_307_238, 73_314_141
IID = '91e52262fcfc4938b0080338c175909d'
PAIR_SHA = 'ffa22ba265ac16cff4399439c1feeef47cfb47119d7c09859d8f110fa6a6cfd5'
META = dict(path=str(P / 'GENERATION_73314141.json'), sha256='dd1a84029b462d18fca701d209a698ded895b84f67a0ec48112ccf1a83ba71a8')
OPERATOR = dict(path=str(PREV / 'input-operator-v2/deployment-seal-receipt.json'), sha256='ddf4bbc8443cc3eabc06bc6731b74b26a200dac54969d46e9edcafef6a23ddf4')
GRANT = dict(path=str(PREV / 'split-v1/GRANT.json'), sha256='1591b61ccd8a64a7d71d6aa001ba59d60e6f2d5703aba62836dd50ffb2928ac5')
BOOT_HASH = '56ccf29f2e58148f560d5022eafff5f807b1f8f3bc332b65b8f33d2f1b64a0f2'


def material():
    previous = read(dict(path=str(predecessor.P / 'CHECKPOINT_PAIR.json'), sha256=PAIR_SHA))
    metadata = [previous['terminal_metadata'], META]
    boot, terminal = (read(pin) for pin in metadata)
    stream_ref = reference(PREV / 'STREAMED_TERMINAL_BANK.json')
    stream = read(stream_ref)
    complete, witness = read(stream['input_completion']), read(stream['witness'])
    need(complete['exit'] == stream['exit'] == 0 and complete['receipt'] == stream['witness']
         and stream['source'] == boot == witness['source'] and stream['raw_archive_readback'] == witness['raw_archive_readback']
         and witness['raw_archive_readback']['sha256'] == BOOT_HASH and witness['bank']['slot'] == FIRST-1,
         'different completed terminal Bank stream')
    catalog = read(previous['catalog'])
    names = []
    for item, slot in ((boot,FIRST-1),(terminal,LAST)):
        name = Path(item['name']).name
        need(re.fullmatch(f'snapshot-{slot}-[1-9A-HJ-NP-Za-km-z]{{32,44}}\\.tar\\.zst', name)
             and item['storage_url'] == 'gs://mainnet-beta-ledger-us-ny5/'+item['name']+'#'+item['generation']
             and [(r['generation'],int(r['size']),r['md5Hash'],r['crc32c']) for r in catalog if r['name']==item['name']]
             == [(item['generation'],item['size'],item['md5_hash'],item['crc32c_hash'])], 'source differs from the hourly catalog')
        names.append(name)
    need((int(boot['generation']),boot['size'],int(terminal['generation']),terminal['size']) ==
         (1634787435758338,2118417413,1634787436801328,2122565026), 'unexpected checkpoint identities')
    return previous, metadata, boot, terminal, stream_ref, stream, names


def bind():
    previous, metadata, boot, terminal, stream_ref, stream, names = material()
    end_ref = reference(PREV / 'split-v1/TERMINAL.json')
    end, grant = read(end_ref), read(GRANT)
    held = read(grant['held'])
    tx = reference(PREV / 'CHECKPOINT169_73300335_FIRST_PROTECTED_TRANSACTIONS.json')
    need(grant['iid'] == held['producer_invocation_id'] == IID and end['grant'] == GRANT
         and end['held'] == grant['held'] and read(tx)['grant'] == GRANT and read(tx)['cumulative_transactions']>0,
         'different guarded predecessor')
    track = dict(scope=reference(PREV/'SCOPE_48.json'), interface=reference(PREV/'INTERFACE_48.json'),
                 index_qualification=reference(PREV/'HELD_INDEX_ACCESS.json'), first_protected_transactions=tx,
                 invocation=IID, held=grant['held'], grant=GRANT, postguard=grant['postguard'], lease=reference(PREV/'split-v1/LEASE.json'))
    source = dict(bootstrap_full_read=stream['input_completion'],bootstrap_generation=boot['generation'],bootstrap_sha256=BOOT_HASH,
                  credential_binding=previous['credential_binding'],epoch=169,first=FIRST,last=LAST,positions=LAST-FIRST+1,
                  predecessor=end_ref,prior_native_bank=stream['witness'],terminal=META,terminal_bank_read=False)
    source_ref = predecessor.persist_json(P/'NEXT_CHECKPOINT_INPUTS.json',source)
    pair = dict(first=FIRST,last=LAST,positions=LAST-FIRST+1,bootstrap=boot,terminal=terminal,bootstrap_metadata=metadata[0],
                terminal_metadata=META,predecessor_stream=stream_ref,prior_native_bank=stream['witness'],running_predecessor=track,
                schema='horizon-169-hourly-input-pair-v1',catalog=previous['catalog'],credential_binding=previous['credential_binding'],
                source_metadata=source_ref)
    closed = prior.accepted(pair,end_ref,end)
    namefile = P/'checkpoints.txt'
    prior.persist(namefile, ('\n'.join(names)+'\n').encode(),0o444)
    pair_ref = predecessor.persist_json(P/'CHECKPOINT_PAIR.json',pair,0o444)
    closed['checkpoint_pair'] = pair_ref
    return pair_ref,predecessor.persist_json(P/'PREDECESSOR_CUSTODY.json',closed),reference(namefile),source_ref


def main():
    need(os.geteuid()==0 and __debug__, 'validated input owner required')
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',revision,'origin/account-updates')
    for path in map(Path,(__file__,predecessor.__file__,prior.__file__)):
        need(git(repo,'show',revision+':'+str(path.relative_to(repo)))==path.read_bytes(), 'unpublished input operator')
    prior.package(OPERATOR)
    pair,custody,names,source = bind()
    common = {'73300335-20261130-v1':'73307237-20261130-v1',PAIR_SHA:pair['sha256'],
              '342448c8c5d60cc32186a844130964b2c88d59a6c6e267156b9b82f5991203f2':BOOT_HASH}
    stage = common|{"OP = ROOT/'input-operator-v2'":"OP = ROOT/'input-operator-v1'",'73300335':'73307237',
        'checkpoint_169_73293577_accounting':'checkpoint_169_73300335_accounting','ab5081beed154caab3f733312250aacd':IID,
        'db83a6a8cdb47d7f88933e4f0806cf2371fcea9e42f9366bcd0e91c87361d52c':custody['sha256'],
        '09d49a3d3ae547497efb5f7359ce26f369ea73a2f9028d6118f70a7df08cc494':names['sha256'],
        '1634787433986566,2117944272,1634787435758338,2118417413':'1634787435758338,2118417413,1634787436801328,2122565026'}
    stream = common|{'SLOT = 73_307_237':'SLOT = 73_314_141','1634787435758338':'1634787436801328',
                     '(73_300_336, SLOT, 6_902)':'(73_307_238, SLOT, 6_904)','2_118_417_413':'2_122_565_026',
                     'from-73300335-independent':'from-73307237-independent'}
    ROOT.mkdir(mode=0o700,exist_ok=True)
    sources = ROOT/'input-source-v1'
    sources.mkdir(mode=0o700,exist_ok=True)
    members = {}
    old = Path(OPERATOR['path']).parent
    for name,changes in [('stage.py',stage),('stream.py',stream)]:
        path = sources/name
        prior.persist(path,predecessor.rewrite((old/name).read_text(),changes),0o444)
        members[name] = path,0o444
    installed = seal(ROOT/'input-operator-v1',members,ROOT/'INPUT_OPERATOR_V1_PLAN.json')
    return predecessor.persist_json(ROOT/'INPUT_HANDOFF.json',dict(revision=revision,operator=installed,pair=pair,custody=custody,
                                        source=source,predecessor=read(source)['predecessor'],next=['fixture','terminal','bootstrap']))


if __name__=='__main__':
    print(json.dumps(main()))
