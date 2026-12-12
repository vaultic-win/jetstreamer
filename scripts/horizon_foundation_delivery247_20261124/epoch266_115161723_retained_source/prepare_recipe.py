"""Write an inert source qualification recipe; never builds, fits, seals, or starts a unit."""
from pathlib import Path
import copy,hashlib,json,sys
D=Path('/home/ubuntu/.jetstreamer-private/266-successor-v998-evidence-dec12')
ROOT=Path(__file__).resolve().parents[3]
DEST=Path('/var/lib/jetstreamer/horizon266-115161723-retained-source-build-dec12-v1')
DONOR=Path('/var/lib/jetstreamer/horizon266-115155416-retained-source-build-dec12-v1/recipe.json')
SOURCE=ROOT/'tools/horizon257-source-profile/src/bin/epoch266_115161723_retained_source.rs'
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main(out):
    raw=DONOR.read_bytes();old=json.loads(raw);r=copy.deepcopy(old)
    oldsource=old['source']['path'];oldkit=str(Path(old['output_directory']).parent)
    for command in r['commands']:
        command['argv']=[x.replace(oldkit,str(DEST)).replace(oldsource,str(SOURCE)) for x in command['argv']]
    r['commands'][-1]['argv']=[str(DEST/'output/source'),str(D/'source-prospect.json'),str(D/'closure-binding-draft.json'),ref(D/'closure-binding-draft.json')['sha256'],str(DEST/'output/source-candidate.json')]
    r.update(schema='foundation-266-115161723-retained-source-qualification-recipe-draft-v1',donor_recipe=dict(path=str(DONOR),sha256=hashlib.sha256(raw).hexdigest()),donor_build=dict(path='/var/lib/jetstreamer/horizon266-115155416-retained-source-build-dec12-v1/accepted-build.json',sha256='81f05e10150b87e54b8b9b87ad2eea2cf34ca1fc788c40a15c1cb1d9ee18c4fc'),source=ref(SOURCE),prospect=ref(D/'source-prospect.json'),closure_binding=ref(D/'closure-binding-draft.json'),closure_binder=ref(Path(__file__).with_name('bind_closure.py')),closure_digest_to_specialize_at_admission=False,worktree=str(ROOT),output_directory=str(DEST/'output'),source_published=False,revision=None,source_commit_must_be_bound_before_admission=True,compiler_started=False,tests_executed=False,source_sealed=False,required_root_operations=['merge source and verify account-updates containment','bind exact local commit and source equivalence','rehash inherited rustc and dependency artifacts','seal the exact input metadata, binder and build recipe','fresh full roster and guarded compiler admission with root-selected CPUs','run all six native tests and actual source validator','accept only PID1 success and exact full drain'])
    Path(out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(ref(Path(out))))
if __name__=='__main__':main(sys.argv[1])
