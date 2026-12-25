"""Convert shortcuts to/from Win32 controls and manage individual registrations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

ALT, CTRL, SHIFT = 1, 2, 4  # MOD_* bits used by RegisterHotKey
MODS = {"ctrl": CTRL, "alt": ALT, "shift": SHIFT}
KEYS = {key: ord(key.upper()) for key in "abcdefghijklmnopqrstuvwxyz0123456789"}
KEYS.update({f"f{n}": 0x6F + n for n in range(1, 12)})  # F12 is reserved.
KEYS.update({
    "space": 0x20, "pageup": 0x21, "pagedown": 0x22, "end": 0x23,
    "home": 0x24, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "insert": 0x2D, "delete": 0x2E, "backspace": 0x08,
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF,
    chr(96): 0xC0, "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
})
NAMES = {value: name for name, value in KEYS.items()}
DEFAULTS = {
    "rewind": "alt+z", "rewind_and_peek": "alt+c", "toggle_peek": "alt+x",
    "toggle_visible": "alt+h", "toggle_lock": "alt+l", "pin": "alt+p",
    "toggle_bar_1": "alt+1", "toggle_bar_2": "alt+2",
    "quit": "ctrl+shift+q",
}
BAR_ACTIONS = {"toggle_bar_1": 0, "toggle_bar_2": 1}
KEEP_HIDDEN = {"toggle_visible", "toggle_lock", "quit"} | BAR_ACTIONS.keys()


@dataclass(frozen=True)
class Shortcut:
    mods: int
    vk: int

    def __post_init__(self) -> None:
        if self.mods & ~7 or self.vk not in NAMES:
            raise ValueError("unsupported key")
        if not self.mods & (CTRL | ALT) and not 0x70 <= self.vk <= 0x7A:
            raise ValueError("missing Alt or Ctrl")

    def __str__(self) -> str:
        parts = [name for name, flag in MODS.items() if self.mods & flag]
        return "+".join(parts + [NAMES[self.vk]])

    @classmethod
    def parse(cls, text: str) -> Shortcut:
        if not isinstance(text, str):
            raise ValueError("expected a string")
        *parts, key = [part.strip().lower() for part in text.split("+")]
        if key not in KEYS or len(set(parts)) != len(parts) or set(parts) - MODS.keys():
            raise ValueError("invalid shortcut")
        return cls(sum(MODS[p] for p in parts), KEYS[key])

    @property
    def packed(self) -> int:
        # The common control swaps the Alt and Shift bits and has an extended bit.
        flags = (self.mods & CTRL) | ((self.mods & ALT) << 2) | ((self.mods & SHIFT) >> 2)
        if 0x21 <= self.vk <= 0x2E:
            flags |= 8
        return self.vk | flags << 8

    @classmethod
    def unpack(cls, word: int) -> Shortcut:
        flags = word >> 8
        mods = (flags & 2) | ((flags & 1) << 2) | ((flags & 4) >> 2)
        return cls(mods, word & 0xFF)


def validate(mapping: dict) -> dict[str, Shortcut]:
    if not isinstance(mapping, dict) or set(mapping) != DEFAULTS.keys():
        raise ValueError("invalid action set")
    result = {name: Shortcut.parse(mapping[name]) for name in DEFAULTS}
    if len(set(result.values())) != len(result):
        raise ValueError("duplicate shortcuts")
    return result


class Registry:
    """Unchanged shortcuts stay registered. Reused combinations can swap actions."""

    def __init__(self, register: Callable, unregister: Callable):
        self.register = register
        self.unregister = unregister
        self.current: dict[Shortcut, tuple[int, str]] = {}
        self.next_id = 0

    def _allocate(self) -> int:
        self.next_id = self.next_id % 0xBFFF + 1
        return self.next_id

    def sync(self, wanted: dict[str, Shortcut], *, strict: bool = False) -> list[str]:
        """A strict update rolls back additions, leaving the previous map intact."""
        if len(set(wanted.values())) != len(wanted):
            raise ValueError("duplicate shortcuts")
        staged = {}
        failures = []
        for name, key in wanted.items():
            if key in self.current:
                number = self.current[key][0]
            else:
                number = self._allocate()
                if not self.register(number, key):
                    failures.append(name)
                    continue
            staged[key] = (number, name)
        if strict and failures:
            for key in staged.keys() - self.current.keys():
                self.unregister(staged[key][0])
            return failures
        for key in self.current.keys() - staged.keys():
            self.unregister(self.current[key][0])
        self.current = staged
        return failures

    def action(self, number: int, data: int) -> str | None:
        for key, (code, name) in self.current.items():
            if code == number and data == (key.vk << 16 | key.mods):
                return name
        return None
