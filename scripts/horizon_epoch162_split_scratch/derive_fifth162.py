"""Extend the issued adjacent-170 roster to the fifth 162 private checkpoint interval."""
import ast
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fifth_interval as run

INTERFACE = dict(path=str(run.BASE/'INTERFACE_54.json'),sha256='6966f8cecd99d9724ea9f4bfa882aa1e3cb9113475f50b154b8f8e8961ad0dcc')
PREVIOUS = dict(path=str(run.OLD/'split-v1/TERMINAL.json'),sha256='693ba53bbc297cda01b8a8757f92ed958067c163c21e61b3e127656c112428a1')
PRICE_ROOT = run.RT/'epoch162-first-hourly-completion-20261127-v2'
WRITER_ROOT = run.RT/'survivor172-cadence-20261122-v1'
need, one = run.need, run.exact


def contract():
    info = run.bind(INTERFACE)
    old = run.bind(dict(path=str(run.OLD_INTERFACE),sha256=run.OLD_INTERFACE_SHA))
    scope = run.bind(info['scope'])
    end = run.bind(PREVIOUS)
    need(info['previous'] == scope['previous'] == PREVIOUS and info['field'] == run.FIELD and info['unit'] == run.UNIT
         and (info['first_slot'],info['last_slot'],scope['position_count']) == (70_011_989,70_019_040,7052)
         and scope['previous_interface'] == run.reference(run.OLD_INTERFACE)
         and info['provider'] == run.reference(run.PACKAGE/'deployment-seal-receipt.json')
         and info['reader'] == run.reference(run.PACKAGE/'status162.py')
         and info['kernel_qualification'] == old['kernel_qualification']
         and end['held']['sha256'] == '8469f553f7a444da34964aeeb85a70489ccb464741310ba897d08a00bc44307b'
         and end['grant']['sha256'] == 'c117835bd3e47e540b5d5c5069c979d4daec8db14177dc91b08eb8a034197434'
         and end['archive']['typed_manifest']['terminal']['slot'] == run.SLOTS[0],
         'different sealed fifth 162 geometry, inputs or fourth custody')
    return info, old


def move_names(text):
    return text.replace('fourth','fifth').replace('third','fourth')


def peer(original, info, old):
    code = original[:original.index('def replace_cap(')]
    a = code.index('    if ready.get("fourth162_interface")')
    b = code.index('    if "fourth162_reader" not in ready',a)
    code = move_names(code[:a]+code[b:])
    replacements = (
        (old['previous']['sha256'],PREVIOUS['sha256']),
        (run.OLD_INTERFACE_SHA,INTERFACE['sha256']),
        (old['provider']['sha256'],info['provider']['sha256']),
        (old['reader']['sha256'],info['reader']['sha256']),
        ('fbac5918bc594780b255eeb22ce87187',run.OLD_IID),
        ('== 70_004_937,','== 70_011_988,'),
        ('[64512,120197325,OUTPUT]','[64512,120259727,OUTPUT]'),
        ('1_727_657_545','1_780_806_534'),
        ('ef72d591464effbab8122bde38214982f295eb32c954310e8c358a0dd5cc78ec',
         '9818a81afd073dbab2ceb41ca21f30ab29db9ab9f1a27d4c78afb4aa7ae69546'),
        ('== 70_004_938 and interface["last_slot"] == 70_011_988','== 70_011_989 and interface["last_slot"] == 70_019_040'),
        ('final["fourth162_producer_residency"]["realized_bytes"] == 0',
         'final["third162_producer_residency"]["realized_bytes"] == final["fourth162_producer_residency"]["realized_bytes"] == 0'),
        ('producer_cap=(54 if before["enrolled"] else 62)*G','producer_cap=54*G'),
        ('and previous["previous"] == after["custody"]["previous"]', '''and previous["owner"]["lease"] == dict(path=str(PRIOR/"split-v1/LEASE.json"),
             sha256="5eef5c4bb7dd2f3bb61203b816f7a1f1a553ca62d9a0dcd578cee851b0b2dd03")
         and previous["owner"]["invocation_id"] == after["custody"]["invocation_id"] and not previous["resident_credit"]
         and previous["previous"] == after["custody"]["previous"]'''),
    )
    for before,after in replacements:
        code = one(code,before,after)
    return code


def lane_price(original, info):
    code = original.replace('fourth','fifth')
    # The compact donor conversion and its independent kernel test belong to interval four.
    code = one(code, '["native"]["fifth162_effective_cap"]','["native"]["fourth162_effective_cap"]')
    code = one(code, 'epoch162-fifth-replay-20261128-v1/FOURTH_54_KERNEL_QUALIFICATION.json', 'epoch162-fourth-replay-20261128-v1/FOURTH_54_KERNEL_QUALIFICATION.json')
    code = one(code, run.OLD_INTERFACE_SHA, INTERFACE['sha256'])
    code = one(code, 'spec["third_terminal"]', 'spec["fourth_terminal"]')
    code = one(code, 'cap["interface"] == spec["interface"]','cap["interface"] == scope["previous_interface"]')
    start = code.index('    adjacent = whole["adjacent_169_accounting"]')
    end = code.index('    free = min(free',start)
    code = code[:start]+'''    runways = whole["fifth162_simultaneous_runways"]
    runway143, runway169, runway170 = (runways[k] for k in ("epoch143","epoch169","epoch170"))
    growth, fair = runways["total"],runways["minimum_floor"]
    need(remaining == runways["epoch162"] and growth == remaining+runway143+runway169+runway170
         and whole["fifth162_joint_guard_requirement"] >= fair+growth, "incomplete simultaneous growth")
    shared = whole["required_home"]
'''+code[end:]
    start = code.index('    required = max(shared')
    end = code.index('    margin =',start)
    code = code[:start]+'''    required = max(shared,whole["fifth162_joint_guard_requirement"],floor+growth)
'''+code[end:]
    code = one(code,'    history = layout["bound"](HISTORY)',
               '''    actual169 = runpy.run_path(str(Path(__file__).with_name("fifth162_runways.py")))["report169"](whole, layout["bound"])
    history = layout["bound"](HISTORY)''')
    return one(code,'peers={"169":former}', 'peers={"169":actual169},original_169_terminal=former')


def derive(files, prior, revision, *, projection=False):
    info, old = contract()
    old_dir=Path(prior['path']).parent
    number=int(old_dir.name.removeprefix('issued-price-v'))
    new_dir=PRICE_ROOT/f'issued-price-v{number+1}'
    history=json.loads(files['SOURCE.json'][0])
    need(old_dir.parent == PRICE_ROOT and number >= 45 and history['fourth162_interface'] == run.reference(run.OLD_INTERFACE)
         and history['successor169_interface'] and history['private_scan_167'] and history['third143_contract_sha256']
         and history['adjacent_hourly170_interface'] and (projection or number >= 47),
         'missing issued 143, 167, 169, 170 or fourth 162 lineage')
    result={k:(v.replace(bytes(old_dir),bytes(new_dir)) if k.endswith('.py') else v,mode)
            for k,(v,mode) in files.items() if k not in ('SHA256SUMS','SOURCE.json')}

    def edit(name, before, after):
        data,mode=result[name]
        result[name]=one(data.decode(),before,after).encode(),mode

    def append(name, anchor, extra):
        edit(name,anchor,anchor+'\n'+extra)

    result['fifth162_peer.py'] = peer(result['fourth162_peer.py'][0].decode(),info,old).encode(),0o444
    result['fifth162_price.py'] = lane_price(result['fourth162_price.py'][0].decode(),info).encode(),0o444
    result['fifth162_runways.py'] = (HERE/'fifth162_runways.py').read_bytes(),0o444
    previous='''def fourth_peer():
    return runpy.run_path(str(Path(__file__).with_name("fourth162_peer.py")))'''
    edit('second162_peer.py',previous,'''def fifth_peer():
    return runpy.run_path(str(Path(__file__).with_name("fifth162_peer.py")))


def fourth_peer():
    prior = runpy.run_path(str(Path(__file__).with_name("fourth162_peer.py")))
    projection = fifth_peer()["prior_fleet"]
    return dict(prior,prior_fleet=lambda peer,fleet: prior["prior_fleet"](peer,projection(peer,fleet)),
                sample=lambda peer,fleet,writer,third: prior["sample"](peer,projection(peer,fleet),writer,third))''')
    anchor="    fourth_before = second['fourth_peer']()['sample'](peer162,fleet,writer,third_before)"
    append('following_peers.py',anchor,"    fifth_before = second['fifth_peer']()['sample'](peer162,fleet,writer,fourth_before)")
    edit('following_peers.py','fourth_162=fourth_before, adjacent_169=', 'fourth_162=fourth_before, fifth_162=fifth_before, adjacent_169=')
    expr="runpy.run_path(str(Path(__file__).with_name('fourth162_peer.py')))['occupant'](first['third_162'],first['fourth_162'])"
    for prefix in ('    second = ','native162='):
        edit('after_stop.py',prefix+expr,prefix+move_names(expr))
    anchor="    native['fourth_162_before'] = first['fourth_162']"
    append('after_stop.py',anchor,move_names(anchor))
    # A fifth row is projected out of the independent fourth cap recheck as well.
    anchor='    sample162 = compact162["sample"](operations[2],fleet,first["writer"],first["third_162"])'
    edit('after_stop.py',anchor,'''    fifthview = runpy.run_path(str(directory/"fifth162_peer.py"))["prior_fleet"](operations[2],fleet)
'''+anchor.replace('operations[2],fleet','operations[2],fifthview'))
    a='"horizon-qualify-162-fourth-replay-20261128-v1.service"'
    edit('successor_price.py',a+'),',a+','+a.replace('fourth','fifth')+'),')
    a=a.replace('"',"'")
    edit('successor_price.py','== '+a+' else 62','in ('+a+','+a.replace('fourth','fifth')+') else 62')
    cap='capacity.py'
    edit(cap,"'fourth162_peer.py','fourth162_price.py',","'fourth162_peer.py','fourth162_price.py','fifth162_peer.py','fifth162_price.py','fifth162_runways.py',")
    edit(cap,'fourth162=False, next169=', 'fourth162=False, fifth162=False, next169=')
    anchor="    fourth['apply_resident'](base,final,early_fourth,later_fourth)"
    append(cap,anchor,'''    fifth = second['fifth_peer']()
    early_fifth = base['native']['fifth_162_before']
    later_fifth = fifth['sample'](peer,fleet,base['writer'],later_fourth)
    fifth['apply_resident'](base,final,early_fifth,later_fifth)''')
    anchor="    fourth['reserve'](custody,early_fourth,later_fourth,fourth162)"
    append(cap,anchor,move_names(anchor))
    anchor="    return third['reserve'](final,fresh,prospective=third143)"
    edit(cap,anchor,'''    allocated = third['reserve'](final,fresh,prospective=third143)
    return runpy.run_path(str(STOPPED.parent/'fifth162_runways.py'))['complete'](allocated)''')
    anchor='    result = runpy.run_path(str(STOPPED.parent/"fourth162_peer.py"))["protect_hourly_170"](result,whole)'
    append(cap,anchor,move_names(anchor))
    key='price143_floor_retry.py'
    text=result[key][0].decode()
    a=text.index('    fourth = quote["fourth_162_accounting"]')
    b=text.index('    checked = []',a)
    append(key,text[a:b].rstrip(),text[a:b].rstrip().replace('fourth','fifth'))
    history.update(revision=revision,prior_shared_price=prior,fifth162_interface=INTERFACE,fifth162_previous=PREVIOUS,
                   fifth162_operator=info['provider'],fifth162_kernel=info['kernel_qualification'])
    result['SOURCE.json']=(json.dumps(history,sort_keys=True,indent=2)+'\n').encode(),0o444
    for name,(raw,mode) in result.items():
        if name.endswith('.py'):
            ast.parse(raw,filename=name)
    return result
