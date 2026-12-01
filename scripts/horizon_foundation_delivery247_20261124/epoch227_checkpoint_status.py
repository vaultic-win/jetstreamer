"""Carry the sealed private 227 owner through Foundation's status reconciliation."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import sys


CONTROL = Path('/var/lib/jetstreamer/horizon-seven-publication-controller-v222')
UNIT = 'horizon-qualify-227-v1625-checkpoint-98095759-v1.service'
BINDING = CONTROL / 'native_binding_replays_260_checkpoint227_v1.py'
PREVIOUS_BINDING_SHA = '5b6c5cac2f09cc959c5dc03c82f8868877af25f339091b49aeeff47f6c6f26f9'
PREVIOUS_CYCLE_SHA = '99742ca9bda11e53f91faf3bf087c4392dd91690df7c98bd00e2339fa950bf8b'


def owns(row, fleet):
    if row.get('producer', {}).get('Id') != UNIT:
        return False
    assert row['epoch'] == 227 and row['phase'] == 'diagnostic-qualification'
    assert row['bounds'] == [98063465, 98095759] and row['ordinary_replay_claim'] is False
    assert row['producer'] == fleet['unit_census'][UNIT]
    claim, = [item for item in fleet['diagnostics'] if item['unit']['Id'] == UNIT]
    assert claim['live'] is True and claim['launch_invocation_id'] == row['producer']['InvocationID']
    assert claim['launch_receipt_sha256'] == row['launch_receipt_sha256']
    return True


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def render_binding(previous):
    assert hashlib.sha256(previous).hexdigest() == PREVIOUS_BINDING_SHA
    text = previous.decode()
    anchor = 'import epoch229_window_98944218_candidate_cadence_v1\n'
    text = replace_once(text, anchor, anchor + 'import epoch227_checkpoint_status\n')
    anchor = '            and not split227(r)\n'
    text = replace_once(text, anchor, anchor + '            and not epoch227_checkpoint_status.owns(r, f)\n')
    compile(text, str(BINDING), 'exec')
    return text.encode()


def render_cycle(previous):
    assert hashlib.sha256(previous).hexdigest() == PREVIOUS_CYCLE_SHA
    text = previous.decode()
    anchor = 'import epoch227_checkpoint_cadence as checkpoint227\n'
    text = replace_once(text, anchor, anchor + 'import epoch227_checkpoint_status\n')
    anchor = '    cmd = [sys.executable, "-B", retry258.__file__,\n'
    text = replace_once(text, anchor, '    cmd = [sys.executable, "-B", epoch227_checkpoint_status.__file__,\n')
    compile(text, 'Foundation epoch 227 status cadence', 'exec')
    return text.encode()


def run_native_binding(previous, version):
    from epoch258_retry_cadence import checked_release
    from epoch258_delivery_cadence import PREVIOUS_BINDING as PRE_258_BINDING
    import epoch229_window_98944218_candidate_cadence_v1 as previous229

    assert Path(previous) == CONTROL / PRE_258_BINDING
    checked_release()
    release = json.loads(previous229.RELEASE.read_bytes())
    checked = previous229.bound_reference
    assert release['previous_release'] == checked(previous229.PREVIOUS_RELEASE)
    assert release['native_binding'] == checked(previous229.BINDING)
    assert release['previous_binding'] == checked(previous229.PREVIOUS_BINDING)
    assert release['adapter'] == checked(Path(previous229.__file__))
    checked(BINDING)
    assert BINDING.read_bytes() == render_binding(previous229.BINDING.read_bytes())

    sys.path.insert(0, '/var/lib/jetstreamer/horizon249-delivery-v214-tools')
    import delivery261_258_retry
    import diagnostic296_meter
    import epoch266_extension_cadence_v3
    import epoch266_115013869_cadence
    import epoch266_115021104_cadence
    import epoch266_115028054_cadence
    import epoch266_115034707_cadence

    for extension in (epoch266_extension_cadence_v3, epoch266_115013869_cadence,
                      epoch266_115021104_cadence, epoch266_115028054_cadence,
                      epoch266_115034707_cadence):
        extension.install_meter(diagnostic296_meter)
    sys.modules['delivery261_258'] = delivery261_258_retry
    sys.modules['delivery261'] = delivery261_258_retry
    sys.argv = [str(BINDING), version]
    runpy.run_path(str(BINDING), run_name='__main__')


if __name__ == '__main__':
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    command, previous, destination = sys.argv[1:]
    if command == '--run-native-binding':
        run_native_binding(previous, destination)
    else:
        render = {'--binding': render_binding, '--cycle': render_cycle}[command]
        body = render(Path(previous).read_bytes())
        with Path(destination).open('xb') as stream:
            stream.write(body)
