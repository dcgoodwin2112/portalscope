"""Controlled extrema trials. Only admitted numeric values cross the model boundary."""
import hashlib

from ..tasks import grader, metrics, questions, runner, shown, solver
from .engine import Problem
from .journey import Journey

REMINDER = " Keep the running minimum or maximum across all pages."


def prepare(question, rows, redactor, retain):
    if not 101 <= len(rows) <= 300 or question.template not in ("minimum", "maximum"):
        raise Problem("Fixed pages require 101 to 300 rows and a minimum or maximum question.")
    column = question.inputs["column"]
    values = []
    for row in rows:
        raw = row.get(column)
        number = metrics.number(raw)
        if number is None:
            raise Problem("Fixed pages require a numeric value in every row.")
        value = format(number.normalize(), "f") if number else "0"
        for text in (getattr(raw, "text", str(raw)), format(number, "f"), value):
            if redactor.secrets(text) != text:
                raise Problem("Fixed pages cannot include masked values.")
        values.append(value)
    instruction = "Answer for all rows supplied so far. Each page lists the requested column in row order."
    blocks = [instruction + (REMINDER if retain else "")]
    frames = []
    for start in range(0, len(values), 100):
        page = values[start:start+100]
        data = "[" + ",".join(page) + "]"
        if shown.preview(data, redactor) != (data, len(data)):
            raise Problem("A fixed page would be masked or truncated.")
        blocks.append(shown.field(f"page {len(blocks)}", data, redactor)[0])
        end = start + len(page)
        answer = metrics.calculate(question.template, values[:end])
        frames.append((end, "\n\n".join(blocks), questions.Key("number", answer, tolerance="0")))
    return frames


class FixedJourney(Journey):
    def __init__(self, *args, retain=False):
        super().__init__(*args)
        self.retain = retain
        self.frames = {}

    def track_table(self, number, question, source):
        whole = source._whole.get(question.inputs["resource"])
        if not whole:
            raise Problem("A complete table is required for fixed pages.")
        self.frames[question.id] = prepare(question, whole.rows, self.fetcher.redactor, self.retain)


class Checkpoints(solver.Tools):
    def __init__(self, frames, row):
        self.frames = frames
        self.results = row["fixedPages"] = []
        self.prefixes = [text for _, text, _ in frames]
        row["fixedSizes"] = [size for size, _, _ in frames]
        # Private equality check on the ordered values only, independent of the reminder.
        row["fixedDigests"] = [hashlib.sha256(text.split("\n\n", 1)[1].encode()).hexdigest()
                               for text in self.prefixes]

    def checkpoint(self, turn, reply):
        end, _, key = self.frames[turn-1]
        kind, answer = grader.read(reply.text)
        if reply.stop == "length" or reply.calls:
            outcome = "limit"
        elif reply.stop != "end" or kind != "answer":
            outcome = "no-answer"
        else:
            outcome = grader.grade(key, answer)
        self.results.append(dict(rows=end, outcome=outcome))


class FixedRun(runner.TaskRun):
    def _trial_tools(self, question, condition):
        return Checkpoints(self.trace.frames[question.id], self.trace.row)
