import hashlib
from pathlib import Path

import pytest

from publisher_library import (
    PublishError,
    check_files,
    check_format,
    check_size,
    hash_file,
    is_video,
    list_media,
    read_caption,
)


def _make_files(folder: Path, *names: str) -> None:
    for name in names:
        (folder / name).write_bytes(name.encode())


@pytest.mark.parametrize(
    ("name", "expected"),
    [("a.mp4", True), ("a.MP4", True), ("a.jpg", False), ("a.jpeg", False), ("a.png", False), ("a.txt", False)],
)
def test_is_video(name: str, expected: bool) -> None:
    assert is_video(Path(name)) is expected


def test_hash_depends_on_the_content_only(tmp_path: Path) -> None:
    (tmp_path / "1.jpg").write_bytes(b"same")
    (tmp_path / "copy.png").write_bytes(b"same")
    assert hash_file(tmp_path / "1.jpg") == hash_file(tmp_path / "copy.png") == hashlib.sha256(b"same").hexdigest()


def test_folder_is_filtered_and_sorted(tmp_path: Path) -> None:
    _make_files(tmp_path, "10.jpg", "03.MP4", "02.mov", "01.jpeg", "01.TXT", "Thumbs.db", "DESKTOP.INI", ".photo.jpg")
    (tmp_path / "04.jpg").mkdir()
    assert [path.name for path in list_media(tmp_path, {".txt"})] == ["01.jpeg", "02.mov", "03.MP4", "10.jpg"]
    assert [path.name for path in list_media(tmp_path)][0] == "01.TXT"


def test_single_file_is_taken_as_it_is(tmp_path: Path) -> None:
    _make_files(tmp_path, "1.jpg", "2.txt")
    assert list_media(tmp_path / "2.txt", {".txt"}) == [tmp_path / "2.txt"]


def test_empty_or_missing_folder_is_an_error(tmp_path: Path) -> None:
    _make_files(tmp_path, "Thumbs.db", "1.txt")
    with pytest.raises(PublishError, match="No .jpg, .jpeg, .png, .mp4 files in"):
        list_media(tmp_path, {".txt"})
    with pytest.raises(PublishError, match="Not a file or folder"):
        list_media(tmp_path / "missing")


def test_first_caption_file_is_read(tmp_path: Path) -> None:
    video = tmp_path / "1.v2.mp4"
    suffixes = (".app.txt", ".txt")
    assert read_caption(video, suffixes) is None
    (tmp_path / "1.v2.txt").write_text("\n Grüße 💚\nzwei \n", encoding="utf-8-sig")
    assert read_caption(video, suffixes) == "Grüße 💚\nzwei"
    (tmp_path / "1.v2.app.txt").touch()
    assert read_caption(video, suffixes) == ""


def test_caption_file_that_is_not_utf8_is_named(tmp_path: Path) -> None:
    (tmp_path / "1.app.txt").write_bytes("Grüße".encode("latin-1"))
    with pytest.raises(PublishError, match=r"^1\.app\.txt: the caption file is not UTF-8$"):
        read_caption(tmp_path / "1.mp4", (".app.txt",))


def test_all_bad_files_are_named(tmp_path: Path) -> None:
    _make_files(tmp_path, "1.jpg", "2.mov")
    (tmp_path / "3.jpg").write_bytes(b"123456")

    def check(path: Path) -> str:
        check_format(path)
        check_size(path, 5, " (hint)")
        return path.stem

    paths = list_media(tmp_path)
    assert check_files(paths[:1], check) == {tmp_path / "1.jpg": "1"}
    with pytest.raises(PublishError) as error:
        check_files(paths, check)
    assert str(error.value) == (
        "Nothing was posted. Fix or remove these files: "
        "2.mov: format is not supported, only .jpg, .jpeg, .png, .mp4; "
        "3.jpg: too large, 0.0 MB of at most 0.0 MB (hint)"
    )
