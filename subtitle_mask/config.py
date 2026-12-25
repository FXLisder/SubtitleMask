"""Read a small, versioned configuration from per-user storage."""

from __future__ import annotations

import json
import logging
import math
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .keys import BAR_ACTIONS, DEFAULTS, Shortcut, validate
from .model import Rect, default_bars


def data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")
    return Path(base) / "SubtitleMask"


@dataclass
class Config:
    bars: list[Rect]
    hotkeys: dict[str, Shortcut]
    language: str
    normal_alpha: float = 1.0
    peek_seconds: int = 3

    @classmethod
    def defaults(cls, screens: list[Rect], language: str) -> Config:
        return cls(default_bars(screens[0]), validate(DEFAULTS), language)

    @classmethod
    def decode(cls, raw: dict, screens: list[Rect], language: str) -> Config:
        if not isinstance(raw, dict):
            raise ValueError("expected a JSON object")
        result = cls.defaults(screens, language)
        if raw.get("language") in ("zh", "en"):
            result.language = raw["language"]
        bars = raw.get("bars")
        if isinstance(bars, list) and len(bars) == 2:
            for i, bar in enumerate(bars):
                if not isinstance(bar, dict):
                    continue
                values = [bar.get(k) for k in ("x", "y", "w", "h")]
                if all(type(n) is int and abs(n) <= 1_000_000 for n in values):
                    result.bars[i] = Rect(*values).fit(screens)
        keys = raw.get("hotkeys", {})
        if isinstance(keys, dict):
            # Merge new actions into older configs without displacing existing shortcuts.
            merged = {key: keys.get(key, default) for key, default in DEFAULTS.items()}
            try:
                used = {Shortcut.parse(merged[k]) for k in DEFAULTS
                        if k not in BAR_ACTIONS or k in keys}
                for action, index in BAR_ACTIONS.items():
                    if action not in keys:
                        number = index + 1
                        for candidate in (f"alt+{number}", f"ctrl+alt+{number}",
                                          f"ctrl+shift+{number}",
                                          *(f"ctrl+alt+f{i}" for i in range(1, 12))):
                            parsed = Shortcut.parse(candidate)
                            if parsed not in used:
                                merged[action] = candidate
                                used.add(parsed)
                                break
                result.hotkeys = validate(merged)
            except ValueError:
                logging.warning("Invalid shortcut configuration. Restored defaults.")
        alpha = raw.get("normal_alpha")
        if type(alpha) in (float, int) and 0.2 <= alpha <= 1.0 and math.isfinite(alpha):
            result.normal_alpha = float(alpha)
        seconds = raw.get("peek_seconds")
        if type(seconds) is int and 1 <= seconds <= 30:
            result.peek_seconds = seconds
        return result

    @classmethod
    def load(cls, path: Path, screens: list[Rect], language: str) -> Config:
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return cls.decode(data, screens, language)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, RecursionError):
            logging.warning("Cannot read configuration. Restored defaults.", exc_info=True)
        return cls.defaults(screens, language)

    def save(self, path: Path) -> None:
        payload = {
            "version": 3,
            "bars": [asdict(bar) for bar in self.bars],
            "hotkeys": {key: str(value) for key, value in self.hotkeys.items()},
            "language": self.language,
            "normal_alpha": self.normal_alpha,
            "peek_seconds": self.peek_seconds,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            dir=path.parent, prefix=".config-", mode="w", encoding="utf-8", delete=False
        ) as f:
            tmp = Path(f.name)
            try:
                json.dump(payload, f, indent=2, ensure_ascii=False)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())
            except BaseException:
                f.close()
                tmp.unlink(missing_ok=True)
                raise
        try:
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
