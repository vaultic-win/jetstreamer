"""Rehearse refusal persistence and idempotent closure using the previous real native terminal."""
from copy import deepcopy
from pathlib import Path
import runpy
from types import SimpleNamespace

import checkpoint169_third_operator as op
from checkpoint169_registration import frozen,need,read
from following_prepare import save
from qualify_checkpoint169 import refused


def run(scratch,contract,joint,whole):
    fixture=scratch/'unreleased-169'
    fixture.mkdir(mode=0o700)
    gate=op.gate
    old_reader=runpy.run_path(contract.old['reader']['path'])
    previous=old_reader['api']()
    actual=read(op.CLOSURE)
    held=read(gate.HELD)
    # Model the fields added by the third gate on top of the actual second invocation's native evidence.
    native_indexes=read(frozen(op.NEW/'HELD_INDEX_ACCESS.json'))['actual']
    adapted=dict(native_indexes,unit=gate.UNIT,invocation=gate.IID,pid=held['producer_pid'],start_ticks=held['start_ticks'])
    def bound(pin):
        return dict(held,held_indexes=adapted) if pin==gate.HELD else read(pin)
    pins=dict(INTENT=gate.INTENT,PRESTART=gate.PRESTART,TERMINAL=gate.TERMINAL)
    def pinned(path):
        path=Path(path)
        if path.parent==fixture and path.stem in pins:
            r=pins[path.stem]
            return read(r),r
        return previous.pinned(path)
    l=SimpleNamespace(**(vars(previous)|dict(DATA=fixture,pinned=pinned,bound=bound)))
    # Exercise the deployed price() ordering with an explicit negative quote. Nothing can activate a unit here.
    launch=runpy.run_path(str(op.OP/'launch.py'))
    price=launch['price'];env=price.__globals__;post=dict(read(gate.REFUSAL),schema='horizon-169-checkpoint-73265924-third-fleet-price-v1')
    # This sample is to the closed V2 unit, so rejection must occur before any positive-price identity checks.
    env.update(l=l,enrollment=lambda:({'capacity':{'path':'fixture'}},gate.ENROLL),sealed_program=lambda _:Path('fixture'),
               runpy=SimpleNamespace(run_path=lambda _:{'quote':lambda **unused:post}))
    rejected=refused(lambda:price('postguard',gate.IID),'no current positive 169 fleet')
    recorded,observed=previous.pinned(fixture/'POST_GUARD_OBSERVED.json')
    need(recorded==post and not recorded['fits'] and recorded['home_margin']==-2254317916,'measured negative quote was lost')
    reason=save(fixture/'HELD_ABORT.json',dict(held=gate.HELD,invocation=gate.IID,observed_postguard=observed,
                account=gate.ACCOUNT,error_type='ValueError',error=rejected))
    probe=runpy.run_path(str(op.OP/'held169_outcome.py'))
    status=SimpleNamespace(native_end=old_reader['native_end'])
    args=(l,status,gate.HELD,gate.LEASE,gate.ENROLL,actual['pid1'])
    need(not (fixture/'UNRELEASED_GUARD_CLOSURE.json').exists(),'unexpected fixture state')
    initial=refused(lambda:probe['close'](*args),'unsealed held-gate closure')
    created=probe['close'](*args,create=True);again=probe['close'](*args)
    closed=read(created)
    need(again==created and closed['observed_postguard']==observed and closed['reason']==reason and closed['no_grant']
         and closed['image_path']==str(gate.IMAGE) and closed['pid1']==actual['pid1'] and closed['guards']==actual['guards'],
         'idempotent unreleased custody check differs from the native terminal')
    save(fixture/'GRANT.json',dict(fixture=True))
    unexpected=refused(lambda:probe['close'](*args),'unproven held owner closure')
    # Exercise the full 162 view using an in-memory third terminal and the actual V2 -> V1 -> Bank predecessor chain.
    sampled=deepcopy(whole)
    lane=sampled[op.ACCOUNT+'_accounting']
    d=op.NEW/'split-v1'
    def ref(name):return dict(path=str(d/(name+'.json')),sha256='4'*64)
    actor,lease,plan,intent,enroll,closure=[ref(name) for name in ('HELD_OWNER','LEASE','GUARD_PLAN','INTENT','ENROLLMENT','UNRELEASED_GUARD_CLOSURE')]
    iid='4'*32
    profile=previous.profile(44)
    owner=dict(phase='terminal',actor=actor,lease=lease,guard_plan=plan,invocation_id=iid,unit={'Id':op.UNIT},release=None,
               terminal=actual['pid1'],unreleased_guard_closure=closure)
    control={r['path']:v for r,v in [
        (actor,dict(producer_invocation_id=iid,producer_unit=op.UNIT,guard_plan=plan,intent=intent)),
        (lease,dict(unit=op.UNIT,donor=contract.info['previous_lease'],owner_enrollment=enroll,profile=profile)),
        (plan,dict(invocation_id=iid,unit=op.UNIT)),(intent,dict(lease=lease,profile=profile,canonical_publication_authorized=False)),
        (closure,dict(no_grant=True,held=actor,lease=lease,invocation=iid,pid1=actual['pid1'],enrollment=enroll))]}
    def joint_bound(pin):
        return control[pin['path']] if pin['path'] in control else read(pin)
    lane.update(charged=True,writer_enrolled=True,phase='terminal',enrollment=enroll,owner=owner)
    report=joint['report169'](sampled,joint_bound)
    need(report['invocation_id']==iid and report['grant'] is None and report['phase']=='terminal' and report['held']==actor,'missing no-grant 162 accounting')
    control[closure['path']]['held']=lease
    tampered=refused(lambda:joint['report169'](sampled,joint_bound),'unproven third 169 no-grant closure')
    return dict(actual_negative_home=recorded['home_margin'],quote_saved_before_rejection=True,repeated_closure=created==again,
                real_pid1=actual['pid1'],real_guard_count=len(actual['guards']),real_image=actual['image'],
                missing_custody=initial,unexpected_grant=unexpected,wrong_actor=tampered,third_report=report,
                controlled_receipt_overlay=True,production_started=False)
