"""Single-threaded Windows message loop, tray menu and native overlay windows."""

import ctypes as c
import logging
import os
import time
from ctypes import wintypes as w

from . import __version__, win32 as api
from .config import Config, data_dir
from .keys import BAR_ACTIONS, DEFAULTS, KEEP_HIDDEN, Registry, Shortcut, validate
from .model import Overlay, Rewind, default_bars
from .strings import label
from .win32 import check, user

TITLE = "SubtitleMask"
CLASS = "SubtitleMask.Main.3"


class App:
    def __init__(self, smoke=False):
        self.smoke = smoke
        self.instance = api.kernel.GetModuleHandleW(None)
        self.callback = api.WNDPROC(self.dispatch)
        self.screens = api.screens()
        self.path = data_dir() / "config.json"
        lang = "zh" if api.kernel.GetUserDefaultUILanguage() & 1023 == 4 else "en"
        self.cfg = (Config.defaults(self.screens, lang) if smoke
                    else Config.load(self.path, self.screens, lang))
        self.state = Overlay()
        self.rewind = Rewind()
        self.registry = Registry(self.register, lambda n: user.UnregisterHotKey(self.main, n))
        self.main = self.dialog = self.font = self.drag = None
        self.failed = False
        self.bars = []
        self.alpha = {}
        self.restart = user.RegisterWindowMessageW("TaskbarCreated")
        self.icon = check(user.LoadImageW(None, str(api.ICON_PATH), 1, 32, 32, 0x10))
        self.cls = api.WNDCLASS(proc=self.callback, instance=self.instance, icon=self.icon,
                                cursor=user.LoadCursorW(None, 32512), background=16, name=CLASS)
        check(user.RegisterClassW(c.byref(self.cls)))

    def t(self, key, *args):
        return label(self.cfg.language, key, *args)

    def window(self, ex, title, style, x, y, width, height, parent=None, kind=CLASS, ident=0):
        return check(user.CreateWindowExW(ex, kind, title, style, x, y, width, height,
                                          parent, ident, self.instance, None))

    def setup(self):
        self.main = self.window(api.TOOL, TITLE, api.WS_POPUP, 0, 0, 1, 1)
        self.tray = api.NOTIFYICONDATA(cbSize=c.sizeof(api.NOTIFYICONDATA), hWnd=self.main,
                                      uID=1, uFlags=7, uCallbackMessage=api.WM_TRAY,
                                      hIcon=self.icon, szTip=f"{TITLE} {__version__}")
        for rect in self.cfg.bars:
            bar = self.window(api.TOOL | api.LAYERED | api.NOACTIVATE, TITLE,
                              api.WS_POPUP, rect.x, rect.y, rect.w, rect.h)
            self.bars.append(bar)
        self.render(True)
        if self.smoke:
            self.settings()
            if self.read_keys() != self.cfg.hotkeys:
                raise RuntimeError("Shortcut control round trip failed")
            self.close_settings()
            self.action("toggle_lock")
            if not all(user.GetWindowLongPtrW(b, -20) & api.TRANSPARENT for b in self.bars):
                raise RuntimeError("Click-through style missing")
            # Use real HWND visibility checks for the individual and global switches.
            # The smoke run briefly shows non-activating overlays, never sends input.
            def verify_visible(expected):
                if tuple(bool(user.IsWindowVisible(b)) for b in self.bars) != expected:
                    raise RuntimeError("Overlay visibility mismatch")
            verify_visible((True, True))
            self.action("toggle_bar_1")
            verify_visible((False, True))
            self.action("toggle_visible")
            verify_visible((False, False))
            self.action("toggle_visible")
            verify_visible((False, True))
            self.action("toggle_bar_2")
            verify_visible((False, False))
            self.action("toggle_bar_1")
            verify_visible((True, False))
            self.action("toggle_bar_2")
            verify_visible((True, True))
            return
        check(api.shell.Shell_NotifyIconW(0, c.byref(self.tray)))
        check(user.SetTimer(self.main, 1, 500, None))
        if not self.path.exists():
            self.notify(self.t("first"))
        self.sync()

    def notify(self, message):
        if self.smoke:
            return
        self.tray.uFlags = 16
        self.tray.szInfoTitle = TITLE
        self.tray.szInfo = message[:250]
        self.tray.dwInfoFlags = 1
        api.shell.Shell_NotifyIconW(1, c.byref(self.tray))
        self.tray.uFlags = 7

    def save(self):
        if self.smoke:
            return True
        try:
            self.cfg.save(self.path)
            return True
        except OSError:
            logging.exception("Save failed")
            self.notify(self.t("save_failed"))
            return False

    def register(self, number, key):
        return user.RegisterHotKey(self.main, number, key.mods | 0x4000, key.vk)

    def sync(self):
        if self.smoke or self.dialog:
            return
        wanted = {k: v for k, v in self.cfg.hotkeys.items()
                  if self.state.visible or k in KEEP_HIDDEN}
        failures = self.registry.sync(wanted)
        if failures:
            self.notify(self.t("conflicts") + "\n" + ", ".join(str(wanted[k]) for k in failures))

    def position(self, i):
        r = self.cfg.bars[i]
        check(user.SetWindowPos(self.bars[i], api.TOPMOST, r.x, r.y, r.w, r.h, api.NO_ACTIVATE))

    def render(self, refresh=False):
        now = time.monotonic()
        for i, bar in enumerate(self.bars):
            alpha = 14 if self.state.is_clear(i, now) else round(255 * self.cfg.normal_alpha)
            if self.alpha.get(i) != alpha:
                check(user.SetLayeredWindowAttributes(bar, 0, alpha, 2))
                self.alpha[i] = alpha
            if refresh:
                style = user.GetWindowLongPtrW(bar, -20) & ~api.TRANSPARENT
                user.SetWindowLongPtrW(bar, -20, style | (api.TRANSPARENT if self.state.locked else 0))
                self.position(i)
                user.InvalidateRect(bar, None, True)
                user.ShowWindow(bar, 4 if self.state.is_visible(i) else 0)

    def tick(self, timer):
        if timer == 1:
            if self.state.visible and not self.dialog:
                for i, bar in enumerate(self.bars):
                    if self.state.is_visible(i):
                        user.SetWindowPos(bar, api.TOPMOST, 0, 0, 0, 0, api.NO_ACTIVATE | api.NO_MOVE_SIZE)
            return
        if timer == 2:
            down = api.modifiers_down()
            target = api.foreground(self.screens, os.getpid())
            if self.rewind.ready(target, time.monotonic(), down):
                if not api.send_left():
                    self.notify(self.t("input_failed"))
                elif self.rewind.peek:
                    self.state.reveal(time.monotonic(), self.cfg.peek_seconds)
                    user.SetTimer(self.main, 3, self.cfg.peek_seconds * 1000, None)
                    self.render()
            if self.rewind.pending is None:
                user.KillTimer(self.main, 2)
        if timer == 3:
            if time.monotonic() >= self.state.until:
                user.KillTimer(self.main, 3)
            self.render()

    def action(self, name):
        if name == "quit":
            user.PostQuitMessage(0)
        elif name == "preferences":
            self.settings()
        elif name == "language":
            self.cfg.language = "en" if self.cfg.language == "zh" else "zh"
            self.save()
        elif isinstance(name, int):
            self.cfg.peek_seconds = name
            self.save()
        elif name == "reset":
            self.cfg.bars = default_bars(self.screens[0])
            self.state = Overlay()
            self.rewind.cancel()
            self.render(True)
            self.sync()
            self.save()
        elif name in ("toggle_visible", "toggle_lock") or name in BAR_ACTIONS:
            self.rewind.cancel()
            self.drag = None
            if user.GetCapture() in self.bars:
                user.ReleaseCapture()
            if name == "toggle_visible":
                self.state.toggle_visible()
                self.sync()
            elif name in BAR_ACTIONS:
                self.state.toggle_bar(BAR_ACTIONS[name])
                self.sync()
            else:
                self.state.toggle_lock()
            self.render(True)
        elif name == "toggle_peek":
            self.state.manual = not self.state.manual
            self.render()
        elif name == "unpin":
            self.rewind = Rewind()
            self.notify(self.t("released"))
        elif name in ("pin", "rewind", "rewind_and_peek"):
            target = api.foreground(self.screens, os.getpid())
            shortcut = str(self.cfg.hotkeys["pin"]).upper()
            if name == "pin" and target:
                self.rewind.pin(target)
                self.notify(self.t("pinned" if self.rewind.pinned else "released", shortcut))
            elif name != "pin" and self.rewind.start(target, time.monotonic(), name == "rewind_and_peek"):
                check(user.SetTimer(self.main, 2, 16, None))
            else:
                self.notify(self.t("target", shortcut))

    def menu(self):
        if self.dialog:
            user.SetForegroundWindow(self.dialog)
            return
        menu = check(user.CreatePopupMenu())
        items = ["toggle_visible", "toggle_bar_1", "toggle_bar_2",
                 "toggle_lock", "reset", None, 1, 3, 5, None]
        if self.rewind.pinned:
            items.append("unpin")
        items += ["preferences", "language", None, "quit"]
        try:
            for n, key in enumerate(items, 1):
                if key is None:
                    user.AppendMenuW(menu, 0x800, 0, None)
                    continue
                title = self.t("duration", key) if isinstance(key, int) else self.t(key)
                if key in self.cfg.hotkeys:
                    title += "\t" + str(self.cfg.hotkeys[key]).upper()
                checked = (key == self.cfg.peek_seconds or (key == "toggle_lock" and self.state.locked)
                           or (key == "toggle_visible" and self.state.visible)
                           or (key in BAR_ACTIONS and self.state.is_visible(BAR_ACTIONS[key])))
                user.AppendMenuW(menu, 8 if checked else 0, n, title)
            user.SetForegroundWindow(self.main)
            choice = user.TrackPopupMenu(menu, 0x102, *api.point(), 0, self.main, None)
            user.PostMessageW(self.main, 0, 0, 0)
        finally:
            user.DestroyMenu(menu)
        if choice:
            self.action(items[choice - 1])

    def settings(self):
        self.rewind.cancel()
        self.registry.sync({})
        m = self.screens[0]
        button_y = 67 + len(DEFAULTS) * 39
        height = button_y + 90
        scale = min(user.GetDpiForSystem() / 96, m.w / 564, m.h / (height + 18))
        def px(n):
            return round(n * scale)
        self.dialog = self.window(8, TITLE + " · " + self.t("preferences"), 0x00C80000,
                                  (m.w - px(550)) // 2, (m.h - px(height)) // 2, px(550), px(height))
        face = "Microsoft YaHei UI" if self.cfg.language == "zh" else "Segoe UI"
        self.font = check(api.gdi.CreateFontW(-px(15), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, face))

        def widget(kind, title, x, y, width, height, ident=0):
            style = api.WS_CHILD | api.WS_VISIBLE | (api.WS_TABSTOP if ident else 0)
            hwnd = self.window(0, title, style, px(x), px(y), px(width), px(height),
                               self.dialog, kind, ident)
            user.SendMessageW(hwnd, 0x30, self.font, 1)
            return hwnd

        widget("STATIC", self.t("tip"), 18, 12, 504, 42)
        self.controls = {}
        for i, name in enumerate(DEFAULTS):
            y = 56 + i * 39
            widget("STATIC", self.t(name), 20, y + 3, 262, 26)
            self.controls[name] = widget("msctls_hotkey32", "", 290, y, 220, 28, 100 + i)
        self.fill_keys(self.cfg.hotkeys)
        widget("BUTTON", self.t("defaults"), 20, button_y, 120, 32, 3)
        widget("BUTTON", self.t("cancel"), 290, button_y, 100, 32, 2)
        widget("BUTTON", self.t("save"), 400, button_y, 110, 32, 1)
        if not self.smoke:
            user.ShowWindow(self.dialog, 5)
            user.SetForegroundWindow(self.dialog)
            user.SetFocus(next(iter(self.controls.values())))

    def fill_keys(self, mapping):
        for name, ctrl in self.controls.items():
            user.SendMessageW(ctrl, 0x401, mapping[name].packed, 0)

    def read_keys(self):
        result = {name: Shortcut.unpack(user.SendMessageW(ctrl, 0x402, 0, 0))
                  for name, ctrl in self.controls.items()}
        if len(set(result.values())) != len(result):
            raise ValueError("duplicates")
        return result

    def apply_settings(self):
        try:
            updated = self.read_keys()
        except ValueError:
            user.MessageBoxW(self.dialog, self.t("invalid"), TITLE, 48)
            return
        failed = self.registry.sync(updated, strict=True)
        if failed:
            detail = "\n".join(str(updated[k]) for k in failed)
            user.MessageBoxW(self.dialog, self.t("conflicts") + "\n" + detail, TITLE, 48)
            return
        old, self.cfg.hotkeys = self.cfg.hotkeys, updated
        if not self.save():
            self.cfg.hotkeys = old
            self.registry.sync({})
            user.MessageBoxW(self.dialog, self.t("save_failed"), TITLE, 48)
            return
        self.close_settings()

    def close_settings(self):
        user.DestroyWindow(self.dialog)
        self.dialog = None
        api.gdi.DeleteObject(self.font)
        self.font = None
        self.sync()

    def bar_event(self, hwnd, msg):
        i = self.bars.index(hwnd)
        r = self.cfg.bars[i]
        if msg == api.WM_PAINT:
            paint = api.PAINTSTRUCT()
            dc = user.BeginPaint(hwnd, c.byref(paint))
            try:
                area = w.RECT(0, 0, r.w, r.h)
                user.FillRect(dc, c.byref(area), api.gdi.GetStockObject(4))
                if not self.state.locked:
                    grip = w.RECT(r.w - 16, r.h - 6, r.w - 4, r.h - 3)
                    user.FillRect(dc, c.byref(grip), api.gdi.GetStockObject(2))
            finally:
                user.EndPaint(hwnd, c.byref(paint))
            return 0
        if msg == api.WM_MOUSEACTIVATE:
            return 3
        if msg == api.WM_CAPTURECHANGED:
            self.state.held.discard(i)
            self.drag = None
            self.render()
            return 0
        if self.state.locked:
            return None
        if msg in (api.WM_LDOWN, api.WM_SETCURSOR):
            x, y = api.point()
            resize = x >= r.right - 22 and y >= r.bottom - 22
            if msg == api.WM_SETCURSOR:
                user.SetCursor(user.LoadCursorW(None, 32642 if resize else 32646))
                return 1
            user.SetCapture(hwnd)
            self.drag = (x, y, r, resize)
        elif msg == api.WM_MOUSEMOVE and self.drag and user.GetCapture() == hwnd:
            x, y = api.point()
            ox, oy, origin, resize = self.drag
            self.cfg.bars[i] = origin.drag(x - ox, y - oy, resize)
            self.position(i)
            user.InvalidateRect(hwnd, None, False)
        elif msg == api.WM_LUP and self.drag:
            self.drag = None
            user.ReleaseCapture()
            self.cfg.bars[i] = r.fit(self.screens)
            self.position(i)
            self.save()
        elif msg == api.WM_RDOWN:
            user.SetCapture(hwnd)
            self.state.held.add(i)
            self.render()
        elif msg == api.WM_RUP:
            user.ReleaseCapture()
        else:
            return None
        return 0

    def dispatch(self, hwnd, msg, wp, lp):
        try:
            if hwnd in self.bars:
                result = self.bar_event(hwnd, msg)
                if result is not None:
                    return result
            if hwnd == self.dialog:
                if msg == api.WM_CLOSE or (msg == api.WM_COMMAND and wp == 2):
                    self.close_settings()
                    return 0
                if msg == api.WM_COMMAND and wp == 3:
                    self.fill_keys(validate(DEFAULTS))
                    return 0
                if msg == api.WM_COMMAND and wp == 1:
                    self.apply_settings()
                    return 0
            if msg == api.WM_CLOSE:
                user.PostQuitMessage(0)
                return 0
            if hwnd == self.main:
                if msg == api.WM_HOTKEY and not self.dialog:
                    self.action(self.registry.action(wp, lp & ~0x4000))
                elif msg == api.WM_TRAY and lp in (api.WM_RUP, api.WM_LUP):
                    self.menu()
                elif msg == api.WM_TIMER:
                    self.tick(wp)
                elif msg == self.restart and self.restart:
                    api.shell.Shell_NotifyIconW(0, c.byref(self.tray))
                elif msg == api.WM_DISPLAYCHANGE:
                    self.screens = api.screens()
                    self.cfg.bars = [r.fit(self.screens) for r in self.cfg.bars]
                    self.render(True)
                else:
                    return user.DefWindowProcW(hwnd, msg, wp, lp)
                return 0
            return user.DefWindowProcW(hwnd, msg, wp, lp)
        except Exception:
            logging.exception("Window message %s failed", msg)
            self.failed = True
            user.PostQuitMessage(1)
            return 0

    def run(self):
        try:
            self.setup()
            msg = w.MSG()
            while not self.smoke:
                ret = user.GetMessageW(c.byref(msg), None, 0, 0)
                if ret < 0:
                    raise c.WinError(c.get_last_error())
                if not ret:
                    break
                if self.dialog and user.IsDialogMessageW(self.dialog, c.byref(msg)):
                    continue
                user.TranslateMessage(c.byref(msg))
                user.DispatchMessageW(c.byref(msg))
            if self.failed:
                raise RuntimeError("Native callback failed")
            self.save()
        finally:
            self.registry.sync({})
            if not self.smoke and hasattr(self, "tray"):
                api.shell.Shell_NotifyIconW(2, c.byref(self.tray))
            if self.dialog:
                user.DestroyWindow(self.dialog)
            if self.font:
                api.gdi.DeleteObject(self.font)
            for hwnd in self.bars + [self.main]:
                if hwnd:
                    user.DestroyWindow(hwnd)
            user.UnregisterClassW(CLASS, self.instance)
            user.DestroyIcon(self.icon)
