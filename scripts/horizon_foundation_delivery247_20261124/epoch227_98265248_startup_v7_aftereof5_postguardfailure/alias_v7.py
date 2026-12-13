"""Strict V5 split alias: readonly backing, no undeclared writable source views.

The complete observed table is retained before validation. No shadowed/hidden
mount exception is made: a second writable source view still refuses release.
"""
from pathlib import Path
import os

HOST=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7')
VISIBLE=HOST.with_name('qualification-227-v1625-retained-98265248-v1')
DIRS=('','state','output')
FIELDS=('device','inode','birth')
MOUNT=('mount_id','unique_mount_id')


def alias(legacy):
    M=legacy['M']
    covering=legacy['covering'];mount_source=legacy['mount_source']
    def directories(base,proc=None):
        base=Path(base);assert base in (HOST,VISIBLE)
        if proc is None:assert base.resolve(strict=True)==base
        else:
            assert type(proc) is int and proc>1 and base==VISIBLE
            base=Path('/proc',str(proc),'root')/base.relative_to('/')
        flags=os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW
        fd=os.open(base,flags)
        try:
            out={'':legacy['_fd_pin'](fd)}
            for name in DIRS[1:]:
                child=os.open(name,flags,dir_fd=fd)
                try:out[name]=legacy['_fd_pin'](child)
                finally:os.close(child)
            return out
        finally:os.close(fd)
    def baseline_fields(value):
        assert value['visible']==str(VISIBLE) and value['backing']==str(HOST)
        old=legacy['original_fields'](value['original_host']);fresh=value['backing_host']
        legacy['same_mount'](fresh)
        assert {v['inode'] for v in old.values()}.isdisjoint(v['inode'] for v in fresh.values())
        assert all(old[''][k]==fresh[''][k] for k in MOUNT)
        row=value['host_mount']
        assert row['mount_id']==fresh['']['mount_id'] and 'rw' in row['flags']
        assert mount_source(row,HOST)!=mount_source(row,VISIBLE)
        assert str(mount_source(row,HOST))==value['source']
        assert set(value['host_namespace'])=={'device','inode'}
        return value
    def baseline():
        ns=M['namespace_identity']();assert ns==M['namespace_identity']('/proc/1/ns/mnt')
        table=M['parse_mountinfo'](Path('/proc/self/mountinfo').read_text())
        assert not any(Path(row['target']).is_relative_to(p) for row in table for p in (HOST,VISIBLE))
        row=covering(table,HOST);assert row==covering(table,VISIBLE)
        return baseline_fields(dict(visible=str(VISIBLE),backing=str(HOST),original_host=legacy['check_original'](),
            backing_host=directories(HOST),source=str(mount_source(row,HOST)),host_mount=row,host_namespace=ns))
    def compare(anchor,dirs,ns,mounts,inputs):
        baseline_fields(anchor)
        assert set(ns)==set(anchor['host_namespace']) and ns!=anchor['host_namespace']
        assert all(type(v) is int and v>0 for v in ns.values())
        fresh=anchor['backing_host'];legacy['same_mount'](dirs)
        for name in DIRS:
            assert all(dirs[name][k]==fresh[name][k] for k in FIELDS)
            assert all(dirs[name][k]!=fresh[name][k] for k in MOUNT)
        visible,=[row for row in mounts if row['target']==str(VISIBLE)]
        assert visible['mount_id']==dirs['']['mount_id']
        assert visible['root']==anchor['source'] and mount_source(visible,VISIBLE)==Path(anchor['source'])
        assert visible['source']==anchor['host_mount']['source']
        assert {'rw','noexec'}<=set(visible['flags']) and 'ro' not in visible['flags']
        assert not any(v.startswith(('shared:','master:','propagate_from:')) for v in visible['optional'])
        assert all(covering(mounts,VISIBLE/name)==visible for name in DIRS)
        readonly=covering(mounts,HOST)
        assert {'ro','noexec'}<=set(readonly['flags']) and 'rw' not in readonly['flags']
        assert mount_source(readonly,HOST)==Path(anchor['source']) and readonly['source']==visible['source']
        targets={r['target'] for r in inputs}
        assert len(inputs)==len(targets)==7
        for target in targets:
            entry,=[r for r in mounts if r['target']==target]
            assert {'ro','noexec'}<=set(entry['flags']) and 'rw' not in entry['flags'],entry
        scratch_rows=[r for r in mounts if r['target']==str(VISIBLE/'scratch')]
        assert len(scratch_rows)==1,scratch_rows
        scratch=scratch_rows[0]
        assert scratch['filesystem']=='tmpfs' and scratch['root']=='/'
        assert scratch['source']=='foundation-227-v7-private-scratch'
        assert sum(r['device']==scratch['device'] for r in mounts)==1,'secondary scratch alias'
        assert {'rw','nosuid','nodev'}<=set(scratch['flags']) and not {'ro','noexec'}&set(scratch['flags'])
        for row in mounts:
            if row==visible:continue
            if Path(row['target']).is_relative_to(VISIBLE):
                if row!=scratch:
                    assert row['target'] in targets|{str(VISIBLE/'ledger/compact-indexes')},row
                    assert {'ro','noexec'}<=set(row['flags']) and 'rw' not in row['flags'],row
            if Path(row['target']).is_relative_to(HOST) or (
                    row['device']==visible['device'] and Path(row['root']).is_relative_to(anchor['source'])):
                assert {'ro','noexec'}<=set(row['flags']) and 'rw' not in row['flags'],row
        return dict(visible_descriptors=dirs,mount_namespace=ns,alias=visible,readonly_backing=readonly,
                    complete_mount_table=mounts,declared_inputs=inputs)
    def snapshot(anchor,proc,inputs):
        assert type(proc) is int and proc>1
        process=Path('/proc',str(proc));ns=M['namespace_identity'](process/'ns/mnt')
        raw=(process/'mountinfo').read_text();table=M['parse_mountinfo'](raw)
        dirs=directories(VISIBLE,proc)
        assert ns==M['namespace_identity'](process/'ns/mnt')
        return dict(anchor=anchor,producer_pid=proc,mount_namespace=ns,visible_descriptors=dirs,
                    mountinfo=raw,mount_table=table,declared_inputs=inputs)
    def validate(anchor,snapshot):
        assert snapshot['anchor']==anchor
        assert M['parse_mountinfo'](snapshot['mountinfo'])==snapshot['mount_table']
        M['assert_private_propagation'](snapshot['mount_table'])
        return compare(anchor,snapshot['visible_descriptors'],snapshot['mount_namespace'],snapshot['mount_table'],snapshot['declared_inputs'])
    def replay(anchor,proof):
        assert proof==compare(anchor,proof['visible_descriptors'],proof['mount_namespace'],proof['complete_mount_table'],proof['declared_inputs'])
        M['assert_private_propagation'](proof['complete_mount_table'])
        return True
    return dict(baseline=baseline,baseline_fields=baseline_fields,compare=compare,snapshot=snapshot,
        validate=validate,replay=replay,check_original=legacy['check_original'],HOST=HOST,VISIBLE=VISIBLE)
