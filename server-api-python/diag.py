import ctypes
import os
import sys

print("exe:", sys.executable)
print("prefix:", sys.prefix)
for name in ("msvcp140.dll","vcruntime140.dll","vcruntime140_1.dll","concrt140.dll"):
    p = os.path.join(sys.prefix, "Scripts", name)
    try:
        ctypes.WinDLL(p)
        print("OK  ", name)
    except OSError as e:
        print("FAIL", name, e)
capi = os.path.join(sys.prefix, "Lib", "site-packages", "onnxruntime", "capi")
for name in ("onnxruntime.dll",):
    try:
        h = ctypes.WinDLL(os.path.join(capi, name))
        print("OK  ", name, h)
    except OSError as e:
        print("FAIL", name, repr(e))
