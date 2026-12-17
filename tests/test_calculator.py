import unittest

from maybell.brain import think
from maybell.skills.calculator import safe_eval, to_expression
from tests.helpers import make_context


class CalculatorTests(unittest.TestCase):
    def test_expression_conversion(self):
        self.assertEqual(to_expression("what is 5 plus 3"), "5 + 3")
        self.assertEqual(to_expression("2 x 3"), "2 * 3")

    def test_spoken_maths_through_the_brain(self):
        ctx, _ = make_context()
        cases = {
            "what is 7 times 6": "42", "10 divided by 4": "2.5", "what is 5 plus 3": "8",
            "2 x 3": "6", "what is 2 to the power of 10": "1024", "calculate (1 + 2) * 3": "9",
        }
        for text, answer in cases.items():
            self.assertIn(answer, think(text, ctx).text, text)

    def test_divide_by_zero(self):
        ctx, _ = make_context()
        self.assertIn("divide by zero", think("5 divided by 0", ctx).text)

    def test_dangerous_power_is_refused(self):
        with self.assertRaises(ValueError):
            safe_eval("9 ** 9 ** 9")
        with self.assertRaises(ValueError):
            safe_eval("(-8) ** 0.5")

    def test_only_math_nodes_allowed(self):
        with self.assertRaises(ValueError):
            safe_eval("__import__('os')")


if __name__ == "__main__":
    unittest.main()
