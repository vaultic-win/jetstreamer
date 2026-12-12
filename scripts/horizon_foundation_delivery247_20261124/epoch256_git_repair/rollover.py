"""Render inert E256 reporting source from authenticated v1005 texts. No writes or operations."""
import ast
import hashlib
import re
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
DONORS = {
    'helper':('report256-v1005-v1.py','631d6a7da9c04db7ad9ba81ba49b96c442cad1d291fae0a4d4b68159e973525e'),
    'config':('reporting-config-v1005-v3.py','05f0f969dc982e0b1e52133fb9e2f109107061d698f2bd248fbc5d9cae005e5a'),
    'accept':('accept-native-v1005-v11.py','4544aa1ece96e3a4ef1c85a787e6000c6ab10018277f10097eca923aeac29cb7'),
    'root':('run-v1005-current-phases-v18.py','ccd4f9ef80ae0d2cf805123894e2f651d17fac722cc4324239bf1431828237b3'),
    'publisher':('publish-scheduled-v1005-root-v15.py','f412b8cfda36920b34fa7827f9e6fdd3c7ee659bb701812aeabcefdf687673ef'),
}


def once(s, before, after):
    assert s.count(before)==1, before
    return s.replace(before,after)


def load(role):
    name,h = DONORS[role]
    path = AUDIT/name
    raw = path.read_bytes()
    assert path.resolve()==path and hashlib.sha256(raw).hexdigest()==h
    return raw.decode()


def helper():
    s = load('helper')
    marker = '    out = dict(claim=claim, launch=launch, admission=admission, proofs=proofs, completion=None)\n'
    s = once(s,marker,marker+'    retry_checked(out,bound)\n')
    marker = "    rows = plan.setdefault('pipeline_claims', [])\n"
    s = once(s,marker,marker+'    retry_plan(plan,docs)\n')
    s += '\n\n'+(HERE/'report_retry.py').read_text()
    ast.parse(s)
    return s


def render(role, source, new_name='report256-v1006-v1.py', previous_name=DONORS['helper'][0]):
    """Apply to a new derivative before unrelated cadence, board or control edits."""
    assert role in {'config','accept','publisher','root'}
    assert re.fullmatch(r'report256-[a-zA-Z0-9-]+\.py',new_name) and previous_name!=new_name
    h = hashlib.sha256(helper().encode()).hexdigest()
    source = once(source,"helper256=Path(__file__).with_name("+repr(previous_name)+")",
                  "helper256=Path(__file__).with_name("+repr(new_name)+")")
    marker = "assert hashlib.sha256(helper256.read_bytes()).hexdigest()=="
    source = once(source,marker+repr(DONORS['helper'][1]),marker+repr(h))
    if role=='config':
        source = once(source,"        assert all(overrides['delivery256'][k]==v for k,v in result['delivery256'].items())",
                      "        e256['handoff_packet'](result['delivery256'],overrides['delivery256'],bound)")
        assert "e256['checked'](config,bound)" in source
    elif role=='accept':
        source = once(source,"    assert config_helper['bound'](fail)['pipeline_claim']==bindings['delivery256']['claim']",
                      "    assert fail==e256['FAILURE'] and config_helper['bound'](fail)['pipeline_claim']==e256['OLD_CLAIM']")
        marker = "    plan['gates']['256']['next_action']='The uploader exited on a Git fetch authentication error"
        source = once(source,marker,"    if delivery256['claim']['invocation_id']==e256['FAILED_IID']:\n    "+marker)
        assert "e256['fleet_plan'](plan,delivery256)" in source
    elif role=='root':
        source = once(source,'def options(board=None,controls=None):','def options(board=None,controls=None,*,claim256):')
        source = once(source,"    assert bound(err256['pipeline_claim'])['evidence']==[err256['admission'],err256['launch']]",
                      "    historic256=e256['original_packet'](err256,claim256,bound,ref)")
        source = once(source,"    for record in ('pid1_events','log','launch','handoff','admission'):assert ref(err256[record]['path'])==err256[record]",
                      "    for record in ('pid1_events','log','handoff'):assert ref(err256[record]['path'])==err256[record]")
        source = once(source,"    assert err256['pipeline_claim']==ref(V/'horizon256-current-reader-delivery-v1/pipeline-claim.json')",
                      "    assert historic256['pipeline-claim.json']['sha256']==err256['pipeline_claim']['sha256']")
        source = once(source,"    x=options(o.board,None)","    x=options(o.board,None,claim256=e256['digest'](o.pipeline256))")
        source = once(source,"    assert o.pipeline256=='39d84542f9bde0acd9fec1d0a616c9a674922be23c26a2640554025ace5311ab'",
                      "    assert o.controls==[x[k+'_acceptance'][field] for k in ('native','fleet') for field in ('path','sha256')]")
    else:
        start = source.index("    failed256=ref(Path(__file__).parent/'256-delivery-git-failure-")
        end = source.index("    assert {r['epoch'] for r in fleet['epochs'] if r['state']=='remote-ready'}",start)
        block = source[start:end]
        donor = load('publisher')
        assert block in donor and "closed_phases[256]=dict(" in block
        source = once(source,block,
                      "    if bindings['delivery256']['claim']==e256['OLD_CLAIM']:\n"+
                      textwrap.indent(block,'    '))
        assert "e256['join_dashboard']" in source
    ast.parse(source)
    return source


def bundle(new_name='report256-v1006-v1.py'):
    """Return texts only. Root supplies actual new bindings, schedule and report metadata."""
    return {'helper':helper(),**{k:render(k,load(k),new_name) for k in DONORS if k!='helper'}}
