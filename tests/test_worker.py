import threading
import time

from flask_jobs.worker import Worker


def test_refresh_requests_during_callback_are_coalesced():
    worker = Worker()
    worker.Kill()
    worker.running = True

    started = threading.Event()
    release = threading.Event()

    def wait_for_release():
        started.set()
        release.wait()

    worker.DoJobs = wait_for_release

    try:
        worker.Refresh(30)
        timer = worker._timer
        worker.Refresh(30)
        assert worker._timer is timer

        worker.Refresh(0)
        assert started.wait(1)

        for _ in range(10):
            worker.Refresh(30)

        with worker._timer_lock:
            assert worker._timer is None
            assert worker._refresh_deadline is not None

        release.set()

        deadline = time.monotonic() + 1
        while time.monotonic() < deadline:
            with worker._timer_lock:
                callback_running = worker._callback_running
                follow_up_timer = worker._timer
            if not callback_running and follow_up_timer is not None:
                break
            time.sleep(0.001)

        assert not callback_running
        assert follow_up_timer is not None
        assert follow_up_timer.daemon

        worker.Kill()
        assert not worker.running
        assert worker._timer is None
    finally:
        release.set()
        worker.Kill()
