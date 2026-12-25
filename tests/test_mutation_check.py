"""Exercise incremental selection in a disposable git index with no commits."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import mutation_check


@unittest.skipUnless(shutil.which("git"), "selection requires git")
class Selection(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(HOME=str(self.root), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.enterContext(patch.dict(os.environ, env, clear=True))
        self.enterContext(patch.object(mutation_check, "ROOT", self.root))
        cases = [
            ("module", "tests.test_a"),
            ("class", "tests.test_a.Case"),
            ("method", "tests.test_a.Case.test_value"),
            ("neighbor", "tests.test_ab.Case.test_value"),
            ("nested", "tests.sub.test_a.Case.test_other"),
            ("suite", None),
        ]
        before = [dict(id=key, file="src/check.py", tests=[test] if test else [])
                  for key, test in cases]
        self.current = before + [dict(id="new", file="src/other.py")]
        self.git("init", "-q")
        for name in ("tests/test_a.py", "tests/support.py", "tests/sub/test_a.py", "src/check.py"):
            path = self.root/name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(name)
        (self.root/"tests/mutations.json").write_text(json.dumps(before))
        self.git("add", ".")
        self.base = self.git("write-tree")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def selection(self):
        return mutation_check.changed_since(self.base, self.current)

    def test_test_file(self):
        self.assertEqual(self.selection(), {"new"})
        self.git("mv", "tests/test_a.py", "tests/test_renamed.py")
        self.assertEqual(self.selection(), {"module", "class", "method", "suite", "new"})
        (self.root/"tests/sub/test_a.py").write_text("changed")
        self.assertEqual(self.selection(), {"module", "class", "method", "nested", "suite", "new"})

    def test_imported_helpers(self):
        (self.root/"tests/support.py").write_text("from .test_a import helper")
        (self.root/"tests/test_ab.py").write_text("from .support import helper")
        (self.root/"tests/sub/test_a.py").write_text("from tests import test_ab")
        self.git("add", ".")
        self.base = self.git("write-tree")
        (self.root/"tests/test_a.py").write_text("helper = 1")
        self.assertEqual(len(self.selection()), 7)

    def test_shared_inputs(self):
        (self.root/"tests/support.py").write_text("changed")
        self.assertEqual(len(self.selection()), 7)

    def test_source_and_untracked(self):
        (self.root/"tests/test_ab.py").write_text("# new file")
        self.assertEqual(self.selection(), {"neighbor", "suite", "new"})
        (self.root/"src/check.py").write_text("changed")
        self.assertEqual(len(self.selection()), 7)
