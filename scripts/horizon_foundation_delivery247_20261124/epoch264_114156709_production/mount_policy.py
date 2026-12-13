"""Exact E264 immutable inputs; no filesystem or service operations."""
from pathlib import PurePosixPath


def path(value):
    assert isinstance(value,str) and value.startswith('/')
    assert str(PurePosixPath(value))==value and '..' not in PurePosixPath(value).parts
    assert not any(c.isspace() or c in ':\\' for c in value)
    return value


def required(profile):
    rows=profile['readonly_bindings']
    assert len(rows)==7
    bindings=[(path(r['path']),path(r['destination'])) for r in rows]
    for name in ('worker','checkpoint_names'):
        value=path(profile[name]['path']);bindings.append((value,value))
    assert len({target for _,target in bindings})==len(bindings)==9
    return bindings


def settings(profile):
    rows=required(profile)
    return ('BindReadOnlyPaths='+' '.join(source+':'+target for source,target in rows),
            'NoExecPaths='+' '.join(target for _,target in rows))


def validate(profile,properties):
    expected=dict(p.split('=',1) for p in settings(profile))
    actual={}
    for item in properties:
        key,sep,value=item.partition('=')
        if key in expected:
            assert sep and key not in actual,'duplicate mount property'
            actual[key]=value
    assert actual==expected,'incomplete or changed read-only/noexec input mounts'
    return expected


def observed(profile,table,covering):
    """Kernel observations remain mandatory; declared properties do not prove mounts."""
    result=[]
    for source,target in required(profile):
        row=covering(table,PurePosixPath(target))
        assert {'ro','noexec'} <= set(row['mode']) | set(row['filesystem_options']),target
        result.append(dict(source=source,target=target,mount=row))
    return result
