"""Exercise the unchanged fitter on synthetic ownership and capacity records only.

This module never inspects systemd, /proc, an archive or a mount. It extracts
only the named functions from the SHA-checked implementations and supplies
in-memory inputs. Its result cannot authorize admission.
"""
import ast
import copy
import hashlib
from pathlib import Path
from types import SimpleNamespace

G=1<<30


def selected(p,functions,constants,**environment):
    tree=ast.parse(p.read_bytes())
    body=[n for n in tree.body if
          (isinstance(n,ast.FunctionDef) and n.name in functions) or
          (isinstance(n,ast.Assign) and len(n.targets)==1 and
           isinstance(n.targets[0],ast.Name) and n.targets[0].id in constants)]
    assert len(body)==len(functions)+len(constants)
    exec(compile(ast.Module(body=body,type_ignores=[]),str(p),'exec'),environment)
    return SimpleNamespace(**{key:environment[key] for key in (*functions,*constants)})


def sources(policy):
    model=policy.prior(212)
    policy.preserved(model)
    assembly=Path(model['support'][3]['ref']['path'])
    project=Path(model['support'][5]['ref']['path'])
    actor=Path(model['package'])/'verify-private.py'
    assert policy.ref(actor)==model['members']['verify-private.py']['ref']
    return assembly,project,actor


def owner(unit,index,cpu,ram):
    return dict(Id=unit,ActiveState='active',InvocationID=f'{index:032x}',MainPID=str(2000+index),
                ControlGroup='/system.slice/'+unit,AllowedCPUs=cpu,MemoryMax=str(ram),MemorySwapMax='0')


class Example:
    def __init__(self,policy,pipeline=True):
        assembly,project,actor=sources(policy)
        self.policy=policy
        self.projection=selected(project,{'project'},{'CONTROLLER','PRODUCER'},copy=copy)
        self.fitter=selected(assembly,{'props','running','cpus','checked_guard_timers','live_scope','assert_same_running'},
                             {'PREFIXES','OWNER','SUPPORT'},BASE=policy.V,run=self.systemd,time=SimpleNamespace(time=lambda:1000))
        self.publisher=policy.Q.PUBLISHER
        self.controller=self.projection.CONTROLLER
        self.producer=self.projection.PRODUCER
        self.dispatch='foundation-212-91677935-retained-verification-dispatch-v1.service'
        self.guard='horizon-fixture-protective.service'
        self.timer=self.guard.removesuffix('.service')+'.timer'
        self.rows={
            self.dispatch:owner(self.dispatch,1,'25',G),
            self.producer:owner(self.producer,2,'26',144*G),
            self.controller:owner(self.controller,3,'27',G//2),
        }
        if pipeline:self.rows[self.publisher]=owner(self.publisher,4,'48-51',32*G)
        self.timer_row=dict(ActiveState='active',InvocationID='a'*32,Unit=self.guard)
        self.census=dict(schema='foundation-active-capacity-census-v1',recorded_unix_seconds=995,
            publication_authorized=False,admission_issued=False,
            owners={u:dict(systemd=dict(row,Job='',SubState='running'),process_start_ticks=7000+i)
                    for i,(u,row) in enumerate(self.rows.items()) if u!=self.controller},
            checkpoint_227_controllers=[dict(self.rows[self.controller],Job='')],
            periodic_guards={'227':dict(timer=self.timer,unit=self.guard,timer_invocation_id='a'*32)},
            active_diagnostic_227_registration={'path':'synthetic-registration','sha256':'d'*64},
            capacity=dict(host_total_memory_bytes=512*G,available_memory_bytes=448*G,
                required_hard_memory_bytes=sum(int(d['MemoryMax']) for d in self.rows.values()),
                required_remaining_memory_bytes=(96+(32 if pipeline else 0))*G,
                available_disk_bytes=1024*G,required_disk_bytes=(256+int(pipeline))*G,
                active_delivery_256_evidence_bytes=G if pipeline else 0,checkpoint_227_controller_memory_bytes=G//2))
        self.identity=dict(owner=self.rows[self.controller].copy(),process_start_ticks=7800,end_start_ticks=7800,
            cpus=[27],uids=['0']*4,argv=['synthetic-controller'],boot_id='b'*32,
            interpreter={'path':'synthetic-interpreter'},invocations=[self.rows[self.controller]['InvocationID']],
            cgroup='0::/system.slice/'+self.controller+'\n')
        self.config=dict(controller_unit=self.controller,producer_unit=self.producer,controller_start_ticks=7800,
            controller_owner=self.rows[self.controller].copy(),argv=self.identity['argv'],boot_id='b'*32,
            interpreter=self.identity['interpreter'],producer_launch=self.census['active_diagnostic_227_registration'],
            producer_invocation=self.rows[self.producer]['InvocationID'],producer_pid=int(self.rows[self.producer]['MainPID']),
            producer_start_ticks=self.census['owners'][self.producer]['process_start_ticks'])
        if pipeline:
            # Native charges the full cap to hard RAM and cap minus current
            # to growth. The values below are fixture values, never a reading.
            self.census['owners'][self.publisher]['memory_current_bytes']=8*G
            self.census['capacity']['required_remaining_memory_bytes']-=8*G
        self.mounts={'held-fixture':dict(active=False,application_ram_bytes=26*G),
                     self.producer:dict(active=True,application_ram_bytes=G)}
        self.actor=selected(actor,{'held_receiver_ram'},{'EVIDENCE'},hashlib=hashlib,Path=Path,
            runpy=SimpleNamespace(run_path=lambda path:{'receivers':lambda:self.mounts}))
        dispatch=next(n for n in ast.parse(actor.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=='dispatch')
        expressions=[n.value for n in ast.walk(dispatch) if isinstance(n,ast.Assign) and
                     any(isinstance(z,ast.Name) and z.id=='margins' for z in n.targets)]
        assert len(expressions)==1
        self.formula=compile(ast.Expression(expressions[0]),'<actor margins>','eval')

    def systemd(self,*command):
        # The exact caller is the retained running()/props() implementation.
        if command==('systemctl','list-units','--type=service','--state=running,activating','--plain','--no-legend'):
            return '\n'.join([u+' loaded active running' for u in self.rows]+['ordinary.service loaded active running'])
        assert command[:2]==('systemctl','show') and command[3]=='-p' and len(command)==5
        unit=command[2]
        row=self.timer_row if unit==self.timer else self.rows[unit]
        return '\n'.join(k+'='+row[k] for k in command[4].split(','))

    def project(self):
        before=copy.deepcopy(self.census)
        result=self.projection.project(self.census,self.config,self.identity)
        assert self.census==before and result['capacity']==self.census['capacity']
        assert set(result['owners'])==set(self.census['owners'])|{self.controller}
        assert all(result['owners'][u]==item for u,item in before['owners'].items())
        return result

    def sample(self):
        projected=self.project()
        owners,guards,extra,disk,ram=self.fitter.live_scope(projected)
        assert guards=={self.guard} and not extra and disk==ram==0
        assert self.publisher not in self.fitter.SUPPORT
        self.fitter.assert_same_running(owners,self.census)
        mounts,held=self.actor.held_receiver_ram(owners)
        assert mounts==self.mounts and held==26*G
        cap=self.census['capacity']
        margins=eval(self.formula,dict(fs=SimpleNamespace(f_frsize=4096,f_bavail=1024*G//4096),mem=448*G,
                                       cap=cap,disk=disk,ram=ram+held,EVIDENCE=self.actor.EVIDENCE))
        assert all({20,21,84,85}.isdisjoint(self.fitter.cpus(d['AllowedCPUs'])) for d in owners.values())
        if self.publisher in owners:
            assert owners[self.publisher]==self.rows[self.publisher]
            assert self.fitter.cpus(owners[self.publisher]['AllowedCPUs'])=={48,49,50,51}
        return owners,margins


def prove(policy):
    with_publisher=Example(policy)
    active,margins=with_publisher.sample()
    idle,released=Example(policy,False).sample()
    assert set(active)==set(idle)|{policy.Q.PUBLISHER}
    delta={k:released[k]-margins[k] for k in margins}
    assert delta==dict(disk=G,hard_ram=32*G,available_ram=24*G)
    # Membership may change only for exact timer-owned guards. The projected
    # controller and delivery must survive both full owner comparisons.
    with_publisher.rows[with_publisher.guard]=owner(with_publisher.guard,5,'28',G)
    with_publisher.fitter.assert_same_running(active,with_publisher.census)
    return dict(synthetic=True,admission_issued=False,live_observation=False,
                publisher=policy.Q.PUBLISHER,projection_preserved=True,
                publisher_fixture_current_bytes=8*G,available_ram_delta_is_fixture_only=True,synthetic_margin_deltas=delta,
                processor_exclusion=[20,21,84,85],supplemental_publisher_charges=0)
