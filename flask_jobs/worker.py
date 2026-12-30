import atexit
import datetime
import sys
import threading
import time

from .jobs import Job
class Worker:
    def __init__(self, app=None, db=None):

        self.running = True
        self.app = app
        self._db = db
        self.logger = None
        self._timer = None
        self._timer_deadline = None
        self._timer_lock = threading.Lock()
        self._callback_running = False
        self._refresh_deadline = None
        self._lock = threading.Lock()
        atexit.register(self.Kill)
        self.Refresh()
        self.print('Worker.__init__(app=', app, ', db=', db)

    def Refresh(self, newTimeout=0.1):
        deadline = time.monotonic() + max(0, newTimeout)
        with self._timer_lock:
            if not self.running:
                return

            if self._callback_running:
                if self._refresh_deadline is None or deadline < self._refresh_deadline:
                    self._refresh_deadline = deadline
                return

            if self._timer is not None:
                if self._timer.is_alive() and self._timer_deadline <= deadline:
                    return
                self._timer.cancel()

            self._ScheduleTimer(deadline)

    def _ScheduleTimer(self, deadline):
        timer = threading.Timer(
            max(0, deadline - time.monotonic()),
            self._RunJobs,
        )
        timer.daemon = True
        self._timer = timer
        self._timer_deadline = deadline
        timer.start()

    def _RunJobs(self):
        timer = threading.current_thread()
        with self._timer_lock:
            if not self.running or self._timer is not timer:
                return
            self._timer = None
            self._timer_deadline = None
            self._callback_running = True

        try:
            self.DoJobs()
        finally:
            with self._timer_lock:
                self._callback_running = False
                deadline = self._refresh_deadline if self.running else None
                self._refresh_deadline = None

            if deadline is not None:
                self.Refresh(max(0, deadline - time.monotonic()))

    def StopTimer(self):
        with self._timer_lock:
            if self._timer:
                self._timer.cancel()
                self._timer = None
                self._timer_deadline = None

    def DoJobs(self):
        if self.running:
            with self._lock:
                with self.app.app_context():
                    nowDT = datetime.datetime.utcnow()

                    # Do all jobs that are past their self['dt']
                    jobs = list(self._db.FindAll(Job, status='pending', _orderBy='dt'))

                    startTime = time.time()
                    for job in jobs:
                        if time.time() - startTime > 60:
                            # if we stay in this loop for more than 60 seconds, stop
                            break

                        if job['dt'] < nowDT:
                            job.DoJob(self)

                            if self.deleteOldJobs and job['kind'] in ['asap', 'schedule']:
                                self._db.Delete(job)

                    # on linux the refresh is triggered by a cron job
                    # cron job calls f'curl {SERVER_HOST_URL}/jobs/refresh' once per minute
                    if sys.platform.startswith('win'):
                        # Find the next 'schedule' or 'repeat' Job
                        nextJobList = list(self._db.FindAll(Job, status='pending', _orderBy='dt', _limit=1))

                        if nextJobList:
                            nextJob = nextJobList[0]
                            delta = (nextJob['dt'] - nowDT).total_seconds()

                            if delta > 10:
                                delta = 10

                            self.Refresh(delta)


        else:
            self.print(f'DoJobs() called, but self.running is {self.running}')

    def print(self, *args):
        if self.logger:
            self.logger(f'{datetime.datetime.utcnow()}: ' + ' '.join([str(a) for a in args]))

    def __del__(self):
        self.Kill()

    def Kill(self):
        with self._timer_lock:
            self.running = False
            self._refresh_deadline = None
            if self._timer:
                self._timer.cancel()
                self._timer = None
                self._timer_deadline = None
        self.print('Worker.Kill()')
