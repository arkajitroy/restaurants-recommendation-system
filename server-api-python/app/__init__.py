"""Process bootstrap.

On Windows, compiled wheels (onnxruntime via fastembed) need the MSVC runtime
DLLs that ``msvc-runtime`` installs into the venv's Scripts directory. That
directory is not on the default DLL search path, so register it explicitly
before any compiled extension is imported. The returned handles must stay alive.
"""

from __future__ import annotations

import os
import sys
from contextlib import suppress
from pathlib import Path

_dll_handles: list[object] = []


def configure_windows_dll_paths() -> None:
    add_dll_directory = getattr(os, "add_dll_directory", None)
    if add_dll_directory is None:
        return
    scripts_dir = Path(sys.prefix) / "Scripts"
    if not scripts_dir.is_dir():
        return
    with suppress(OSError):
        _dll_handles.append(add_dll_directory(str(scripts_dir)))


configure_windows_dll_paths()
