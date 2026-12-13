"""Revalidate the compiled parent revision from local Git source, without executing it."""
from pathlib import Path
import hashlib
import json
import runpy
import subprocess
import tomllib

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/'contract.py'))
need=C['need']
FILES = {
 'jetstreamer-node/src/main.rs':'2e45873cef7f3f040d02d1fa617e2dc80328611cf64d7ee10bef3c936402cafb',
 'jetstreamer-node/src/checkpoint_continuation231.rs':'55599efdac00acce12f8a48d1ea1123ec5857dab1263db14a8b3fd2b884568d7',
 'jetstreamer-node/Cargo.toml':'4d1d3b0cfc047ab8ca00813c050ca380a1a3f8a42fed34c590c0eff8be45d0d6',
}
FEATURE = 'epoch231-retained-99958116-diagnostic'
FEATURES = ['epoch231-adjacent-99849803-diagnostic','epoch231-adjacent-99857650-diagnostic',
 'epoch231-adjacent-99865367-diagnostic','epoch231-adjacent-99873490-diagnostic',
 'epoch231-adjacent-99881173-diagnostic','epoch231-checkpoint-continuation-diagnostic',
 'epoch231-hourly-checkpoint-diagnostic','epoch231-retained-99958116-diagnostic']


def validate(blobs, confirmation):
    need(set(blobs) == set(FILES), 'three exact compiled source inputs')
    need(all(hashlib.sha256(blobs[n]).hexdigest() == digest for n,digest in FILES.items()), 'compiled revision source SHA-256')
    main = blobs['jetstreamer-node/src/main.rs'].decode()
    checkpoint = blobs['jetstreamer-node/src/checkpoint_continuation231.rs'].decode()
    cargo = tomllib.loads(blobs['jetstreamer-node/Cargo.toml'].decode())['features']
    seen = set()
    def visit(name):
        need(name in cargo, 'unknown feature')
        if name in seen:
            return
        seen.add(name)
        for child in cargo[name]:
            need('/' not in child and not child.startswith('dep:'), 'local feature chain')
            visit(child)
    visit(FEATURE)
    need(sorted(seen) == FEATURES, 'exact qualified feature closure')
    entry = main[main.index('async fn main() {'):]
    call = 'let continuation231 = checkpoint_continuation231::parse(&probe_args).unwrap_or_else(|error| {\n        eprintln!("{error}");\n        exit(2);\n    });'
    need(call in entry and entry.index(call) < entry.index('setup_logger('), 'rejection before logger/replay initialization')
    parse = checkpoint[checkpoint.index('pub(super) fn parse(args: &[String])'):]
    stop = parse.index('    let path = plan')
    prefix = parse[:stop]
    need('let epoch_arg = if HOURLY { "231" } else { "231-232" };' in prefix
         and 'let [epoch, dest, verify, plan, digest] = args else {' in prefix
         and 'return Err(format!(' in prefix
         and 'usage: {epoch_arg} DEST --verify --checkpoint-continuation-plan=PATH --checkpoint-continuation-plan-sha256=HEX' in prefix,
         'one argument is rejected before opening a plan')
    return dict(schema='foundation-231-99958116-parent-rejection-source-v1',
                parent_confirmation=confirmation,parent_revision=C['PARENT_REVISION'],parent_sha256=C['NODE_SHA'],
                sources=FILES,features=FEATURES,no_default_features=True,argv_tail=[C['PROBE']],
                expected_exit_code=2,stderr_sha256=hashlib.sha256(C['STDERR']).hexdigest(),
                stdout_bytes=0,plan_opened=False,normal_initialization_reached=False,
                worker_started=False,replay_started=False,publication_authorized=False,
                caveat='The tokio entry runtime initializes before async main; this is not a zero-thread proof.')


def from_git(tree,confirmation):
    C['exact'](confirmation,C['PARENT_DIR']/'qualified-parent.json')
    git = ['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree)]
    return validate({name:subprocess.check_output([*git,'show',C['PARENT_REVISION']+':'+name]) for name in FILES}, confirmation)
