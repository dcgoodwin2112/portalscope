"""Sanitized measurements from the 16 December local grant studies.

CKAN Gemma maximum, pagination guidance, round 2, attempt 1. Each entry
contains the GET sequence, offset and digest of ten delivered whole-dollar
values. No raw trace, model prose or network path is bundled.
"""

TRACE_SHA = "94199a5b26f8845e86674445245f58d4f5eeb70057a4e0439aa450e5bfbb6bbc"
ANSWER = 977000
PAGES = (
    (5, 0, '618410e96aa2b6c6d22f4b8ece8ecfc63261a703ee349e602aa79f7b2e7d9236'),
    (7, 10, 'e33470560b262eeca8d9494d9a3af804fcd4126924fc3b64d9e46ad3e615e71d'),
    (9, 20, 'a1ec77b42caf133759de6ed77ac2598f6c9ea8e7b56ab85ed96ce26a4a0f2f52'),
    (11, 30, '2ee373789c9cf887cc835da36d6908cd3526bb568e01ffd174c0790d53360a8a'),
    (13, 40, 'c12fdadba51de5b71216bf21d4c64d9e0d31083307a17fa56123cf057bb229cc'),
    (15, 50, '8b5896d7b74dc8d1e44570845b88cf52d4c687675e55b405c6df7d7563e4bd6b'),
    (17, 60, 'f1afd7b3ebb002858e3c833e0ae5bd681c97bfdbe33a602085693a0c083d1823'),
    (19, 70, '592c24d4705175289c5f0d0468c98f06449cbbc413be6b03ec1d99e11a656b12'),
)

# Fresh grouped trials only. Separate evidence and format studies.
# (accepted after recovery, attempts, additional portal requests)
EVIDENCE = (1, 2, 1)
FORMAT = (5, 5, 0)
