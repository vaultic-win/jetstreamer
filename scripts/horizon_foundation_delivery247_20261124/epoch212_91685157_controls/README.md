# E212 compiler qualification through 91685157

Only the restored history is public. Merge the tip containing this directory as a descendant of `985ced9abacd882aa8fc4c256f1cefef150ba65a`. The private build checkout stays clean at `ddefcbe91f9987f8fbe0a0a6ea7aa18786264712`. This preserves all eight canonical source locations. The verifier checks both the published aliases and the exact private compiler paths.

Use the sibling `epoch212_91685157_retained/README.md` to prepare the runtime and assets from that private checkout. Run both emitted Rust sealer commands before compilation. The four ignored tests use actual sealed metadata. Keep the current E253 delivery release available for the fresh census. Each compiler needs physical CPUs 20 through 23, excluding siblings 84 through 87, a 6 GiB no-swap limit and 128 MiB persistent space. They run serially with limits of 180, 180 and 240 seconds. The existing live fitter and its controller projection are unchanged.

Offline review reads only the named source and accepted metadata. It leaves all actor code inert.

```sh
W=/home/ubuntu/.jetstreamer-private
D=scripts/horizon_foundation_delivery247_20261124
K="$W/foundation212-kits-v1018-dec12/$D/epoch212_91685157_controls"
A="$W/queue-audit-20261210.vrXfEf6g/212-91685157-controls-v1018-dec12-v1"
sudo -n /usr/bin/python3 -IB "$K/test_prepare.py"
sudo -n /usr/bin/python3 -IB "$K/prepare.py" review
```

After publication, the root operator may prepare the approved bytes, seal each kit and then qualify the compiler roles within a suitable admission window. The online gate checks the current remote ref against the locally tracked tip. The qualifier rechecks all earlier drains before each next role. Invoking the roles separately in order is also supported.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$K/prepare.py" prepare 3465f5709b66f29992f808b04cd0e2a6693094dfc26b814bebdfad0240e880a6
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$A/seal-kits.py"
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$A/qualify.py" native collector fleet
```

The source review projects 329 native, 145 collector and 702 fleet compiled inputs. Across the three builds, 854 distinct prior inputs become 863. The compiler inputs preserve the donor commands, dependencies, roles and test suites. There are 185, 317 and 64 explicit test results to verify. Fleet also requires the 146 native registry results, recorded by the native compiler. Actual successful PID 1 exits, complete drains and exact dependency file maps are required before acceptance. Finish the three controls using the separate operator instructions in the private checkout. No command in this compiler sequence starts the replay or publishes results.
