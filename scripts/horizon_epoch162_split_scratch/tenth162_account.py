"""Keep the ninth image charged while the tenth interval uses the same compute allowance."""


def tenth_peer():
    return runpy.run_path(str(Path(__file__).with_name("tenth162_peer.py")))


def prior_fleet(peer, fleet):
    return ninth_prior_fleet(peer, tenth_peer()["prior_fleet"](peer, fleet))


def sample(peer, fleet, writer, fourth):
    child = tenth_peer()
    earlier = ninth_sample(peer, child["prior_fleet"](peer, fleet), writer, fourth)
    observation = child["sample"](peer, fleet, writer, earlier)
    return dict(observation, preceding_ninth=earlier)


def occupant(fourth, tenth):
    previous = ninth_occupant(fourth, tenth["preceding_ninth"])
    child = tenth_peer()
    need(previous["invocation_id"] == child["PRIOR_IID"] and previous["phase"] == "terminal",
         "the completed ninth 162 interval still occupies the loan")
    return child["occupant"](tenth["preceding_ninth"], tenth)


def apply_resident(base, final, before, after):
    old, new = before["preceding_ninth"], after["preceding_ninth"]
    need(old == new and old["phase"] == "terminal" and not old["resident"], "ninth custody changed across the census")
    ninth_apply_resident(base, final, old, new)
    tenth_peer()["apply_resident"](base, final, before, after)


def reserve(whole, before, after, prospective_fifth, prospective_sixth, prospective_seventh, prospective_eighth, prospective_ninth, prospective_tenth):
    old, new = before["preceding_ninth"], after["preceding_ninth"]
    need(old == new and old["phase"] == "terminal" and old["enrollment"] and not old["resident"],
         "unsecured ninth interval before tenth booking")
    ninth_reserve(whole, old, new, prospective_fifth, prospective_sixth, prospective_seventh, prospective_eighth, prospective_ninth)
    return tenth_peer()["reserve"](whole, before, after, prospective_tenth)
