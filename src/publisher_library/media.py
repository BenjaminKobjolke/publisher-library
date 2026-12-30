"""Find, check and hash the image and video files to publish, and read their captions."""

import hashlib
from collections.abc import Callable, Collection, Iterable
from pathlib import Path
from typing import TypeVar

from publisher_library.constants import IGNORED_FILES, MEDIA_MIMETYPES, VIDEO_KIND
from publisher_library.errors import PublishError

CheckResult = TypeVar("CheckResult")


def is_video(path: Path) -> bool:
    return MEDIA_MIMETYPES.get(path.suffix.lower(), "").startswith(f"{VIDEO_KIND}/")


def hash_file(path: Path) -> str:
    """Return the SHA-256 of the content, which stays the same when the file is renamed, moved or copied."""
    with path.open("rb") as content:
        return hashlib.file_digest(content, "sha256").hexdigest()


def list_media(source: Path, ignored_suffixes: Collection[str] = ()) -> list[Path]:
    """List the file, or the files of the folder in posting order.

    Files of other formats are included, so that the check of the files can name them.
    The ignored suffixes are in lower case and count only inside a folder.
    """
    if source.is_file():
        return [source]
    if not source.is_dir():
        raise PublishError(f"Not a file or folder: {source}")

    def is_candidate(path: Path) -> bool:
        name = path.name.lower()
        ignored = name.startswith(".") or name in IGNORED_FILES or path.suffix.lower() in ignored_suffixes
        return path.is_file() and not ignored

    paths = sorted(filter(is_candidate, source.iterdir()), key=lambda path: path.name)
    if not paths:
        raise PublishError(f"No {', '.join(MEDIA_MIMETYPES)} files in {source}")
    return paths


def read_caption(path: Path, suffixes: Iterable[str]) -> str | None:
    """Return the text of the first caption file next to the file, or None when there is none.

    A caption file has the name of the file with one of the suffixes, such as ".txt", instead of its own.
    """
    for suffix in suffixes:
        caption_file = path.with_suffix(suffix)
        if caption_file.is_file():
            try:
                # "-sig" also accepts the byte order mark that some Windows editors write.
                return caption_file.read_text(encoding="utf-8-sig").strip()
            except UnicodeDecodeError:
                raise PublishError(f"{caption_file.name}: the caption file is not UTF-8") from None
    return None


def check_format(path: Path) -> None:
    if path.suffix.lower() not in MEDIA_MIMETYPES:
        raise PublishError(f"{path.name}: format is not supported, only {', '.join(MEDIA_MIMETYPES)}")


def check_size(path: Path, max_bytes: int, hint: str = "") -> None:
    size = path.stat().st_size
    if size > max_bytes:
        limit = f"{size / 1024**2:.1f} MB of at most {max_bytes / 1024**2:.1f} MB"
        raise PublishError(f"{path.name}: too large, {limit}{hint}")


def check_files(paths: Iterable[Path], check: Callable[[Path], CheckResult]) -> dict[Path, CheckResult]:
    """Return the result of the check for each file; raise when any file fails it, naming all of them.

    One file that cannot be posted rejects the whole folder, so that a run does not stop halfway.
    """
    results = {}
    problems = []
    for path in paths:
        try:
            results[path] = check(path)
        except PublishError as error:
            problems.append(str(error))
    if problems:
        raise PublishError(f"Nothing was posted. Fix or remove these files: {'; '.join(problems)}")
    return results
