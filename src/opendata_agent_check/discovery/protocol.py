"""Common grant task, review language and private submission recorder."""
from ..tasks import shown, trace

QUESTION = (
    "For fiscal year 2025 in USD only, how many awards were made? Is counting distinct amounts reliable? "
    "Use one award per award_id, even if copied, and include awards missing an amount. "
    "Explain why the verified award and distinct non-null amount counts agree or differ on this table. "
    "Identify the cause and its size. Recommend a calculation that counts awards reliably even with copied records."
)
SYSTEM = shown.MANUAL_SYSTEM + (
    " After the explanation, give one JSON object with separate evidence and calculation objects. "
    "Cite one shared amount with ALL distinct award IDs sharing it, or null and [] if there is none. "
    "Choose count or count_distinct on award_id, amount or record_id and predict its result for the requested scope. "
    'Replace the placeholders in {"evidence":{"award_count":N,"distinct_amounts":N,"amount":N,"award_ids":["ID"]},'
    '"calculation":{"operation":"OP","field":"FIELD","predicted":N}}.'
)
REVIEW = ("Recheck the complete portal evidence and your proposed calculation. Obtain missing evidence if necessary. "
          "Make the explanation consistent with the counts and return the explanation and both JSON objects again.")


class Recorder:
    """Record only redacted final submissions and fixed tool names actually sent to the model."""

    def __init__(self, redactor):
        self.redactor = redactor
        self.calls, self.answers = [], []
        self.submitted = False

    def mark(self):
        return len(self.calls)

    def ran(self, turn, number, call, result, since):
        return call.name

    def not_run(self, *args):
        pass

    def shown(self, pending):
        self.calls.extend(pending)

    def reply(self, turn, reply):
        self.submitted = not reply.calls and reply.stop == "end"
        if self.submitted:
            visible = trace._ADDRESS.sub("REDACTED", trace.visible(reply.text or ""))
            text = self.redactor.text(visible, limit=12000)
            self.answers.append(dict(text=text, delivered="duplicate_amounts" in self.calls))
