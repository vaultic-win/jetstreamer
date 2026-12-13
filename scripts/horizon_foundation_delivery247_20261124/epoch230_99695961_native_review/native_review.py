"""Compare already authenticated native test outputs, without granting admission."""
from pathlib import Path
import re
import runpy

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"render.py"))
T=runpy.run_path(str(HERE/"trial.py"))
require=T["require"]

SUMMARY=re.compile(r"test result: ok\. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out(?:; finished in [0-9.]+s)?")
SAMPLE=re.compile(r"synthetic store activation=true candidate=(true|false) writes=(9|10) "
                  r"delta=(\S+) inverse=(\S+) nominal=(\S+)")


def values(output, candidate):
    require(type(output) is bytes and 0 < len(output) <= 65536, "bounded stdout")
    lines=output.decode("utf8").splitlines()
    results=[r for r in lines if r.startswith("test ") and not r.startswith("test result:")]
    require(len(results) == 5 and set(results) == {"test "+k+" ... ok" for k in R["TESTS"]},
            "missing, repeated, skipped or failed test")
    summary=[r for r in lines if r.startswith("test result:")]
    require(len(summary)==1 and SUMMARY.fullmatch(summary[0]), "wrong suite")
    samples=[r for r in lines if r.startswith("synthetic store ")]
    require(len(samples)==1, "missing or ambiguous native values")
    m=SAMPLE.fullmatch(samples[0])
    require(m and m.groups()[:2]==(("true","9") if candidate else ("false","10")), "wrong policy")
    measured,inverse,nominal=m.groups()[2:]
    for key in (measured,inverse,nominal):
        T["decode32"](key)
    require(len({measured,inverse,nominal})==3,"not a discriminating store")
    return measured,inverse,nominal


def compare(outputs):
    require(set(outputs)=={"original","vendored-control","existing-rule-test"},"wrong matrix")
    original=values(outputs["original"],False)
    default=values(outputs["vendored-control"],False)
    sibling=values(outputs["existing-rule-test"],True)
    require(original==default,"vendored behavior drift")
    require(sibling==(original[1],original[0],original[2]),"synthetic reverse reconstruction failed")
    return dict(original_delta=original[0],without_token_delta=sibling[0],
                nominal_synthetic_token_leaf=original[2],historical_cause_proven=False,
                admission_authorized=False,publication_authorized=False)
