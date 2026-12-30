"""Recognize files that were already posted, by a key such as the hash of their content."""

from collections.abc import Iterable
from datetime import datetime
from typing import TypeVar

from publisher_library.constants import CAPTION_PREVIEW_CHARS
from publisher_library.errors import PublishError

Key = TypeVar("Key")


def format_local_time(seconds: int) -> str:
    return datetime.fromtimestamp(seconds).strftime("%Y-%m-%d %H:%M")


def check_repeat(key: Key, seen: set[Key], posted_at: int | None, live_after: int) -> tuple[bool, int | None]:
    """Tell whether to skip a file, and when it was posted if that post is no longer online.

    A file is skipped when its last post (posted_at) is still online, that is newer than live_after, or when
    its key is in seen. Pass the same set for all files of a run; the key is added to it.
    """
    if key in seen:
        return True, None
    seen.add(key)
    if posted_at is None:
        return False, None
    if posted_at > live_after:
        return True, None
    return False, posted_at


def reject_repeats(files: Iterable[tuple[str, int | None]]) -> None:
    """Raise when any of the files, given as name and time of the expired post, was posted before."""
    repeats = [f"{name} on {format_local_time(posted_at)}" for name, posted_at in files if posted_at is not None]
    if repeats:
        raise PublishError(
            f"Nothing was posted. Already posted before: {'; '.join(repeats)}. Add --again to post them anyway"
        )


def format_preview(
    name: str, expired_post_at: int | None, needs_shrinking: bool, *, again: bool, caption: str = ""
) -> str:
    """Describe in a dry run what happens to a file that is not skipped."""
    repeated = expired_post_at is not None
    line = f"{'repeat' if repeated and not again else 'post'}  {name}"
    if expired_post_at is not None:
        line += f"  (already posted on {format_local_time(expired_post_at)})"
    if needs_shrinking:
        line += "  (will be shrunk)"
    if caption:
        # Captions may have several lines; each file gets one.
        line += f"  {' '.join(caption.split())[:CAPTION_PREVIEW_CHARS]}"
    return line
