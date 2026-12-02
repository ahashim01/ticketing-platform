import pytest

from long import longest_unique_stretch


@pytest.mark.parametrize(
    ("event_ids", "expected"),
    [
        pytest.param([], 0, id="empty"),
        pytest.param(["A"], 1, id="single-event"),
        pytest.param(["A", "A"], 1, id="identical-neighbors"),
        pytest.param(["A", "B", "A", "C"], 3, id="shift-past-old-copy"),
        pytest.param(["A", "B", "B", "A"], 2, id="repeat-in-middle"),
        pytest.param(["A", "B", "C", "C"], 3, id="longest-window-ends-early"),
        pytest.param(["AB", "A"], 2, id="whole-id-compared"),
        pytest.param(["A", "B", "C", "A", "D"], 4, id="grow-after-repeat"),
        pytest.param(["A", "B", "C", "D", "D"], 4, id="remove-several-events"),
    ],
)
def test_longest_unique_stretch(event_ids, expected):
    assert longest_unique_stretch(event_ids) == expected
