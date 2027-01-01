"""Live counts are a snapshot of recorded calls, never model reasoning."""
import unittest
from types import SimpleNamespace

from opendata_agent_check.workspace import compact, journey, terminal


class Progress(unittest.TestCase):
    def setUp(self):
        self.call = dict(trial=1, call=1, turn=1, shown=False, state="returned", content="private")
        self.path = dict(trial=1, calls=[self.call], turns=1)
        self.view = dict(journeys=[self.path], tasks=dict(trials=[]))

    def test_stages(self):
        self.assertEqual(journey.progress(dict(journeys=[])), dict(attempts=0, calls=0, returned=0, handedOff=0,
                                                                    followedByReply=0, results=0))
        first = journey.progress(self.view)
        self.assertEqual(first, dict(attempts=1, calls=1, returned=1, handedOff=0, followedByReply=0, results=0))
        self.call["shown"] = True
        self.assertEqual(journey.progress(self.view), dict(first, handedOff=1))
        self.path["turns"] = 2
        self.view["tasks"]["trials"].append({"outcome":"no-answer"})
        for i, state in enumerate(("error", "refused", "stopped"), 2):
            self.path["calls"].append(dict(self.call, call=i, state=state))
        final = dict(first, calls=4, handedOff=1, followedByReply=1, results=1)
        self.assertEqual(journey.progress(self.view), final)
        self.assertEqual(journey.progress(self.view), final)

    def test_incomplete(self):
        for view in (None, {}, dict(journeys=[None]), dict(journeys=[], tasks=dict(trials=[{}])),
                     dict(journeys=[dict(self.path, cut=True)]), dict(journeys=[dict(self.path, turns=0)])):
            self.assertIsNone(journey.progress(view))
        for override in (dict(trial=2), dict(call=2), dict(shown=1), dict(state="unknown"), dict(turn=2)):
            self.path["calls"] = [dict(self.call, **override)]
            self.assertIsNone(journey.progress(self.view))

    def test_watch(self):
        final = dict(attempts=2, calls=4, returned=3, handedOff=2, followedByReply=2, results=2)
        records = [dict(seq=1, state="running", agentProgress=None),
                   dict(seq=2, state="finished", agentProgress=final)]
        api = SimpleNamespace(read=lambda key, cursor: {"run":records[cursor or 0]})
        events = []
        row = terminal.wait_for(api, "key", events.append)
        self.assertIsNone(events[0]["recorded"])
        self.assertEqual(events[1]["recorded"], 2)
        self.assertEqual(events[1]["agentProgress"], final)
        self.assertEqual(row, records[-1])
        events.clear()
        api.read = lambda key, cursor: {"run":dict(seq=2, state="finished", view=dict(rows=[{}, {}]))}
        terminal.wait_for(api, "key", events.append)
        self.assertNotIn("agentProgress", events[0])
        self.assertEqual(events[0]["recorded"], 2)

    def test_cli_recorded_progress(self):
        from unittest.mock import patch

        def watch(api, args, emit):
            emit(dict(state="running", seq=10, activity="private", agentProgress=journey.progress(self.view)))
            return {}

        events = []
        with patch.object(terminal, "dispatch", watch):
            terminal.execute(None, SimpleNamespace(compact=True), events.append)
        self.assertEqual(events, [dict(state="running", seq=10, agentProgress=journey.progress(self.view))])

    def test_cli_compact(self):
        p = journey.progress(self.view)
        row = dict(kind="agent", settings=dict(conditions=["fetch"], model="scripted", selected=["q"], attempts=1),
                   view=dict(journeys=self.view["journeys"]), agentProgress=p)
        brief = compact.summary(row)
        self.assertEqual(brief["agentProgress"], p)
        self.assertNotIn("private", str(brief))
