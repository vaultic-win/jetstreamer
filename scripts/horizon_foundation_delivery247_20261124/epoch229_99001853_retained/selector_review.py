"""Offline source check for fully qualified Rust selectors and their ignored flags."""
import argparse
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ROOTS={'native':'tools/singleton211-launch/src/lib.rs',
       'collector':'tools/horizon266-overlap-compare/src/main_retained230_next.rs',
       'fleet':'jetstreamer-r2/src/main.rs'}


def validate(root,role,row):
    current=root/ROOTS[role]
    text=current.read_text()
    parts=row['selector'].split('::')
    assert all(re.fullmatch('[A-Za-z0-9_]+',part) for part in parts)
    for module in parts[:-1]:
        pattern=r'(?m)^([ \t]*)(?:#\[[^\n]+?\][ \t]+)*(?:pub(?:\([^)]*\))?\s+)?mod\s+'+module+r'\s*([;{])'
        found=list(re.finditer(pattern,text))
        assert len(found)==1,(current,module,len(found))
        m=found[0]
        if m[2]=='{':
            stop=re.search(r'(?m)^'+m[1]+r'\}\s*$',text[m.end():])
            assert stop,(current,module)
            text=text[m.end():m.end()+stop.start()]
        else:
            path=re.search(r'#\[path\s*=\s*"([^"]+)"\]\s*$',text[:m.start()])
            if path:
                current=(current.parent/path[1]).resolve()
            else:
                folder=current.parent
                if current!=root/ROOTS[role] and current.name!='mod.rs':
                    folder=folder/current.stem
                current=folder/(module+'.rs')
                if not current.exists():
                    current=folder/module/'mod.rs'
            assert current.resolve(strict=True).is_relative_to(root.resolve())
            text=current.read_text()
    matches=list(re.finditer(r'(?m)^((?:[ \t]*#\[[^\n]+\]\s*)+)\s*fn\s+'+parts[-1]+r'\s*\(',text))
    assert len(matches)==1,(row,current,len(matches))
    attributes=matches[0][1]
    assert '#[test]' in attributes,(current,row)
    assert ('#[ignore' in attributes) is row['ignored'],(current,row,attributes)
    return str(current.relative_to(root))


def review(root,selection):
    report={}
    for role in ROOTS:
        rows=selection[role]
        tests={}
        for row in rows:
            assert row['selector'] not in tests
            tests[row['selector']]=validate(root,role,row)
        report[role]=dict(files=sorted(set(tests.values())),selectors=len(tests),ignored=sum(x['ignored'] for x in rows))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--selection',type=Path,default=HERE/'prepared/control-selectors.json')
    args=parser.parse_args()
    rows=json.loads(args.selection.read_bytes())
    print(json.dumps(review(args.root.resolve(),rows.get('roles',rows)),indent=2))
