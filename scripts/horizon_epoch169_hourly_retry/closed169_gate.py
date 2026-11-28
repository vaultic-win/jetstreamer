"""Authenticate the stopped, unreleased epoch 169 gate and its retained image."""
import os
from pathlib import Path
import stat

IID = '4a0b7748f744496c9635fd99b43766a8'
UNIT = 'horizon-qualify-169-from-73265924-20261128-v2.service'
ROOT = Path('/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73265924-20261128-v2')
DATA = ROOT/'split-v1'
IMAGE = Path('/home/sol/.jetstreamer-private')/ROOT.name/'mutable.ext4'


def ref(path,digest):
    return dict(path=str(path),sha256=digest)


TERMINAL = ref(DATA/'TERMINAL.json','87e57dddbefae99903652d918761fb6b9c39037c7d888784054f77fc11d8612e')
HELD = ref(DATA/'HELD_OWNER.json','10ef48312131d29ccf7580291b57a2f730074b02bc6063f12e5f70bacd2acdb2')
LEASE = ref(DATA/'LEASE.json','ab08d794f3852bee0c5bac6d443ac5615421242483286812e95a2429fdf33bdb')
INTENT = ref(DATA/'INTENT.json','a5a78430671414d1dfd7b36344e274283512624c158e36a1cd823e69eea3c5e8')
PLAN = ref(DATA/'GUARD_PLAN.json','eb82e7fe0d6fe0c3caf32d87f77337419e8434a39fb59fbb31f345340a8f99be')
PRESTART = ref(DATA/'PRESTART.json','659feae282c417cbb7c11a87c22a9ea7e5aa202a24d251242263f3af8c53d851')
REFUSAL = ref(ROOT/'CHECKPOINT169_73265924_RETRY_PRICE_DECLINED_postguard_1795892741615409011.json','c40168bacacee930c4482be0ab46e409562224a5a5c5befc3c1e0b6245c174d1')
ENROLL = ref(ROOT/'CHECKPOINT169_73265924_RETRY_ENROLLMENT.json','4815f04560b754dae27cb4064454c4ad62b4ac338d8d54ecb1a79d9381bdff46')
FIELD = 'current_private169_from_73265924_retry'
ACCOUNT = 'checkpoint_169_73265924_retry_accounting'


def need(ok,message):
    if not ok:
        raise ValueError(message)


def validate(bound, iid, unit, held, lease, enrollment, native_end):
    need((iid,unit,held,lease,enrollment)==(IID,UNIT,HELD,LEASE,ENROLL),'foreign unreleased 169 owner')
    end,actor,booking,intent,plan,pre,post=map(bound,(TERMINAL,HELD,LEASE,INTENT,PLAN,PRESTART,REFUSAL))
    lane=post['whole_roster'][ACCOUNT]
    node=IMAGE.lstat()
    need(end['held']==HELD and end['pid1']==native_end and native_end['MESSAGE_ID']=='7ad2d189f7e94e70a38c781354912448'
         and end['disposition']=='closed-before-release' and not any(end[k] for k in ('canonical_writes','private_checkpoint_matched','complete_epoch','resource_credit_bytes'))
         and actor['producer_invocation_id']==plan['invocation_id']==post['held_invocation']==IID
         and actor['producer_unit']==plan['unit']==booking['unit']==pre['unit']==post['unit']==UNIT
         and actor['intent']==INTENT and actor['guard_plan']==PLAN and intent['lease']==LEASE
         and intent['prestart']==booking['prestart']==PRESTART and intent['profile']==booking['profile']==pre['profile']==post['profile']
         and pre['enrollment']==post['enrollment']==booking['owner_enrollment']==ENROLL
         and pre['fits'] and not post['fits'] and pre['phase']=='prestart' and post['phase']=='postguard'
         and post['home_margin']==-2254317916 and post['ram_margin']==7412529152 and pre['guard_floor']==post['guard_floor']==plan['minimum_free_bytes']
         and pre['fleet']==post['fleet'] and pre['writer']==post['writer'] and not pre['held_invocation']
         and lane['phase']=='held' and lane['owner']['actor']==HELD and lane['owner']['lease']==LEASE
         and lane['owner']['guard_plan']==PLAN and not lane['owner']['release'] and not lane['resident_bytes']
         and end['image_path']==str(IMAGE)==actor['mounts']['backing'] and IMAGE.resolve(strict=True)==IMAGE
         and stat.S_ISREG(node.st_mode) and node.st_nlink==1 and node.st_uid==0 and not node.st_mode&0o222
         and end['image']==actor['mounts']['image']==[node.st_dev,node.st_ino,node.st_size]==[64512,114508275,4<<30]
         and not any(os.path.lexists(x) for x in (DATA/'GRANT.json',DATA/'POST_GUARD.json',ROOT/'barrier/allow')),
         'unreleased 169 terminal, retained inode, guard or negative quote changed')
    return dict(terminal=TERMINAL,held=HELD,lease=LEASE,intent=INTENT,guard_plan=PLAN,prestart=PRESTART,
                refusal=REFUSAL,enrollment=ENROLL,invocation=IID,unit=UNIT,image=end['image'],image_path=str(IMAGE),
                physical_bytes=node.st_blocks*512,no_grant=True,resource_credit_bytes=0)
