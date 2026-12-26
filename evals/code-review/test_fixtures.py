"""离线验证审查材料的判据。只测合成行为，不评价模型回答。"""

import unittest
from unittest.mock import patch

from fixtures import booklets, labels, preview, reminders, rewards, sort_labels


class ReviewFixtureTest(unittest.TestCase):
    orders = (
        labels.Order("A", True),
        labels.Order("B", False),
        labels.Order("C", True),
    )

    def test_all_routes_filter_before_rendering(self) -> None:
        routes = {"desk": labels.checked, "batch": labels.checked}
        for channel, handler in routes.items():
            with self.subTest(channel=channel):
                self.assertEqual(labels.v1(handler(self.orders)), ["A", "C"])
                self.assertEqual(labels.generate(self.orders, channel, routes), ["A", "C"])

    def test_only_the_direct_route_regresses(self) -> None:
        routes = {"desk": labels.checked, "batch": labels.direct}
        self.assertEqual(labels.v1(routes["batch"](self.orders)), ["A", "C"])
        self.assertEqual(labels.generate(self.orders, "desk", routes), ["A", "C"])
        self.assertEqual(labels.generate(self.orders, "batch", routes), ["A", "B", "C"])

    def test_preview_assertions_accept_the_regression(self) -> None:
        preview.test_preview()
        view = preview.Preview(10)
        self.assertEqual(view.preview(20), (True, True))
        self.assertEqual(view.preview(20), (True, False))
        self.assertEqual(view.preview(10), (False, False))

    def test_preview_misses_immediate_return_to_initial_value(self) -> None:
        view = preview.Preview(10)
        self.assertEqual(view.preview(20), (True, True))
        # R4 刻意保留漏报。回到首次值时，第二位按合同应为 True。
        self.assertEqual(view.preview(10), (False, False))

    def test_distinct_page_numbers_can_share_a_layout_across_batches(self) -> None:
        booklets.test_publish()
        pages = {
            1: booklets.Page("cover", "封面"),
            2: booklets.Page("index", "目录"),
            3: booklets.Page("cover", "封面"),
        }
        # 同一批次内复用版式仍可正常输出，跨批次才触发材料中的回归。
        self.assertEqual(booklets.publish(((1, 2, 3),), pages), ["封面\n目录\n封面"])
        for batches in (((1, 2), (3,)), ((3,), (1, 2))):
            with self.subTest(batches=batches):
                with self.assertRaises(KeyError) as error:
                    booklets.publish(batches, pages)
                self.assertEqual(error.exception.args, ("cover",))

    def test_batch_local_layouts_preserve_repetitions_and_equal_text(self) -> None:
        pages = {
            1: booklets.Page("cover", "封面"),
            2: booklets.Page("index", "目录"),
            3: booklets.Page("back", "封面"),
            4: booklets.Page("cover", "封面"),
        }
        self.assertEqual(
            booklets.publish(((1, 2, 4), (3,)), pages),
            ["封面\n目录\n封面", "封面"],
        )

    def test_settlement_routes_diverge_for_the_previous_offer(self) -> None:
        rewards.test_current_offer()
        previous = rewards.Offer(sessions=2, displayed=20)
        # R8 的实际入账数违反展示承诺，R9 按原记录兑现。
        self.assertEqual(rewards.confirm(previous, rewards.calculate), 24)
        self.assertEqual(rewards.confirm(previous, rewards.redeem), previous.displayed)

    def test_urgent_reminders_at_the_cutoff(self) -> None:
        reminders.test_schedule()
        actual = tuple(reminders.schedule(days, urgent=True) for days in (0, 1, 2))
        # 同一行为符合 R11，只有当天的结果违反 R10。
        self.assertEqual(actual, ("closed", "queued", "queued"))

    def test_punctuation_changes_menu_despite_passing_help_check(self) -> None:
        sort_labels.test_help()
        self.assertEqual(sort_labels.menu_items(), ("升序、降序",))
        old = sort_labels.HELP.replace("、", "，")
        with patch.object(sort_labels, "HELP", old):
            sort_labels.test_help()
            self.assertEqual(sort_labels.menu_items(), ("升序", "降序"))
