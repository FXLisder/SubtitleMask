import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from subtitle_mask.config import Config
from subtitle_mask.keys import DEFAULTS, KEYS, KEEP_HIDDEN, Registry, Shortcut, validate
from subtitle_mask.model import Focus, Overlay, Rect, Rewind, default_bars
from subtitle_mask.strings import TEXT

SCREEN = Rect(0, 0, 1920, 1080)
VIDEO = Focus(1, 11, 22, True)


class ModelTests(unittest.TestCase):
    def test_rectangles(self):
        a, b = default_bars(SCREEN)
        self.assertLess(a.bottom, b.y)
        self.assertEqual(a.fit([SCREEN]), a)
        self.assertEqual(a.drag(20, 5, True).x, a.x)
        self.assertEqual(a.drag(20, 5, False).w, a.w)
        self.assertEqual(a.drag(-9000, -5, True).w, 80)

    def test_negative_monitor_and_gaps(self):
        left = Rect(-1280, 0, 1280, 720)
        r = Rect(-1000, 850, 600, 54)
        self.assertEqual(r.fit([SCREEN, left]).bottom, 720)
        self.assertEqual(r.fit([SCREEN]).x, 0)

    def test_hold_manual(self):
        s = Overlay()
        s.held.add(0)
        self.assertTrue(s.is_clear(0))
        self.assertFalse(s.is_clear(1))
        s.manual = True
        s.toggle_lock()
        self.assertFalse(s.held)
        self.assertTrue(s.is_clear(0))
        s.toggle_visible()
        s.toggle_visible()
        self.assertFalse(s.is_clear(0))

    def test_independent_visibility_and_peek(self):
        s = Overlay()
        s.held.add(0)
        s.toggle_bar(0)
        self.assertEqual(s.enabled, {1})
        self.assertFalse(s.held)
        s.manual = True
        self.assertFalse(s.is_clear(0))
        self.assertTrue(s.is_clear(1))
        s.toggle_visible()
        self.assertFalse(s.visible)
        s.toggle_visible()
        self.assertEqual(s.enabled, {1})
        self.assertFalse(s.is_clear(1))
        s.toggle_bar(1)
        self.assertFalse(s.visible)
        s.toggle_bar(0)
        self.assertEqual(s.enabled, {0})
        s.toggle_bar(0)
        s.toggle_visible()
        self.assertEqual(s.enabled, {0, 1})

    def test_independent_shortcuts_available_when_all_hidden(self):
        self.assertTrue({"toggle_bar_1", "toggle_bar_2"} <= KEEP_HIDDEN)
        keys = validate(DEFAULTS)
        self.assertEqual(str(keys["toggle_bar_1"]), "alt+1")
        self.assertEqual(str(keys["toggle_bar_2"]), "alt+2")

    def test_one_press(self):
        r = Rewind()
        self.assertTrue(r.start(VIDEO, 1))
        self.assertFalse(r.ready(VIDEO, 1.1, True))
        self.assertTrue(r.ready(VIDEO, 1.2, False))
        self.assertFalse(r.ready(VIDEO, 1.3, False))

    def test_cancel_on_timeout_or_focus_change(self):
        for target, now in [(VIDEO, 2), (None, 1), (Focus(1, 11, 23, True), 1)]:
            r = Rewind()
            r.start(VIDEO, 0)
            self.assertFalse(r.ready(target, now, False))
            self.assertIsNone(r.pending)

    def test_pin(self):
        r = Rewind()
        window = Focus(2, 3, 4, False)
        self.assertFalse(r.start(window, 0))
        r.pin(window)
        self.assertTrue(r.start(window, 0))
        self.assertFalse(r.start(VIDEO, 0))
        r.pin(window)
        self.assertIsNone(r.pinned)


class KeyTests(unittest.TestCase):
    def test_native_conversion(self):
        for key in KEYS:
            for mod in ("alt", "ctrl", "ctrl+shift", "alt+ctrl+shift"):
                hk = Shortcut.parse(mod + "+" + key)
                self.assertEqual(Shortcut.unpack(hk.packed), hk)
                self.assertEqual(Shortcut.parse(str(hk)), hk)
        self.assertEqual(Shortcut.parse("alt+z").packed, 0x045A)

    def test_invalid(self):
        for spec in ("", "z", "shift+c", "win+p", "f12", "alt++z", "alt+alt+z", "ctrl+"):
            with self.assertRaises(ValueError):
                Shortcut.parse(spec)
        with self.assertRaises(ValueError):
            validate(dict(DEFAULTS, rewind="shift+ctrl+q"))
        self.assertTrue(set(DEFAULTS) <= TEXT.keys())

    def test_partial_startup_and_strict_rollback(self):
        live = set()

        def register(n, key):
            if key == Shortcut.parse("alt+z"):
                return False
            live.add(n)
            return True

        reg = Registry(register, live.remove)
        self.assertEqual(reg.sync(validate(DEFAULTS)), ["rewind"])
        self.assertEqual(len(live), len(DEFAULTS) - 1)
        old = live.copy()
        reg.sync(validate(dict(DEFAULTS, quit="ctrl+alt+q")), strict=True)
        self.assertEqual(live, old)
        key = Shortcut.parse("alt+h")
        ident = reg.current[key][0]
        self.assertEqual(reg.action(ident, (key.vk << 16) | 1), "toggle_visible")
        reg.sync({})
        self.assertFalse(live)
        self.assertIsNone(reg.action(ident, (key.vk << 16) | 1))


class ConfigTests(unittest.TestCase):
    def test_roundtrip_and_atomic_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "test.json"
            cfg = Config.load(file, [SCREEN], "zh")
            cfg.save(file)
            self.assertEqual(cfg, Config.load(file, [SCREEN], "en"))
            with patch("os.replace", side_effect=PermissionError), self.assertRaises(PermissionError):
                cfg.save(file)
            self.assertEqual(list(file.parent.iterdir()), [file])
            self.assertEqual(cfg, Config.load(file, [SCREEN], "en"))

    def test_partial_damage(self):
        cfg = Config.decode({"bars": [{}, None], "hotkeys": {"quit": "alt+x"},
                             "normal_alpha": float("nan"), "peek_seconds": True}, [SCREEN], "zh")
        self.assertEqual(cfg, Config.defaults([SCREEN], "zh"))

    def test_migrate_existing_custom_binding(self):
        cfg = Config.decode({"hotkeys": {"rewind": "alt+1", "quit": "ctrl+alt+2",
                                        "toggle_peek": "alt+2"}}, [SCREEN], "en")
        self.assertEqual(str(cfg.hotkeys["rewind"]), "alt+1")
        self.assertEqual(str(cfg.hotkeys["toggle_peek"]), "alt+2")
        self.assertEqual(str(cfg.hotkeys["quit"]), "ctrl+alt+2")
        self.assertEqual(str(cfg.hotkeys["toggle_bar_1"]), "ctrl+alt+1")
        self.assertEqual(str(cfg.hotkeys["toggle_bar_2"]), "ctrl+shift+2")

    def test_removed_shortcut_ignored_when_loading_legacy_config(self):
        cfg = Config.decode({"hotkeys": {"rewind_and_peek": "alt+c", "rewind": "ctrl+alt+z"}},
                            [SCREEN], "en")
        self.assertNotIn("rewind_and_peek", cfg.hotkeys)
        self.assertNotIn(Shortcut.parse("alt+c"), cfg.hotkeys.values())
        self.assertEqual(str(cfg.hotkeys["rewind"]), "ctrl+alt+z")

    def test_legacy_config(self):
        cfg = Config.decode({"hotkeys": {"quit": "ctrl+alt+q"}}, [SCREEN], "en")
        self.assertEqual(str(cfg.hotkeys["quit"]), "ctrl+alt+q")
        self.assertEqual(str(cfg.hotkeys["pin"]), "alt+p")
