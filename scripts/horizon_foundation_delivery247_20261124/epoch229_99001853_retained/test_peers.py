"""Offline tests for private installation or closed-output proofs across all peers."""
from copy import deepcopy
import hashlib
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE/'peer_dispatches.py'))
BOOT = '12345678-1234-5678-9abc-123456789abc'
EPOCHS = P['EPOCHS']


def ref(path, sha=None):
    return dict(path=str(path),sha256=sha or hashlib.sha256(str(path).encode()).hexdigest())


def binding(epoch):
    lane = P['routing'](epoch)
    default = ('d'*32,None,None)
    iid,reg,watcher = P['BINDINGS'].get(epoch,default)
    root = lane['runtime']
    return lane,iid,dict(profile=ref(root/'profile.json',P['PROFILE'][epoch]),
        registration=ref(root/'cadence-registration.json',reg),watcher=ref(root/'terminal-watcher.json',watcher))


def combined(mask):
    refs, choices, closed = {}, [], []
    builds = {k:ref(k) for k in ('roster','fleet','collector')}
    common = dict(native=builds['roster'],collector=builds['collector'],fleet=builds['fleet'],
                  roster_release=ref('release'))
    for i,epoch in enumerate(EPOCHS):
        if not mask & (1<<i):
            closed.append(epoch)
            choices.append('closed')
            continue
        lane,_,tests = binding(epoch)
        root = lane['new']
        refs[epoch] = dict(**common,registration=tests['registration'],watcher=tests['watcher'],
                           prepared=ref(root/'prepared.json'),scope=ref(root/'dispatch-scope.json'),
                           worker_scope=ref(lane['state']/'dispatch-scope.json'),
                           verified_installation=ref(root/'verified-installation.json'),
                           installation=ref(root/'installation.json'))
        choices.append(refs[epoch]['verified_installation']['sha256'])
    return dict(schema='foundation-after229-four-dispatch-installations-v1',installation_only=True,
                publication_authorized=False,verification_admitted=False,replay_admitted=False,
                references=refs,closed=closed,boot_id=BOOT if refs else None,
                controls=dict(common,compiler_plan=ref('plan')) if refs else None),choices,builds


def closed(epoch):
    lane,iid,r=binding(epoch)
    end,full,overlap,raw=P['COUNTS'][epoch]
    start=end-full[0]+1
    r['terminal']=ref(lane['runtime']/'terminal.json')
    r['pid1']=ref(lane['runtime']/'exit/pid1-exit.json')
    for key,name in (('admission','admission'),('launch','launch'),('poh','poh-completion'),
                     ('strict','strict-overlap'),('completion','completion'),('drain','verified-drain')):
        r[key]=ref(lane['state']/(name+'.json'))
    def scope(size):
        return dict(positions=size[0],blocks=size[1],skipped_slots=size[2],publication_authorized=False)
    producer=dict(Id=lane['producer'],InvocationID=iid,Result='success',ExecMainStatus='0')
    boot=BOOT.replace('-','')
    manifest,archive=ref('manifest'),ref('archive')
    proof=dict(**scope(full),schema=f'foundation-epoch{epoch}-{end}-independent-private-poh-v1',
        terminal=r['terminal'],producer_invocation=iid,launch=r['launch'],verifier_invocation='a'*32,
        archive=archive,manifest=manifest,full_poh_verified=True)
    completion=dict(proof,schema=f'foundation-epoch{epoch}-{end}-independent-private-full-and-overlap-v1',
        full_poh=r['poh'],strict_overlap=r['strict'],strict_overlap_verified=True,overlap_positions=overlap[0])
    if epoch=='231':completion.update(overlap_blocks=overlap[1],overlap_skipped_slots=overlap[2])
    evidence=dict(
        registration=dict(profile=r['profile'],unit=lane['producer'],invocation_id=iid,epoch=int(epoch),
            canonical_epoch_publication_authorized=False,main_pid=888,launched=True),
        watcher=dict(unit=lane['watcher'],registration=r['registration'],watcher=dict(InvocationID='b'*32),
            publication_authorized=False),
        terminal=dict(unit=lane['producer'],epoch=int(epoch),invocation_id=iid,producer=producer,
            launch=r['registration'],boot_id=boot,pid1_exit=r['pid1'],producer_pid=888,state='checkpoint-verified',
            failure=None,guard_drained=True,producer_drained=True,timer=dict(Id=lane['guard']+'.timer',ActiveState='inactive'),
            guard=dict(Id=lane['guard']+'.service',ActiveState='inactive'),first_recorded_slot=start,
            last_slot=end,recorded_positions=full[0],private_output=dict(archive=archive,manifest=manifest),
            publication_authorized=False),
        pid1=dict(boot_id=boot,properties=producer,producer_pid=888),
        admission=dict(terminal=r['terminal'],closure=dict(registration=r['registration'],watcher=r['watcher'],
            terminal=r['terminal'],pid1_success={lane[k]:'s='+k for k in ('producer','watcher')}),publication_authorized=False),
        launch=dict(terminal=r['terminal'],admission=r['admission'],owner=dict(Id=lane['verifier'],InvocationID='a'*32)),
        poh=proof,strict=dict(**scope(overlap),schema=f'foundation-epoch{epoch}-{end}-strict-retained-overlap-v1',
            epoch=int(epoch),strict_overlap_accepted=True,successor=r['terminal'],successor_full_poh=r['poh'],
            successor_archive=archive,successor_invocation=iid,first_slot=start,last_slot=start+overlap[0]-1,
            raw_write_start=raw[0],raw_write_end_exclusive=raw[1],normalized_sha256='a'*64),
        completion=completion,drain=dict(completion=r['completion'],guarded_producer_closed=True,
            verifier_invocation='a'*32,pid1_success_cursor='s=verifier',launch=r['launch'],publication_authorized=False))
    return r,evidence


class PeerReceiptTests(unittest.TestCase):
    def test_every_combination(self):
        for mask in range(16):
            packet,choices,builds=combined(mask)
            expected=set(packet['closed'])
            self.assertEqual(P['coverage'](packet,choices,builds,BOOT),expected)
            for k in expected:
                self.assertEqual(P['validate_closed'](k,BOOT,*closed(k)),P['routing'](k))
            for i in range(4):
                changed=choices.copy()
                changed[i]='f'*64 if changed[i]=='closed' else 'closed'
                with self.assertRaises(AssertionError): P['coverage'](packet,changed,builds,BOOT)
            for name in ('publication_authorized','installation_only','replay_admitted','verification_admitted'):
                with self.assertRaises(AssertionError):
                    P['coverage'](dict(packet,**{name:not packet[name]}),choices,builds,BOOT)
            if mask:
                with self.assertRaises(AssertionError): P['coverage'](packet,choices,builds,'other')

    def test_installed_rejects_foreign_roles_and_paths(self):
        packet,choices,builds=combined(15)
        for k in builds:
            with self.assertRaises(AssertionError):
                P['coverage'](packet,choices,dict(builds,**{k:ref('mismatch')}),BOOT)
        for epoch,row in packet['references'].items():
            for name in row:
                if name=='prepared':continue
                changed=deepcopy(packet)
                changed['references'][epoch][name]=ref('other')
                with self.subTest(epoch=epoch,name=name),self.assertRaises(AssertionError):
                    P['coverage'](changed,choices,builds,BOOT)

    def test_closure_rejects_cross_owner_and_partial_receipts(self):
        for epoch in EPOCHS:
            refs,docs=closed(epoch)
            P['validate_closed'](epoch,BOOT,refs,docs)
            for key in refs:
                changed=dict(refs,**{key:ref('foreign')})
                with self.subTest(epoch=epoch,ref=key),self.assertRaises(AssertionError):
                    P['validate_closed'](epoch,BOOT,changed,docs)
            for role,obj in docs.items():
                for key in obj:
                    changed=deepcopy(docs)
                    changed[role][key]=0 if obj[key] is None else None
                    with self.subTest(epoch=epoch,role=role,key=key),self.assertRaises((AssertionError,TypeError,KeyError)):
                        P['validate_closed'](epoch,BOOT,refs,changed)
            with self.assertRaises(AssertionError):
                P['validate_closed'](epoch,'wrong-boot',refs,docs)

if __name__=='__main__':unittest.main()
