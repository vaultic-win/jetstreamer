"""Synthetic E212 admission examples with E266 replay or verification and optional E256."""
from types import SimpleNamespace

G=1<<30
PHASES=('idle','replay','dispatch','verify','collect')


def fixture(C,P,phase,delivery):
    assert phase in PHASES and type(delivery) is bool
    N=C.N

    class Fixture(P.Example):
        def systemd(self,*args):
            if len(args)==5 and args[:2]==('systemctl','show') and args[2]==self.timer266:
                assert args[3:]==('-p','ActiveState,InvocationID,Unit')
                return '\n'.join(f'{k}={self.guard266[k]}' for k in args[4].split(','))
            return super().systemd(*args)

    fixture=Fixture(C,pipeline=delivery)
    fixture.timer266=N.GUARD.removesuffix('.service')+'.timer'
    fixture.guard266=dict(ActiveState='active',InvocationID='c'*32,Unit=N.GUARD)
    fixture.phase=phase
    fixture.expected_guards={fixture.guard}
    fixture.additional={}
    fixture.envelope=dict(disk=0,hard_ram=0,available_ram=0)
    # These are inputs to the retained actor's actual formula. Physical
    # observations are never taken here and these are not candidate quotes.
    cap=fixture.census['capacity']
    def registered(unit,index,cores,ram,current):
        row=P.owner(unit,index,cores,ram)
        fixture.additional[unit]=dict(row)
        fixture.rows[unit]=row
        fixture.census['owners'][unit]=dict(systemd=dict(row,Job='',SubState='running'),
                                             process_start_ticks=9000+index,memory_current_bytes=current)
        fixture.envelope['hard_ram']+=ram
        fixture.envelope['available_ram']+=ram-current
    if phase=='replay':
        registered(N.PRODUCER,6,'56-61',192*G,72*G)
        registered(N.WATCHER,7,'63',2*G,G//2)
        fixture.expected_guards.add(N.GUARD)
        fixture.census['periodic_guards']['266']=dict(timer=fixture.timer266,unit=N.GUARD,timer_invocation_id='c'*32)
        fixture.envelope['hard_ram']+=G
        fixture.envelope['available_ram']+=G
        # Sample an intermediate remaining disk obligation within the entire tree allowance.
        fixture.envelope['disk']=90*G
    if phase in ('dispatch','verify','collect'):
        stage=('dispatch','verify','collect').index(phase)
        work=phase=='verify'
        registered(N.VERIFIERS[stage],8+stage,'56-57' if work else '63',5*G if work else G,G//2)
        fixture.envelope['disk']=64<<20
    cap['required_hard_memory_bytes']+=fixture.envelope['hard_ram']
    cap['required_remaining_memory_bytes']+=fixture.envelope['available_ram']
    cap['required_disk_bytes']+=fixture.envelope['disk']
    return fixture


def inspect(f):
    roster=f.project()
    owners,guards,extra,disk,ram=f.fitter.live_scope(roster)
    assert guards==f.expected_guards and not extra and disk==ram==0
    f.fitter.assert_same_running(owners,f.census)
    assert owners.keys()==roster['owners'].keys()|set(owners).intersection(guards)
    for unit,expected in f.additional.items():
        assert owners[unit]==expected and unit not in f.fitter.SUPPORT
    forbidden={20,21,84,85}
    assert all(forbidden.isdisjoint(f.fitter.cpus(row['AllowedCPUs'])) for row in owners.values())
    if f.phase=='replay':
        assert f.policy.N.GUARD in guards and 62 not in forbidden
    mounts,held=f.actor.held_receiver_ram(owners)
    assert mounts==f.mounts and held==26*G
    cap=roster['capacity']
    values=eval(f.formula,dict(fs=SimpleNamespace(f_frsize=4096,f_bavail=1024*G//4096),mem=448*G,
                               cap=cap,disk=disk,ram=ram+held,EVIDENCE=f.actor.EVIDENCE))
    return values


def prove(C,P):
    prior=P.prove(C)
    results={}
    for delivery in (False,True):
        base=inspect(fixture(C,P,'idle',delivery))
        for phase in PHASES:
            f=fixture(C,P,phase,delivery)
            v=inspect(f)
            assert {k:base[k]-v[k] for k in base}==f.envelope
            if phase=='replay':
                f.rows[C.N.GUARD]=P.owner(C.N.GUARD,11,'62',G)
                assert inspect(f)==v
            if delivery:
                assert {k:results[phase][k]-v[k] for k in v}==prior['synthetic_margin_deltas']
            else:
                results[phase]=v
    return prior|dict(verified_synthetic_phases=list(PHASES),delivery_states=[False,True],
                      controller_projection_unchanged=True,held_fixture_bytes=26*G,
                      registered_266_owner_only=True,additional_266_surcharge_bytes=0)
