"""Bounded, thread-owned Windows idle sleep request; no global power setting edits."""
import atexit
import ctypes
import os
from threading import Event,Thread
from time import monotonic

class SleepLease:
    def __init__(self,call=None):
        self.call=call;self.thread=None;self.stop=None;self.until=0;self.message="Sleep prevention off"
        atexit.register(self.release)

    def acquire(self,seconds=21600):
        if not 1<=seconds<=86400:raise ValueError("Sleep request must be bounded to 1..86400 seconds")
        self.release();self.stop=Event();ready=Event();self.until=monotonic()+seconds
        def run():
            call=self.call
            try:
                if call is None:
                    if os.name!="nt":raise OSError("Sleep request is available only on Windows")
                    call=ctypes.windll.kernel32.SetThreadExecutionState
                    call.argtypes=[ctypes.c_uint];call.restype=ctypes.c_uint
                if not call(0x80000001):raise OSError("Windows refused the sleep request")
                self.message="Idle sleep request active (bounded); forced sleep/lid/shutdown can interrupt"
                ready.set();self.stop.wait(seconds)
            except Exception as error:self.message="Sleep request unavailable: "+str(error)
            finally:
                if call:
                    try:call(0x80000000)
                    except Exception:pass
                if self.message.startswith("Idle"):self.message="Sleep request released / expired"
                ready.set()
        self.thread=Thread(target=run,name="PyleMetrics bounded sleep lease",daemon=True);self.thread.start()
        ready.wait(1)
        return self.message

    def release(self):
        if self.stop:self.stop.set()
        if self.thread:self.thread.join(timeout=1)
        self.thread=None;self.until=0

    def status(self):return self.message
