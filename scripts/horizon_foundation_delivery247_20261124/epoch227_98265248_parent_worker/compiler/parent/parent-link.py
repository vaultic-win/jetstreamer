#!/usr/bin/python3 -I
"""Keep the compiler invocation unchanged except the final node and test's system C++ library."""
import os
import sys
from pathlib import Path
rustc,*args=sys.argv[1:]
expected='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustc'
assert rustc==expected
package=os.environ.get('CARGO_PKG_NAME')
if package=='jetstreamer-node' and '--crate-name' in args and args[args.index('--crate-name')+1]=='jetstreamer_node':
    is_node='--crate-type' in args and args[args.index('--crate-type')+1]=='bin'
    is_test='--test' in args
    if is_node or is_test:
        args.extend(['-C','link-arg=-lstdc++'])
os.execv(rustc,[rustc,*args])
