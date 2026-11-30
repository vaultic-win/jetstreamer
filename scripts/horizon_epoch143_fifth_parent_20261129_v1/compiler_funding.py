"""Bind the long-lived compiler to a fresh observation of its issued shared reservation."""

from pathlib import Path
import runpy


def current(api, operator, seconds):
    need, ref, read, package = (api[k] for k in ('need', 'ref', 'read', 'package'))
    selected = api['current']()
    (_, provider), (_, active_path) = selected
    provider_ref, active_ref, op_ref = package(provider), ref(active_path), package(operator)
    active = read(active_ref)
    writer = Path(active['new']['program']).parent
    need(read(active['ready'])['package'] == package(writer) and not active['producer_mutations'],
         'invalid active cadence')
    module = runpy.run_path(str(provider / 'capacity.py'))
    need('compiler143_roster' in module, 'this compiler is absent from the active capacity provider')
    price = module['compiler143_roster'](seconds)
    latest = max(api['R'].glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'), key=lambda path:path.stat().st_mtime_ns)
    room = price['room']
    need(api['current']() == selected and price['writer'] == active_ref and price['package'] == provider_ref
         and price['fleet'] == ref(latest) and read(price['fleet'])['owner'] == '/root' and price['operator'] == op_ref,
         'fleet, writer, provider, or registered compiler operator changed')
    need(price['compiler'] == dict(active=False, owner=None, resource_credit_bytes=0)
         and room['seconds'] == seconds and room['booked_ram'] == 6 << 30 and room['booked_cpu_micros'] == 1_000_000
         and room['additional_home'] == room['additional_ram'] == room['additional_cpu'] == room['resource_credit_bytes'] == 0,
         'compiler reservation is occupied or has different caps')
    return dict(**price, fits=room['fits'])
