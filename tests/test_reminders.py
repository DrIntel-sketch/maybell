import time
import unittest

from maybell.brain import think
from maybell.skills.reminders import format_duration, parse_duration
from maybell.timers import TimerManager
from tests.helpers import make_context


class DurationTests(unittest.TestCase):
    def test_parse(self):
        cases = {
            "5 minutes": 300, "set a timer for 1 hour 30 minutes": 5400,
            "ten seconds": 10, "half an hour": 1800, "an hour": 3600,
            "three minutes": 180,
            "a minute and 30 seconds": 90, "2 hrs": 7200, "no time here": None,
        }
        for text, expected in cases.items():
            self.assertEqual(parse_duration(text), expected, text)

    def test_format(self):
        self.assertEqual(format_duration(5400), "1 hour and 30 minutes")
        self.assertEqual(format_duration(60), "1 minute")
        self.assertEqual(format_duration(3725), "1 hour, 2 minutes and 5 seconds")


class TimerSkillTests(unittest.TestCase):
    def setUp(self):
        self.ctx, self.fired = make_context()

    def tearDown(self):
        self.ctx.timers.cancel_all()

    def test_set_list_cancel(self):
        self.assertIn("timer set for 5 minutes", think("set a timer for 5 minutes", self.ctx).text)
        self.assertEqual(len(self.ctx.timers.remaining()), 1)
        self.assertIn("one timer", think("how long is left on my timer", self.ctx).text)
        self.assertIn("Cancelled 1", think("cancel my timer", self.ctx).text)
        self.assertEqual(self.ctx.timers.remaining(), [])

    def test_reminder_splits_on_last_in(self):
        reply = think("remind me to turn in the report in 10 minutes", self.ctx)
        self.assertIn("turn in the report", reply.text)
        self.assertEqual(len(self.ctx.timers.remaining()), 1)

    def test_missing_or_huge_duration(self):
        self.assertIn("How long", think("set a timer", self.ctx).text)
        self.assertIn("24 hours", think("set a timer for 48 hours", self.ctx).text)

    def test_stop_the_timer_does_not_exit(self):
        self.assertFalse(think("stop the timer", self.ctx).end_session)


class ManagerTests(unittest.TestCase):
    def test_fires_callback_and_cancel_works(self):
        fired = []
        manager = TimerManager(on_fire=fired.append)
        manager.start(0.05, "ding")
        manager.start(5, "never")
        time.sleep(0.3)
        self.assertEqual(fired, ["ding"])
        self.assertEqual(manager.cancel_all(), 1)


if __name__ == "__main__":
    unittest.main()
