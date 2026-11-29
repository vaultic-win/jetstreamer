"""Bind the completed 73,279,774 checkpoint and the retained P68/V99 replay contracts."""
from pathlib import Path

import checkpoint169_after_73279774 as op
import following169_registration as preceding
import following169_retry_registration as postguard
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = postguard.KEY, postguard.ACCOUNT
NORMAL_KEY, NORMAL_ACCOUNT = preceding.KEY, preceding.ACCOUNT
INTERFACE_SHA = "f3de21a475caca1de1ee2db0c18006a9f5bae9e65fca440879bb50d203f3cb47"
INDEX_SHA = "07a10d73e68da79f20b66a92657dc75025c425fcdbca5cc29ef570b1676b2ffc"
TERMINAL_SHA = "c3f00f612ff04688ad02fbd25629518fd97941e4702db55006c8ffe635c9b88c"
PRICE_PARENT_SHA = "f0349196ca87cd1d5bf234d9c263cb41907ca5b5c7cb42857c57690513badf6b"
WRITER_OWNER_SHA = "c7d8871506c4264228a47f03bf780c7826a86acaa1d34cc8a8592f71a9e8d640"
WRITER_PACKAGE_SHA = "b2187009fd20d9694271d0a873e87f6f272b8fa0c1006b32e279c91a7657f824"
WRITER_READY_SHA = "f02555447fa343c3e66f6f740cb288ae58c6b641145964fd99c58012a481e644"


class Contract(preceding.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73279774-enrollment-v1"
    after_73279774 = True

    def __init__(self, interface_sha=INTERFACE_SHA, terminal_sha=TERMINAL_SHA):
        need((interface_sha, terminal_sha) == (INTERFACE_SHA, TERMINAL_SHA), "different completed 169 checkpoint")
        super().__init__(interface_sha, terminal_sha)
        need(self.additional["held_index_access"]["sha256"] == INDEX_SHA and
             self.info["previous_interface"] == postguard.INTERFACE and
             self.previous == read(op.CUSTODY)["terminal"], "different 169 index, custody or previous operator")

    def parents(self, ledger, ready):
        previous = postguard.Contract(postguard.INTERFACE["sha256"], postguard.op.CLOSURE["sha256"])
        previous.parents(ledger, ready)
        for field, expected in dict(interface=previous.interface, predecessor=previous.previous,
                                    provider=previous.info["provider"], donor=previous.info["previous_lease"],
                                    **previous.additional).items():
            name = OLD_KEY + "_" + field
            need(ledger[name] == ready[name] == expected, "changed predecessor binding " + name)
        fourth = ledger["fourth_hourly143_v4"]
        for field in ("contract", "operator", "drain"):
            need(fourth[field] == ready["fourth_hourly143_v4_" + field] and
                 frozen(Path(fourth[field]["path"])) == fourth[field], "changed fourth 143 " + field)
        for name in ("sixth162_interface", "sixth162_indexes", "hourly170_from_73794079_interface"):
            need(ledger[name] == ready[name] and frozen(Path(ready[name]["path"])) == ready[name],
                 "inconsistent shared " + name)
