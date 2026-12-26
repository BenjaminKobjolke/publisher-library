import threading
from contextlib import nullcontext
from unittest.mock import MagicMock, call

import pytest

from publisher_library import PublishError, report_progress


@pytest.mark.parametrize("failure", [None, PublishError("x"), KeyboardInterrupt()])
def test_progress_is_logged_until_the_operation_ends(
    failure: BaseException | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("publisher_library.progress.PROGRESS_SECONDS", 0.01)
    updated_twice = threading.Event()
    log = MagicMock()
    log.side_effect = lambda *_, **__: updated_twice.set() if log.call_count >= 3 else None
    threads = threading.active_count()

    with (
        pytest.raises(type(failure)) if failure else nullcontext(),
        report_progress(log, "Working", file="1.mp4"),
    ):
        assert updated_twice.wait(timeout=5)
        if failure:
            raise failure
    assert threading.active_count() == threads
    assert log.mock_calls[:2] == [
        call("Working", file="1.mp4"),
        call("Working, still running", file="1.mp4", seconds=0),
    ]
