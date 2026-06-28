from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass


def enable_dpi_awareness() -> None:
    if not hasattr(ctypes, "windll"):
        return

    user32 = ctypes.windll.user32
    try:
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return
    except (AttributeError, OSError):
        pass

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except (AttributeError, OSError):
        pass

    try:
        user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass


@dataclass(frozen=True)
class Monitor:
    left: int
    top: int
    right: int
    bottom: int
    primary: bool = False

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top

    @property
    def label(self) -> str:
        mark = "主屏" if self.primary else "副屏"
        return f"{mark} {self.width}x{self.height} ({self.left},{self.top})"


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def enum_monitors() -> list[Monitor]:
    if not hasattr(ctypes, "windll"):
        return [Monitor(0, 0, 1366, 768, True)]

    user32 = ctypes.windll.user32
    monitors: list[Monitor] = []

    def callback(hmonitor, _hdc, _rect, _data):
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(hmonitor, ctypes.byref(info)):
            rect = info.rcMonitor
            monitors.append(
                Monitor(
                    rect.left,
                    rect.top,
                    rect.right,
                    rect.bottom,
                    bool(info.dwFlags & 1),
                )
            )
        return 1

    monitor_enum_proc = ctypes.WINFUNCTYPE(
        ctypes.c_int,
        wintypes.HMONITOR,
        wintypes.HDC,
        ctypes.POINTER(RECT),
        wintypes.LPARAM,
    )
    user32.EnumDisplayMonitors(0, 0, monitor_enum_proc(callback), 0)

    if not monitors:
        width = user32.GetSystemMetrics(0)
        height = user32.GetSystemMetrics(1)
        monitors.append(Monitor(0, 0, width, height, True))

    return monitors
