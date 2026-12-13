"""Pinned metadata request; no network or payload access at import."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
PREV=91685157
LAST=91692166
FIRST=91635542
RPC="https://api.mainnet-beta.solana.com"
CAPTURE=Path('/home/ubuntu/.jetstreamer-private/epoch212-91692166-header-capture-dec13-v1')
HEADER=dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)
PREFIX='gs://mainnet-beta-ledger-us-ny5/91583512/hourly/'
OBJECTS={
 'bootstrap':dict(name='snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst',generation='1629232349262936',size=8615654334,crc32c='nhIyuw==',md5='EWCDVnSuRohQ5QCPfSqOyA=='),
 'seam':dict(name='snapshot-91685157-GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG.tar.zst',generation='1629232332809949',size=8666033767,crc32c='euDULw==',md5='V6XTAEPqDAIp528eWU812w=='),
 'terminal':dict(name='snapshot-91692166-5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t.tar.zst',generation='1629232342933916',size=8672408392,crc32c='YoSOhQ==',md5='F142sHRkFxmwdAljjdqJNw==')}
DEADLINE_SECONDS=900
MAXIMUM_FILE_BYTES=1<<20
MAXIMUM_TOTAL_BYTES=32<<20

def uri(role):
 r=OBJECTS[role];return PREFIX+r['name']+'#'+r['generation']
def ranges():return [(start,min(start+499,LAST)) for start in range(PREV+1,LAST+1,500)]
def request(name,method,params):return dict(jsonrpc='2.0',id=name,method=method,params=params)
def pages():return [request(f'blocks-{a}-{b}','getBlocks',[a,b,{'commitment':'finalized'}]) for a,b in ranges()]
def boundary(slot):return request(f'block-{slot}','getBlock',[slot,HEADER])
def object_identity(role,row):
 r=OBJECTS[role];name='91583512/hourly/'+r['name'];bucket='mainnet-beta-ledger-us-ny5'
 assert row['bucket']==bucket and row['name']==name
 def decimal(value):
  assert type(value) is int or (type(value) is str and value.isascii() and value.isdecimal())
  return int(value)
 assert decimal(row['generation'])==int(r['generation']) and decimal(row['size'])==r['size']
 identities={'storage_url':uri(role),'id':bucket+'/'+name+'/'+r['generation']}
 assert any(key in row for key in identities),'missing versioned object identity'
 for key,expected in identities.items():
  if key in row:assert row[key]==expected,'conflicting object identity alias'
 for aliases,expected in [(('crc32c_hash','crc32c'),r['crc32c']),(('md5_hash','md5Hash'),r['md5'])]:
  assert any(key in row for key in aliases),'missing required digest'
  for key in aliases:
   if key in row:assert row[key]==expected,'conflicting digest alias'
 return dict(bucket=bucket,name=name,generation=r['generation'],size=r['size'],crc32c=r['crc32c'],md5=r['md5'],etag=row.get('etag'))
def finalized_page(query,response):
 assert response['jsonrpc']=='2.0' and response['id']==query['id'] and 'error' not in response
 value=response['result'];assert type(value) is list and len(value)<=500
 a,b,_=query['params'];assert value==sorted(set(value)) and all(type(x) is int and a<=x<=b for x in value)
 return value

def assess(slots,edges):
 assert slots==sorted(set(slots)) and len(slots)>=2 and slots[-1]==LAST and all(PREV<s<=LAST for s in slots)
 assert set(edges)=={str(s) for s in (PREV,slots[0],LAST)}
 old,first,last=(edges[str(s)] for s in (PREV,slots[0],LAST))
 assert old['blockhash']=='5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS' and old['blockHeight']==81890300
 assert first['parentSlot']==PREV and first['previousBlockhash']==old['blockhash'] and first['blockHeight']==old['blockHeight']+1
 assert last['blockHeight']==old['blockHeight']+len(slots) and last['parentSlot']==slots[-2]
 assert all(type(row['blockhash']) is str and row['blockhash'] for row in edges.values())
 assert all(not row.get('transactions') and not row.get('rewards') for row in edges.values()),'header capture must contain no transaction or reward bodies'
 return dict(first_new=slots[0],new_positions=LAST-PREV,new_blocks=len(slots),new_skips=LAST-PREV-len(slots),full_positions=LAST-FIRST+1,full_blocks=43300+len(slots),full_skips=6316+LAST-PREV-len(slots),terminal_blockhash=last['blockhash'],finalized=True,index_comparison_pending=True)
