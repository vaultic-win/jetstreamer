# Qualify the epoch 266 replay and the epoch 264 dispatcher

Publish the local descendant containing this directory with the full history of
`15f3aacc2f1022335a732a1538c0599f41465183`. That merge retains
`6ec447441da7b8a0d20d8ff641db7ce555ff25b3` and restored child
`a18a2777f5e8502c8355e842f3967673a6979ab7`. Keep the private build
checkout at its exact revision. The public source comparison expects 893
historical paths plus 35 additive paths from this generation. The dispatcher
installer needs a published revision containing both restored histories.
Use the merge above for that argument.

## Review and deploy runtime metadata

Run only in the operator's approved window. The runtime and its assets must
be sealed before the four ignored tests can read the genuine fixtures. Each
stage below uses a distinct, previously absent directory.

```sh
W=/home/ubuntu/.jetstreamer-private
A=$W/queue-audit-20261210.vrXfEf6g
D=scripts/horizon_foundation_delivery247_20261124
P=6b498d6dec992c7fe0cb22d18623f52b16ede9c9
Q=$W/foundation266-production-v1020-private-dec12/$D/epoch266_115167580_retained
K=$W/foundation266-controls-v1020-dec12/$D/epoch266_115167580_controls
C=$A/266-115167580-controls-v1020-dec12-v1
F=$A/266-115167580-profile-v1020-dec12-v1
R=$A/266-115167580-deployment-v1020-dec12-v1
V=/var/lib/jetstreamer/horizon266-115167580-controls-v1020-dec12-v1
sudo -n /usr/bin/python3 -IB "$K/test_prepare.py"
sudo -n /usr/bin/python3 -IB "$K/prepare.py" review
sudo -n /usr/bin/python3 -IB "$Q/render_profile.py" --stage "$F"
sudo -n /usr/bin/python3 -IB "$Q/prepare_deployment.py" --revision "$P" --profile-dir "$F" --stage "$R"
```

Check the printed profile and preflight hashes against
`epoch266_115167580_retained/profile-digests.json`. Check the two
`commands` entries in the returned plan. Run each as root, in order,
using the exact sealer, plan paths, plan hashes and sealer hash from
`prepared.json`. The names are `runtime-plan.json` and
`assets-plan.json`. Their destinations are
`/var/lib/jetstreamer/horizon266-115167580-retained-disk-dec12-v1`
and its `assets` subdirectory.

## Prepare the compiler controls after publication

The remote containment check uses the existing repository account.
The offline review should produce aggregate `a0d0140f0a128bbbd877965bcc5c1d364683a617cc751744130bd051d61ad61a`,
prepared kits `3f15448fa98eb0b836f00ed89bd31ba2d54721e35cbbe5694e47e7bb8710c7eb`,
and joint review `fccbe59a181e843cf18569bc588ec21648e52c248af9b4afc5d9bef401fec497`.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$K/prepare.py" prepare a0d0140f0a128bbbd877965bcc5c1d364683a617cc751744130bd051d61ad61a
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$C/seal-kits.py"
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$C/qualify.py" native collector fleet
```

The operator may instead invoke the three qualifier roles one at a time in
the same order to respect the next reporting cut. Each admission starts with
a fresh census from the accepted E230 after212 native release
`161eb81bcd79f631641cb71e43a0a2efd5795a31d007c90d78b8fa07fef358f8`.
It requires cores 8–11 with siblings 72–75 excluded, 6 GiB of memory with no
swap, 128 MiB persistent storage, and 180, 180 and 240 second limits
respectively. The three roles retain the donor's 3, 5 and 3 compiler
commands and 34, 56 and 34 dependency checks. Expected results are 335, 149
and 708 compiled inputs, 197, 322 and 67 explicit test results and 158
native registry checks. The three accepted receipts and their actual
process drains are required for the next step.

## Connect the separate verifier and check readiness

```sh
sudo -n /usr/bin/python3 -IB "$Q/finish_controls.py" \
  --revision "$P" \
  --roster "$V-native/accepted-build.json" \
  --collector "$V-collector/accepted-build.json" \
  --fleet "$V-fleet/accepted-build.json" \
  --verification-stage "$A/266-115167580-verification-v1020-dec12-v1"
```

This seals the verifier, installs its idle handlers and checks the inherited
proofs and deployment. Use the exact launch command returned in
`qualified-controls-handoff.json` only when the replay can be admitted.
The E264 dispatcher and its preserved worker use their separate installer.
Keep earlier source and service identities unchanged. An older dispatcher
that still needs a fresh census must first recognize every prospective live
owner or complete its own dispatch. Check E212 and E230 before the E266
launch. Any launch requires a current full resource fit. The preceding
commands neither issue replay admission nor publish results.
