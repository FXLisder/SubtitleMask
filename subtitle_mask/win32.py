"""Small, explicitly typed Unicode Win32 interface for 64-bit Windows."""

import ctypes as c
from ctypes import wintypes as w
from pathlib import Path

from .model import Focus, Rect

P, I, U, D, S, B = c.c_void_p, c.c_int, w.UINT, w.DWORD, w.LPCWSTR, w.BOOL
WP, LP = c.c_size_t, c.c_ssize_t
WNDPROC = c.WINFUNCTYPE(LP, P, U, WP, LP)
MONITORPROC = c.WINFUNCTYPE(B, P, P, c.POINTER(w.RECT), LP)


class WNDCLASS(c.Structure):
    _fields_ = [
        ("style", U), ("proc", WNDPROC), ("clsExtra", I), ("wndExtra", I),
        ("instance", P), ("icon", P), ("cursor", P), ("background", P),
        ("menu", S), ("name", S),
    ]


class NOTIFYICONDATA(c.Structure):
    _fields_ = [
        ("cbSize", D), ("hWnd", P), ("uID", U), ("uFlags", U),
        ("uCallbackMessage", U), ("hIcon", P), ("szTip", w.WCHAR * 128),
        ("dwState", D), ("dwStateMask", D), ("szInfo", w.WCHAR * 256),
        ("uTimeout", U), ("szInfoTitle", w.WCHAR * 64), ("dwInfoFlags", D),
        ("guidItem", c.c_ubyte * 16), ("hBalloonIcon", P),
    ]


class PAINTSTRUCT(c.Structure):
    _fields_ = [
        ("hdc", P), ("erase", B), ("rect", w.RECT), ("restore", B),
        ("update", B), ("reserved", c.c_ubyte * 32),
    ]


class GUITHREADINFO(c.Structure):
    _fields_ = [
        ("cbSize", D), ("flags", D), ("active", P), ("focus", P),
        ("capture", P), ("menu", P), ("move", P), ("caret", P), ("rect", w.RECT),
    ]


class KEYBDINPUT(c.Structure):
    _fields_ = [
        ("vk", w.WORD), ("scan", w.WORD), ("flags", D), ("time", D), ("extra", WP),
    ]


class MOUSEINPUT(c.Structure):
    _fields_ = [
        ("dx", w.LONG), ("dy", w.LONG), ("data", D), ("flags", D), ("time", D), ("extra", WP),
    ]


class INPUTDATA(c.Union):
    _fields_ = [("key", KEYBDINPUT), ("mouse", MOUSEINPUT)]


class INPUT(c.Structure):
    _fields_ = [("type", D), ("data", INPUTDATA)]


def _dll(name, specs):
    library = c.WinDLL(name, use_last_error=True)
    for symbol, (result, *params) in specs.items():
        fn = getattr(library, symbol)
        fn.restype = result
        fn.argtypes = params
    return library


kernel = _dll("kernel32", {
    "GetModuleHandleW": (P, S),
    "GetUserDefaultUILanguage": (w.WORD,),
    "CreateMutexW": (P, P, B, S),
    "CloseHandle": (B, P),
})
user = _dll("user32", {
    "SetProcessDpiAwarenessContext": (B, P),
    "GetDpiForWindow": (U, P),
    "GetDpiForSystem": (U,),
    "RegisterClassW": (w.WORD, c.POINTER(WNDCLASS)),
    "UnregisterClassW": (B, S, P),
    "CreateWindowExW": (P, D, S, S, D, I, I, I, I, P, P, P, P),
    "DestroyWindow": (B, P),
    "DefWindowProcW": (LP, P, U, WP, LP),
    "GetMessageW": (I, c.POINTER(w.MSG), P, U, U),
    "TranslateMessage": (B, c.POINTER(w.MSG)),
    "DispatchMessageW": (LP, c.POINTER(w.MSG)),
    "IsDialogMessageW": (B, P, c.POINTER(w.MSG)),
    "PostQuitMessage": (None, I),
    "PostMessageW": (B, P, U, WP, LP),
    "SendMessageW": (LP, P, U, WP, LP),
    "SetTimer": (WP, P, WP, U, P),
    "KillTimer": (B, P, WP),
    "RegisterWindowMessageW": (U, S),
    "GetWindowLongPtrW": (LP, P, I),
    "SetWindowLongPtrW": (LP, P, I, LP),
    "SetWindowPos": (B, P, P, I, I, I, I, U),
    "SetLayeredWindowAttributes": (B, P, D, c.c_ubyte, D),
    "ShowWindow": (B, P, I),
    "IsWindowVisible": (B, P),
    "InvalidateRect": (B, P, P, B),
    "GetWindowRect": (B, P, c.POINTER(w.RECT)),
    "GetClientRect": (B, P, c.POINTER(w.RECT)),
    "EnumDisplayMonitors": (B, P, P, MONITORPROC, LP),
    "GetSystemMetrics": (I, I),
    "GetForegroundWindow": (P,),
    "GetShellWindow": (P,),
    "GetDesktopWindow": (P,),
    "GetWindowThreadProcessId": (D, P, c.POINTER(D)),
    "GetGUIThreadInfo": (B, D, c.POINTER(GUITHREADINFO)),
    "GetClassNameW": (I, P, w.LPWSTR, I),
    "SetForegroundWindow": (B, P),
    "SetFocus": (P, P),
    "GetAsyncKeyState": (c.c_short, I),
    "SendInput": (U, U, c.POINTER(INPUT), I),
    "RegisterHotKey": (B, P, I, U, U),
    "UnregisterHotKey": (B, P, I),
    "LoadCursorW": (P, P, P),
    "SetCursor": (P, P),
    "LoadImageW": (P, P, S, U, I, I, U),
    "DestroyIcon": (B, P),
    "GetCursorPos": (B, c.POINTER(w.POINT)),
    "SetCapture": (P, P),
    "GetCapture": (P,),
    "ReleaseCapture": (B,),
    "CreatePopupMenu": (P,),
    "AppendMenuW": (B, P, U, WP, S),
    "TrackPopupMenu": (U, P, U, I, I, I, P, P),
    "DestroyMenu": (B, P),
    "MessageBoxW": (I, P, S, S, U),
    "BeginPaint": (P, P, c.POINTER(PAINTSTRUCT)),
    "EndPaint": (B, P, c.POINTER(PAINTSTRUCT)),
    "FillRect": (I, P, c.POINTER(w.RECT), P),
})
gdi = _dll("gdi32", {
    "GetStockObject": (P, I),
    "CreateSolidBrush": (P, D),
    "DeleteObject": (B, P),
    "CreateFontW": (P, I, I, I, I, I, D, D, D, D, D, D, D, D, S),
})
shell = _dll("shell32", {"Shell_NotifyIconW": (B, D, c.POINTER(NOTIFYICONDATA))})
common = _dll("comctl32", {"InitCommonControlsEx": (B, P)})

# Window messages and styles used by the application.
WM_CLOSE, WM_PAINT, WM_COMMAND, WM_TIMER = 0x10, 0x0F, 0x111, 0x113
WM_HOTKEY, WM_TRAY, WM_DISPLAYCHANGE, WM_DPICHANGED = 0x312, 0x8001, 0x7E, 0x2E0
WM_MOUSEMOVE, WM_LDOWN, WM_LUP, WM_RDOWN, WM_RUP = range(0x200, 0x205)
WM_CAPTURECHANGED, WM_SETCURSOR, WM_MOUSEACTIVATE = 0x215, 0x20, 0x21
WS_POPUP, WS_CHILD, WS_VISIBLE, WS_TABSTOP = 0x80000000, 0x40000000, 0x10000000, 0x10000
TOOL, LAYERED, NOACTIVATE, TRANSPARENT = 0x80, 0x80000, 0x08000000, 0x20
TOPMOST, NO_ACTIVATE, NO_MOVE_SIZE, FRAME_CHANGED = -1, 0x10, 0x03, 0x20
ICON_PATH = Path(__file__).parent / "assets" / "subtitlemask.ico"


def check(value):
    if not value:
        raise c.WinError(c.get_last_error())
    return value


def prepare() -> None:
    # A manifest may already have selected per-monitor v2.
    user.SetProcessDpiAwarenessContext(-4)
    controls = (D * 2)(8, 0x40)  # ICC_HOTKEY_CLASS
    check(common.InitCommonControlsEx(c.byref(controls)))


def rectangle(r: w.RECT) -> Rect:
    return Rect(r.left, r.top, r.right - r.left, r.bottom - r.top)


def screens() -> list[Rect]:
    monitors = []

    @MONITORPROC
    def collect(_monitor, _dc, area, _data):
        monitors.append(rectangle(area.contents))
        return 1

    if not user.EnumDisplayMonitors(None, None, collect, 0) or not monitors:
        return [Rect(0, 0, user.GetSystemMetrics(0), user.GetSystemMetrics(1))]
    return sorted(monitors, key=lambda r: (r.x, r.y) != (0, 0))


def point() -> tuple[int, int]:
    pt = w.POINT()
    check(user.GetCursorPos(c.byref(pt)))
    return pt.x, pt.y


def class_name(hwnd: int) -> str:
    name = c.create_unicode_buffer(256)
    user.GetClassNameW(hwnd, name, len(name))
    return name.value.lower()


def foreground(monitors: list[Rect], own_pid: int) -> Focus | None:
    hwnd = user.GetForegroundWindow()
    if not hwnd or hwnd in (user.GetShellWindow(), user.GetDesktopWindow()):
        return None
    pid = D()
    thread = user.GetWindowThreadProcessId(hwnd, c.byref(pid))
    if not thread or pid.value == own_pid:
        return None
    info = GUITHREADINFO(cbSize=c.sizeof(GUITHREADINFO))
    if not user.GetGUIThreadInfo(thread, c.byref(info)) or info.active != hwnd:
        return None
    if info.flags & 0x1E or info.caret or info.capture:
        return None
    if class_name(hwnd) in {"progman", "workerw", "shell_traywnd", "shell_secondarytraywnd"}:
        return None
    child = info.focus or hwnd
    if class_name(child).startswith(("edit", "richedit")):
        return None
    bounds = w.RECT()
    if not user.GetWindowRect(hwnd, c.byref(bounds)):
        return None
    full = any(rectangle(bounds).covers(m) for m in monitors)
    return Focus(hwnd, pid.value, child, full)


def pressed(vk: int) -> bool:
    return bool(user.GetAsyncKeyState(vk) & 0x8000)


def modifiers_down() -> bool:
    return any(pressed(vk) for vk in (0x10, 0x11, 0x12, 0x5B, 0x5C, 0x25))


def send_left() -> bool:
    # Both events in one call. Never release or re-press the user's modifiers.
    events = (INPUT * 2)()
    for item, flags in zip(events, (0x01, 0x03)):
        item.type = 1  # INPUT_KEYBOARD
        item.data.key = KEYBDINPUT(0x25, 0, flags, 0, 0)
    sent = user.SendInput(2, events, c.sizeof(INPUT))
    if sent == 1:
        user.SendInput(1, c.byref(events[1]), c.sizeof(INPUT))
    return sent == 2
