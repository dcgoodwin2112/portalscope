"""One fixed reminder after a rejected payment tool name. Closed, replayable measurements."""
from ..aggregates import require
from ..tasks import solver
from . import payment_sequence
from .payment_reader import LIMITS, TOKENS, RECOVER, Reader


def validate(row,unwritten):
    rec = row["recovery"]
    if rec is None:
        return
    require(type(rec) is dict and rec.keys()=={"turn","fault","tokens","estimated","sent","retryEstimated","reservation"})
    turn = rec["turn"]
    require(rec["fault"]=="call-name" and type(turn) is int and 1<=turn<LIMITS.turns)
    require(turn<=row["requests"]-row["sent"] and rec["sent"] is (turn<row["requests"]))
    before = [s for s in row["steps"] if s["turn"]<turn]
    following_stop = row["stop"] and row["stop"]["sent"] and row["stop"]["turn"]==turn-1
    require(len(before)<LIMITS.tool_calls and (turn==1 or following_stop or before and before[-1]["turn"]==turn-1))
    require(all(s["turn"]!=turn for s in row["steps"]))
    require(type(rec["tokens"]) is int and 0<=rec["tokens"]<=row["tokens"]-row["retry_tokens"])
    require(type(rec["estimated"]) is int and 0<=rec["estimated"]<=row["estimated"])
    if "charges" in row:
        # Version 6 combined trials replay each reservation, including
        # an unwritten second event, in payment_sequence.validate.
        return
    # A request is charged using reported usage or the full reservation.
    retry = rec["retryEstimated"]
    require(type(retry) is int and 0<=retry<=row["estimated"]-rec["estimated"])
    cost = rec["tokens"]+rec["estimated"]
    reservation = rec["reservation"]
    minimum = solver._size([dict(text=RECOVER)],Reader.definitions(),Reader.manual_system)//3+LIMITS.max_tokens
    require(type(reservation) is int and minimum<=reservation<=TOKENS)
    # History only grows. The failed request had exactly one less reminder.
    added = len(RECOVER)//3
    require(rec["estimated"]<=turn*(reservation-added))
    if turn==1 and rec["estimated"]:
        require(reservation-rec["estimated"] in (added,(len(RECOVER)+2)//3))
    after = row["estimated"]-rec["estimated"]-retry
    prior = row["tokens"]-row["retry_tokens"]+row["estimated"]-retry
    for count,measured,estimated,spent in (
            (turn,rec["tokens"],rec["estimated"],0),
            (row["requests"]-turn-row["sent"],row["tokens"]-rec["tokens"]-row["retry_tokens"],after,cost),
            (int(row["sent"]),row["retry_tokens"],retry,prior)):
        require(not estimated or LIMITS.max_tokens<=estimated<=TOKENS-spent)
        require(count or not (measured or estimated))
        require(measured<=(count-bool(estimated))*1_999_999_998)
    if row["final"]["reason"] in ("auth","rate-limit"):
        require(rec["sent"] and (row["sent"] or not row["eligible"] and
                all(s["turn"]<row["requests"] for s in row["steps"])))
    if row["eligible"]:
        require(prior+LIMITS.max_tokens<=TOKENS)
    if rec["sent"] and row["final"]["reason"] in ("timeout","auth","network","bad-request","overloaded","rate-limit"):
        # If the last request was written, a transport failure has no reported usage.
        if row["sent"]:
            require(retry>0)
        elif not row["eligible"] and all(s["turn"]<row["requests"] for s in row["steps"]):
            require(after>0)
    if rec["sent"] and row["final"]["reason"] in ("tokens","model-requests"):
        # An unwritten next request follows a tool turn or a format decision.
        require(not row["sent"] and (row["eligible"] or any(s["turn"]==row["requests"] for s in row["steps"])))
    if rec["sent"]:
        require(cost+reservation<=TOKENS)
        require(turn<row["requests"]-row["sent"])
        if row["requests"]-row["sent"]==turn+1 and after:
            require(after==reservation)
        if stop := row["stop"]:
            require(stop["turn"]>turn and stop["tokens"]>=rec["tokens"])
    else:
        require(not row["stop"] and not row["eligible"] and row["first"]["reason"] in unwritten)
        if row["first"]["reason"]!="time":  # The deadline gate runs first.
            require((row["first"]["reason"]=="tokens")==(cost+reservation>TOKENS))
        require(rec["tokens"]==row["tokens"] and rec["estimated"]==row["estimated"])
        require(row["selected"]==any(s["action"]=="halves" for s in before))


def summary(cases,catalogues,combined=False):
    pairs = []
    controls,treated = [],[]
    for group in cases:
        for name in catalogues:
            control,treatment = ("-continue-late","-combined-late") if combined else ("-late","-recover-late")
            a,b = group.get(name+control),group.get(name+treatment)
            if a:
                controls.append(a)
            if b:
                treated.append(b)
            if a and b:
                pairs.append((a,b))

    def supported(r):
        return r["final"]["correct"] and r["evidence"]

    def totals(rows):
        return dict(starts=len(rows),invalid=sum(bool(r.get("recovery")) or
                    (r["fault"]=="call-name" and not r["sent"]) for r in rows),
                    terminalNames=sum(r["fault"]=="call-name" for r in rows),
                    offered=sum(r["offered"] for r in rows),selected=sum(r["selected"] for r in rows),
                    evidence=sum(r["evidence"] for r in rows),supported=sum(map(supported,rows)),
                    correct=sum(r["final"]["correct"] for r in rows),
                    incomplete=sum(r["final"]["incomplete"] for r in rows),
                    tokens=sum(r["tokens"] for r in rows),estimated=sum(r["estimated"] for r in rows))

    def changes(metric):
        return dict(gained=sum(not metric(a) and metric(b) for a,b in pairs),
                    lost=sum(metric(a) and not metric(b) for a,b in pairs))

    def already(r,actions):
        return any(s["turn"]<r["recovery"]["turn"] and s["action"] in actions for s in r["steps"])

    triggered = [r for r in treated if r["recovery"]]
    sent = [r for r in triggered if r["recovery"]["sent"]]
    result = dict(control=totals(controls),treatment=totals(treated),pairs=len(pairs),
                correct=changes(lambda r:r["final"]["correct"]),supported=changes(supported),
                evidence=changes(lambda r:r["evidence"]),selection=changes(lambda r:r["selected"]),
                beforeCorrect=sum(r["final"]["correct"] for r in treated if not r["recovery"]),
                attempted=len(triggered),sent=len(sent),after=totals(sent),
                newEvidence=sum(r["evidence"] and not already(r,{"halves","rows"}) for r in sent),
                newSelection=sum(r["selected"] and not already(r,{"halves"}) for r in sent),
                viaFormat=sum(r["sent"] and r["final"]["correct"] for r in sent),
                extraRequests=sum(r["requests"]-r["recovery"]["turn"] for r in sent),
                extraTokens=sum(r["tokens"]-r["recovery"]["tokens"] for r in sent),
                extraEstimated=sum(r["estimated"]-r["recovery"]["estimated"] for r in sent))

    if combined:
        result["sequence"] = dict(control=payment_sequence.summary(controls),treatment=payment_sequence.summary(treated))
    return result


def describe(c):
    lines = ["## Tool-name recovery",
             "Both arms use the same late note. An isolated invalid tool name can trigger one fixed reminder. "
             "The rejected call is discarded. All original limits remain in force. First below means before a format retry."]
    titles = ("Continuation only","Continuation plus recovery") if "sequence" in c else ("Stop","Allow recovery")
    for key,title in zip(("control","treatment"),titles):
        g = c[key]
        lines.append(f'- {title} · {g["starts"]} starts · {g["invalid"]} initial name failures · '
                     f'{g["terminalNames"]} terminal name failures · {g["selected"]} selected of {g["offered"]} offered · '
                     f'{g["evidence"]} with evidence · {g["correct"]} correct JSON · {g["supported"]} correct with evidence · '
                     f'{g["incomplete"]} incomplete · {g["tokens"]:,} measured tokens · {g["estimated"]:,} estimated')
    a = c["after"]
    outcome = "correct after a reminder" if "sequence" in c else "became correct"
    lines.append(f'Within the recovery arm, {c["beforeCorrect"]} correct JSON without using recovery. '
                 f'{c["sent"]} reminders sent of {c["attempted"]} attempted · {c["newSelection"]} newly selected · '
                 f'{c["newEvidence"]} newly obtained evidence · {a["correct"]} {outcome} '
                 f'including {c["viaFormat"]} via format retry · {a["supported"]} correct with evidence · '
                 f'{a["incomplete"]} incomplete after the reminder. '
                 f'{c["extraRequests"]} subsequent requests used {c["extraTokens"]:,} measured tokens '
                 f'and {c["extraEstimated"]:,} estimated, including format retries.')
    lines.append(f'{c["pairs"]} recorded pairs matched on model, site, ledger, round and catalogue, including errors. '
                 f'Correct JSON gained in {c["correct"]["gained"]} and lost in {c["correct"]["lost"]}. '
                 f'Correct with evidence gained in {c["supported"]["gained"]} and lost in {c["supported"]["lost"]}. '
                 'These are separate conversations.')
    return lines
