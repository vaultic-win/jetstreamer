def report169(whole, bound):
    """Identify the actual 169 loan for a fifth 162 quote, including a genuinely held start."""
    previous = predecessor169(whole,bound)
    lane = whole['checkpoint_169_73265924_accounting']
    custody = lane['previous']
    need(previous['phase']=='terminal' and custody['grant']==GRANT and custody['held']==HELD
         and custody['lease']==SUCCESSOR_LEASE and custody['previous_invocation']==SUCCESSOR_IID
         and custody['terminal']==lane['predecessor'] and bound(custody['terminal'])['grant']==GRANT,
         'unverified previous 169 custody')
    owner = lane['owner']
    if not owner:
        need(lane['phase']=='precharged' and lane['resident_bytes']==0, 'unidentified 169 owner')
        return previous
    root = ROOT/'epoch169-from-73265924-20261128-v1'
    held, lease = bound(owner['actor']),bound(owner['lease'])
    intent = bound(held['intent'])
    plan = bound(owner['guard_plan'])
    iid = owner['invocation_id']
    phase = owner['phase']
    need(lane['charged'] and lane['writer_enrolled'] and phase==lane['phase'] and iid!=SUCCESSOR_IID
         and owner['actor']['path']==str(root/'split-v1/HELD_OWNER.json') and owner['lease']['path']==str(root/'split-v1/LEASE.json')
         and owner['guard_plan']==held['guard_plan'] and intent['lease']==owner['lease'] and lease['donor']==SUCCESSOR_LEASE
         and iid==held['producer_invocation_id']==plan['invocation_id'] and owner['unit']['Id']==plan['unit']==held['producer_unit']==lease['unit']
         and lease['unit']=='horizon-qualify-169-from-73265924-20261128-v1.service'
         and lane['enrollment']==lease['owner_enrollment'] and intent['profile']==lease['profile']
         and lease['profile']['combined_ram']==49*G and not intent['canonical_publication_authorized'],
         'foreign 169 lease or held actor')
    grant = None
    grant_path = root/'split-v1/GRANT.json'
    if phase=='held':
        import os
        need(not owner['release'] and not os.path.lexists(grant_path) and not lane['resident_bytes'],
             'unexpected grant while held')
    else:
        from hashlib import file_digest
        import stat
        node = grant_path.lstat()
        need(grant_path.resolve(strict=True)==grant_path and stat.S_ISREG(node.st_mode) and node.st_uid==0
             and not node.st_mode&0o222 and node.st_nlink==1, 'unsealed 169 grant')
        with grant_path.open('rb') as stream:
            grant = dict(path=str(grant_path),sha256=file_digest(stream,'sha256').hexdigest())
        release = bound(grant)
        post = bound(release['postguard'])
        need(phase in ('bootstrap','worker','terminal') and iid==release['iid']==post['held_invocation']
             and release['held']==owner['actor'] and release['writer']==post['enrollment']==lane['enrollment']
             and release['profile']==lease['profile'] and post['fits'] and post['phase']=='postguard'
             and not release['canonical_publication_authorized'] and (phase=='terminal' or owner['release']==grant),
             '169 release belongs to a different booking')
    if phase!='terminal':
        need(owner['unit']['InvocationID']==iid and int(owner['unit']['MainPID'])==held['producer_pid'],
             '169 guard protects a different running process')
    return dict(phase=phase,invocation_id=iid,unit=lease['unit'],held=owner['actor'],lease=owner['lease'],
                grant=grant,guard_plan=owner['guard_plan'],start_intent=held['intent'],guard_floor=lane['observed_floor'],
                remaining_home_and_control=lane['additional_home'],resident_bytes=lane['resident_bytes'])


def protect170(candidate,whole):
    lane = whole['checkpoint_169_73265924_accounting']
    if not lane['charged'] or lane['phase']=='terminal':
        return candidate
    joint = whole['fifth162_simultaneous_runways']
    growth = joint['total']-joint['epoch170']+candidate['candidate_170_growth_bytes']
    required = max(candidate['required_home'],whole['checkpoint169_73265924_joint_guard_requirement'],candidate['guard_floor']+growth)
    home = min(candidate['home_margin'],candidate['available_home']-required-candidate['shared_drawdown_allowance'])
    return dict(candidate,required_home=required,home_margin=home,fits=candidate['fits'] and home>=0,
                protected_169_remaining=joint['epoch169'])
