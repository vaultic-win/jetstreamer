"""Exact previous production identifiers used only to add successor arms to the CPU build."""
import re

PROFILE="9cea3795a897fa81481503a3e202b41b982b02fb5b67083f2dc03cf897a222f1"
PREFLIGHT="77321fea51ecffaaf4b224e231c21ad1d6c04791482113c4c2c0151f8365a4c9"
STARTUP="e610a7075fd8ef6b6f2005bdda7c0456cbf7edabea531d725c97f2f0cb544920"
EXTENT="d3808e377fad9f38f38485a7b6f38b22200d64c76a6b5a6d19850e1810f8b8c4"
CHECKPOINTS="bd87ca2b19b25bc8f0e3d28f453327347c54f4a0d147c6fc04840134b0bb3b37"
NEXT_CHECKPOINTS="93d4bcc6e50cdde18e8d8c480ea5348f8e0dc929f69b013b1de416c254f46efd"
LAST="372axwQeHB5beBxB8kRDcUNkeAhCA4bY1a9NQdkfbtbM"
ACCOUNTS="2n92BMm9XpfsVwGnjYawRvfKcnpJiGbd9WAsx4JRniMN"
HASH="a511BKLZBwhdoddSWVxbEWAfVR4wWLar9744tR99SGX"
TERMINAL="DCqUXsRBPb7XEmsXFNkCu737g1cbgKD5aN36rWvtQWiJ"


def new(text):
    for k,v in ((PROFILE,"__PROFILE_SHA__"),(PREFLIGHT,"__PREFLIGHT_SHA__"),(STARTUP,"__STARTUP_SHA__"),
                (EXTENT,"__EXTENT_SHA__"),(LAST,HASH),(ACCOUNTS,TERMINAL),(CHECKPOINTS,NEXT_CHECKPOINTS),
                ("epoch230_99689371_retained_retry","epoch230_99698428_retained_v3"),
                ("99689371-retry","99698428"),("99689371_retry","99698428"),("99689371_RETRY","99698428"),
                ("99689371","99698428"),("99_689_371","99_698_428"),("99,689,371","99,698,428"),
                ("99698428-retained-workerless-dec12-v2","99698428-retained-workerless-dec12-v3"),
                ("retained-retry-disk-window","retained-disk-window")):
        text=text.replace(k,v)
    return text


def span(text):
    tokens={"15540":"23727","14700":"22500","840":"1227","23727":"32784","22500":"31100",
            "1227":"1684","8187":"9057","7800":"8600","387":"457"}
    return re.sub(r"(?<![a-zA-Z0-9_])("+"|".join(tokens)+r")(?![a-zA-Z0-9_])",lambda m:tokens[m[1]],text)
