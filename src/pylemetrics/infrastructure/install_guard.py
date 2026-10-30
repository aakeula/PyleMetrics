"""Keep installer/uninstaller away from running attended capture (Windows only)."""
import sys

_handle = None
MUTEX = r'Local\PyleMetrics.Preview.Running'

def hold_install_guard():
    global _handle
    if sys.platform != 'win32' or _handle is not None:
        return
    import ctypes
    from ctypes import wintypes
    api = ctypes.WinDLL('kernel32', use_last_error=True)
    api.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    api.CreateMutexW.restype = wintypes.HANDLE
    _handle = api.CreateMutexW(None, False, MUTEX)
    if not _handle:
        raise ctypes.WinError(ctypes.get_last_error())
    # Deliberately retained to process exit: Inno Setup checks existence, not ownership.
