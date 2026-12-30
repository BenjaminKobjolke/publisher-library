# publisher-library

Shared code of the publisher tools, which post images and videos to a platform from the command line:

- list the files of a folder in posting order and check them, naming all bad files at once;
- read the caption from a text file next to a file;
- recognize files that were already posted, by their content instead of their name;
- log the progress of long operations;
- measure, shrink and thumbnail videos with ffmpeg.

The library holds only what is the same for every platform. Each publisher keeps its own command line, API client,
database, logger, limits and rules for captions.

## Requirements

- Python 3.11+ and [uv](https://docs.astral.sh/uv/)
- For videos: [ffmpeg](https://ffmpeg.org/) with `ffprobe`, both on the `PATH`
- No Python packages at runtime

## Installation

Publishers use the library as an editable path dependency, checked out next to them:

```bat
uv add --editable ../publisher-library
```

A change in the library therefore reaches every publisher at once. Run their tests too.

Library development:

```bat
install.bat                      :: uv sync + tests
tools\run_tests.bat
tools\run_integration_tests.bat  :: converts generated clips with the real ffmpeg
update.bat                       :: upgrade the lock file, lint, test
```

## What it contains

| Function | Purpose |
|---|---|
| `list_media(source, ignored_suffixes)` | The file, or the files of the folder sorted by name, without hidden and Windows files |
| `check_files(paths, check)` | Runs a check of the publisher on every file and raises one error that names all bad ones |
| `check_format(path)`, `check_size(path, max_bytes, hint)` | Checks to use in it |
| `read_caption(path, suffixes)` | Text of the first caption file next to the file, such as `beach.txt` for `beach.jpg`; `None` without one |
| `is_video(path)`, `hash_file(path)` | Kind of the file, SHA-256 of its content |
| `check_repeat(key, seen, posted_at, live_after)` | Whether to skip a file, and when it was posted if that post has expired |
| `reject_repeats(files)` | Raises one error that names all files with an expired post |
| `format_preview(...)`, `format_local_time(seconds)` | Line of a dry run with the start of the caption, local date and time |
| `report_progress(log, message, file=...)` | Logs the start and, every 10 seconds, the elapsed time |
| `is_available()`, `shrink_video(...)`, `make_thumbnail(...)`, `video_duration(...)` | ffmpeg and ffprobe |

Expected failures are `PublishError`, a subclass of `AppError`. A publisher derives its own errors from `AppError` too, so
its command line catches one type. `log` is the `info` method of the publisher's own logger.

## Repeat check

The library never opens a database. The publisher supplies when each file was last posted, for example with
`SELECT sha256, MAX(posted_at) FROM posts WHERE session = ? GROUP BY sha256`, and how long a post stays online:

```python
from publisher_library import check_repeat, hash_file, reject_repeats

last_posted = store.last_posted(session)
live_after = int(time.time()) - LIFETIME_SECONDS
seen: set[str] = set()
for path in paths:
    sha256 = hash_file(path)
    already_posted, expired_post_at = check_repeat(sha256, seen, last_posted.get(sha256), live_after)
```

| Last post of the same content | Result | Meaning |
|---|---|---|
| None | `(False, None)` | Post it |
| Still online, or an earlier file of this run | `(True, None)` | Skip it, also with `--again` |
| Expired | `(False, <time>)` | Stop with `reject_repeats`, or post it with `--again` |

The key can be more than the hash. `instagram-publisher` uses `(kind, hash)`, because a story and a feed post do not count
as a repeat of each other.

## How to build a new publisher

1. Start from `whatsapp-publisher` and add this library as shown under Installation.
2. Re-export `AppError` and `PublishError` in its `errors.py` and derive its own errors from `AppError`.
3. Define the limits of the platform: largest file, largest short side of a video, how long a post stays online.
4. Store the hash of the **original** file and the time of each post, and write `last_posted` for its scope, such as the account.
5. Select: `list_media`, `check_files`, `read_caption`, `hash_file`, `check_repeat`. Give the caption files a suffix of their own,
   such as `.whatsapp.txt`, so that one file can have another text on each platform.
6. Publish: unless `--again` is given, `reject_repeats` **before** anything is prepared or sent. Then `shrink_video`, and
   `report_progress` around each upload. Record each post before the next one is sent.

## Publishers that use this library

| Publisher | Posts to | A file is a repeat within |
|---|---|---|
| [whatsapp-publisher](https://github.com/BenjaminKobjolke/whatsapp-publisher) | WhatsApp status | the WAHA session |
| [instagram-publisher](https://github.com/BenjaminKobjolke/instagram-publisher) | Instagram stories and feed | the account and the kind (story or feed post) |

Add a new publisher to this table.
