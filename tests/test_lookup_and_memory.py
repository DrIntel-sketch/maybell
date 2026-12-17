import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from maybell.brain import think
from maybell.memory import Memory
from maybell.skills.lookup import clean_extract, find_local
from tests.helpers import make_context


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.ctx, _ = make_context()

    def test_local_knowledge_first_and_fuzzy(self):
        self.assertIn("invisible force", find_local("gravity"))
        self.assertIn("invisible force", find_local("gravvity"))
        self.assertIsNone(find_local("sunday"))        # old code wrongly matched "sun"

    def test_local_answer_never_hits_network(self):
        with patch("maybell.skills.lookup.fetch_summary") as fetch:
            self.assertIn("invisible force", think("what is gravity", self.ctx).text)
            fetch.assert_not_called()

    def test_wikipedia_used_when_not_local(self):
        with patch("maybell.skills.lookup.fetch_summary", return_value="A cat is a mammal."):
            self.assertEqual(think("tell me about cats", self.ctx).text, "A cat is a mammal.")

    def test_offline_and_not_found(self):
        with patch("maybell.skills.lookup.fetch_summary", side_effect=OSError("no net")):
            self.assertIn("can't reach the internet", think("who is ada lovelace", self.ctx).text)
        with patch("maybell.skills.lookup.fetch_summary", return_value=None):
            self.assertIn("couldn't find", think("what is zzzqqq", self.ctx).text)

    def test_other_skills_beat_lookup(self):
        with patch("maybell.skills.lookup.fetch_summary") as fetch:
            think("what is the time", self.ctx)
            think("what is 2 plus 2", self.ctx)
            think("what is my name", self.ctx)
            fetch.assert_not_called()

    def test_clean_extract(self):
        self.assertEqual(clean_extract("Ada (born 1815; /ˈeɪdə/) was a mathematician."),
                         "Ada was a mathematician.")
        long = ("Sentence one is here. " * 40)
        self.assertLessEqual(len(clean_extract(long)), 400)
        self.assertIsNone(clean_extract("   "))


class MemoryTests(unittest.TestCase):
    def test_round_trip(self):
        path = Path(tempfile.mkdtemp()) / "m.json"
        a = Memory(path)
        a.user_name = "Ada"
        a.add_note("hello")
        b = Memory(path)
        self.assertEqual((b.user_name, b.notes), ("Ada", ["hello"]))

    def test_corrupt_file_does_not_crash(self):
        path = Path(tempfile.mkdtemp()) / "m.json"
        path.write_text("{not json")
        mem = Memory(path)
        self.assertEqual(mem.user_name, "Boss")
        self.assertTrue(path.with_suffix(".corrupt").exists())


if __name__ == "__main__":
    unittest.main()
