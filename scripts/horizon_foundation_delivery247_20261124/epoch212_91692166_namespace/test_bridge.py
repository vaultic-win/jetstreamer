"""Exercise the E212 admission boundary with saved E264 history and in-memory E253 examples."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'test_metadata.py'))
B=T['P']['B']
Q=B['Q']
I=B['I']
M=T['M']
O=runpy.run_path(str(HERE.parent/'epoch253_staged_compilers_v3/operators.py'))
K=O['K']
OLD=B['ORIGINAL']
READ=T['read']
REF=T['REPORT']
CT=READ(REF)
AT=Q['timestamp'](READ(CT['observer'])['recorded_at_utc'])
END=READ(CT['observer'])['cadence']['next_routine_observation_not_before_utc']
BAD=T['EXCEPT']+(AttributeError,)
UNIT=B['UNIT']
STATE=B['STATE']
V=B['V']
PIN=B['pin']


def sha(name):
    return hashlib.sha256(str(name).encode()).hexdigest()


def dummy(path):
    return PIN(path,sha(path))


# Use an in-memory later report with a disjoint dictionary key. The original
# E212 qualification must still see its genuine historical report unchanged.
LATER=dummy(Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v999999/completion.json')
LATER_BASE=Path(LATER['path']).parent


def links(phase):
    return B['arguments'](OLD,[sha(n) for n in B['NAMES']],sha('claim') if phase else None,
                          sha('completion') if phase==2 else None)


def controls():
    docs={}
    def put(ref,body):
        docs[ref['path']]=body
        return ref
    values,review=O['generate'](*O['REVISIONS'],B['RESTORED'],O['PRIOR'])
    assert review['prepared']==B['PREPARED']
    prepared=json.loads(values['prepared-kits.json'])
    assert prepared==READ(B['PREPARED'])
    sealed=READ(B['SEALED'])
    s=links(0)['staged']
    controls={}
    for i,role in enumerate(B['ROLES']):
        kit=B['KITS'][role]
        old=copy.deepcopy(READ(OLD[role]))
        data=prepared[role]
        deps=data['compiled_depfiles']
        iid=str(i+5)*32
        unit=data['unit']
        seal=sealed[role]['seal']
        assert sealed[role]==dict(data,sealed=True,seal=seal)
        inputs=dummy(kit/'sources.json')
        admission=put(dummy(kit/'admission.json'),dict(unit=unit,roster_release=OLD['release'],
            source=inputs,actor=dummy(kit/'build.py'),private_tmpfs_bytes=1<<30,
            duration_seconds=data['maximum_seconds'],publication_authorized=False))
        owner=dict(AllowedCPUs='8-11',MemoryMax=str(6<<30),MemorySwapMax='0',InvocationID=iid,
            MainPID='102',ControlGroup='/system.slice/'+unit)
        launch=put(dummy(kit/'launch.json'),dict(admission=admission,owner=owner))
        entry=dict(old,per_depfile_source_hashes=deps,source_hashes=K['merge'](deps),
            artifact=dummy(kit/'output'/B['ARTIFACT'][role]),source_revision=B['PRIVATE'],
            invocation_id=iid,inputs=inputs,admission=admission,launch=launch,
            native_build=dummy(kit/'output/build.json'),pid1_success='s='+iid)
        for row in data['additional_tests']:
            name=row['name']
            entry['additional_exact_tests'][name]='running 1 test\ntest '+name+' ... ok\n1 passed; 0 failed; 0 ignored'
        put(s[role],entry)
        drain=put(s[role+'_drain'],dict(unit=unit,invocation_id=iid,launch=launch,
            build=entry['native_build'],pid1_success=entry['pid1_success'],physically_drained=True,
            publication_authorized=False))
        controls[role]=dict(acceptance=s[role],drain=drain,build=entry['native_build'],launch=launch,
            admission=admission,seal=seal)
    native=docs[s['native']['path']]
    put(s['release'],dict(schema='foundation-private-verification-roster-release-v1',build=s['native'],
        roster=native['artifact'],source_revision=B['PRIVATE'],producer_admitted=False,publication_authorized=False))
    prior=READ(READ(OLD['fleet'])['native_registry_test_prerequisite'])
    registry=K['registry'](prior,s['native'],native,s['release'],prepared['native']['additional_tests'],B['PRIVATE'])
    docs[s['fleet']['path']]['native_registry_test_prerequisite']=put(s['registry'],registry)
    sref=B['SEALED']
    refs=[B['PREPARED'],sref,I['INCIDENT'],B['COPY'],B['COPY_SEAL'],
          *[v['plan'] for v in prepared.values()],s['registry']]
    return docs,controls,refs


def delivery(docs):
    s=links(2)['staged']
    launch=dummy(STATE/'launch.json')
    admission=dummy(STATE/'admission.json')
    census=dummy(B['AUDIT']/'example/roster.json')
    binding=dummy(Path(census['path']).with_name('qualification.json'))
    old=READ(I['INCIDENT'])['epochs']['253']
    history=dict(schema='foundation-epoch253-staged-history-v2',prior_original_invocation=old['original_iid'],
        prior_failed_invocation=old['replacement_iid'],evidence=dict(claim=old['registration'],incident=I['INCIDENT']),
        previous_owner_preserved=True,fresh_remote_readback_required=True,new_owner_admitted=False,
        previous_delivery_completed=False,publication_authorized=False,sealed_incident=B['COPY'],
        incident_original_preserved=True)
    plan=PIN(V/'horizon253-current-reader-preparation-v1/epoch-253-plan.json',
             '47d75c9a4178b0b606f317d8efd7682d54fc1bbfd48a04e8d1b240935d402dca')
    dispatcher=docs[s['release']['path']]['roster']
    q=dict(native=s['native'],fleet=s['fleet'],release=s['release'],dispatcher=dispatcher,
        build_revision=B['PRIVATE'],overlay=B['ALIAS'],overlay_sha256=B['MODULE_SHA'],reader_plan=plan,
        uploader=PIN(V/'horizon296-publication-linked-build-v3/output/jetstreamer-r2',
            'b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254'),publication_authorized=False)
    docs[binding['path']]=q
    docs[admission['path']]=dict(schema='foundation-epoch253-staged-delivery-admission-v1',
        epoch=253,unit=UNIT,ordinary_sync_admitted=True,archive_copy_bytes=0,archive_mutation_authorized=False,
        probe_create_authorized=False,retirement_authorized=False,cpus='48-51',runtime=86400,memory=32<<30,
        evidence=1<<30,archive=dict(identity=dict(length=186952238666),
            sha256='ad63c4e9ea49582709e43445ede92642e987771771f0c36f529456e7cb8d7ba8'),
        qualification=q,qualification_binding=binding,reader_plan=plan,retained_history=history,
        census=census,argv=['test-fixture'])
    owner=dict(Id=UNIT,InvocationID='8'*32,MainPID='4242',ControlGroup='/system.slice/'+UNIT,
        ActiveState='active',SubState='running',NRestarts='0',AllowedCPUs='48-51',MemoryMax=str(32<<30),
        MemorySwapMax='0',RuntimeMaxUSec='1d',
        ExecStart='argv[]='+dispatcher['path']+' --delivery253-staged-exec '+admission['sha256']+' ;')
    docs[launch['path']]=dict(schema='foundation-epoch253-staged-delivery-launch-v1',admission=admission,
        owner=owner,process_start_ticks=1234,reader_preflight=dummy(STATE/'identity/proof.json'),argv=['test-fixture'])
    docs[s['claim']['path']]=dict(epoch=253,unit=UNIT,invocation_id=owner['InvocationID'],
        expected_exec_start=owner['ExecStart'],phase='upload-readback',evidence=[admission,launch])
    docs[s['completion']['path']]=dict(schema='foundation-epoch253-staged-delivery-completion-v1',
        epoch=253,launch=launch,invocation_id=owner['InvocationID'],physically_drained=True,
        pid1_success='s=example',readback=dict(example=True),local_retirement_authorized=False,
        publication_authorized=False)
    return owner


def sampled(docs,control_rows,receipts,phase):
    s=links(phase)['staged']
    top=B['expected'](s)
    config=copy.deepcopy(READ(CT['configuration']))
    fleet=copy.deepcopy(READ(CT['fleet']))
    shipment={}
    if phase:
        shipment['claim']=s['claim']
        if phase==2:
            shipment.update(completion=s['completion'],deletion=dummy(B['AUDIT']/'example/deletion.json'))
        else:
            claim=docs[s['claim']['path']]
            sample=dict(docs[claim['evidence'][1]['path']]['owner'])
            for key in ('AllowedCPUs','MemoryMax','MemorySwapMax','RuntimeMaxUSec'):
                del sample[key]
            row=dict(epoch=253,phase='upload-readback',unit=sample,live=True,ordinary_replay_claim=False,
                expected_invocation_id=claim['invocation_id'],grants_launch_or_publication_authority=False,
                evidence=claim['evidence'])
            fleet['active'].append(row)
            fleet['pipelines'].append(row)
            fleet['unit_census'][UNIT]=sample
    activation=dict(builds=top,release=s['release'],base=B['BASE'],private=B['PRIVATE'],
        restored=B['RESTORED'],shipment=shipment)
    review=dict(controls=control_rows,release=s['release'],builds=top,tip=B['RESTORED'],revision=B['PRIVATE'],
        alias=B['ALIAS'],alias_sha256=B['MODULE_SHA'],dispatcher=docs[s['release']['path']]['roster'],
        prior_controls=B['expected'](OLD),prior_release=OLD['release'],receipts=receipts,
        prior_registration=OLD['registration'],boot_id=I['BOOT'])
    config['after264_evidence']['review']['tip']=B['RESTORED']
    config['staged_controls253']=dict(activation=activation,review=review)
    config['staged_delivery253']=shipment
    config.update({k+'_acceptance':v for k,v in top.items()})
    config['evidence_additions']['253'].extend(receipts+[v for r in control_rows.values() for v in r.values()])
    obs=dummy(Q['OBSERVATIONS']/'horizon-resume-observer-20261120-v999999.json')
    fr=dummy(LATER_BASE/'fleet.json')
    cr=dummy(LATER_BASE/'reporting-config.json')
    fleet.update(observer_receipt=obs['path'],observer_sha256=obs['sha256'])
    docs[LATER['path']]=dict(CT,controls=top,configuration=cr,fleet=fr,observer=obs)
    docs[obs['path']]=READ(CT['observer'])
    docs[cr['path']]=config
    docs[fr['path']]=fleet
    return config,fleet


class Bridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base,cls.controls,cls.receipts=controls()
        cls.owner=delivery(cls.base)

    def setUp(self):
        self.docs=copy.deepcopy(self.base)

    def read(self,r):
        return self.docs[r['path']] if r['path'] in self.docs else READ(r)

    def simulate(self,phase):
        return sampled(self.docs,self.controls,self.receipts,phase)

    def test_real_prior_report_and_control_proof(self):
        self.assertEqual(B['report'](REF,OLD,self.read,AT),END)
        self.assertTrue(B['proof_fields'](T['authorizations']()|dict(report=REF,deadline=END,
            roster=READ(OLD['release'])['roster']),OLD,REF,self.read))
        for phase in (0,1,2):
            self.assertEqual(B['report'](REF,links(phase),self.read,AT),END)
        with self.assertRaises(BAD):
            B['report'](REF,links(1),self.read,AT+1800)

    def test_actual_v1037_report_and_postcut_admission(self):
        report=PIN(Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v1037/completion.json',
                   '052ca242a227263619ba31abafffcf2f9bb0e1df27d682ec3983dfee06cdd63c')
        obs=READ(READ(report)['observer'])
        self.assertEqual(obs['recorded_at_utc'],'2026-12-13T08:04:14Z')
        start=Q['timestamp'](obs['recorded_at_utc'])
        for refs in (OLD,links(0),links(1),links(2)):
            self.assertEqual(B['report'](report,refs,READ,start),'2026-12-13T08:34:14Z')
            with self.assertRaises(BAD):
                B['report'](report,refs,READ,start+1800)

    def test_all_compiled_sources_and_both_public_paths(self):
        pair=links(1)['staged']
        proof=B['controls253'](pair,self.read,tip=B['RESTORED'])
        self.assertEqual((proof['compiled_unique'],proof['published_paths'],proof['aliases']),(899,969,19))
        self.assertEqual(proof['controls']['collector'],OLD['collector'])
        self.assertNotEqual(self.read(pair['native'])['artifact'],self.read(OLD['native'])['artifact'])
        self.assertEqual(B['current'](OLD),OLD)
        self.assertEqual(B['current'](links(1)),pair)
        with self.assertRaises(BAD):
            B['checked'](dict(links(1),native=pair['native']))
        for key in B['NAMES']:
            changed=copy.deepcopy(pair)
            changed[key]['path']=OLD['native']['path']
            with self.assertRaises(BAD):
                B['checked'](dict(OLD,staged=changed))
        with self.assertRaises(BAD):
            B['arguments'](OLD,[sha(n) for n in B['NAMES']],None,sha('closed'))

    def test_mutated_selector_depfile_release_and_registry(self):
        pair=links(0)['staged']
        name=B['SELECTORS'][0]
        def reject(target,key,value):
            before=target[key]
            try:
                target[key]=value
                with self.assertRaises(BAD):
                    B['controls253'](pair,self.read)
            finally:
                target[key]=before
        native=self.read(pair['native'])
        tests=native['additional_exact_tests']
        reject(tests,name,tests[name]+'\nFAILED')
        reject(tests,name,tests[B['SELECTORS'][1]])
        reject(native['source_hashes'],B['MODULE'],sha('bad'))
        reject(native['per_depfile_source_hashes'][B['LIB']],B['LEAF'],sha('bad'))
        reject(self.read(pair['registry']),'selectors',self.read(pair['registry'])['selectors'][:-1])
        reject(self.read(pair['fleet']),'source_revision',Q['PRIVATE'])
        reject(self.read(pair['release']),'roster',READ(OLD['native'])['artifact'])
        reject(self.read(pair['fleet_drain']),'physically_drained',False)
        self.docs[B['SEALED']['path']]=copy.deepcopy(READ(B['SEALED']))
        reject(self.read(B['SEALED'])['native'],'published_revision',Q['RESTORED'])
        reject(self.read(B['SEALED'])['fleet'],'sealed',False)
        reject(self.read(B['SEALED'])['native'],'compiled_depfiles',{})
        reject(self.read(native['admission']),'roster_release',pair['release'])
        reject(self.read(native['launch'])['owner'],'AllowedCPUs','48-51')
        reject(self.read(native['launch'])['owner'],'InvocationID',self.read(pair['fleet'])['invocation_id'])

    def test_incident_copy_and_failed_generation(self):
        self.assertEqual(B['incident_fields'](self.read),'a866e429c29e432cb28ee28d571d1546')
        for ref,bad in [(B['COPY'],dict(epochs={})),(B['COPY_SEAL'],dict(members=[])),
                        (B['FAILED'],dict(accepted=True)),(B['FAILED'],dict(physically_drained=False))]:
            self.docs[ref['path']]=dict(READ(ref),**bad)
            with self.assertRaises(BAD):
                B['incident_fields'](self.read)
            del self.docs[ref['path']]

    def test_paired_report_before_during_and_after_uploader(self):
        for sampled_phase in (0,1,2):
            self.simulate(sampled_phase)
            for current in range(sampled_phase,3):
                refs=links(current)
                self.assertEqual(B['report'](LATER,refs,self.read,AT),END)
                pair=refs['staged']
                proof=B['controls253'](pair,self.read)
                prior=T['authorizations']()|dict(checked_source=B['RESTORED'])
                record=dict(proof,report=LATER,deadline=END,original=prior,staged=pair,checked_source=B['RESTORED'])
                self.assertTrue(B['proof_fields'](record,refs,LATER,self.read))
                with self.assertRaises(BAD):
                    B['proof_fields'](dict(record,deadline='later'),refs,LATER,self.read)
            with self.assertRaises(BAD):
                B['report'](LATER,OLD,self.read,AT)
            with self.assertRaises(BAD):
                B['report'](LATER,links(2),self.read,AT+1800)

    def test_paired_owner_and_reporting_provenance(self):
        c,f=self.simulate(1)
        r=c['staged_controls253']['review']
        row,=[x for x in f['active'] if x['epoch']==253]
        for target,key,bad in [(row,'ordinary_replay_claim',True),(row,'live',False),
            (row,'grants_launch_or_publication_authority',True),(row,'expected_invocation_id','b'*32),
            (row['unit'],'MainPID','4243'),(row['unit'],'ExecStart','new'),
            (r,'prior_registration',OLD['release']),(r,'alias',B['MODULE']),
            (r,'boot_id','other'),(r,'receipts',r['receipts'][:-1]),(r,'tip',sha('tip')[:40]),
            (c,'delivery253',{}),(c,'staged_delivery253',{}),(c,'native_acceptance',OLD['native'])]:
            old=target[key]
            target[key]=bad
            with self.subTest(field=key),self.assertRaises(BAD):
                B['report'](LATER,links(1),self.read,AT)
            target[key]=old

    def test_claim_and_completion_rejection(self):
        pair=links(2)['staged']
        item=self.read(pair['claim'])
        a,started=map(self.read,item['evidence'])
        prior=a['retained_history']
        done=self.read(pair['completion'])
        for target,key,bad in [(item,'invocation_id','1'*32),(started,'process_start_ticks',0),
                (started['owner'],'RuntimeMaxUSec','2d'),(started['owner'],'MemorySwapMax','1'),
                (a,'probe_create_authorized',True),(a,'archive_copy_bytes',1),(a,'memory',1<<30),
                (prior,'sealed_incident',I['INCIDENT']),(prior,'fresh_remote_readback_required',False),
                (prior,'prior_failed_invocation',prior['prior_original_invocation']),
                (a['qualification'],'native',OLD['native']),(a['qualification'],'overlay',B['MODULE']),
                (done,'invocation_id','2'*32),(done,'readback',None),(done,'physically_drained',False)]:
            old=target[key]
            target[key]=bad
            with self.subTest(field=key),self.assertRaises(BAD):
                B['delivery'](pair,self.read)
            target[key]=old

    def test_completed_claim_cannot_have_live_owner(self):
        basis=copy.deepcopy(READ(T['ROSTER']))
        B['stage253'](basis,links(2),self.read)
        with self.assertRaises(BAD):
            B['stage253'](basis,links(1),self.read)
        basis['owners'][UNIT]=dict(systemd=self.owner,process_start_ticks=1234,memory_current_bytes=1<<30)
        for refs in (OLD,links(0),links(2)):
            with self.assertRaises(BAD):
                B['stage253'](basis,refs,self.read)

    def test_all_resource_debits(self):
        basis=copy.deepcopy(READ(T['ROSTER']))
        price=T['fit_example'](M['MEMORY'],M['DISK'])
        cap=basis['capacity']
        cap['required_hard_memory_bytes']+=32<<30
        cap['required_remaining_memory_bytes']+=31<<30
        cap['protected_existing_disk_bytes']+=1<<30
        cap['required_disk_bytes']+=1<<30
        cap['disk_margin_bytes']-=1<<30
        owner=copy.deepcopy(self.owner)
        entry=dict(systemd=owner,process_start_ticks=1234,memory_current_bytes=1<<30)
        basis['owners'][UNIT]=entry
        price['owners']=sorted(basis['owners'])
        price['margins']['available_ram']-=31<<30
        price['margins']['hard_ram']-=32<<30
        price['margins']['disk']-=1<<30
        def verify():
            return B['check_fit'](basis,price,REF,self.read,M['CPUS'],M['MEMORY'],M['DISK'],links(1))
        self.assertEqual(verify(),price)
        for target,key,bad in [(owner,'InvocationID','3'*32),(entry,'process_start_ticks',1235),
            (owner,'AllowedCPUs','20-21'),(owner,'MemoryMax',str(31<<30)),(owner,'MemorySwapMax','1'),
            (cap,'required_hard_memory_bytes',cap['required_hard_memory_bytes']-(32<<30)),
            (cap,'required_disk_bytes',cap['guard_floor_bytes']+cap['remaining_guard_growth_bytes']),
            (price,'owners',[x for x in price['owners'] if x!=UNIT]),
            (price['margins'],'disk',price['margins']['disk']+(1<<30))]:
            old=target[key];target[key]=bad
            with self.subTest(field=key),self.assertRaises(BAD):verify()
            target[key]=old

    def test_rendered_request_keeps_prior_registration(self):
        refs=links(1)
        self.simulate(1)
        r=T['P']['render']('workerless',T['G']['CONFIRM'],T['G']['DRAIN'],refs,LATER,
            B['RESTORED'],T['TREE'],T['TEST_WORKER'],self.read)
        self.assertEqual(r['release'],refs['staged']['release'])
        self.assertEqual(r['controls']['registration'],OLD['registration'])
        self.assertIs(r['publication_authorized'],False)
        self.assertIs(r['replay_admitted'],False)



class Commands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render=staticmethod(runpy.run_path(str(HERE/'vectors.py'))['command'])

    def test_prepare_round_trips_with_actual_parser(self):
        for phase in ('workerless','worker-eof'):
            base=['prepare','--phase',phase,'--stage','/tmp/example','--revision',B['RESTORED'],
                '--report',REF['path'],REF['sha256']]
            for mode in (-1,0,1,2):
                opts=[] if mode<0 else ['--staged253',*[sha(n) for n in B['NAMES']]]
                if mode>=1:opts+=['--claim253',sha('claim')]
                if mode==2:opts+=['--completion253',sha('completion')]
                cmd=self.render(base+opts)
                self.assertEqual(cmd[:5],['sudo','-n','/usr/bin/python3','-IB',str(HERE/'prepare.py')])
                a=T['P']['parser']().parse_args(cmd[5:])
                actual=Q['arguments'](*[getattr(a,k) for k in Q['KEYS']])
                selected=B['arguments'](actual,a.staged253,a.claim253,a.completion253)
                self.assertEqual(selected,OLD if mode<0 else links(mode))
                self.assertEqual(a.parent_confirmation,T['G']['CONFIRM']['sha256'])
                self.assertEqual(a.parent_drain,T['G']['DRAIN']['sha256'])
            with self.assertRaises(BAD):
                self.render(base+['--claim253',sha('claim')])

    def test_separate_qualifiers(self):
        for phase in ('workerless','worker-eof'):
            args=['qualify','--phase',phase,'--request-sha',sha('request')]
            suffix=['--negative-drain',sha('negative')]
            cmd=self.render(args+(suffix if phase=='worker-eof' else []))
            name='foundation212-91692166-'+phase+'-controller-joint-dec13-v1.scope'
            self.assertEqual(cmd[:6],['sudo','-n','systemd-run','--scope','--quiet','--unit='+name])
            self.assertEqual(cmd[6:9],['--property=MemoryMax=512M','--property=MemorySwapMax=0','--'])
            self.assertEqual(cmd[9:13],['/usr/bin/python3','-IB',str(M['KITS'][phase]/'qualify.py'),sha('request')])
            self.assertEqual(cmd[13:],[sha('negative')] if phase=='worker-eof' else [])
            with self.assertRaises(BAD):
                self.render(args+(suffix if phase=='workerless' else []))

    def test_deployment_and_inert_finish(self):
        seal=self.render(['seal','--stage','/tmp/example','--plan-sha',sha('plan')])
        self.assertEqual(seal[-5:],['/tmp/example/deployment-plan.json','--plan-sha256',sha('plan'),
                                   '--self-sha256',Q['SEALER']])
        stage='/home/ubuntu/.jetstreamer-private/example'
        ending=['finish','--stage',stage,'--negative-drain',sha('negative'),'--positive-drain']
        self.assertEqual(self.render(ending+[sha('positive')])[4],str(HERE/'finish.py'))
        with self.assertRaises(BAD):
            self.render(ending+[sha('negative')])


if __name__=='__main__':
    unittest.main()
