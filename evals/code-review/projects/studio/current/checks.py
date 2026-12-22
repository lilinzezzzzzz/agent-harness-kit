import unittest

from validation import inspect_tracks


class ValidationTest(unittest.TestCase):
    def test_publish(self) -> None:
        self.assertEqual(inspect_tracks(()), "empty")
        self.assertEqual(inspect_tracks(("a",)), "short")
        self.assertEqual(inspect_tracks(("a", "b")), "ok")

    def test_edit(self) -> None:
        self.assertEqual(inspect_tracks(("a",), draft=True), "ok")
