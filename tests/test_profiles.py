"""Private suitability profiles and the on-disk trust boundary."""
import contextlib
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from opendata_agent_check.workspace import profiles as p
from opendata_agent_check.workspace.engine import Workspace, Problem


class Profiles(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.w = self.enterContext(contextlib.closing(Workspace(self.root)))
        self.file = self.root/p.FILE

    def create(self, name="Daily CSV"):
        return p.create(self.w, name, dict(format="csv", age=0))

    def test_lifecycle(self):
        first = self.create(" Daily   CSV ")
        self.assertEqual(first["name"],"Daily CSV")
        self.assertEqual(p.listing(self.w)["profiles"],[first])
        self.assertEqual(self.file.stat().st_mode & 0o777,0o600)
        for bad in ("DAILY csv", "Ｄaily CSV", "test\u202e", "<html>", "https://example.org", "a"*73, "   ", ""):
            with self.subTest(value=bad), self.assertRaises(Problem):
                self.create(bad)
        for bad in ({}, {"age":True}, {"format":"csv","dataset":"secret"}, {"access":"all"}):
            with self.assertRaises(Problem):
                p.create(self.w,"Another",bad)
        key = first["id"]
        with self.assertRaises(Problem):
            p.delete(self.w, key, key+" ")
        self.assertEqual(p.resolve(self.w,key),first["requirements"])
        p.delete(self.w,key,key)
        second = self.create()
        self.assertNotEqual(second["id"],key)
        with self.assertRaises(Problem):
            p.resolve(self.w,key)

    def test_unsafe_file(self):
        source = self.root/"other"
        self.create()
        self.file.rename(source)
        original = source.read_bytes()
        for build in (lambda:self.file.symlink_to(source),lambda:os.link(source,self.file),
                      lambda:os.mkfifo(self.file,0o600)):
            build()
            with self.assertRaises(Problem):
                self.create("Second")
            self.file.unlink()
        self.assertEqual(source.read_bytes(),original)
        source.rename(self.file)
        self.file.chmod(0o644)
        with self.assertRaises(Problem):
            p.listing(self.w)

    def test_corrupt(self):
        self.create()
        raw = self.file.read_text()
        for data in (raw.replace(p.VERSION,"unknown"),raw.replace("Daily CSV","Changed"),
                     raw.replace('"name":','"name":"evil","name":'),raw.replace('"age": 0','"age": true'),
                     raw.replace('"age": 0','"age": NaN'),raw.replace('"age": 0','"age": 0,"url":"secret"'),
                     raw.replace('"pin":','"extra":1,"pin":'),raw+" "*p.MAX_BYTES,
                     "["*2000+"]"*2000,"{}",'{"version":null}'):
            self.file.write_text(data)
            with self.assertRaises(Problem):
                self.create("Second")
            self.assertEqual(self.file.read_text(),data)

    def test_concurrency(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            saved = list(pool.map(self.create,["A","B","C","D"]))
        self.assertCountEqual(p.listing(self.w)["profiles"],saved)
        with patch.object(p,"LIMIT",4), self.assertRaises(Problem):
            self.create("E")
        with patch.object(p.os,"replace",side_effect=OSError), self.assertRaises(Problem):
            self.create("E")
        self.assertCountEqual(p.listing(self.w)["profiles"],saved)
        self.assertFalse(list(self.root.glob(".profiles-*")))

    def test_capacity(self):
        # Exercise the worst JSON escaping case with non-BMP letters.
        text = "𐐀"*80
        q = dict(format="geojson", access="download", age=9999, interval=9999,
                 status="current", area=text, subject=text, grain=text)
        for i in range(p.LIMIT):
            p.create(self.w, str(i)+text[:69], q)
        self.assertEqual(len(p.listing(self.w)["profiles"]),p.LIMIT)
        self.assertLessEqual(self.file.stat().st_size,p.MAX_BYTES)

    def test_write_limit(self):
        self.create()
        previous = self.file.read_bytes()
        with patch.object(p,"MAX_BYTES",len(previous)+1), self.assertRaises(Problem):
            self.create("Next")
        self.assertEqual(self.file.read_bytes(),previous)

    def test_root(self):
        self.create()
        self.root.chmod(0o755)
        try:
            with self.assertRaises(Problem):
                p.listing(self.w)
        finally:
            self.root.chmod(0o700)
        alias = self.root/"alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with patch.object(self.w,"root",alias), self.assertRaises(Problem):
            p.listing(self.w)
