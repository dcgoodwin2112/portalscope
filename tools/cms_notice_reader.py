"""Local evidence observations and visibly separate derived results on saved routes."""
from tools import cms_status_score as status, cms_notice_policy as policy

prior, q, b, require = status.prior, status.q, status.b, status.require


def observe(route, entries, files):
    selected = route["selected"]
    def read(key):
        end = route["history"][-1]
        require(end["verdict"]=="accepted" and end["proposed"]==key and key in end["ids"])
        path = dict(first=dict(query=end["term"]), retry=None, final=end["ids"])
        state = q.TASKS[route["key"]].state
        return prior.sc.s.previous.old.View(entries, files, path).read(key, state)
    return policy.availability(selected, read)


def audit_cells(task, evidence):
    """Benchmark-only breakdown. A read success alone says nothing about a requested cell."""
    cells = []
    for measure in task.measures:
        matches = [r for r in evidence["rows"] if r.get("Measure ID")==measure]
        require(len(matches)==1 and task.field in matches[0])
        row = matches[0]
        cells.append(policy.cell(row[task.field]))
    return cells


def assess(route, row, entries, files, keys, replay):
    ctx = [row[k] for k in ("site","model","repeat","key")]
    task, selected = q.TASKS[row["key"]], row["selected"]
    require(all(route[k]==row[k] for k in ("site","model","repeat","key","selected","file")))
    notice, evidence = observe(route, entries, files)
    # Unexpected read failures invalidate this sealed comparison.
    require(notice!="read_failed")
    require((notice=="not_selected")== (selected is None))
    require(row["right"]==bool(selected and selected==task.key))
    result = {k:row[k] for k in ("site","model","repeat","key","kind","selected","right","wrong",
                                  "original","full","compact","fullLabel","label")}
    result.update(notice=notice, cells=[], adjusted=False, corrected=row["full"],
                  reader=row["original"], provenance="original" if selected else "none")
    if notice=="available":
        require(selected in files and row["file"] is True)
        if row["right"]:
            result["cells"] = audit_cells(task, evidence)
    elif notice=="no_local_file":
        require(selected not in files and row["file"] is False)
        card = prior.sc.reader.cards([selected], entries, files)[0]
        del card["number"]
        grade = status.read(replay,ctx,task,selected,card,evidence,keys[row["key"]],"full")
        fixed = policy.correction(notice,grade)
        result["provenance"] = "reader"
        result["reader"] = row["right"] and task.expected==b.NOFILE
        if fixed is not None:
            result["adjusted"] = True
            result["corrected"] = b.grade(task,keys[row["key"]],selected,fixed)["supported"]
        require(result["reader"]==row["auto"])
        require(result["corrected"]==(row["full"] or row["fieldRemoval"]))
    require(not (result["reader"] or result["corrected"] or result["compact"]) or row["right"])
    return result
