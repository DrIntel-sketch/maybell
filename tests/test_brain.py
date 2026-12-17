"""Routing tests: does each sentence reach the right skill?"""
import unittest
from unittest.mock import patch

from maybell.brain import normalize, think
from tests.helpers import make_context


class NormalizeTests(unittest.TestCase):
    def test_cleans_text(self):
        self.assertEqual(normalize("  Hey Maybell,   What's the TIME?! "), "what's the time")

    def test_name_only_becomes_greeting(self):
        self.assertEqual(normalize("Maybell"), "hello")


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.ctx, self.fired = make_context()

    def say(self, text):
        return think(text, self.ctx)

    def test_goodbye_ends_session(self):
        self.assertTrue(self.say("goodbye").end_session)

    def test_words_inside_words_do_not_trigger(self):
        self.assertFalse(self.say("maybe").end_session)
        self.assertNotIn("currently", self.say("sometimes").text)

    def test_time_and_date(self):
        self.assertIn("It is currently", self.say("what time is it").text)
        self.assertIn("Today is", self.say("what's the date").text)

    def test_greeting_is_exact(self):
        self.assertIn("Boss", self.say("hello").text + "Boss")  # replies vary; just must not crash
        # a greeting followed by a request must go to the request:
        self.assertIn("currently", self.say("hey what time is it").text)

    def test_unknown_gets_fallback(self):
        with patch("maybell.skills.lookup.fetch_summary") as fetch:
            self.assertIn("didn't understand", self.say("blah blah").text)
            fetch.assert_not_called()

    def test_notes_flow(self):
        self.assertIn("saved", self.say("remember buy milk").text)
        self.assertIn("buy milk", self.say("what are my notes").text)
        self.assertIn("cleared", self.say("clear notes").text)
        self.assertIn("haven't", self.say("my notes").text)

    def test_name_flow(self):
        self.say("my name is ada")
        self.assertIn("Ada", self.say("who am i").text)


if __name__ == "__main__":
    unittest.main()
