import unittest

from rectangle import Rectangle


class RectangleTests(unittest.TestCase):
    def test_iteration_yields_length_then_width(self):
        rectangle = Rectangle(length=10, width=5)

        self.assertEqual(
            list(rectangle),
            [{"length": 10}, {"width": 5}],
        )


if __name__ == "__main__":
    unittest.main()
