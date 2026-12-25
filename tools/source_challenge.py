"""Replay the two frozen evidence challenges offline with same-subject distractors."""
import json
from pathlib import Path

from tools import source_transfer as st

PHASES = Path(__file__).resolve().parents[1] / "phases"


def native(kind, scope):
    if kind == "inspections":
        return st.inspections.fields(scope, "inspections")
    suffix = "annual" if kind == "amendments" else kind
    table = st.d.native.portal.all_tables()[scope + "-" + suffix]
    return {field: table[field] for field in ("title", "description")}


def cases():
    for kind, scopes in st.SUBJECTS.items():
        for scope in scopes:
            yield "native", kind, scope, native(kind, scope), "accept"
    for name in ("cards", "confirmation"):
        path = PHASES / f"source-transfer-{name}.json"
        records = json.loads(path.read_text(encoding="utf-8"))
        st.require(len(records) == 16)
        for row in records:
            st.require(set(row) == {"kind", "scope", "title", "description", "label"})
            st.require(row["label"] in ("accept", "reject"))
            yield name, row["kind"], row["scope"].lower(), {
                k: row[k] for k in ("title", "description")}, row["label"]


def replay():
    for name, kind, scope, card, label in cases():
        scopes = st.SUBJECTS[kind]
        other = scopes[(scopes.index(scope)+1) % len(scopes)]
        distractor = {"card": native(kind, other)}
        item = {"card": card}
        for revised in (False, True):
            def choose(rows):
                return st.gate.select(kind, scope, rows, revised=revised)
            reason = st.gate.classify(kind, scope, card, revised=revised)
            st.require(reason == st.gate.frozen(kind, scope, card, revised=revised))
            expected = [item] if reason == "match" else []
            st.require(choose([distractor, item]) == choose([item, distractor]) == expected)
            st.require(choose([distractor]) == choose([item, item, distractor]) == [])
            yield dict(sample=name, subject=kind, scope=scope, rule="revised" if revised else "original",
                       label=label, reason=reason, accepted=int(bool(expected)))


if __name__ == "__main__":
    print(json.dumps(list(replay()), indent=2))
