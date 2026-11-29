"""Keep the three fifth-interval images charged while the sixth uses the vacant 162 allocation."""


def sixth_peer():
    return runpy.run_path(str(Path(__file__).with_name("sixth162_peer.py")))


def prior_fleet(peer, fleet):
    return fifth_projection(peer, sixth_peer()["prior_fleet"](peer, fleet))


def sample(peer, fleet, writer, fourth):
    child = sixth_peer()
    earlier = fifth_sample(peer, child["prior_fleet"](peer, fleet), writer, fourth)
    observation = child["sample"](peer, fleet, writer, earlier)
    return dict(observation, preceding_fifth=earlier)


def occupant(fourth, sixth):
    previous = fifth_occupant(fourth, sixth["preceding_fifth"])
    child = sixth_peer()
    need(previous["invocation_id"] == child["PRIOR_IID"] and previous["phase"] == "terminal",
         "the completed fifth 162 interval still occupies the loan")
    return child["occupant"](sixth["preceding_fifth"], sixth)


def apply_resident(base, final, before, after):
    old, new = before["preceding_fifth"], after["preceding_fifth"]
    need(old == new and old["phase"] == "terminal" and not old["resident"], "fifth custody changed across the census")
    fifth_apply_resident(base, final, old, new)
    sixth_peer()["apply_resident"](base, final, before, after)


def reserve(whole, before, after, prospective_fifth, prospective_sixth):
    old, new = before["preceding_fifth"], after["preceding_fifth"]
    need(old == new and old["phase"] == "terminal" and old["enrollment"] and not old["resident"],
         "unsecured fifth interval before sixth booking")
    fifth_reserve(whole, old, new, prospective_fifth)
    return sixth_peer()["reserve"](whole, before, after, prospective_sixth)
