"""Static identity and synthetic transport tests. Never invokes a service."""
import hashlib
import json
from pathlib import Path
import re
import runpy
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
TOP = HERE.parents[2]
S = runpy.run_path(str(HERE/"submit.py"))
ALIASES = json.loads((HERE/"aliases.json").read_bytes())
SOURCE = (TOP/ALIASES["source"]).read_text()
SELECTORS = json.loads((HERE/"selectors.json").read_bytes())
FAKE = dict(zip(S["KEYS"],["https://"+"1"*32+".r2.cloudflarestorage.com","example-only","example-secret"]))
FAKE["SSH_AUTH_SOCK"]="/run/user/1000/agent"
FAKE["OTHERVAR"]="unrelated"
ARGV=["launch", "a"*64,"b"*64,"c"*64,"d"*64]

class Offline(unittest.TestCase):
    def test_exact_command(self):
        recorded=[]
        def inert(*args, **kwargs):
            recorded.append((args,kwargs))
            return SimpleNamespace(returncode=9)
        for op in ["launch","abort-own"]:
            self.assertEqual(S["send"]([op,*ARGV[1:]],FAKE,inert),9)
            (cmd,),options=recorded[-1]
            self.assertEqual(cmd[5],S["OPERATIONS"][op])
            self.assertEqual(set(options["env"]),{"PATH","SSH_AUTH_SOCK"})
            self.assertEqual(set(options),{"input","env","close_fds","check"})
            for value in (FAKE[k] for k in S["KEYS"]):
                self.assertNotIn(value,str(cmd)+str(options["env"]))
            self.assertEqual(json.loads(options["input"])[1:],[FAKE[k] for k in S["KEYS"][1:]])
    def test_alternate_request_rejected(self):
        for i in range(len(ARGV)):
            a=ARGV.copy()
            a[i]="unexpected" if i==0 else "0"*64
            with self.assertRaises((KeyError,ValueError)):
                S["send"](a,FAKE,None)
    def test_destination(self):
        origin=FAKE[S["KEYS"][0]]
        for endpoint in [origin,origin+"/",origin+"/"+S["BUCKET"]]:
            frame=S["encode"](dict(FAKE,HORIZON_S3_ENDPOINT=endpoint))
            self.assertEqual(json.loads(frame)[0],origin+"/"+S["BUCKET"])
        for endpoint in [origin+"/other",origin+":443",origin+"/?x",origin.upper(),origin+"/a/b",origin+"#x",origin.replace("https","http")]:
            with self.assertRaises(ValueError):
                S["encode"](dict(FAKE,HORIZON_S3_ENDPOINT=endpoint))
        for key in S["KEYS"][1:]:
            for wrong in ["","x\ny"," "*20,"x"*4097]:
                with self.assertRaises(ValueError):
                    S["encode"](dict(FAKE,**{key:wrong}))
    def test_production_entry(self):
        for wrong in ("delivery271::AUTH","--setenv=HORIZON","EnvironmentFile=",
                      "ExecStartPre=","/environ", "std::env::vars(", ".show(",
                      "operation.log", "std::env::set_var"):
            self.assertNotIn(wrong, SOURCE)
        for marker in ("SO_PEERCRED","root_peer(&s)?","root_peer(&peer)?","process_image(pid,DISPATCHER)?",
                       "source(handoff)?==cohort","permission_binding(","synthetic.json",
                       "--property=StandardError=null","--property=StandardOutput=null",
                       "git_uid","actual_fetch","helper_qualification", "reader_preflight",
                       "preparation_sha256", S["PREPARATION"], str(S["ACTOR"])):
            self.assertIn(marker,SOURCE)
        for key in S["KEYS"]:
            self.assertEqual(SOURCE.count(key),1)
            self.assertIn('.env("'+key+'"',SOURCE)
    def test_qualified_selectors(self):
        self.assertEqual(len(SELECTORS),16)
        names=re.findall(r"#\[test\]\s*fn (\w+)\(",SOURCE)
        self.assertEqual(SELECTORS,["native262::foundation_roster::publication253::tests::"+i for i in names])
        declaration=SOURCE.split("const SELECTORS:")[1].split("];")[0]
        self.assertEqual(names,re.findall(r'"(\w+)"',declaration))
    def test_stable_relocations(self):
        mapping=ALIASES["canonical"]
        self.assertEqual(len(mapping),5)
        for path,record in mapping.items():
            for generation in ("accepted","compiled"):
                data=(TOP/record[generation+"_copy"]).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(),record[generation+"_sha256"])
            observed=hashlib.sha256((TOP/path).read_bytes()).hexdigest()
            self.assertIn(observed,(record["canonical_sha256"],record["compiled_sha256"]))
        self.assertEqual(sum(row["accepted_sha256"]!=row["compiled_sha256"] for row in mapping.values()),1)

if __name__=="__main__":
    unittest.main()
