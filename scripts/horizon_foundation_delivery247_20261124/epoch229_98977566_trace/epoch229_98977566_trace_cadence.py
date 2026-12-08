"""Enroll the qualified private epoch 229 trace in the Foundation observation."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
import sys

BASE = Path('/var/lib/jetstreamer')
CONTROL = BASE/'horizon-seven-publication-controller-v222'
RELEASE = BASE/'horizon229-98977566-trace-fleet-v1/acceptance.json'
CYCLE = CONTROL/'cycle-epoch229-98977566-trace-v1.py'
SCHEMA = 'foundation-epoch229-98977566-trace-fleet-release-v1'
BINDING = 'epoch229_98977566_trace_cadence.py'
REGISTRATION = 'epoch229_98977566_registration.py'


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    release=bound(sealed(RELEASE))
    assert release['schema']==SCHEMA and release['publication_authorized'] is release['admission_authorized'] is False
    prior=bound(release['previous_release'])
    assert release['previous_binding']==prior['binding'] and release['previous_fleet']==prior['fleet']
    assert release['binding']==sealed(Path(__file__))==release['cadence_entry']
    assert release['cycle']==sealed(CYCLE) and release['registration']==sealed(CONTROL/REGISTRATION)
    proof=bound(release['qualification'])
    assert proof['same_cutoff_equivalent'] and proof['previous_release']==release['previous_release']
    assert proof['publication_authorized'] is proof['admission_issued'] is False
    for key in ('collector','file_cache'):
        assert release[key]==prior[key]==proof['protected_predecessor'][key]==sealed(Path(prior[key]['path']))
    for key in ('roster','fleet','profile','scope','build_drain'):
        assert release[key]==proof[key]==sealed(Path(release[key]['path']))
    return release


def render_cycle(previous, raw):
    assert sha256(raw).hexdigest()==previous['cycle']['sha256']
    src=raw.decode()
    import_marker='import epoch229_98975264_registration as checkpoint229_98975264\n'
    observers="cfg['diagnostic_replays'] += checkpoint229_98975264.configuration()\n"
    cohort='    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    owns='and not checkpoint229_98975264.owns(r)'
    closed='            checkpoint229_next_before = checkpoint229_98975264.closed_reference()\n'
    retry='                    or (checkpoint229_next_before is None and checkpoint229_98975264.await_closed_reference())\n'
    [native] = re.findall(r'str\(T / "[a-zA-Z0-9_.-]+\.py"\),\n +"--run-native-binding"',src)
    replacement='str(T / "'+BINDING+'"),\n           "--run-native-binding"'
    inject='''    trace_released = trace229_binding.checked_release()
    assert publication_handoff.checked_image(trace_released["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(trace_released["fleet"]))
    trace_closed = trace229_98977566.register(plan)
    trace_launch, _ = trace229_98977566.registration()
    if trace_launch is not None:
        cohort += "-epoch229-98977566-" + (trace_closed or trace_launch)["sha256"]
    cohort += "-epoch229-98977566-trace"
'''
    for before,after in (
        (import_marker,import_marker+'import epoch229_98977566_registration as trace229_98977566\n'
         'import epoch229_98977566_trace_cadence as trace229_binding\n'),
        (observers,observers+"cfg['diagnostic_replays'] += trace229_98977566.configuration()\n"),
        (cohort,inject+cohort),
        (owns,owns+' and not trace229_98977566.owns(r)'),
        (closed,closed+'            trace229_before = trace229_98977566.closed_reference()\n'),
        (retry,retry+'                    or (trace229_before is None and trace229_98977566.await_closed_reference())\n'),
        (native,replacement),
    ):
        assert src.count(before)==1,before
        src=src.replace(before,after)
    compile(src,str(CYCLE),'exec')
    return src.encode()


def main():
    assert __debug__
    sys.path.insert(0,str(BASE/'horizon249-delivery-v214-tools'))
    release=checked_release()
    if sys.argv[1:]==['run']:
        import cadence_file_cache

        assert str(Path(cadence_file_cache.__file__).resolve())==release['file_cache']['path']
        cadence_file_cache.install()
        import epoch230_99579782_retry_status_cadence as active230
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import epoch296_128287189_direct_split_cadence as prior
        import seven_status
        incumbent=prior.previous.previous.incumbent_module()
        existing=runpy.run_path(str(incumbent.ENTRY))
        baseline=existing['checked_release']()
        existing['prior']['active_sample'](existing['ops'],baseline|{'roster':release['roster']})
        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE),run_name='__main__')
    else:
        assert len(sys.argv)==4 and sys.argv[1]=='--run-native-binding'
        previous=release['previous_binding']['path']
        sys.argv[0]=previous
        runpy.run_path(previous,run_name='__main__')


if __name__=='__main__':
    main()
