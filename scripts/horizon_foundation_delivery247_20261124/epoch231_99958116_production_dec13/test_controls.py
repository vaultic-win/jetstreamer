"""Offline policy checks. Never touch a service, startup root or verifier directory."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha1,sha256
import ast
import runpy
import unittest

HERE=Path(__file__).resolve().parent
S=HERE.parent
M5=S/'epoch229_99001853_postincident_enrollment_v5'
M=runpy.run_path(str(HERE/'controls.py'))
O,C,I,CACHE=(M[n] for n in ('O','C','I','CACHE'))
F=runpy.run_path(str(HERE/'fit.py'))
U=runpy.run_path(str(HERE/'prepare_verification.py'))
J=runpy.run_path(str(M5/'joint.py'))
Q=J['Q']
P=runpy.run_path(str(HERE/'peer227.py'))
D=runpy.run_path(str(S/'epoch227_98265248_after231_229_dec13/dispatch.py'))
sha=lambda data:sha256(data).hexdigest()
pin=lambda path,h='a'*64:dict(path=str(path),sha256=h)


def handoff():
    docs={}
    def put(p,body):
        docs[str(p)]=body
        return pin(p)
    old=dict(automatic_handoff_armed=True,scopes={},units={})
    old_ref=put(P['PRIOR']('verification')/'installation.json',old)
    producer=pin('/launch')
    controls=dict(activation=dict(installation=old_ref,registration=producer))
    qualified=put(Q['BASE']/'qualified-controls.json',dict(scope_bindings=dict(roster_release=pin('/roster'))))
    before=dict(prepared=pin('/prepared'),links={},publication_authorized=False)
    doc=dict(schema=D['INSTALLED'],qualified_controls=qualified,native_release=pin('/roster'),old_installation=old_ref,
        worker_unchanged=True,collector_unchanged=True,admission_issued=False,publication_authorized=False,
        scopes={},seals={},units={},prepared=before['prepared'],
        intent=put(P['NEW']('verification')/'switch-intent.json',before))
    for role,stem in D['PHASES'].items():
        previous,new=D['folders'](role)
        common=dict(handback_unit=f'foundation-227-98265248-private-{stem}-dispatch-v7.service',
                    collection_unit=f'foundation-227-98265248-private-{stem}-collect-v7.service',
                    worker_unit=f'qa-foundation-227-98265248-private-{stem}-v7.service',
                    producer_launch=producer)
        worker=dict(common,actor=pin(previous/'verify-private.py',D['OLD_SHA']))
        prior=put(previous/'dispatch-scope.json',worker)
        old['scopes'][role]=prior
        scope=dict(common,schema=D['SCHEMA'],phase=role,installation=old_ref,qualified_controls=qualified,
            native_release=doc['native_release'],publication_authorized=False,normalization_authorized=False,
            actor=pin(new/'verify-private.py',P['ACTOR']),gate=pin(new/'source_gate.py','b'*64),
            cache=pin(new/'source_cache.py','c'*64),worker_scope=prior,worker_actor=worker['actor'])
        doc['scopes'][role]=put(new/'dispatch-scope.json',scope)
        doc['seals'][role]=pin(new/'deployment-seal-receipt.json')
        d,c=common['handback_unit'],common['collection_unit']
        doc['units'][c]=old['units'][c]=pin(previous/c)
        doc['units'][d]=pin(new/d)
        before['links'][role]=dict(previous=dict(target=str(previous/d)),replacement=dict(target=str(new/d)),
            collector=dict(target=str(previous/c)),retained_path=str(P['SYSTEM']/('.'+d+'.before-after231-229-'+'a'*64)))
    put(P['INSTALL'],doc)
    native=dict(source_hashes={D['ACTOR']:P['ACTOR'],P['ORIGINAL']:D['OLD_SHA']})
    return docs,(qualified,controls,native,'b'*64,'c'*64)


class Controls(unittest.TestCase):
    def reject(self,function,*args):
        with self.assertRaises((ValueError,KeyError,AssertionError,TypeError)):
            function(*args)

    def test_peer_switch_receipt_and_both_worker_scopes(self):
        docs,args=handoff()
        def verify(rows):
            return P['metadata'](pin(P['INSTALL']),rows[str(P['INSTALL'])],lambda r:rows[r['path']],*args)
        self.assertEqual(verify(docs),docs[str(P['NEW']('verification')/'switch-intent.json')])
        for field in ('worker_unchanged','collector_unchanged','native_release','publication_authorized','old_installation','prepared'):
            bad=deepcopy(docs);bad[str(P['INSTALL'])][field]=None
            self.reject(verify,bad)
        for stem in P['NAMES'].values():
            for field in ('worker_scope','worker_actor','actor','gate','cache','phase','publication_authorized','installation'):
                bad=deepcopy(docs);bad[str(P['NEW'](stem)/'dispatch-scope.json')][field]=None
                self.reject(verify,bad)
            for field in ('worker_unit','handback_unit','collection_unit','producer_launch'):
                bad=deepcopy(docs);bad[str(P['PRIOR'](stem)/'dispatch-scope.json')][field]=None
                self.reject(verify,bad)

    def test_joint_alias_installed_exactly(self):
        src=Path(O['ACTOR_PATH'])
        raw=(HERE.parents[2]/src).read_text()
        self.assertEqual(sha(raw.encode()),O['ORIGINAL_ACTOR_SHA'])
        amended=J['actor'](raw)
        self.assertEqual(sha(amended.encode()),O['JOINT_ACTOR_SHA'])
        self.assertEqual(U['SOURCE'],Q['ALIAS'])
        self.assertEqual(Q['ALIAS'],O['ACTOR_ALIAS'])
        self.assertEqual(Q['NAME'],O['ACTOR_PATH'])
        self.assertEqual(Q['ACTOR'],O['ACCEPTED'])
        self.assertEqual(Q['PREFLIGHT'],O['PREFLIGHT'])
        self.assertEqual(sha((HERE.parents[2]/D['ACTOR']).read_bytes()),P['ACTOR'])
        self.assertEqual(sha((HERE.parents[2]/P['ORIGINAL']).read_bytes()),P['OLD'])
        self.assertIn('build["source_hashes"][ACTOR_SOURCE] == actor["sha256"]',amended)
        self.assertIn('assert expected_path=="'+O['ACTOR_ALIAS']+'"',amended)
        self.reject(J['actor'],raw+'\n')

    def test_dispatch_scope_consumes_producer_and_collector(self):
        rr=pin(O['STATE']/('dispatch-release-'+'a'*64+'.json'))
        ar=pin(U['STATE']/'verify-private.py',O['JOINT_ACTOR_SHA'])
        native=pin('/native')
        release=dict(schema=O['RELEASE'],native_builds=dict(roster=native))
        hits=[]
        def bound(r):
            self.assertEqual(r,rr)
            return release
        def verify(body,actor):
            self.assertEqual((body,actor),(release,ar));hits.append(True)
        def plan(**kw):
            self.assertEqual(kw,dict(release=release));hits.append(True)
            return dict(reader=pin('/reader'))
        v=dict(verification_roster=verify,plan=plan,PROJECTORS={},PRODUCER=O['UNIT'],
               DISPATCH=O['DISPATCH'],COLLECTION=O['COLLECTION'])
        h=dict(bound=bound,reference=lambda p:C['PROFILE'])
        data=U['prepare_scope'](v,h,'a'*64,'e'*40,ar)
        self.assertEqual(hits,[True,True])
        self.assertEqual(data['verification_roster'],native)
        self.assertEqual(data['roster_release'],rr)
        self.assertEqual(data['raw_write_range'],C['RAW_RANGE'])
        self.assertEqual(data['checkpoint_slots'],C['CHECKPOINTS'])
        self.assertEqual(data['full_positions'],C['POSITIONS'])
        self.assertEqual(data['strict_positions'],C['OVERLAP_POSITIONS'])
        self.assertEqual(data['timeout_seconds'],7200)
        self.assertEqual(data['memory_bytes'],16<<30)
        release['schema']='foreign'
        self.reject(U['prepare_scope'],v,h,'a'*64,'e'*40,ar)

    def test_compiler_drains_require_three_distinct_identities(self):
        data={};scope=dict(drains={});builds={};expected={}
        for n,role in enumerate(Q['ROLES'],1):
            kit=Q['kit'](role)
            row=dict(unit='qa-foundation-'+kit.name.removeprefix('horizon')+'.service',
                     invocation_id=str(n)*32,pid1_success='cursor'+role,physically_drained=True)
            scope[role]=pin(kit/'accepted-build.json')
            scope['drains'][role]=pin(kit/'verified-drain.json')
            data[scope['drains'][role]['path']]=row
            expected[(row['unit'],row['invocation_id'],C['BOOT'])]=dict(__CURSOR=row['pid1_success'])
            builds[role]=dict(invocation_id=row['invocation_id'],pid1_success=row['pid1_success'],
                     artifact=pin(kit/'output'/'binary'),tests_passed=True,publication_authorized=False)
        def run(rows,physical=True):
            return M['compiler_drains'](scope,rows,lambda r:data[r['path']],pin,lambda *args:expected[args],lambda unit:physical)
        self.assertEqual(set(run(builds)),set(Q['ROLES']))
        self.reject(run,builds,False)
        for role in builds:
            for k in ('invocation_id','tests_passed','pid1_success','publication_authorized','artifact'):
                bad=deepcopy(builds);bad[role][k]=None
                self.reject(run,bad)

    def test_batched_git_only_returns_the_requested_blob(self):
        body=b'content\n';path='a/test.py';rev='e'*40
        expected={rev:{path:sha(body)}}
        oid=sha1(b'blob 8\0'+body,usedforsecurity=False).hexdigest().encode()
        data=oid+b' blob 8\n'+body+b'\n'
        def verify(output):
            def git(*argv,raw=None):
                if not raw:return b'uncached'
                self.assertEqual(argv,('cat-file','--batch'))
                self.assertEqual(raw,(rev+':'+path+'\n').encode())
                return output
            return CACHE['batched'](expected,git)
        lookup=verify(data)
        self.assertEqual(lookup('show',rev+':'+path),body)
        self.assertEqual(lookup('show','a'*40+':'+path),b'uncached')
        for corrupted in (data[:-1],data+b'x',data.replace(body,b'foreign\n'),data.replace(oid,b'0'*40),
                          data.replace(b'blob',b'tree'),data.replace(b'8\n',b'7\n')):
            self.reject(verify,corrupted)

    def test_exact_seal_modes_and_immutable_identity(self):
        folder=Path('/staging')
        seal=pin(folder/'deployment-seal-receipt.json')
        names={'actor.py':('a'*64,0o400)}
        member=dict(name='actor.py',mode='0400',sha256='a'*64,bytes=95)
        body=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=str(folder),members=[member],
            sealer_sha256=C['SEALER_SHA'],publication_authorized=False,replay_launch_authorized=False,
            remote_mutations=False,r2_mutations=False)
        info=dict(uid=0,gid=0,mode=0o400,size=95)
        def check(meta=info):
            return M['exact_seal'](seal,body,folder,names,lambda p:meta,pin)
        self.assertEqual(check(),seal)
        for k in info:self.reject(check,dict(info,**{k:1024}))
        body['members'].append(member)
        self.reject(check)

    def test_no_caching_of_controller_pid_or_capacity(self):
        census=dict(capacity={'delivery_booking':pin('/delivery')},owners={'producer':{}},
            checkpoint_227_controllers=[dict(Id='controller')])
        config=dict(delivery_booking=pin('/delivery'))
        def project(data,c,identity):
            result=deepcopy(data)
            result['owners']['controller']=dict(systemd=data['checkpoint_227_controllers'][0],process_start_ticks=7)
            return result
        adapter=dict(CONTROLLER='controller',project=project)
        identity=dict(process_start_ticks=7)
        self.assertEqual(F['project'](census,config,adapter,lambda c:identity)[1],identity)
        changes=iter([identity,dict(process_start_ticks=8)])
        self.reject(F['project'],census,config,adapter,lambda c:next(changes))
        adapter['project']=lambda *a:dict(project(*a),capacity={})
        self.reject(F['project'],census,config,adapter,lambda c:identity)
        self.assertEqual(F['receiver_charge']({'held':dict(active=False,application_ram_bytes=77),
            'producer':dict(active=True,application_ram_bytes=73)},census['owners']),77)

    def test_inventory_report_and_named_candidate(self):
        census=dict(observer=pin('/observer'),completion=pin('/completion'),fleet=pin('/fleet'),epoch=231,recorded_unix_seconds=15)
        inventory=[dict(epoch=e,state='missing') for e in range(201,301)]
        records={'/completion':dict(observer=census['observer'],fleet=census['fleet']),
                 '/observer':dict(recorded_at_utc='1970-01-01T00:00:10Z'),
                 '/fleet':dict(first_epoch=201,last_epoch=300,inventory=dict(entries=inventory))}
        read=lambda r:records[r['path']]
        self.assertEqual(F['report_bound'](census,read,30),(inventory[30],1810))
        self.reject(F['report_bound'],census,read,1810)
        self.reject(F['report_bound'],census,read,14)
        inventory[30]['state']='ready-pair'
        self.reject(F['report_bound'],census,read,30)
        inventory[30]['state']='missing'
        inventory[-1]=inventory[0]
        self.reject(F['report_bound'],census,read,30)

    def test_capacity_counts_original_owners_once(self):
        base=O['RAM']+(8<<30)
        capacity=dict(candidate_total_memory_bytes=O['RAM'],candidate_disk_bytes=O['DISK'],
                      required_disk_bytes=O['DISK']+500,protected_existing_disk_bytes=500,
                      checkpoint_227_controller_memory_bytes=512<<20,
                      combined_host_and_periodic_memory_reserve_bytes=8<<30,
                      required_hard_memory_bytes=base+3000,required_remaining_memory_bytes=base+2000)
        row=dict(systemd=dict(Id='producer',MemorySwapMax='0',MemoryMax='3000'),process_start_ticks=56,
            memory_current_bytes=1000)
        q=dict(capacity=capacity,focused_231_quote=dict(candidate_memory_bytes=O['RAM'],candidate_disk_bytes=O['DISK']),
               owners={'producer':row})
        self.assertEqual(F['booked'](q),(base+3000,base+2000))
        for k in capacity:
            bad=deepcopy(q);bad['capacity'][k]+=1
            self.reject(F['booked'],bad)
        row['memory_current_bytes']=3001
        self.reject(F['booked'],q)

    def test_first_guard_success_before_mode_change(self):
        root=ast.parse((HERE/'lifecycle.py').read_bytes())
        body=ast.unparse(next(row for row in root.body if getattr(row,'name',None)=='freeze_guard'))
        sequence=["I['success'](GUARD", "I['closed'](GUARD)", "os.fchmod(fd", "I['ref'](path) == ref", "I['read'](ref)"]
        indices=[body.index(x) for x in sequence]
        self.assertEqual(indices,sorted(indices))

    def test_full_held_fit_precedes_first_guard(self):
        module=ast.parse((HERE/'launch.py').read_bytes())
        start=next(n for n in module.body if getattr(n,'name',None)=='start')
        body=ast.unparse(start)
        ordered=['current = check(', 'ready = I[', 'awaiting = check(', "L['guard_start']", "L['first_guard']",
                  "F['guarded']", "L['publish_token']", 'reg = register(']
        indices=[body.index(x) for x in ordered]
        self.assertEqual(indices,sorted(indices))

if __name__=='__main__':unittest.main()
