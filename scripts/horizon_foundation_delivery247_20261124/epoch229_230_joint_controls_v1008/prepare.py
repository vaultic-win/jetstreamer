"""Emit inert E230, E229 and optional E264 joint compiler metadata from a private checkout."""
import argparse
import ast
import json
import os
from pathlib import Path
import runpy
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
C = SimpleNamespace(**runpy.run_path(str(HERE / "contract.py")))
D, R = C.D, C.R


def guard(private, published, approved, contract_digest, e264_runtime):
    scripts = {str(HERE / name): D.sha((HERE / name).read_bytes())
               for name in ("donors.py", "donors.json", "recipes.py", "contract.py", "prepare.py")}
    return f"""BUILD_REV={private!r}
PUBLISHED_REV={published!r}
BUILD_TREE=Path({str(D.TREE)!r})
APPROVED={approved!r}
CONTRACT={contract_digest!r}
SCRIPTS={scripts!r}
def current_sources():
 assert __debug__ and os.geteuid()==0
 for name,digest in SCRIPTS.items():
  p=Path(name)
  assert p.resolve(strict=True)==p and hashlib.sha256(p.read_bytes()).hexdigest()==digest
 api=runpy.run_path({str(HERE / "contract.py")!r})
 D=api['D']
 D.bound(dict(path=str(BASE/'prepared-kits.json'),sha256=APPROVED))
 wanted=D.bound(dict(path=str(BASE/'joint-review.json'),sha256=CONTRACT))
 checked=api['current'](BUILD_REV,PUBLISHED_REV,{e264_runtime!r})
 assert checked['request']==wanted
 return checked

"""


PRIOR_GATE = """  order=['native','collector','fleet']
  for prior in order[:order.index(kind)]:
   item=prepared[prior]
   path=Path(item['kit'])
   h['drained'](item['unit'])
   previous=bound(ref(path/'accepted-build.json'))
   done=bound(ref(path/'verified-drain.json'))
   assert done['physically_drained'] is True and done['publication_authorized'] is False
   assert previous['source_revision']==revision and previous['tests_passed'] is True
   assert done['unit']==item['unit'] and done['pid1_success']==previous['pid1_success'] and done['pid1_success']
   assert done['invocation_id']==previous['invocation_id'] and done['build']==previous['native_build']
   assert done['launch']==previous['launch']==ref(path/'launch.json')
   assert done['build']==ref(path/'output/build.json')
   assert bound(done['launch'])['owner']['InvocationID']==done['invocation_id']
   assert bound(bound(done['launch'])['admission'])['roster_release']==item['admission_release']
   assert previous['artifact']==ref(previous['artifact']['path'])
   review['compare_compiled'](prior,bound(item['donor_acceptance']),previous,revision)
"""


def operators(stage, private, published, approved, contract_digest, e264_runtime):
    manifest = D.pins()
    shared = guard(private, published, approved, contract_digest, e264_runtime)
    output = {}
    for name, template in manifest["templates"].items():
        qualifier = name == "qualify.py"
        text = D.pinned(template).decode()
        text = R.once(text, str(Path(template["path"]).parent), str(stage))
        a = text.index("BUILD_REV=")
        b = text.index("def strings(" if qualifier else "def ref(", a)
        text = text[:a] + shared + text[b:]
        if qualifier:
            assert manifest["common"]["path"] in text and manifest["common"]["sha256"] in text
            old = next(line for line in text.splitlines() if line.startswith("REGISTRY_DONOR="))
            text = R.once(text, old, "REGISTRY_DONOR=Path(" + repr(manifest["registry"]["path"]) + ")")
            old = next(line for line in text.splitlines() if line.startswith("REGISTRY_SHA="))
            text = R.once(text, old, "REGISTRY_SHA=" + repr(manifest["registry"]["sha256"]))
            text = R.once(text, "assert len(old_registry['selectors'])==73 and len(selectors)==78",
                          "assert len(old_registry['selectors'])==99 and "
                          "len(selectors)==99+len(prepared['native']['additional_tests'])")
            text = R.once(text, "schema='foundation-epoch212-native-build-acceptance-v1'",
                          "schema='foundation-epoch230-joint-native-build-acceptance-v1'")
            anchor = "  if kind=='fleet':\n   native_kit="
            text = R.once(text, anchor, PRIOR_GATE + anchor)
            original = next(line for line in text.splitlines() if "save(kit/'native-registry-tests.json'" in line)
            value = original.split("save(kit/'native-registry-tests.json',", 1)[1][:-1]
            text = R.once(text, original, "   registry=" + value + """
   path=kit/'native-registry-tests.json'
   if not path.exists():save(path,registry)
   assert bound(ref(path))==registry""")
            text = R.once(text, "  subprocess.run(['/usr/bin/python3','-IB',str(kit/'admit.py')],check=True)",
                          """  assert not (kit/'admission.json').exists() and not (kit/'launch.json').exists()
  assert not list((kit/'output').iterdir())
  subprocess.run(['/usr/bin/python3','-IB',str(kit/'admit.py')],check=True)""")
            text = R.once(text, "  assert b['artifact']==ref(b['artifact']['path'])",
                          """  assert b['artifact']==ref(b['artifact']['path'])
  assert l['admission']==ref(kit/'admission.json')
  admit=bound(l['admission'])
  assert admit['roster_release']==row['admission_release'] and admit['actor']==ref(kit/'build.py')
  assert admit['unit']==unit and admit['source']==ref(kit/'sources.json')
  assert l['owner']['AllowedCPUs']=='0-3' and l['owner']['MemorySwapMax']=='0'
  assert l['owner']['MemoryMax']==str(6<<30)""")
            text = R.once(text, "   assert bound(b['native_registry_test_prerequisite'])['native_acceptance']==native_ref",
                          """   assert bound(b['native_registry_test_prerequisite'])['native_acceptance']==native_ref
   library='libhorizon_singleton211_launch.d'
   assert result['per_depfile_source_hashes'][library]==native['per_depfile_source_hashes'][library]""")
        else:
            text = R.once(text, "canonical 212 compiler kits", "joint compiler kits")
            text = R.once(text, "781a680148b67bc884de682e48648ebeb7011d87bd6152a78780bd869d8952fd", approved)
            text = R.once(text, "loaded['CPUS']=={20,21}", "loaded['CPUS']=={0,1,2,3}")
            line = next(x for x in text.splitlines() if "assert ref(loaded['RELEASE'])==" in x)
            text = R.once(text, line, "  assert ref(loaded['RELEASE'])==row['admission_release']==" +
                          repr(manifest["release"]))
        ast.parse(text)
        output[name] = text.encode()
    return output


def assemble(current, private, published, stage, e264_runtime, tracked, source_hashes):
    packets = current["packets"]
    paths = {kind: set(packet["descriptor"][R.roles(kind)[1]]) | set(tracked)
             for kind, packet in packets.items()}
    closure = set().union(*paths.values())
    mapping = source_hashes(private, closure)
    assert set(mapping) == closure
    rows = {}
    data = {}
    for kind in D.ROLES:
        selected = {key: mapping[key] for key in sorted(paths[kind])}
        row, bundle = R.make(kind, packets[kind], private, selected, current["contract"], current["suites"])
        plan = dict(schema="jetstreamer-sealed-deployment-plan-v1", destination=row["kit"],
                    members=[dict(name=n, source=str(stage / kind / n), sha256=D.sha(body), mode=0o444)
                             for n, body in bundle.items()])
        body = D.encode(plan)
        row["plan"] = dict(path=str(stage / kind / "deployment-plan.json"), sha256=D.sha(body))
        row["published_revision"] = published
        row["profile_seals"] = current["request"]["fixtures"]
        rows[kind] = row
        bundle["deployment-plan.json"] = body
        for name, value in bundle.items():
            data[kind + "/" + name] = value
    data["joint-review.json"] = D.encode(current["request"])
    data["prepared-kits.json"] = D.encode(rows)
    data.update(operators(stage, private, published, D.sha(data["prepared-kits.json"]),
                          D.sha(data["joint-review.json"]), e264_runtime))
    return data


def persist(stage, data):
    assert stage.is_absolute() and stage.resolve() == stage and not stage.exists()
    stage.mkdir(mode=0o700)
    for kind in D.ROLES:
        (stage / kind).mkdir(mode=0o700)
    for name, body in data.items():
        with (stage / name).open("xb") as out:
            os.fchmod(out.fileno(), 0o400)
            out.write(body)
            out.flush()
            os.fsync(out.fileno())
    for folder in (stage, *(stage / kind for kind in D.ROLES)):
        fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def prepare(private, published, stage, e264_runtime):
    assert __debug__ and os.geteuid() == 0
    assert stage.is_absolute() and stage.resolve() == stage and not stage.exists()
    assert not stage.is_relative_to(D.TREE)
    checked = C.current(private, published, e264_runtime, audit=True)
    tracked = C.git("ls-files", "--", *R.ROOTS).decode().splitlines()
    data = assemble(checked, private, published, stage, e264_runtime, tracked, C.source_hashes)
    rows = json.loads(data["prepared-kits.json"])
    assert all(not Path(item["kit"]).exists() for item in rows.values())
    assert C.current(private, published, e264_runtime)["request"] == checked["request"]
    persist(stage, data)
    return dict(stage=str(stage), private_build=private, published=published,
                expected=checked["contract"]["result"]["expected"],
                exact={kind: D.DIM[kind][3] + len(row["additional_tests"]) for kind, row in rows.items()},
                native_registry=99 + len(rows["native"]["additional_tests"]),
                sha256={name: D.sha(body) for name, body in data.items()},
                compiler_started=False, admission_issued=False, publication_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--published", required=True)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--e264-runtime")
    args = parser.parse_args()
    print(json.dumps(prepare(args.revision, args.published, args.stage, args.e264_runtime), sort_keys=True))
