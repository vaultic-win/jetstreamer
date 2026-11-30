"""Exercise the booked unit's PID1 and kernel bindings with an inert, independently named fixture."""

import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import time

from following_prepare import need, reference, save
from test_compiler143_census import with_globals, rejects

HERE=Path(__file__).resolve().parent


def exercise(scope, *, census_path=None, actual_image=None, input_fixture=None):
    binder=runpy.run_path(str(Path(scope['operator']['path']).with_name('book.py')))
    census=runpy.run_path(str(census_path or HERE/'compiler143_census.py'))
    api=runpy.run_path(str(binder['PRICER']/'stage.py'))
    old = input_fixture or api['read'](api['ref'](binder['STAGE']/'attempt-1796019083046421616/BOOKING.json'))
    actual_image = actual_image or binder['IMAGE']
    retained_id=binder['image_identity'](actual_image)
    template='jetstreamer-private-compiler-bind-{}.service'
    pattern=re.compile(r'jetstreamer-private-compiler-bind-([1-9][0-9]+)\.service')
    with tempfile.TemporaryDirectory(prefix='jetstreamer-compiler-native-',dir='/run') as tmp:
        root=Path(tmp)
        stage,op=root/'stage',root/'operator'
        for d in (stage,op):
            d.mkdir(mode=0o700)
        script=op/'build.sh'
        serial,operation,shadow=root/'compiler.lock',root/'operation.lock',stage/'compiler.ext4'
        for p in (serial,operation,shadow):
            p.touch(mode=0o600)
        # PID1 receives only this inert script, a private lock and a zero-byte
        # image. The retained cache is inspected from the test controller only.
        script.write_text(f'''#!/bin/bash
set -eu
exec 8<{serial}
flock -nx 8
for ((i=0;i<300;i++)); do
    [[ -e "${{1%/*}}/output/RELEASE" ]] && exit 0
    sleep .1
done
exit 31
''')
        script.chmod(0o555)
        script_pin=reference(script)
        manifest=save(op/'deployment-seal-receipt.json',dict(destination=str(op),members=[dict(name='build.sh',sha256=script_pin['sha256'])]))
        registry=root/'compiler143_registration.json'
        save(registry,dict(scope,operator=manifest,script=script_pin))
        def image_id(path):
            need(path==shadow and path.stat().st_size==0,'native fixture image changed')
            return retained_id
        booked=with_globals(binder['book'],OP=op,STAGE=stage,IMAGE=shadow,SERIAL=serial,
                            UNIT_FORMAT=template,image_identity=image_id)
        active_new=with_globals(binder['enroll'],book=booked,SERIAL=serial,
                  existing=with_globals(binder['existing'],STAGE=stage,UNIT=pattern),
                  funding=lambda api,seconds:dict(fits=True,seconds=seconds))
        prior,active=active_new(dict(api,LOCK=operation),Path(old['source']),old['inputs'],7200,manifest)
        unit,_,_,native,bound,folder,_,_=active
        def candidates():
            output=census['run']('/usr/bin/systemctl','list-units','--plain','--no-legend','--all',
                                 '--type=service','--state=running,activating,deactivating,reloading',unit)
            return [line.split()[0] for line in output.splitlines() if line.strip()]
        current=with_globals(census['current'],BASE=root,STAGE=stage,IMAGE=actual_image,SCOPE=registry,
                             PATTERN=pattern,SERIAL=serial,candidates=candidates)
        try:
            owner=current()
            need(not prior and owner['bound']==bound and owner['operator']==manifest
                 and owner['invocation_id']==native['InvocationID'] and owner['unit']==unit,
                 'inert service did not reconcile to its exact native booking')
            with operation.open('rb') as op_lock, serial.open('rb') as compile_lock:
                fcntl.flock(op_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                try:
                    fcntl.flock(compile_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:
                    pass
                else:
                    raise ValueError('inert child lost its exclusive compiler lock')
            need(rejects(with_globals(current,SERIAL=operation)),'accepted a different compiler lock')
        finally:
            (folder/'output/RELEASE').touch(mode=0o400)
            finish=with_globals(binder['finish'],IMAGE=shadow,image_identity=image_id)
            try:
                finish(api,active)
            except ValueError as exc:
                if not str(exc).startswith('compiler failed; '):
                    raise
        terminal=api['read'](api['ref'](folder/'NATIVE_EXIT.json'))
        need(terminal['native']['Result']=='success' and terminal['native']['ExecMainStatus']=='0'
             and terminal['bound']==bound and terminal['outcome']=='invalid-output' and terminal['artifact'] is None
             and not candidates() and current() is None,'inert exit created a qualified node or retained a process')
        return dict(passed=True,unit=unit,invocation=native['InvocationID'],pid=native['MainPID'],
                    start_ticks=owner['start_ticks'],boot_id=owner['boot_id'],runtime_seconds=7200,
                    ordinary_system_slice=True,cpu_micros=owner['cpu_micros'],ram_bytes=owner['ram'],
                    no_swap=True,canonical_operator=scope['operator'],fixture_booking=bound['sha256'],
                    compiler_lock_held=True,operation_lock_available=True,wrong_lock_rejected=True,
                    retained_image_identity=retained_id,fixture_image_bytes=0,terminal=terminal['outcome'])
