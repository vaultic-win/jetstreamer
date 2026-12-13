"""Check the immutable E231 V4 controls and retained E229 publication without executing a builder."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat

HERE = Path(__file__).resolve().parent
OP = HERE.parents[2]
W = Path('/home/ubuntu/.jetstreamer-private')
D = 'scripts/horizon_foundation_delivery247_20261124/'
assert __debug__ and OP == W/'foundation229-99001853-controls-operator-v1029b-dec13'
WIDTH = HERE.parent/'epoch231_99958116_width_controls/review.py'
assert hashlib.sha256(WIDTH.read_bytes()).hexdigest() == '92643a6107e0e6bdd2bce44964e951e2f25d2d505f077c990aeaa67ba6184a82'
parent = runpy.run_path(str(WIDTH))
for key in ('V','A','read','sha','pinned','ref','git','blobs','encode','leaves','PROJECT','kit_for',
            'RELEASE','RELEASE_SHA','FLEET_REGISTRY_SHA','OLD','OLD_TREE','old','ORIGINAL','donor'):
    globals()[key] = parent[key]
BASE = A/'229-99001853-controls-v1029-dec13-v1'
STEM = 'horizon'+BASE.name
BUILD = '137005b5d119a094697f2d06bbfde1a354d8e09f'
RESTORED = '8302d1af7ccecca5f2a3a4a92916a0bcd73bd287'
MERGED = '83a9bd675c5b16dad4f9d303cf536783e247a370'
BEFORE = '829c9958314e4fd295158cfd85359ba23a9982de'
TREE = W/'foundation229-99001853-controls-private-v1029-dec13'
SOURCE = D+'joint_dispatch_212_231_264_266/dispatch.py'
PACKAGE = D+'epoch229_99001853_retained/'
MANIFEST = PACKAGE+'prepared/source-manifest.json'
LEDGER_SHA = '58281f27ae5dea8313b4a8b282f21f5c44158d50c8608f97c6e2b02f052d14ee'
ACTOR = 'd2c8ccf3543ffcd70d5c72f85436f4f1ed3116253e70ac61bbabc2fbc00bc7c6'
PROFILE = '643f06a71023377edb8d8886b80a4a54814f9913f377bbb71f647dd4799afb99'
ACTUAL_PREFLIGHT = '768d20c40c93d227104af0eb145eceb86126211803817f26185adec8b63cf671'
STATE = V/'horizon229-99001853-retained-disk-v1'
SEALER = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
ROLES = ('native','collector','fleet')


def locked(path, digest):
    data = git(TREE,'show',BUILD+':'+path)
    assert sha(data) == digest
    for tree in (TREE, OP):
        assert (tree/path).resolve(strict=True) == tree/path and (tree/path).read_bytes() == data
    return data


locked(SOURCE, ACTOR)
dispatch = runpy.run_path(str(TREE/SOURCE), init_globals={'EPOCH':'231'})
assert dispatch['DONOR'] == ORIGINAL and dispatch['KIT'] == STEM+'-'
manifest = json.loads(locked(MANIFEST, LEDGER_SHA))
assert manifest['compiled_tests_run'] is manifest['publication_authorized'] is manifest['release_issued'] is False
assert manifest['private_donor']==ORIGINAL and manifest['preserved_public']==old['RESTORED']
aliases = json.loads(locked(dispatch['ALIASES'],dispatch['ALIASES_SHA']))['paths']
checks = json.loads(locked(dispatch['CHECKS'],dispatch['CHECKS_SHA']))
additions = manifest['additions']


def translated(mapping):
    return dispatch['translated'](mapping,aliases,additions)


def compare_compiled(k, previous, result, revision):
    assert result['source_revision']==revision==BUILD
    assert dispatch['check_compiled'](k,result,previous,aliases,additions,checks)


def preflight_document(digest):
    assert digest==ACTUAL_PREFLIGHT and manifest['preflight']==ref(STATE/'preflight.json',digest)
    assert manifest['profile']==ref(STATE/'profile.json',PROFILE)
    for name in ('preflight','profile'):
        assert locked(PACKAGE+'prepared/'+name+'.json',manifest[name]['sha256'])
    return manifest['preflight']


def preflight_proof(digest):
    """The preflight source digest alone never proves a deployment."""
    proof=preflight_document(digest)
    for label,folder in (('runtime',STATE),('assets',STATE/'assets')):
        plan_name='prepared/'+label+'-deployment-plan.json'
        plan=json.loads(locked(PACKAGE+plan_name,manifest['operators'][plan_name]))
        path=folder/'deployment-seal-receipt.json'
        assert path.resolve(strict=True)==path and path.stat().st_size<1<<20
        seal=pinned(path,sha(path.read_bytes()))
        assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['sealer_sha256']==SEALER
        assert seal['destination']==plan['destination']==str(folder)
        assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'))
        rows={row['name']:row for row in seal['members']}
        assert len(rows)==len(plan['members'])==len(seal['members'])
        for member in plan['members']:
            name=member['name']
            assert Path(name).name==name and name not in ('.','..') and member['mode']==0o444
            row=rows[name]
            assert row['mode']=='0444' and row['sha256']==member['sha256']
            target=folder/name
            meta=target.lstat()
            assert stat.S_ISREG(meta.st_mode) and stat.S_IMODE(meta.st_mode)==0o444
            assert (meta.st_uid,meta.st_gid,meta.st_nlink)==(0,0,1)
            assert len(read(target,member['sha256']))==row['bytes']
    return proof


def previous_files():
    def call(*args):return git(TREE,*args)
    assert call('rev-parse','HEAD').decode().strip()==BUILD and not call('status','--porcelain')
    for commit,parents in ((BUILD,[ORIGINAL]),(RESTORED,[BUILD]),(MERGED,[BEFORE,RESTORED])):
        assert call('show','-s','--format=%P',commit).decode().split()==parents
    assert aliases==dispatch['alias_rows'](call,BUILD)
    altered={p for p,row in aliases.items() if row['compiled_sha256']!=row['donor_sha256']}
    assert len(altered)==8 and parent['ROSTER'] in altered
    assert dispatch['REGISTRY'] in altered
    def delta(left,right):
        return {tuple(line.split('\t')) for line in
                call('diff','--name-status','--no-renames',left,right).decode().splitlines()}
    created={f for action,f in delta(ORIGINAL,BUILD) if action=='A'}
    assert len(created)==31 and set(additions)<=created
    assert delta(ORIGINAL,BUILD)=={('A',p) for p in created}|{('M',p) for p in altered}
    added=created|{aliases[p]['compiled_copy'] for p in altered}
    assert len(added)==39
    originals=('jetstreamer-r2/src/fleet.rs','jetstreamer-r2/src/fleet/focused_foundation.rs')
    correction='85fa3dbd0ad1e6f2a994aebef7b48807a3f5eeac'
    repair_aliases={p[:-3]+'_launch231_v1029.rs':aliases[p]['retained'][p[:-3]+'_launch231_v1029.rs'] for p in originals}
    assert blobs(TREE,correction,originals)=={p:repair_aliases[p[:-3]+'_launch231_v1029.rs'] for p in originals}
    assert delta(old['RESTORED'],RESTORED)=={('A',p) for p in added|set(repair_aliases)}
    assert delta(BEFORE,MERGED)=={('A',p) for p in added}
    assert blobs(TREE,BEFORE,repair_aliases)==blobs(TREE,MERGED,repair_aliases)==repair_aliases
    for name in originals:
        if name.endswith('/fleet.rs'):
            assert aliases[name]['compiled_sha256']==repair_aliases[name[:-3]+'_launch231_v1029.rs']
        else:
            # The focused file additionally enrolls E229. Keep every correction hunk.
            previous=call('show',correction+':'+name)
            combined=call('show',BUILD+':'+name)
            for marker,end in ((b'fn retained231_record(',b'fn evidence('),
                               (b'    let command = if claim.unit == super::V4_231_UNIT', b'        let plan: BoundFile')):
                portion=previous[previous.index(marker):previous.index(end,previous.index(marker))]
                assert combined.count(portion)==1
            assert combined.count(b'|| retained231_record(registration, key, &bound, meta.mode(), meta.gid())')==1
    public=blobs(TREE,RESTORED,added)
    assert public==blobs(OP,MERGED,added,True)
    for name,digest in manifest['operators'].items():
        assert public[PACKAGE+name]==digest
    assert public[SOURCE]==ACTOR and public[MANIFEST]==LEDGER_SHA
    assert public[PACKAGE+'selector_review.py']=='949aa277873a40f852b821dc65e194a525de5e7d57c728a7e7d217ca4a9b6b02'
    selector=runpy.run_path(str(TREE/PACKAGE/'selector_review.py'))
    grouping=selector['review'](TREE,checks)
    assert {k:r['selectors'] for k,r in grouping.items()}=={'native':13,'collector':37,'fleet':5}
    return public


def review(online=False):
    history,inputs,prior=parent['previous']()
    assert len(inputs)==878 and len(prior)==922
    added=previous_files()
    width=parent['review'](False)
    assert width['history']==history
    table={};selectors={};depfiles={}
    for k in ROLES:
        accepted,known=donor(k)
        assert known==history['donors'][k]
        selectors[k]=dispatch['additional'](k,accepted,checks)
        per={name:translated(mapping) for name,mapping in accepted[leaves(k)].items()}
        union=translated(accepted['source_hashes'])
        assert union=={name:h for row in per.values() for name,h in row.items()}
        assert len(union)==dict(native=345,collector=154,fleet=716)[k]
        assert all(table.setdefault(name,h)==h for name,h in union.items())
        depfiles[k]={name:len(row) for name,row in per.items()}
    assert len(table)==885 and translated(inputs)==table==blobs(TREE,BUILD,table,True)
    assert dispatch['SELECTORS']<={r['name'] for r in selectors['native'] if not r['ignored']}
    for name,lane in dispatch['LANES'].items():
        assert table[lane['origin']]==inputs[lane['origin']]==lane['actor']
    assert table[dispatch['BEFORE_SOURCE']]==inputs[dispatch['BEFORE_SOURCE']]==dispatch['BEFORE_ACTOR']
    public=dispatch['public_rows'](aliases,table)
    assert len(public)==941 and prior.items()-public.items()=={
        (D+'epoch231_99958116_enrollment_v4/additional-tests.json',
         'ef546b7e353450e6728acce7684b5cb5777c23a98b1f464cf5f564fd764c86e3')}
    public.update(prior)
    assert len(public)==942
    assert blobs(TREE,RESTORED,public)==public and blobs(OP,MERGED,public,True)==public
    width_paths={parent['ALIAS']:parent['ROSTER_SHA'],parent['LEDGER']:parent['LEDGER_SHA']}
    assert blobs(OP,MERGED,width_paths,True)==width_paths
    if online:
        assert os.geteuid()==0 and not git(OP,'status','--porcelain')
        tip=git(TREE,'rev-parse','origin/account-updates').decode().strip()
        revision=git(OP,'rev-parse','HEAD').decode().strip()
        for commit in (MERGED,revision):
            git(TREE,'merge-base','--is-ancestor',commit,tip)
        required={**public,**added,**width_paths}
        assert blobs(TREE,tip,required)==required
        operators=git(OP,'ls-files','--',D+HERE.name, str(Path(SOURCE).parent),PACKAGE).decode().splitlines()
        assert operators and blobs(OP,revision,operators,True)==blobs(TREE,tip,operators)
        preflight_proof(ACTUAL_PREFLIGHT)
    return dict(schema='foundation-229-99001853-four-dispatch-controls-review-v1',
                history=history,build=BUILD,restored=RESTORED,merge=MERGED,operator_base=BEFORE,
                width_alias=width_paths,previous_width_contract=sha(encode(width)),ledger=LEDGER_SHA,
                aliases=aliases,selectors=selectors,active_inputs=len(table),published_paths=len(public),
                additional_public=added,coverage=depfiles,preflight=preflight_document(ACTUAL_PREFLIGHT),
                publication_authorized=False,compiler_started=False)
