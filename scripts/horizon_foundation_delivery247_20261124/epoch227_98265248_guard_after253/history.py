"""Exact failed V1 identity. No hash or scan of the unverified private archive."""
from pathlib import Path

V=Path('/var/lib/jetstreamer')
P=Path('/home/ubuntu/.jetstreamer-private')
H=V/'horizon227-checkpoint-98265248-retained-production-v1'
INCIDENT=dict(path=str(P/'queue-audit-20261210.vrXfEf6g/incident-063016-v1034-dec13-v1/incident.json'),
    sha256='1cc08ae9f5f302c5aa4f695cb37a2f4acf7c1efe3f09b7f82992e9d2fe739872')
LAUNCH=dict(path=str(H/'launch.json'),sha256='39c20fa002d4303e0530141efdeb332dcc2b1bcb864099794832f64a10ffbee0')
TERMINAL=dict(path=str(H/'terminal.json'),sha256='24f4ad65207a18883207d59ce235eeb7f6f15817e7401c7f49be87907bd0fcef')
PLAN=dict(path=str(H/'guard-plan.json'),sha256='3e15f945b191a730a2afb3472035c8af3941124b788a92bf69126bb60ed70e31')
PROFILE=dict(path=str(H/'profile.json'),sha256='320e3270a358031c464b9eac2056b7c9cc8cb8a6ab7d948cc30d591bb41d1a24')
DONOR=dict(path=str(V/'horizon227-checkpoint-98265248-retained-guard-build-dec13-v1/accepted-build.json'),
    sha256='bd2f884907332c2c2fe9f09cf059faed60c94c5030d44e0f2873c538e04433ac')
IID='7e91832df26c42c2bca4cc5cbe5b6aa2'
FAILED='7490ee241a064192a04587f5bd18fbf6'
VISIBLE=P/'qualification-227-v1625-retained-98265248-v1'
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98265248-v1.service'
ORIGINAL=dict(device=66305,inode=81835248,birth=[1797136359,477677321])
OUTPUT=dict(device=66305,inode=81835252,birth=[1797136359,477677321])


def check(read):
    event=read(INCIDENT)
    assert event['schema']=='foundation-unattended-restart-20261213-v1'
    assert event['all_interrupted_drained'] is True and event['reclaimed_bytes']==0
    assert event['publication_authorized'] is event['verification_accepted'] is False
    item=event['epochs']['227']
    launch,terminal,plan,profile=map(read,(LAUNCH,TERMINAL,PLAN,PROFILE))
    assert item['unit']==launch['unit']==plan['unit']==terminal['unit']==UNIT
    assert item['registration']==terminal['launch']==LAUNCH and item['terminal']==TERMINAL
    assert launch['profile']==PROFILE and launch['guard_plan']==PLAN and profile['guard_acceptance']==DONOR
    assert launch['run_root']==str(VISIBLE)==plan['worker_root']
    assert item['original_iid']==launch['invocation_id']==terminal['invocation_id']==plan['invocation_id']==IID
    assert item['replacement_iid']==FAILED and item['exit_properties']['InvocationID']==FAILED
    assert item['exit_properties']['ActiveState']==item['dispatch']['exit_properties']['ActiveState']=='failed'
    assert item['controller']['exit_properties']['ActiveState']=='inactive'
    for row in (item,item['dispatch'],item['controller']):
        st=row['exit_properties']
        assert st['MainPID']==st['ControlPID']=='0' and st['ControlGroup']==st['Job']==''
    assert item['guard_exit']['ActiveState']==item['timer_exit']['ActiveState']=='inactive'
    assert item['guard_drained'] is item['physically_drained'] is True
    assert terminal['producer_drained'] is terminal['guard_drained'] is True
    assert terminal['terminal_checkpoint_verified'] is terminal['publication_authorized'] is False
    assert type(terminal['exit_status']) is int and terminal['exit_status']==1 and terminal['terminal_accounts_hash'] is terminal['terminal_blockhash'] is None
    assert terminal['private_output']==dict(path=str(VISIBLE/'output/epoch-227-through-98265248.jet'),
        sha256='bf918b1042b65617827de7d597eca6ca21f3b50b3a7608349425295086e13012')
    split=plan['epoch227_split_storage']
    assert split['home_run_root']==ORIGINAL and OUTPUT.items()<=split['scope']['home_output'].items()
    assert split['scope']['invocation_id']==IID
    assert plan['maximum_root_physical_bytes']==(20<<30)+(80<<20)
    assert split['maximum_scratch_used_bytes']==(160<<30)-(64<<20)
    assert split['minimum_free_scratch_inodes']==1024
    return dict(incident=INCIDENT,original=LAUNCH,terminal=TERMINAL,guard=PLAN,profile=PROFILE,
        retained_backing=ORIGINAL,retained_output=OUTPUT,original_invocation=IID,failed_replacement=FAILED,
        launch_authorized=False,checkpoint_credit=False,retirement_authorized=False,reclaimed_bytes=0)
