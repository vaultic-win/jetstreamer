"""Price and seal disjoint input reads while the preceding epoch 169 interval is replaying."""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73314141 as intake
from following_prepare import git, need, read, reference, seal
from input169_after_73300335 import persist_json


def replace_section(text, first, last, replacement):
    left, sep, rest = text.partition(first)
    need(sep and not rest.count(first), 'ambiguous source section ' + first)
    middle, sep, right = rest.partition(last)
    need(sep, 'missing source section end ' + last)
    return left + replacement + last + right


def source_material(intake=intake):
    previous, meta, boot, terminal, stream_ref, stream, names = intake.material()
    grant = read(intake.GRANT)
    held = read(grant['held'])
    progress = reference(intake.PREV/f"CHECKPOINT169_{intake.predecessor.FIRST-1}_FIRST_PROTECTED_TRANSACTIONS.json")
    tx = read(progress)
    need(grant['iid'] == held['producer_invocation_id'] == tx['actor']['invocation'] == intake.IID
         and tx['grant'] == intake.GRANT and tx['held'] == grant['held'] and tx['transaction_delta'] > 0
         and read(grant['postguard'])['fits'], 'different running producer or replay evidence')
    custody = dict(invocation=intake.IID, held=grant['held'], grant=intake.GRANT,
                   guard_plan=held['guard_plan'], lease=reference(intake.PREV/'split-v1/LEASE.json'),
                   postguard=grant['postguard'], first_transactions=progress)
    pair = dict(first=intake.FIRST, last=intake.LAST, positions=intake.LAST-intake.FIRST+1,
                bootstrap=boot, terminal=terminal, bootstrap_metadata=meta[0], terminal_metadata=meta[1],
                prior_native_bank=stream['witness'], predecessor_stream=stream_ref, catalog=previous['catalog'],
                credential_binding=previous['credential_binding'])
    return pair, custody, names


def members(pair, custody, names, intake=intake):
    source = intake.operator_members(pair, custody, names)
    stage = source['stage.py'].decode()
    stage = stage.replace("OP = ROOT/'input-operator-v1'", "OP = ROOT/'input-prefetch-v2'")
    stage = stage.replace("P/'CHECKPOINT_PAIR.json'", "P/'PREFETCH_PAIR.json'")
    stage = stage.replace("P/'PREDECESSOR_CUSTODY.json'", "P/'PREFETCH_PREDECESSOR.json'")
    stage = replace_section(stage, "    end=read(custody['terminal'])", "    witness=read(pair",
        """    grant=read(custody['grant'])
    need(grant['iid']==IID==custody['invocation'] and grant['held']==custody['held']
         and read(custody['held'])['guard_plan']==custody['guard_plan']
         and grant['postguard']==custody['postguard'] and read(grant['postguard'])['fits']
         and read(custody['first_transactions'])['grant']==custody['grant'], 'different pinned live predecessor')
""")
    stage = replace_section(stage, '    """An already drained', '    joint=q["fifth162_simultaneous_runways"]',
        """    lane=q[NEXT]
    owner=lane["owner"]
    unit=owner["unit"]
    actors=[r for r in q["base_169"]["native"]["observed_actors"] if r["epoch"]==169]
    need(lane["charged"] and lane["writer_enrolled"] and lane["phase"] == owner["phase"] == "worker"
         and unit["ActiveState"] == "active" and unit["InvocationID"] == IID == owner["invocation_id"]
         and len(actors)==1 and actors[0]["invocation_id"]==IID and actors[0]["unit"]==unit["Id"]
         and owner["actor"]==custody["held"] and owner["guard_plan"]==custody["guard_plan"]
         and owner["lease"]==custody["lease"] and owner["release"]==custody["grant"] and not owner["terminal"]
         and lane["observed_floor"]==read(custody["guard_plan"])["minimum_free_bytes"]
         and owner["worker"], "live predecessor, reservation, or guard differs")
""")
    stage = replace_section(stage, '        floor=max(protected,sibling+draw)', '    floor+=64*M',
        """    # The admission still covers the current complete roster and all measured
    # active guard thresholds plus their remaining writes. The historical peak
    # is not an additional write by this bounded reader.
    floor=max(protected,sibling)
    need(floor>=q["required_home"] and floor>=lane["observed_floor"]+joint["total"],
         "live replay threshold or named remaining writes are underfunded")
""")
    stream = source['stream.py'].decode().replace("'CHECKPOINT_PAIR.json'", "'PREFETCH_PAIR.json'")
    need('PREFETCH_PAIR.json' in stream and 'PREFETCH_PREDECESSOR.json' in stage
         and 'different pinned live predecessor' in stage, 'incomplete early-stage source')
    return {'stage.py': stage.encode(), 'stream.py': stream.encode()}


def main(intake=intake, finalize=None, version=2, derive=members):
    need(os.geteuid()==0 and __debug__, 'validated input preparation owner required')
    os.umask(0o077)
    repo=HERE.parents[1]
    rev=git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for module in (Path(__file__), Path(intake.__file__)):
        need(git(repo,'show',rev+':'+str(module.relative_to(repo)))==module.read_bytes(),'unpublished early reader')
    intake.prior.package(intake.OPERATOR)
    data, track, entries = source_material(intake)
    pair=persist_json(intake.P/'PREFETCH_PAIR.json', data, 0o444)
    custody=persist_json(intake.P/'PREFETCH_PREDECESSOR.json', track)
    namefile=intake.P/'checkpoints.txt'
    intake.prior.persist(namefile, ('\n'.join(entries)+'\n').encode(),0o444)
    names=reference(namefile)
    intake.ROOT.mkdir(mode=0o700,exist_ok=True)
    directory=intake.ROOT/f'prefetch-source-v{version}'
    directory.mkdir(mode=0o700,exist_ok=True)
    files={}
    bodies = derive(pair,custody,names,intake)
    if finalize:
        bodies = finalize(bodies)
    for name, body in bodies.items():
        path=directory/name
        compile(body,str(path),'exec')
        intake.prior.persist(path,body,0o444)
        files[name]=(path,0o444)
    operator=seal(intake.ROOT/f'input-prefetch-v{version}',files,intake.ROOT/f'INPUT_PREFETCH_V{version}_PLAN.json')
    return persist_json(intake.ROOT/f'INPUT_PREFETCH_HANDOFF_V{version}.json',
                        dict(revision=rev,pair=pair,predecessor=custody,operator=operator))


if __name__=='__main__':
    print(json.dumps(main()))
