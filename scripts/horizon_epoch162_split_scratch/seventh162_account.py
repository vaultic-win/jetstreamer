"""Keep the sixth image charged while the seventh interval uses the same compute allowance."""


def seventh_peer():
    return runpy.run_path(str(Path(__file__).with_name("seventh162_peer.py")))


def prior_fleet(peer, fleet):
    return sixth_prior_fleet(peer, seventh_peer()["prior_fleet"](peer, fleet))


def sample(peer, fleet, writer, fourth):
    child = seventh_peer()
    earlier = sixth_sample(peer, child["prior_fleet"](peer, fleet), writer, fourth)
    observation = child["sample"](peer, fleet, writer, earlier)
    return dict(observation, preceding_sixth=earlier)


def occupant(fourth, seventh):
    previous = sixth_occupant(fourth, seventh["preceding_sixth"])
    child = seventh_peer()
    need(previous["invocation_id"] == child["PRIOR_IID"] and previous["phase"] == "terminal",
         "the completed sixth 162 interval still occupies the loan")
    return child["occupant"](seventh["preceding_sixth"], seventh)


def apply_resident(base, final, before, after):
    old, new = before["preceding_sixth"], after["preceding_sixth"]
    need(old == new and old["phase"] == "terminal" and not old["resident"], "sixth custody changed across the census")
    sixth_apply_resident(base, final, old, new)
    seventh_peer()["apply_resident"](base, final, before, after)


def reserve(whole, before, after, prospective_fifth, prospective_sixth, prospective_seventh):
    old, new = before["preceding_sixth"], after["preceding_sixth"]
    need(old == new and old["phase"] == "terminal" and old["enrollment"] and not old["resident"],
         "unsecured sixth interval before seventh booking")
    sixth_reserve(whole, old, new, prospective_fifth, prospective_sixth)
    return seventh_peer()["reserve"](whole, before, after, prospective_seventh)
