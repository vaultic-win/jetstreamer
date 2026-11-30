"""Stage the guarded 169 reader for slots 73,314,142 through 73,320,933."""
import json
import os
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73307237 as predecessor
from input169_after_73300335 import persist_json, rewrite
from following_prepare import git, need, read, reference, seal

prior = predecessor.prior
P = prior.PRIVATE / 'epoch169-after-73314141-20261130-v1'
ROOT = prior.RT / 'epoch169-from-73314141-20261130-v1'
PREV = predecessor.ROOT
FIRST, LAST = 73_314_142, 73_320_933
IID = '968de00434624b46af505641445ed389'
PAIR_SHA = 'af25f7f3223e0ae7ebf18f3a3f4ca2ebd6c9767a56150bc875daad01b9db0f2e'
META = dict(path=str(P / 'GENERATION_73320933.json'), sha256='edb5ae8da2f18b0c5a6e9d6a15f0af7f90dbac6f68abdec30570413389036f62')
OPERATOR = dict(path=str(PREV / 'input-operator-v1/deployment-seal-receipt.json'), sha256='ac237604b540102add8deda322abc38aebd099295a7491b276d706acba15320c')
GRANT = dict(path=str(PREV / 'split-v1/GRANT.json'), sha256='8c88174ec4b06ad3bb2ff1d937770f3d9cb762dfea9023ed6d72e710ee925b7b')
BOOT_HASH = 'ad4bee451e237f7c5c6a16c1e48c9af464e3621f51f026cf6866eb001c8db8f4'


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
         (1634787436801328,2122565026,1634787433130418,2120896257), 'unexpected checkpoint identities')
    return previous, metadata, boot, terminal, stream_ref, stream, names


def bind():
    previous, metadata, boot, terminal, stream_ref, stream, names = material()
    end_ref = reference(PREV / 'split-v1/TERMINAL.json')
    end, grant = read(end_ref), read(GRANT)
    held = read(grant['held'])
    tx = reference(PREV / 'CHECKPOINT169_73307237_FIRST_PROTECTED_TRANSACTIONS.json')
    need(grant['iid'] == held['producer_invocation_id'] == IID and end['grant'] == GRANT
         and end['held'] == grant['held'] and read(tx)['grant'] == GRANT and read(tx)['cumulative_transactions']>0,
         'different guarded predecessor')
    track = dict(scope=reference(PREV/'SCOPE_48.json'), interface=reference(PREV/'INTERFACE_48.json'),
                 index_qualification=reference(PREV/'HELD_INDEX_ACCESS.json'), first_protected_transactions=tx,
                 invocation=IID, held=grant['held'], grant=GRANT, postguard=grant['postguard'], lease=reference(PREV/'split-v1/LEASE.json'))
    source = dict(bootstrap_full_read=stream['input_completion'],bootstrap_generation=boot['generation'],bootstrap_sha256=BOOT_HASH,
                  credential_binding=previous['credential_binding'],epoch=169,first=FIRST,last=LAST,positions=LAST-FIRST+1,
                  predecessor=end_ref,prior_native_bank=stream['witness'],terminal=META,terminal_bank_read=False)
    source_ref = persist_json(P/'NEXT_CHECKPOINT_INPUTS.json',source)
    pair = dict(first=FIRST,last=LAST,positions=LAST-FIRST+1,bootstrap=boot,terminal=terminal,bootstrap_metadata=metadata[0],
                terminal_metadata=META,predecessor_stream=stream_ref,prior_native_bank=stream['witness'],running_predecessor=track,
                schema='horizon-169-hourly-input-pair-v1',catalog=previous['catalog'],credential_binding=previous['credential_binding'],
                source_metadata=source_ref)
    closed = prior.accepted(pair,end_ref,end)
    namefile = P/'checkpoints.txt'
    prior.persist(namefile, ('\n'.join(names)+'\n').encode(),0o444)
    pair_ref = persist_json(P/'CHECKPOINT_PAIR.json',pair,0o444)
    closed['checkpoint_pair'] = pair_ref
    return pair_ref,persist_json(P/'PREDECESSOR_CUSTODY.json',closed),reference(namefile),source_ref


def operator_members(pair, custody, names):
    common = {'73307237-20261130-v1':'73314141-20261130-v1',PAIR_SHA:pair['sha256'],
              predecessor.BOOT_HASH:BOOT_HASH}
    stage = common|{'73307237':'73314141',
        'checkpoint_169_73300335_accounting':'checkpoint_169_73307237_accounting',predecessor.IID:IID,
        'b8d5af22a7db47ed96c4ea09c092546e979ad973fbda61623fc74962e31f6f1a':custody['sha256'],
        'd974c6731ae560b404644ce9ed922def45066bad84bfc12c11828405d18b2f2d':names['sha256'],
        '1634787435758338,2118417413,1634787436801328,2122565026':'1634787436801328,2122565026,1634787433130418,2120896257'}
    stream = common|{'SLOT = 73_314_141':'SLOT = 73_320_933','1634787436801328':'1634787433130418',
                     '(73_307_238, SLOT, 6_904)':'(73_314_142, SLOT, 6_792)','2_122_565_026':'2_120_896_257',
                     'from-73307237-independent':'from-73314141-independent'}
    parent = Path(OPERATOR['path']).parent
    return {name: rewrite((parent/name).read_text(), changes)
            for name, changes in [('stage.py', stage), ('stream.py', stream)]}


def main():
    need(os.geteuid()==0 and __debug__, 'validated input owner required')
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',revision,'origin/account-updates')
    for path in map(Path,(__file__,predecessor.__file__,predecessor.predecessor.__file__,prior.__file__)):
        need(git(repo,'show',revision+':'+str(path.relative_to(repo)))==path.read_bytes(), 'unpublished input operator')
    prior.package(OPERATOR)
    pair,custody,names,source = bind()
    ROOT.mkdir(mode=0o700,exist_ok=True)
    sources = ROOT/'input-source-v1'
    sources.mkdir(mode=0o700,exist_ok=True)
    members = {}
    for name,body in operator_members(pair,custody,names).items():
        path = sources/name
        prior.persist(path,body,0o444)
        members[name] = path,0o444
    installed = seal(ROOT/'input-operator-v1',members,ROOT/'INPUT_OPERATOR_V1_PLAN.json')
    return persist_json(ROOT/'INPUT_HANDOFF.json',dict(revision=revision,operator=installed,pair=pair,custody=custody,
                                        source=source,predecessor=read(source)['predecessor'],next=['fixture','terminal','bootstrap']))


if __name__=='__main__':
    print(json.dumps(main()))
