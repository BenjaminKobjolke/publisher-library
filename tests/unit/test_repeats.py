from datetime import datetime

import pytest

from publisher_library import PublishError, check_repeat, format_local_time, format_preview, reject_repeats

CUTOFF = 1_000
FIRST = int(datetime(2026, 12, 20, 14, 30, 59).timestamp())
SECOND = int(datetime(2026, 12, 21, 8, 5).timestamp())


def test_local_time_has_no_seconds() -> None:
    assert format_local_time(FIRST) == "2026-12-20 14:30"


@pytest.mark.parametrize(
    ("posted_at", "expected"),
    [
        (None, (False, None)),
        (CUTOFF + 1, (True, None)),
        (CUTOFF, (False, CUTOFF)),
        (0, (False, 0)),
    ],
)
def test_last_post_decides(posted_at: int | None, expected: tuple[bool, int | None]) -> None:
    assert check_repeat("hash", set(), posted_at, CUTOFF) == expected


@pytest.mark.parametrize("posted_at", [None, CUTOFF + 1, CUTOFF])
def test_second_copy_in_a_run_is_skipped(posted_at: int | None) -> None:
    seen: set[str] = set()
    check_repeat("hash", seen, posted_at, CUTOFF)
    assert check_repeat("hash", seen, posted_at, CUTOFF) == (True, None)
    assert check_repeat("other", seen, None, CUTOFF) == (False, None)


def test_all_repeats_are_named_with_their_date() -> None:
    reject_repeats([("1.jpg", None), ("2.jpg", None)])
    with pytest.raises(PublishError) as error:
        reject_repeats([("b.jpg", FIRST), ("new.jpg", None), ("a.jpg", SECOND)])
    assert str(error.value) == (
        "Nothing was posted. Already posted before: b.jpg on 2026-12-20 14:30; a.jpg on 2026-12-21 08:05. "
        "Add --again to post them anyway"
    )


@pytest.mark.parametrize(
    ("expired_post_at", "needs_shrinking", "again", "expected"),
    [
        (None, False, False, "post  1.mp4"),
        (None, True, True, "post  1.mp4  (will be shrunk)"),
        (FIRST, False, False, "repeat  1.mp4  (already posted on 2026-12-20 14:30)"),
        (FIRST, True, True, "post  1.mp4  (already posted on 2026-12-20 14:30)  (will be shrunk)"),
    ],
)
def test_preview(expired_post_at: int | None, needs_shrinking: bool, again: bool, expected: str) -> None:
    assert format_preview("1.mp4", expired_post_at, needs_shrinking, again=again) == expected


def test_preview_shows_the_start_of_the_caption_on_one_line() -> None:
    line = format_preview("1.mp4", None, True, again=False, caption="First line\n\nsecond line " + "x" * 40)
    assert line == "post  1.mp4  (will be shrunk)  First line second line " + "x" * 17
