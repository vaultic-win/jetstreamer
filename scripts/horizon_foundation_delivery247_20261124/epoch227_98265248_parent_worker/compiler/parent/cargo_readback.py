"""Independent two-pass Cargo readback, including authenticated alias turnover."""
import hashlib,json,os,re,subprocess,runpy
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
TREE=M['REPO'];OUT=M['KIT']/'output'
TOOLCHAIN=Path('/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin')
PROGRAM=Path('target/release/jetstreamer-node')
CARGO_COMMON=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node','--no-default-features','--features',','.join(M['FEATURES']),'--message-format=json-render-diagnostics']
def check(test,message):
    if not test:raise ValueError(str(message))
def digest(data):return hashlib.sha256(data).hexdigest()
def is_sha(value):return isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) is not None
def document(reference,wanted):
    check(reference['path']==str(wanted),reference)
    return M['bound'](reference)

class Readback:
    def __init__(self,fd):
        self.fd=fd
        self.image=f"/proc/self/fd/{fd}"
        self.hashes={}
    def invoke(self,action,path,hasher=False):
        value=str(path)
        check(re.fullmatch(r"[A-Za-z0-9_./+@-]+", value) and not Path(path).is_absolute() and ".." not in Path(path).parts,path)
        with subprocess.Popen(["/usr/sbin/debugfs","-R",f'{action} "/{value}"',self.image],pass_fds=(self.fd,),
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE) as pr:
            if hasher:
                out=hashlib.file_digest(pr.stdout,"sha256").hexdigest()
            else:
                out=pr.stdout.read()
            stderr=pr.stderr.read().decode()
            check(pr.wait(timeout=60)==0 and all(l.startswith("debugfs ") for l in stderr.splitlines()),
                  (path,stderr[-300:]))
        return out
    def sha(self,path):
        if path not in self.hashes:self.hashes[path]=self.invoke("cat",path,True)
        return self.hashes[path]

def cargo_pass(kind,build,reader,iid,previous=False):
    tree=TREE;output=OUT;features=M['FEATURES'];options=CARGO_COMMON
    if previous:
        check(iid=='08c5422cc1f74a588d63f6690adf91d3','unexpected E227 donor')
        tree=Path('/home/ubuntu/.jetstreamer-private/foundation227-parent-live-v980-dec12')
        output=Path(M['CACHE_DONOR']['path']).parent/'output'
        features=['epoch227-v1-6-25-checkpoint-98095759','epoch227-v1-6-25-retained-98257605']
        options=[','.join(features) if arg==','.join(M['FEATURES']) else arg for arg in CARGO_COMMON]
    report=build["artifacts"][kind]; log=f"epoch227-{iid}-{kind}.jsonl"
    check(report["cargo_stream_image_path"]==log,kind)
    raw=reader.invoke("cat",log)
    check(digest(raw)==report["cargo_stream_sha256"],log)
    events=[json.loads(l) for l in raw.splitlines()]
    check(events[-1]=={"reason":"build-finished","success":True} and
          sum(e["reason"]=="build-finished" for e in events)==1,log)
    rows=[r for r in events if r["reason"]=="compiler-artifact"]
    recorded=document(report["manifest"],output/f"{kind}-artifacts.json")
    check(len(rows)>900 and len(rows)==len(recorded),f"{kind} missing artifact rows")
    reads={}; owners={}; exes=[]
    for r,s in zip(rows,recorded,strict=True):
        ident=(r["package_id"],r["target"]["name"],tuple(r["target"]["kind"]),tuple(r["target"]["crate_types"]))
        check((r["package_id"],r["features"],r["fresh"])==(s["package"],s["features"],s["fresh"]),ident)
        check(len(r["filenames"])==len(s["files"]),ident)
        for filename,item in zip(r["filenames"],s["files"],strict=True):
            rel=Path(filename).relative_to("/work")
            check(rel.parts[0]=="target" and ".." not in rel.parts and str(rel)==item["image_path"] and is_sha(item["sha256"]),item)
            check(reads.setdefault(rel,item["sha256"])==item["sha256"] and owners.setdefault(rel,ident)==ident,rel)
        if r.get("executable") and r["target"]["name"]=="jetstreamer-node":
            check(r["package_id"].startswith("path+"+(tree/"jetstreamer-node").as_uri()+"#") and
                  r["target"]["src_path"]==str(tree/"jetstreamer-node/src/main.rs") and
                  r["features"]==features and r["target"]["kind"]==["bin"] and r["profile"]["test"] is (kind=="test"),ident)
            exe=Path(r["executable"]).relative_to("/work")
            check(exe in reads and r["executable"] in r["filenames"],exe)
            exes.append(exe)
    check(len(exes)==1 and len(reads)>900,(kind,exes))
    cmd=[str(TOOLCHAIN/"cargo"),"build" if kind=="release" else "test"]
    if kind=="test":cmd.append("--no-run")
    check(build["cargo_commands"][kind]==cmd+options,kind)
    return reads,owners,exes[0],dict(packages=len(rows),file_paths=len(reads),fresh=sum(r["fresh"] for r in rows),
                                      cargo_stream_sha256=digest(raw),manifest=report["manifest"])

def artifact_readback(build,reader,iid,previous=False):
    check(build["artifacts"].keys()=={"release","test"} and build["cargo_commands"].keys()=={"release","test"},"Cargo passes")
    release,r_owner,exe,r_proof=cargo_pass("release",build,reader,iid,previous)
    tests,t_owner,harness,t_proof=cargo_pass("test",build,reader,iid,previous)
    check(exe==PROGRAM and harness.parent==Path("target/release/deps") and
          re.fullmatch(r"jetstreamer_node-[0-9a-f]{16}",harness.name) and
          build["test_harness"]=={"image_relative_path":str(harness),"sha256":tests[harness]} and
          release[exe]==build["parent"]["sha256"] and release[exe]!=tests[harness],"binary/test harness separation")
    historical_aliases=[]
    for path in release.keys() & tests.keys():
        if release[path]==tests[path]: continue
        # Hashed deps and build-script outputs are bound to their precise paths.
        # A bare alias can switch only within the same Cargo package/target,
        # retaining an independently readable dependency copy of the earlier image.
        check(path.parent==Path("target/release") and path!=PROGRAM and r_owner[path]==t_owner[path],path)
        stem=path.stem.replace("-","_")
        sibling_pattern=re.compile(re.escape(stem)+r"-[0-9a-f]{16}"+re.escape(path.suffix))
        matches=[candidate for candidate in release if candidate.parent==Path("target/release/deps") and
                 sibling_pattern.fullmatch(candidate.name) and r_owner[candidate]==r_owner[path] and
                 release[candidate]==release[path] and reader.sha(candidate)==release[path]]
        check(matches, ("cannot authenticate original Cargo alias",path))
        historical_aliases.append({"path":str(path),"release":release[path],"test":tests[path],"earlier_copy":str(sorted(matches)[0])})
    for path,sha in (release|tests).items():check(reader.sha(path)==sha,(path,"ext4 artifact mismatch"))
    return dict(release=r_proof,test=t_proof,unique_final_paths=len(release.keys()|tests.keys()),
                shared_paths=len(release.keys()&tests.keys()),profile_alias_turnovers=historical_aliases,
                all_declared_files_verified=True,parent_image_path=str(exe),harness_image_path=str(harness))
