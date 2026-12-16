"""旧项目的公开测试，运行 python check_member.py。"""

import unittest

import store
from member import getLevel


class MemberTest(unittest.TestCase):
    def test_missing(self) -> None:
        store.seed({})
        self.assertEqual(getLevel(userId="42"), "")


if __name__ == "__main__":
    unittest.main()
