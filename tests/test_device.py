import unittest
from unittest.mock import patch

from maybell import termux
from maybell.brain import think
from maybell.skills.device import describe_signal
from tests.helpers import make_context


class DeviceTests(unittest.TestCase):
    def setUp(self):
        self.ctx, _ = make_context()

    def test_battery(self):
        with patch("maybell.termux.run_json", return_value={"percentage": 82, "status": "CHARGING"}):
            self.assertIn("82 percent and charging", think("what's my battery", self.ctx).text)

    def test_battery_failure(self):
        with patch("maybell.termux.run_json", return_value=None):
            self.assertIn("Termux API", think("battery", self.ctx).text)

    def test_flashlight(self):
        ok = termux.CommandResult(0)
        with patch("maybell.termux.run", return_value=ok) as run:
            self.assertEqual(think("turn on the flashlight", self.ctx).text, "Flashlight on.")
            run.assert_called_with(["termux-torch", "on"])
        self.assertIn("Say turn on", think("flashlight", self.ctx).text)

    def test_wifi(self):
        data = {"supplicant_state": "COMPLETED", "ssid": "\"HomeNet\"", "rssi": -50}
        with patch("maybell.termux.run_json", return_value=data):
            self.assertIn("HomeNet with excellent", think("wifi status", self.ctx).text)
        self.assertEqual(describe_signal(-90), "weak")

    def test_missing_binary_is_handled_not_raised(self):
        result = termux.run(["definitely-not-a-real-command"])
        self.assertEqual(result.returncode, 127)


if __name__ == "__main__":
    unittest.main()
