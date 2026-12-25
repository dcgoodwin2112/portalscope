"""Grouped questions share one identity and key across two submission formats."""

import json
import re
from dataclasses import replace

from ..adapters.aggregates import TABLES
from ..redact import MARK
from . import questions as q, shown
from .text import normal
from .trace import marked


GRANT_CATEGORIES = ("Competitive", "Continuation", "Cooperative agreement", "Formula")
ORDERED = "Give four counts separated by spaces only, in this order: " + ", ".join(GRANT_CATEGORIES) + "."
GRANT_QUESTION = "How many awards are there in each award_type across the full table? " + ORDERED


def grant_text(platform, supplied, question=GRANT_QUESTION):
    table = f" (table_id: {TABLES[platform]})" if supplied else ""
    return f"Use the Grant awards, fiscal year 2025 table{table}. {question}"


def counts(answer, categories):
    if not isinstance(answer, str) or not re.fullmatch(r"(?:0|[1-9][0-9]{0,11})(?: (?:0|[1-9][0-9]{0,11})){1,11}", answer):
        raise q.QuestionsError("grouped counts need space-separated nonnegative integers of at most 12 digits")
    if len(answer.split()) != len(categories):
        raise q.QuestionsError("a grouped question needs one count per category")


def custom(entry, redactor):
    """Build the entire instruction here. Table, column and labels are untrusted data."""
    names = entry.get("categories")
    table, column = entry.get("table"), entry.get("column")
    if (set(entry) != {"template", "kind", "table", "column", "categories", "answer"}
            or not isinstance(names, list) or not 2 <= len(names) <= 12
            or not all(q.slot(v, redactor) and marked(v) == v and MARK not in v for v in (table, column, *names))
            or len({normal(name) for name in names}) != len(names)
            or not all(normal(name) and q.plain_pair(column, name, redactor) for name in names)):
        raise q.QuestionsError("grouped-counts needs a table, column, 2 to 12 distinct category labels and an answer")
    counts(entry["answer"], names)
    key = q.Key("string", entry["answer"])
    identity = q.question_id(q.HAND, entry)
    fields = (("table", table), ("column", column)) + tuple((f"category {i}", name) for i, name in enumerate(names, 1))
    return q.Question(identity, q.HAND, "grouped-counts",
                      "Across the full table, how many rows have each listed category in the specified column?",
                      fields, fingerprint=q.fingerprint(identity, key), hand=key, categories=tuple(names))


def grant_json(sentence):
    keys = ", ".join(json.dumps(name) for name in GRANT_CATEGORIES)
    return sentence.removesuffix(ORDERED) + (
        f"Give one JSON object with exactly these keys: {keys}. Each value must be a nonnegative integer count.")


def configure(questions, platform, choice):
    # Only the published grant prompts qualify as legacy grouped questions. Never
    # infer a protocol from a string answer or rewrite arbitrary operator prose.
    grants = {grant_text(platform, supplied) for supplied in (True, False)}
    protocol = shown.KEYED if choice == "json" else shown.LINE
    prepared = []
    for question in questions:
        text = question.sentence
        if question.categories:
            text += (" Give one JSON object with exactly the category values as keys and nonnegative integer counts as values."
                     if protocol == shown.KEYED else
                     " Give the counts separated by spaces only, in the order of the numbered category fields.")
        elif question.template == q.HAND and question.kind == "string" and text in grants:
            counts(question.hand.canonical, GRANT_CATEGORIES)
            question = replace(question, categories=GRANT_CATEGORIES)
            if protocol == shown.KEYED:
                text = grant_json(text)
        else:
            prepared.append(question)
            continue
        prepared.append(replace(question, sentence=text, answer_format=protocol))
    if protocol == shown.KEYED and not any(question.categories for question in prepared):
        raise q.QuestionsError("--answer-format json requires a grouped-counts question or a supported grant question")
    return prepared
