"""Fixed diagnostic triples, held outside discovery and answer metrics."""
from tools.cms_first_capture import t, b, require

T = b.Task
# Relevant, same topic at opposite level, same level with a different topic.
PANEL = {
    "wash": (T("How many Washington (WA) hospitals were rated worse for postoperative hemorrhage "
               "or hematoma from July 2023 through June 2025?", "", "bs2r-24vh", "WA", b.WORSE,
               ("PSI_09",), "0"), "qqw3-t4ie", "4gkm-5ypv"),
    "ore": (T("How many Oregon (OR) hospitals were rated worse for pressure ulcers between July "
              "2023 and June 2025?", "", "bs2r-24vh", "OR", b.WORSE, ("PSI_03",), "0"),
            "qqw3-t4ie", "apyc-v239"),
    "COPD": (T("For Washington (WA), how many hospitals were rated worse for COPD patient "
                 "death rates for July 2022 to June 2025?", "", "bs2r-24vh", "WA", b.WORSE,
                 ("MORT_30_COPD",), b.MISSING), "qqw3-t4ie", "4gkm-5ypv"),
    "failure": (T("In Oregon (OR), how many hospitals were rated worse for heart failure mortality "
                  "between July 2022 and June 2025?", "", "bs2r-24vh", "OR", b.WORSE,
                  ("MORT_30_HF",), b.MISSING), "qqw3-t4ie", "4gkm-5ypv"),
    "utah": (T("What was Utah's (UT) Medicare spending per beneficiary score in 2024?", "",
               "rs6n-9qwg", "UT", "Score", ("MSPB-1",), "0.96"), "3n5g-6b7f", "dc76-gh7x"),
    "screen": (T("What was the Utah (UT) breast cancer screening recall score for the year ending "
                 "June 2025?", "", "if5v-4x48", "UT", "Score", ("OP_39",), "5.7"),
               "di9i-zzrc", "dc76-gh7x"),
    "survey": (T("What national proportion of HCAHPS respondents gave the hospital a high overall "
                 "rating?", "", "99ue-w85f", expected=b.NOFILE), "84jm-wiui", "cvcs-xecj"),
    "visits": (T("What was the national result for unplanned visits after outpatient procedures "
                 "across all hospitals?", "", "cvcs-xecj", expected=b.NOFILE),
               "4gkm-5ypv", "isrn-hqyy"),
}


def validate(entries, files):
    earlier = [v for source in (t.b, t.e, t.old, t) for v in source.TASKS.values()]
    for task, other_level, other_topic in PANEL.values():
        require(len({task.key, other_level, other_topic}) == 3)
        require(all(task.question != x.question and not (task.measures and t.cells(task) & t.cells(x))
                    for x in earlier))
        earlier.append(task)
        b.evidence(task, files, entries)
        for key, state in ((task.key, bool(task.state)), (other_level, not task.state),
                           (other_topic, bool(task.state))):
            require(entries[key]["title"].endswith("State" if state else "National"))
