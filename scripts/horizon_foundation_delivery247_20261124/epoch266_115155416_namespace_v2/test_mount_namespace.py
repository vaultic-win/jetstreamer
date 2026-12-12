"""Pure contract tests. No mount, process, service, namespace or host census calls."""
from pathlib import Path
import copy
import os
import runpy
import unittest

M=runpy.run_path(str(Path(__file__).with_name('mount_namespace.py')))
RUN='/synthetic/private-v2'
BOOT='12345678-1234-1234-1234-123456789abc'


def rows():
    return [dict(path='/synthetic/held/'+str(i),destination=RUN+'/'+suffix,kind=kind,
                 device=os.makedev(8,1),inode=100+i,size=1000+i,ctime_ns=1,mtime_ns=2,uid=0,gid=1000,mode=0o440)
            for i,(suffix,kind) in enumerate(zip(M['DESTINATIONS'],['bootstrap','index','index','index','genesis','worker']))]


def mounts(strict=True):
    flags='ro,nosuid,noexec'+(',nodev' if strict else '')
    return M['parse_mountinfo']('\n'.join(f'{i+20} 1 8:1 /held/{i} {r["destination"]} {flags} - ext4 /dev/sda1 rw,nodev' for i,r in enumerate(rows())))


def credentials():
    return dict(Uid='1000 1000 1000 1000',Gid='1000 1000 1000 1000',Groups='',NoNewPrivs='1',**{f:'00000000' for f in M['CAP_FIELDS']})


def scope_proof():
    r=rows();host=dict(device=4,inode=1);private=dict(device=4,inode=2)
    scope=dict(host_mount_namespace=host,boot_id=BOOT,profile=dict(run_root=RUN,readonly_bindings=r[:5],worker_binding=r[5]))
    proof=dict(schema='foundation-266-115155416-private-bind-remount-v2',host_mount_namespace=host,private_mount_namespace=private,boot_id=BOOT,before=mounts(False),after=mounts(),identities=[{k:r[k] for k in M['FIELD_NAMES']} for r in r],remount_flags=M['REMOUNT_FLAGS'],root_propagation_private=True,scope_sha256='a'*64,invocation='b'*32,pid=123)
    return scope,proof,private


class Contract(unittest.TestCase):
    def reject(self,fn,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):fn(*args)

    def test_exact_six_sources_and_destinations_are_required(self):
        good=rows();M['validate_bindings'](good,RUN)
        for count in (0,5,7):self.reject(M['validate_bindings'],(good+good)[:count],RUN)
        for key,value in [('destination','/elsewhere'),('path',good[1]['path']),('path',good[0]['destination']),('path','/synthetic/../changed'),('kind','worker'),('mode',0o640),('uid',1000),('inode','100')]:
            changed=copy.deepcopy(good);changed[0][key]=value;self.reject(M['validate_bindings'],changed,RUN)

    def test_mount_requires_exact_file_mountpoint_and_vfs_flags(self):
        r=rows();good=mounts();M['file_mounts'](r,good,True)
        for flag in M['REQUIRED_FLAGS']:
            changed=copy.deepcopy(good);changed[0]['flags'].remove(flag);self.reject(M['file_mounts'],r,changed,True)
        # nodev on the superblock is insufficient; the first VFS option set wins.
        missing=mounts(False);self.reject(M['file_mounts'],r,missing,True)
        M['file_mounts'](r,missing,False)
        self.reject(M['file_mounts'],r,good[:-1],True)
        self.reject(M['file_mounts'],r,good+[good[0]],True)
        for key,value in [('target',RUN+'/input'),('mount_id',good[1]['mount_id']),('device','8:2')]:
            changed=copy.deepcopy(good);changed[0][key]=value;self.reject(M['file_mounts'],r,changed,True)

    def test_remount_preserves_mount_identity_and_rejects_propagation(self):
        before=mounts(False);after=mounts();M['validate_remounts'](before,after)
        for key in ('mount_id','parent_id','device','root','target','filesystem','source'):
            changed=copy.deepcopy(after);changed[0][key]=99 if isinstance(changed[0][key],int) else 'changed'
            self.reject(M['validate_remounts'],before,changed)
        M['assert_private_propagation'](after)
        for tag in ('shared:3','master:2','propagate_from:1'):
            changed=copy.deepcopy(after);changed[0]['optional']=[tag];self.reject(M['assert_private_propagation'],changed)

    def test_namespace_must_differ_from_captured_pid1_and_same_boot(self):
        host=dict(device=4,inode=100);private=dict(device=4,inode=101)
        M['assert_private_namespace'](host,private,BOOT,BOOT)
        self.reject(M['assert_private_namespace'],host,host,BOOT,BOOT)
        self.reject(M['assert_private_namespace'],host,private,BOOT,BOOT.replace('a','b'))
        self.reject(M['assert_private_namespace'],host,dict(private,inode=0),BOOT,BOOT)
        self.reject(M['assert_private_namespace'],host,private,'wrong','wrong')

    def test_complete_privilege_drop(self):
        good=credentials();M['assert_dropped_credentials'](good)
        for key in M['CAP_FIELDS']:
            changed=dict(good);changed[key]='00000001';self.reject(M['assert_dropped_credentials'],changed)
        for key,value in [('Uid','1000 0 1000 1000'),('Gid','1000 1000 1000 0'),('Groups','1000'),('NoNewPrivs','0')]:
            changed=dict(good);changed[key]=value;self.reject(M['assert_dropped_credentials'],changed)
        argv=M['drop_argv']('/fixed/fixture.py','a'*64)
        self.assertEqual(argv,['/usr/bin/setpriv','--reuid=1000','--regid=1000','--clear-groups','--bounding-set=-all','--inh-caps=-all','--ambient-caps=-all','--no-new-privs','--','/usr/bin/python3','-IB','/fixed/fixture.py','inside','a'*64])

    def test_bootstrap_capabilities_are_narrow(self):
        good=credentials();good.update(Uid='0 0 0 0',Gid='0 0 0 0')
        for key in M['CAP_FIELDS']:good[key]=hex(M['BOOTSTRAP_CAPS'])
        M['assert_bootstrap_credentials'](good)
        for key in M['CAP_FIELDS']:
            changed=dict(good);changed[key]=hex(M['BOOTSTRAP_CAPS']|1);self.reject(M['assert_bootstrap_credentials'],changed)
        changed=dict(good,CapEff='0');self.reject(M['assert_bootstrap_credentials'],changed)

    def test_invocation_bound_proof_rejects_mutated_identity_or_flags(self):
        scope,proof,private=scope_proof()
        validate=lambda p:M['validate_proof'](p,scope,'a'*64,'b'*32,123,private)
        validate(proof)
        for key,value in [('scope_sha256','c'*64),('invocation','d'*32),('pid',124),('remount_flags',M['REMOUNT_FLAGS']-M['MS_NODEV']),('root_propagation_private',False),('private_mount_namespace',scope['host_mount_namespace'])]:
            changed=copy.deepcopy(proof);changed[key]=value;self.reject(validate,changed)
        changed=copy.deepcopy(proof);changed['identities'][0]['inode']+=1;self.reject(validate,changed)
        changed=copy.deepcopy(proof);changed['after'][0]['flags'].remove('nodev');self.reject(validate,changed)

    def test_bootstrap_operation_sequence_is_private_and_exact_using_only_fakes(self):
        import types
        scope,proof,private=scope_proof();r=rows();calls=[];private_done=False;remounts=0
        def read(path):
            if path=='/proc/self/status':
                status=credentials();status.update(Uid='0 0 0 0',Gid='0 0 0 0')
                for key in M['CAP_FIELDS']:status[key]=hex(M['BOOTSTRAP_CAPS'])
                return '\n'.join(k+': '+v for k,v in status.items())
            if path=='/proc/sys/kernel/random/boot_id':return BOOT
            assert path=='/proc/self/mountinfo';return 'synthetic'
        def operation(target,flags):
            nonlocal private_done,remounts
            calls.append((target,flags))
            if not private_done:
                self.assertEqual((target,flags),('/',M['MS_REC']|M['MS_PRIVATE']));private_done=True
            else:
                self.assertEqual((target,flags),(r[remounts]['destination'],M['REMOUNT_FLAGS']));remounts+=1
        fn=M['bootstrap'];g=fn.__globals__;saved={k:g[k] for k in ('Path','namespace_identity','exact_metadata','parse_mountinfo','mount_call','validate_bindings')}
        try:
            g['Path']=lambda p:types.SimpleNamespace(read_text=lambda:read(p))
            g['namespace_identity']=lambda:private
            g['exact_metadata']=lambda row:{k:row[k] for k in M['FIELD_NAMES']}
            g['parse_mountinfo']=lambda raw:mounts(remounts==6)
            g['mount_call']=operation
            # validate_bindings needs pathlib, while mocked proc readers do not.
            g['validate_bindings']=lambda got,run:self.assertEqual((got,run),(r,RUN))
            result=fn(scope,RUN)
            self.assertEqual(len(calls),7);self.assertEqual(result['remount_flags'],4143)
        finally:
            g.update(saved)

if __name__=='__main__':unittest.main()
