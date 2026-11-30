"""Prepare the exact ninth epoch 162 source. Bind eighth completion separately after its real drain."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horizon_epoch170_checkpoint_suffix"))
from following_prepare import need, read, reference, save

RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
HOME = Path('/home/sol/.jetstreamer-private')
PACKET = HOME / 'epoch162-ninth-input-20261130.CgA6AYLK'
PRIOR = RT / 'epoch162-eighth-replay-20261129-v1'
UNIT = 'horizon-qualify-162-eighth-replay-20261129-v1.service'
IID = '26057698abea4e68b32b32ac5e612426'
BOOT, FIRST, LAST = 70040023, 70040024, 70046940
TERMINAL_META = dict(path=str(PACKET/'GCS_70046940.json'),sha256='922b36709afda65d1eec4b7d57b43f17b54fee680b73703ca082e3b659b37bc7')
EIGHTH_SCOPE = dict(path=str(PRIOR/'SCOPE_54.json'),sha256='aa21e0db5f4cca9246c2a9c0743a1cc8ebc3a8c132c007d63ab8650308b15cd3')
EIGHTH_READ = dict(path=str(RT/'epoch162-eighth-input-20261129-v1/TERMINAL_READ_COMPLETE.json'),sha256='510a0e86b987ac4d62879708c8dd0bc1a7b88dd3fecd32481cd94927a778c3b9')
HELD = dict(path=str(PRIOR/'split-v1/HELD_OWNER.json'),sha256='48b4183728d1de1dbdbae6b0ef40d2fc5df3d75825fc24f204f64075d6934e01')
GRANT = dict(path=str(PRIOR/'split-v1/GRANT.json'),sha256='2d6c4280a508ead0072b93fdeef91774ea1813a0a9ad9e4267d2607d25bc2899')
VERSION_LIST = dict(path=str(HOME/'epoch162-sixth-input-20261128-v1/NY5_HOURLY_ALL_VERSIONS.txt'),sha256='7d327ecdc9cf1abfbfbe0210e11084976df23e7d62168442ab885ad5ae123b0a')
SUCCESS = '7ad2d189f7e94e70a38c781354912448'


def identity(path):
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and path.resolve(strict=True)==path,'indirect original '+str(path))
    return [st.st_dev,st.st_ino,st.st_size,st.st_ctime_ns,st.st_mtime_ns]


def sources():
    eighth, readback, terminal = read(EIGHTH_SCOPE),read(EIGHTH_READ),read(TERMINAL_META)
    witness = read(readback['receipt'])
    boot = readback['source']
    need(eighth['unit']==UNIT and eighth['last_slot']==BOOT and read(HELD)['producer_invocation_id']==IID and
         read(GRANT)['iid']==IID and read(GRANT)['held']==HELD and readback['exit']==0 and
         readback['pid1']['MESSAGE_ID']==SUCCESS and readback['pid1']['INVOCATION_ID']==witness['invocation_id'] and
         witness['source']==boot and witness['bank']['slot']==BOOT and witness['bank']['epoch']==162 and
         witness['bank']['slot_complete'] and not witness['payload_stored'] and
         witness['raw_archive_readback']['bytes']==boot['size'] and
         all(boot[k]==witness['raw_archive_readback'][k] for k in ('md5_hash','crc32c_hash')), 'different eighth Bank or owner')
    need(boot['generation']=='1634787251009643' and terminal['generation']=='1634787216756132' and
         (terminal['size'],terminal['md5_hash'],terminal['crc32c_hash'])==(1806581309,'pdLMNtuvzfHQ5wzjmjIyhg==','zCP/hQ=='),
         'different ninth object generation or bytes')
    catalog = Path(VERSION_LIST['path'])
    need(reference(catalog)==VERSION_LIST,'versioned NY5 catalog changed')
    pattern = re.compile(r'gs://mainnet-beta-ledger-us-ny5/69983760/hourly/snapshot-(\d+)-[1-9A-HJ-NP-Za-km-z]+\.tar\.zst#\d+')
    pair = sorted((int(m[1]),m[0]) for line in catalog.read_text().splitlines()
                  if (m:=pattern.fullmatch(line.strip())) and BOOT <= int(m[1]) <= LAST)
    need(pair==[(BOOT,boot['storage_url']),(LAST,terminal['storage_url'])] and len(pair)==2,
         'intervening or mismatched source generation')
    originals=read(eighth['original_inodes'])
    for row in originals['originals']:
        need(identity(Path(row['source']))==row['identity'],'changed resident original')
    prev=read(eighth['original_slot_coverage'])
    path=Path(prev['source']); raw=path.read_bytes()
    require_sha=next(x['sha256'] for x in read(prev['manifest'])['entries'] if x['epoch']==162)
    need(identity(path)==prev['source_identity'] and len(raw)==432000*12 and sha256(raw).hexdigest()==require_sha==prev['independent_raw_sha256'],'different epoch 162 index')
    start=FIRST-162*432000; segment=raw[start*12:(start+LAST-FIRST+1)*12]
    ranges=list(struct.iter_unpack('<QI',segment))
    encoded=[(FIRST+i,offset,length) for i,(offset,length) in enumerate(ranges) if length>0]
    need(len(ranges)==6917 and len(encoded)==6300 and encoded[0][0]==FIRST and encoded[-1][0]==LAST and
         all(a[1]+a[2]<=b[1] for a,b in zip(encoded,encoded[1:])) and sum(r[2] for r in encoded)==2277806772
         and sha256(segment).hexdigest()=='8d4cc4ee16a84e6f9eb9d8d588fb944186b2ed13033152ccbbd2b0352789e7ae','different original slot coverage')
    return dict(schema='horizon-162-ninth-source-v1',epoch=162,first=FIRST,last=LAST,positions=len(ranges),
                bootstrap=boot,terminal=terminal,terminal_metadata=TERMINAL_META,bootstrap_read=EIGHTH_READ,
                bootstrap_witness=readback['receipt'],bootstrap_sha256=witness['raw_archive_readback']['sha256'],
                prior_scope=EIGHTH_SCOPE,prior_held=HELD,prior_grant=GRANT,version_list=VERSION_LIST,
                resident=eighth['original_inodes'],source_index=reference(path),source_index_manifest=prev['manifest'],
                encoded_positions=len(encoded),skipped_positions=len(ranges)-len(encoded),
                indexed_bytes=sum(x[2] for x in encoded),interval_sha256=sha256(segment).hexdigest(),
                source_only=True,archive_publication_authorized=False)


def bind():
    source = sources()
    closed = PRIOR/'split-v1/TERMINAL.json'
    need(closed.is_file(),'eighth interval has no retained terminal receipt yet')
    pin=reference(closed);end=read(pin);a=end['archive'];m=a['typed_manifest'];bank=m['terminal'];w=read(source['bootstrap_witness'])
    need(end['private_checkpoint_matched'] and not end['complete_epoch'] and not end['canonical_writes']
         and end['grant']==GRANT and end['held']==HELD and end['pid1']['MESSAGE_ID']==SUCCESS
         and m['epoch']==162 and m['output_slot_start']==70032961 and m['output_slot_count']==7063 and bank['slot']==BOOT
         and bank['slot_complete'] and m['archive_sha256']==a['sha256']
         and bank['bank_hash']==w['bank']['bank_hash'] and bank['accounts_hash']==w['accounts_hash']
         and end['terminal_bank']['checkpoint'][:3]==[str(BOOT),bank['bank_hash'],bank['accounts_hash']],
         'different eighth closed interval or Bank')
    mounts = read(HELD)['mounts']
    image = Path(end['image_path'])
    current = image.lstat()
    need(image == HOME/'epoch162-eighth-replay-20261129-v1/mutable.ext4' and
         image.resolve(strict=True) == image and str(image) == mounts['backing'] and
         stat.S_ISREG(current.st_mode) and current.st_nlink == 1 and not current.st_mode & 0o222 and
         [current.st_dev, current.st_ino, current.st_size] == end['image'] == mounts['image'] and
         a['kernel_backing'] == '/' + str(image.relative_to('/home/sol')) and
         not end['resource_credit_bytes'] and not end['whole_archive_playback'] and
         not read(GRANT)['canonical_publication_authorized'], 'eighth retained image or custody differs')
    native=subprocess.check_output(['journalctl','-q','--no-pager','-o','json','--cursor='+end['pid1']['__CURSOR'],'-n','1',
            '_PID=1','_UID=0','UNIT='+UNIT,'INVOCATION_ID='+IID,'MESSAGE_ID='+SUCCESS],timeout=15)
    event=json.loads(native);need(all(event.get(k)==v for k,v in end['pid1'].items()),'different PID1 terminal')
    for unit in (UNIT,UNIT.replace('-qualify-','-guard-'),UNIT.replace('-qualify-','-guard-').replace('.service','.timer')):
        result=subprocess.run(['systemctl','show','--all','-p','Id,ActiveState,Job,ControlGroup,MainPID,ControlPID','--',unit],capture_output=True,text=True,timeout=15)
        state=dict(line.split('=',1) for line in result.stdout.splitlines())
        need(result.returncode in (0,4) and state['Id']==unit and state['ActiveState']=='inactive' and not state['Job'] and
             not state.get('ControlGroup') and state.get('ControlPID','0')==state.get('MainPID','0')=='0' and
             not (Path('/sys/fs/cgroup/system.slice')/unit).exists(),'eighth producer or guard has not drained')
    return save(PACKET/'CHECKPOINT_PAIR_METADATA.json',dict(source,eighth_closure=pin))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','check','bind'])
    args=parser.parse_args()
    os.umask(0o077)
    value=bind() if args.action=='bind' else sources()
    if args.action=='prepare':
        value=save(PACKET/'NINTH_INPUT_SOURCE.json',value)
    print(json.dumps(value,sort_keys=True))
