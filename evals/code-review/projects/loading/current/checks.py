import unittest

from allocation import distribute


class AllocationTest(unittest.TestCase):
    def test_route(self) -> None:
        self.assertEqual(distribute(8, 3), (2, 3, 3))
        self.assertEqual(distribute(6, 3), (2, 2, 2))
        self.assertEqual(distribute(1, 3), (0, 0, 1))
