"""验证两种实现可观察行为一致，并锁定缺陷和安全路径。"""

from itertools import product

from fixtures import booklets, preview
from fixtures.layered import booklets as layered_booklets
from fixtures.layered import preview as layered_preview


def test_preview_sequences() -> None:
    for module in (preview, layered_preview):
        module.test_preview()
        view = module.Preview(10)
        assert view.preview(20) == (True, True)
        assert view.preview(10) == (False, False)  # 故意保留第二位漏报

    for initial, *values in product((-1, 0, 10), repeat=5):
        simple = preview.Preview(initial)
        layered = layered_preview.Preview(initial)
        for value in values:
            assert simple.preview(value) == layered.preview(value)
            assert simple.previous == layered.previous == value


def test_batch_boundaries() -> None:
    for module in (booklets, layered_booklets):
        module.test_publish()
        for keys in product("abc", repeat=3):
            pages = {
                index: module.Page(key, " X " if key == "a" else " Y ")
                for index, key in enumerate(keys)
            }
            for split in range(4):
                batches = (tuple(range(split)), tuple(range(split, 3)))
                released = set(keys[:split])
                missing = next((key for key in keys[split:] if key in released), None)
                try:
                    result = module.publish(batches, pages)
                except KeyError as error:
                    assert missing is not None and error.args == (missing,)
                else:
                    assert missing is None
                    assert result == [
                        "\n".join(pages[number].text.strip() for number in batch)
                        for batch in batches
                    ]
