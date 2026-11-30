"""Seal the next input reader from the verified epoch 169 checkpoint at 73,300,335."""
from pathlib import Path
import ast
import json
import os
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import handoff169_after_73293577 as prior
from following_prepare import git, need, read, reference, seal

P = prior.PRIVATE/'epoch169-after-73300335-20261130-v1'
ROOT = prior.RT/'epoch169-from-73300335-20261130-v1'
PREV = prior.RT/'epoch169-from-73293577-20261129-v1'
PAIR_SHA = 'e0830f65b3277a895ffa630c6ec8b486e7b0677fa187f397e3df9b11a7d02213'
INPUTS = dict(path=str(P/'NEXT_CHECKPOINT_INPUTS.json'),sha256='496724bc914fe3ae22391481a39bc651fb9eee3bf816d888dce82b99dc158409')
PARENT = dict(path=str(PREV/'input-operator-v1/deployment-seal-receipt.json'),sha256='3268727c59cd9ed0344b460a1d947cede6c4a310ef1baaf5b4af10409dedb4e9')


def persist_json(path, data, mode=0o400):
    prior.persist(path,prior.json_bytes(data),mode)
    return reference(path)


def bind_inputs():
    inputs = read(INPUTS)
    previous = read(dict(path=str(prior.INPUT/'CHECKPOINT_PAIR.json'),sha256=PAIR_SHA))
    end = read(inputs['predecessor'])
    held = read(end['held'])
    lease = read(reference(PREV/'split-v1/LEASE.json'))
    grant = read(end['grant'])
    need(grant['held']==end['held'] and grant['postguard']==reference(PREV/'split-v1/POST_GUARD.json')
         and held['producer_invocation_id']=='ab5081beed154caab3f733312250aacd' and lease,
         'predecessor grant or invocation changed')
    track = dict(scope=reference(PREV/'SCOPE_48.json'),interface=reference(PREV/'INTERFACE_48.json'),
                 index_qualification=reference(PREV/'HELD_INDEX_ACCESS.json'),
                 first_protected_transactions=reference(PREV/'CHECKPOINT169_73293577_FIRST_PROTECTED_TRANSACTIONS.json'),
                 invocation=held['producer_invocation_id'],held=end['held'],grant=end['grant'],
                 postguard=grant['postguard'],lease=reference(PREV/'split-v1/LEASE.json'))
    stream_ref=reference(PREV/'STREAMED_TERMINAL_BANK.json')
    stream=read(stream_ref)
    witness=read(inputs['prior_native_bank'])
    complete=read(inputs['bootstrap_full_read'])
    b,t=(read(pin) for pin in (previous['terminal_metadata'],inputs['terminal']))
    need(complete['exit']==0 and complete['receipt']==stream['witness']==inputs['prior_native_bank']
         and stream['input_completion']==inputs['bootstrap_full_read'] and stream['source']==b==witness['source']
         and stream['raw_archive_readback']==witness['raw_archive_readback']
         and witness['raw_archive_readback']['sha256']==inputs['bootstrap_sha256']
         and inputs['credential_binding']==previous['credential_binding'], 'bootstrap readback or route changed')
    catalog=read(previous['catalog'])
    names=[]
    for item,slot in ((b,73300335),(t,73307237)):
        name=Path(item['name']).name
        need(re.fullmatch(f'snapshot-{slot}-[1-9A-HJ-NP-Za-km-z]{{32,44}}\\.tar\\.zst',name)
             and item['storage_url']==f"gs://mainnet-beta-ledger-us-ny5/73007829/hourly/{name}#{item['generation']}"
             and [(r['generation'],int(r['size']),r['md5Hash'],r['crc32c']) for r in catalog if r['name']==item['name']]
             ==[(item['generation'],item['size'],item['md5_hash'],item['crc32c_hash'])], 'different next input identity')
        names.append(name)
    names_path=P/'checkpoints.txt'
    prior.persist(names_path,('\n'.join(names)+'\n').encode(),0o444)
    pair=dict(first=73300336,last=73307237,positions=6902,bootstrap=b,terminal=t,bootstrap_metadata=previous['terminal_metadata'],
              terminal_metadata=inputs['terminal'],predecessor_stream=stream_ref,prior_native_bank=inputs['prior_native_bank'],
              running_predecessor=track,schema='horizon-169-hourly-input-pair-v1',catalog=previous['catalog'],
              credential_binding=previous['credential_binding'],source_metadata=INPUTS)
    custody=prior.accepted(pair,inputs['predecessor'],end)
    pair_pin=persist_json(P/'CHECKPOINT_PAIR.json',pair,0o444)
    custody['checkpoint_pair']=pair_pin
    return pair_pin,persist_json(P/'PREDECESSOR_CUSTODY.json',custody),reference(names_path),inputs


def rewrite(text, mapping):
    need(all(k in text for k in mapping),'different inherited reader source')
    pattern='|'.join(re.escape(k) for k in sorted(mapping,key=len,reverse=True))
    result=re.sub(pattern,lambda m:mapping[m.group()],text)
    ast.parse(result)
    return result.encode()


def main():
    need(os.geteuid()==0 and __debug__, 'use the input owner with validation')
    repo=HERE.parents[1]
    rev=git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for source in (Path(__file__),Path(prior.__file__)):
        need(git(repo,'show',rev+':'+str(source.relative_to(repo)))==source.read_bytes(),'unpublished input operator')
    prior.package(PARENT)
    pair,custody,names,inputs=bind_inputs()
    old=PREV/'input-operator-v1'
    shared={'73293577-20261129-v1':'73300335-20261130-v1',PAIR_SHA:pair['sha256'],
            '47b30b0560fc273914433e8be20344c4d1d38daeda50f5ee12160d339033f3dc':inputs['bootstrap_sha256']}
    base=ROOT/'input-source-v2'
    ROOT.mkdir(mode=0o700,exist_ok=True)
    base.mkdir(mode=0o700,exist_ok=True)
    stage=shared|{"OP = ROOT/'input-operator-v1'":"OP = ROOT/'input-operator-v2'",
                  '73293577':'73300335','checkpoint_169_73286733_accounting':'checkpoint_169_73293577_accounting',
                  '7e4d7e539b164002a42840e5059fdfa9':'ab5081beed154caab3f733312250aacd',
                  'bcd20c83b88116a9c69df80a2910e103014fc3792043a9a5b49b2d40fba69fde':custody['sha256'],
                  'd6be17f97ff7bb62dab3d4ddc7702f03837689c781d2c3edbe54c54b250bf9dd':names['sha256'],
                  '1634787437083270,2112627774,1634787433986566,2117944272':'1634787433986566,2117944272,1634787435758338,2118417413'}
    stream=shared|{'SLOT = 73_300_335':'SLOT = 73_307_237','1634787433986566':'1634787435758338',
                   '(73_293_578, SLOT, 6_758)':'(73_300_336, SLOT, 6_902)',
                   '2_117_944_272':'2_118_417_413','from-73293577-independent':'from-73300335-independent'}
    members={}
    for name,mapping in (('stage.py',stage),('stream.py',stream)):
        path=base/name
        prior.persist(path,rewrite((old/name).read_text(),mapping),0o444)
        members[name]=(path,0o444)
    dest=ROOT/'input-operator-v2'
    installed=seal(dest,members,ROOT/'INPUT_OPERATOR_V2_PLAN.json')
    print(json.dumps(persist_json(ROOT/'INPUT_HANDOFF_V2.json',dict(revision=rev,operator=installed,pair=pair,custody=custody,
                     predecessor=inputs['predecessor'],next=['fixture','terminal','bootstrap']))))


if __name__=='__main__':
    main()
