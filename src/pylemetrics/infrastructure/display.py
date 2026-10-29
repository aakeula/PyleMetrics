"""Read Windows accessibility preference; no system setting changes."""
import ctypes
import os

def high_contrast_enabled():
    if os.name!='nt':return False
    class HighContrast(ctypes.Structure):
        _fields_=[('size',ctypes.c_uint),('flags',ctypes.c_uint),('scheme',ctypes.c_wchar_p)]
    value=HighContrast();value.size=ctypes.sizeof(value)
    return bool(ctypes.windll.user32.SystemParametersInfoW(0x42,value.size,ctypes.byref(value),0) and value.flags&1)
