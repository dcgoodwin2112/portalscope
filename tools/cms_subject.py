"""Score sealed local search results with the original CMS reader and evidence rules."""
from pathlib import Path

from tools import cms_capture as capture, cms_replay as replay

q = capture.q
b = q.b
require = q.require


def terminal(row):
    return (row["retry"] if row["retry"] is not None else row["first"])["query"]


def validate(j, tag, row, entries):
    first = q.base.check_proposal(row["first"])
    require(first == q.get(f"q-{j}-{tag}.json"))
    require((row["retry"] is not None) == (not row["ids"]))
    if row["retry"] is not None:
        require(q.base.check_proposal(row["retry"]) == q.get(f"retry-{j}-{tag}.json"))
        if terminal(row):
            require(terminal(row).lower() != (first["query"] or "").lower())
    else:
        require(row["ids"] == row["final"])
    require(not row["ids"] or first["query"])
    require(not row["final"] or terminal(row))
    expected = capture.prefixes(first["query"]) if tag.endswith("-plain") else []
    require(len(row["sweep"]) == len(expected))
    for ids in [row["ids"], row["final"], *row["sweep"]]:
        require(type(ids) is list and len(ids) == len(set(ids)) <= 8 and set(ids) <= entries.keys())


def inputs():
    require(capture.seal() == q.get("capture.json"))
    return dict(capture=capture.seal(), blocks=[q.digest(capture.closed(i)) for i in range(4)],
                code=[b.snap.digest(Path(path).read_bytes()) for path in (__file__, replay.__file__)])


def jobs(entries):
    seen = {}
    for i, (site, j) in enumerate(b.BLOCKS):
        paths = capture.closed(i)["paths"]
        for model, key, arm in q.schedule(j):
            tag = f"{model}-{key}-{arm}"
            row = paths[tag]
            validate(j, tag, row, entries)
            label = f"{i}-{tag}"
            # Only the final query, question and verified ordered cards reach
            # selection. Evidence after choosing a card is identical by construction.
            signature = (j, model, key, terminal(row), tuple(row["final"]))
            yield label, seen.setdefault(signature, label), site, j, model, key, arm, row


class View:
    def __init__(self, entries, files, row):
        self.entries, self.files = entries, files
        self.row = row

    def search(self, term):
        if term == self.row["first"]["query"]:
            return self.row["ids"]
        require(term and term == terminal(self.row))
        return self.row["final"]

    def read(self, key, state):
        return replay.Replay(self.entries, self.files, terminal(self.row), self.row["final"]).read(key, state)


def continuation(model, key, row, entries, files, cited):
    task = b.TASKS[key]
    result = b.evaluate(View(entries, files, row), model, task, cited, row["first"],
                        lambda: row["retry"], [])
    require(result["first"] == row["ids"] and result["final"] == row["final"])
    # Never share initial eligibility, ranks or retry status between arms.
    return {k: result[k] for k in ("choice","selected","right","wrong","contract","factual",
                                   "cited","supported","tokens","calls")}


def main():
    frozen = inputs()
    entries, files, keys = q.base.pins()
    schedule = list(jobs(entries))
    require(len(schedule) == 288)
    q.save("scoring.json", frozen)
    data = {}
    for label, origin, _, _, model, key, _, path in schedule:
        if label != origin:
            continue
        score = continuation(model, key, path, entries, files, keys[key])
        q.save(f"answer-{origin}.json", score)
        data[origin] = score
        if len(data) % 16 == 0:
            print("distinct continuations", len(data), flush=True)
    require(frozen == inputs())
    q.base.pins()
    q.save("closed.json", dict(inputs=frozen, scores=q.digest(data)))
    print("scored", len(data), "distinct continuations", flush=True)


if __name__ == "__main__":
    main()
