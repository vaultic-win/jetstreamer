"""Offline semantics and substitutions. No host probes, binaries or payload reads."""
from pathlib import Path
import ast
import copy
import json
import runpy
import unittest

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE / 'contract.py'))
L = runpy.run_path(str(HERE / 'lifecycle.py'))
N = runpy.run_path(str(HERE / 'namespace.py'))
R = runpy.run_path(str(HERE / 'render_profile.py'))
DATA = json.loads((HERE / 'testdata.json').read_bytes())['documents']


def changed(value, path, substitute):
    result = copy.deepcopy(value)
    item = result
    for name in path[:-1]:
        item = item[name]
    item[path[-1]] = substitute
    return result


def profile():
    refs = {C[key]['path']: key for key in DATA}
    return R['render'](lambda ref: copy.deepcopy(DATA[refs[ref['path']]]))


def node_binding():
    return dict(path=str(C['STATE'] / 'images/jetstreamer-node'),
                destination=str(C['STATE'] / 'images/jetstreamer-node'), kind='node-exec',
                sha256=C['NODE_SHA'], device=66305, inode=999999999, size=49777536,
                mtime_ns=1, ctime_ns=1, uid=0, gid=1000, mode=0o555)


class ContractTests(unittest.TestCase):
    def test_closed_semantics_and_inert_profile(self):
        p = profile()
        self.assertEqual((p['positions'], p['blocks'], p['skips']), (38742, 35600, 3142))
        self.assertFalse(p['replay_admitted'])
        self.assertFalse(p['production_namespace_qualified'])
        self.assertEqual(p['lifecycle']['new_bootstrap_bytes'], 0)
        self.assertEqual(p['node_plan_inputs']['worker'], DATA['EOF_SCOPE']['profile']['worker'])

    def test_extent_and_cursor_mutations_rejected(self):
        bad = [(['last_slot'],99950049), (['positions'],30675), (['blocks'],35599),
               (['skips'],3141), (['new_segment','positions'],8066),
               (['strict_overlap','positions'],22465), (['strict_overlap','raw_write_start'],0),
               (['strict_overlap','raw_write_end_exclusive'],118376056734),
               (['strict_overlap','cursor_normalization_authorized'],True),
               (['strict_overlap','all_record_fields_required'],False),
               (['strict_overlap','all_ten_checkpoint_fields_required'],False),
               (['normalization_authorized'],True), (['new_snapshot_payload_bytes'],10297474046),
               (['original_unit_succeeded'],True), (['target_snapshot','fresh_metadata_authenticated'],True)]
        for path, value in bad:
            with self.subTest(path=path), self.assertRaises((ValueError, KeyError, TypeError)):
                C['source_fields'](changed(DATA['SOURCE'], path, value))

    def test_every_checkpoint_field_required(self):
        for i in range(4):
            for key in C['CHECKPOINT_FIELDS']:
                s = copy.deepcopy(DATA['SOURCE'])
                cp = s['strict_overlap']['intermediate_checkpoints'][i] if i < 3 else s['strict_overlap']['checkpoint']
                del cp[key]
                with self.subTest(checkpoint=i, field=key), self.assertRaises((ValueError, KeyError, TypeError)):
                    C['source_fields'](s)

    def test_each_bank_field_is_compared_to_the_actual_predecessor(self):
        for i in range(4):
            for key in C['CHECKPOINT_FIELDS']:
                s = copy.deepcopy(DATA['SOURCE'])
                cp = s['strict_overlap']['intermediate_checkpoints'][i] if i < 3 else s['strict_overlap']['checkpoint']
                value = cp[key]
                cp[key] = False if isinstance(value, bool) else ('foreign' if isinstance(value, str) else value + 1)
                with self.subTest(checkpoint=i, field=key), self.assertRaises(ValueError):
                    C['predecessor_fields'](DATA['PREDECESSOR'], DATA['COMPOSITE'], s)

    def test_predecessor_recovery_must_not_be_relabelled(self):
        for path, value in [(['original_unit_succeeded'],True), (['collector_drained'],False),
                            (['normalization_authorized'],True), (['full_poh_verified'],False),
                            (['strict_overlap_verified'],False), (['overlap_positions'],30675),
                            (['full_poh_invocation'],'0'*32), (['overlap_invocation'],'0'*32)]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                C['predecessor_fields'](DATA['PREDECESSOR'], changed(DATA['COMPOSITE'],path,value), DATA['SOURCE'])

    def test_terminal_must_be_physically_closed(self):
        for field in ('guard_drained','producer_drained'):
            for value in (False,0,1,None,'true'):
                with self.subTest(field=field,value=value), self.assertRaises(ValueError):
                    C['predecessor_fields'](changed(DATA['PREDECESSOR'],[field],value),DATA['COMPOSITE'],DATA['SOURCE'])

    def test_eof_is_bound_to_actual_child_and_no_frames(self):
        def check(value):
            C['fixture_fields'](DATA['NEGATIVE'],DATA['EOF'],value,DATA['EOF_SCOPE'],DATA['PARENT'])
        for path,value in [(['protocol_frames_sent'],1), (['parent_started'],True), (['replay_started'],True),
                           (['worker_exec_proof','stdin_bytes_sent'],1), (['worker_exec_proof','returncode'],1),
                           (['worker_exec_proof','child_reaped'],False), (['worker_exec_proof','copy','sha256'],'0'*64),
                           (['worker_exec_proof','child_cgroup'],'0::/wrong'),
                           (['worker_exec_proof','source_mount_flags'],['ro','nosuid','nodev']),
                           (['worker_exec_proof','child_exec_attestation','matched_observations'],[])]:
            with self.subTest(path=path),self.assertRaises(ValueError):check(changed(DATA['EOF_STDOUT'],path,value))

    def test_all_fixture_drains_required(self):
        for which in ('NEGATIVE','EOF'):
            for key in ('producer_drained','guard_drained','scratch_drained'):
                for value in (False,None,0,1,'true'):
                    docs = copy.deepcopy(DATA);docs[which][key]=value
                    with self.subTest(which=which,key=key,value=value), self.assertRaises(ValueError):
                        C['fixture_fields'](*(docs[k] for k in ('NEGATIVE','EOF','EOF_STDOUT','EOF_SCOPE','PARENT')))

    def test_lifecycle_accounts_watchers_guard_and_tmpfs_once(self):
        p=L['validate'](L['projection']())
        self.assertEqual(p['candidate_total_memory_bytes'],209916526592)
        self.assertEqual(p['complete_future_home_bytes'],26038239232)
        for key in ('candidate_total_memory_bytes','watcher_ram_bytes','startup_ram_bytes','scratch_tmpfs_bytes','guard_sampling_allowance_bytes'):
            with self.subTest(key=key),self.assertRaises(ValueError):L['validate'](changed(p,[key],0))

    def test_physical_turnover_not_exit_only(self):
        keys=['producer_pid1_success','producer_cgroup_absent','producer_tasks_absent','scratch_mount_absent',
              'guard_drained','collector_drained','terminal_custody_verified','fresh_full_roster_fit']
        good={k:True for k in keys}
        self.assertTrue(L['gate_transition']('full-poh-and-strict-overlap',good))
        for key in keys:
            for value in (False,None,0,1,'true'):
                with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                    L['gate_transition']('full-poh-and-strict-overlap',good|{key:value})

    def test_retained_requires_new_full_and_strict_extents(self):
        keys=['verifier_pid1_success','verifier_cgroup_absent','verifier_tasks_absent','full_poh_verified',
              'strict_raw_overlap_verified','all_ten_checkpoint_fields_verified','collector_drained']
        good={k:True for k in keys}|dict(full_positions=38742,overlap_positions=30675,normalization_authorized=False)
        self.assertTrue(L['gate_transition']('retained',good))
        for key,value in [('full_positions',30675),('overlap_positions',22465),('normalization_authorized',True)]:
            with self.assertRaises(ValueError):L['gate_transition']('retained',good|{key:value})

    def test_separate_root_sealed_parent_view_required(self):
        p=profile();node=node_binding();N['node_view'](p,node)
        for key,value in [('uid',1000),('mode',0o755),('gid',0),('size',8972784),('sha256','0'*64),
                          ('destination',p['readonly_bindings'][-2]['destination']),
                          ('inode',p['readonly_bindings'][-2]['inode'])]:
            with self.subTest(key=key),self.assertRaises(ValueError):N['node_view'](p,node|{key:value})

    def test_source_noexec_and_new_exec_view_are_distinct(self):
        p=profile();node=node_binding()
        rows=[dict(node,path=str(C['STATE']/'admitted'/name),destination=str(C['STATE']/'admitted'/name),
                   kind='admitted',mode=0o444) for name in ('admission.json','node_plan.json')]
        props=N['properties'](p,node,rows)
        self.assertTrue(all(r['destination'] in props['NoExecPaths'].split() for r in p['readonly_bindings']))
        self.assertNotIn(node['destination'],props['NoExecPaths'].split())
        self.assertEqual(props['PrivateNetwork'],'no')
        self.assertIn('noswap',props['TemporaryFileSystem'])
        for flags in (['rw','nosuid','nodev'],['ro','nosuid'],['ro','nosuid','nodev','noexec']):
            with self.assertRaises(ValueError):N['validate_exec_mount'](node,dict(target=node['destination'],flags=flags,optional=[]))

    def test_all_python_parses_without_running_actor(self):
        for path in HERE.glob('*.py'):
            ast.parse(path.read_text(),filename=str(path))


if __name__=='__main__':
    unittest.main()
