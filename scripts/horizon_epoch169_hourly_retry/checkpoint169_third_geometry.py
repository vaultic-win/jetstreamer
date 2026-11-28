"""Price the held transition using both physical measurements from the preceding stopped attempt."""
PRE = '/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73265924-20261128-v2'
BEFORE=dict(path=PRE+'/split-v1/PRESTART.json',sha256='659feae282c417cbb7c11a87c22a9ea7e5aa202a24d251242263f3af8c53d851')
AFTER=dict(path=PRE+'/CHECKPOINT169_73265924_RETRY_PRICE_DECLINED_postguard_1795892741615409011.json',sha256='c40168bacacee930c4482be0ab46e409562224a5a5c5befc3c1e0b6245c174d1')
LOSS = 14_081_449_984
REQUIRED_GROWTH = 14_405_865_472
IMAGE_SEED = 2_301_952
ALLOWANCE = max(LOSS,REQUIRED_GROWTH)+IMAGE_SEED


def evidence(bound):
    pre,post=map(bound,(BEFORE,AFTER))
    def free(q): return min(q['current_free_home'],q['whole_roster']['available_home'])
    loss=pre['home_margin']-post['home_margin']
    growth=post['required_home']-pre['required_home']
    seed=pre['charged_169_remaining']-post['charged_169_remaining']
    if (pre['phase'],post['phase'],pre['fits'],post['fits'])!=('prestart','postguard',True,False) or not (
        pre['enrollment']==post['enrollment'] and pre['writer']==post['writer'] and pre['fleet']==post['fleet']
        and pre['guard_floor']==post['guard_floor'] and post['held_invocation']=='4a0b7748f744496c9635fd99b43766a8'
        and pre['charged_169_remaining']==4<<30 and pre['home_margin']==free(pre)-pre['required_home']
        and post['home_margin']==free(post)-post['required_home']
        and (loss,growth,seed)==(LOSS,REQUIRED_GROWTH,IMAGE_SEED) and loss==growth-(free(post)-free(pre))):
        raise ValueError('unrelated epoch 169 startup measurements')
    return dict(prestart=BEFORE,postguard=AFTER,margin_loss=loss,requirement_growth=growth,seed_physical=seed,allowance=ALLOWANCE)


def budget(whole, free, ram, fair, growth, mandatory, installed, phase):
    slack=min(whole['home_margin'],free-mandatory)
    pre=phase=='prestart'
    cushion=min(ALLOWANCE,max(0,slack)//3) if pre else 0
    floor=max(installed,fair+cushion)
    required=max(mandatory,floor+growth)
    # Reserve the historical drawdown until the actual measured postguard transition.
    # The seed is already allocated at the second measurement.
    reserve=ALLOWANCE if pre else 0
    margin=min(whole['home_margin'],free-required)-reserve
    ram_margin=min(whole['ram_margin'],ram-whole['required_ram'])
    return dict(guard_floor=floor,required_home=required,required_ram=whole['required_ram'],home_margin=margin,
                ram_margin=ram_margin,minimum_fair_floor=fair,unarmed_home_margin=slack,prestart_guard_cushion=cushion,
                measured_startup_drawdown=LOSS,measured_required_growth=REQUIRED_GROWTH,seed_physical_bytes=IMAGE_SEED,
                startup_allowance=reserve,conservative_home_requirement=required+reserve,
                fits=bool(whole['fits'] and min(margin,ram_margin)>=0 and (cushion>0 if pre else floor==installed)))
