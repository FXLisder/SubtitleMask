"""Platform-independent overlay geometry, reveal state and rewind policy."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    @property
    def right(self) -> int:
        return self.x + self.w

    @property
    def bottom(self) -> int:
        return self.y + self.h

    def drag(self, dx: int, dy: int, resize: bool) -> Rect:
        """Use the rectangle at button-down, so moving and resizing never mix."""
        if resize:
            return Rect(self.x, self.y, max(80, self.w + dx), max(24, self.h + dy))
        return Rect(self.x + dx, self.y + dy, self.w, self.h)

    def fit(self, screens: list[Rect]) -> Rect:
        """Keep the grip on a real display, including non-rectangular layouts."""
        def score(screen: Rect) -> tuple[int, int]:
            w = min(self.right, screen.right) - max(self.x, screen.x)
            h = min(self.bottom, screen.bottom) - max(self.y, screen.y)
            area = max(0, w) * max(0, h)
            distance = min(0, w) ** 2 + min(0, h) ** 2
            return area, -distance

        screen = max(screens, key=score)
        w = min(screen.w, max(80, self.w))
        h = min(screen.h, max(24, self.h))
        x = max(screen.x, min(self.x, screen.right - w))
        y = max(screen.y, min(self.y, screen.bottom - h))
        return Rect(x, y, w, h)

    def covers(self, screen: Rect) -> bool:
        return (self.x <= screen.x and self.y <= screen.y
                and self.right >= screen.right and self.bottom >= screen.bottom)


def default_bars(screen: Rect) -> list[Rect]:
    width = max(80, round(screen.w * 0.60))
    height = max(24, round(screen.h * 0.055))
    x = screen.x + (screen.w - width) // 2
    y = screen.bottom - round(screen.h * 0.06) - height
    return [Rect(x, top, width, height).fit([screen]) for top in (y - height - 5, y)]


@dataclass
class Overlay:
    enabled: set[int] = field(default_factory=lambda: {0, 1})
    restore: set[int] = field(default_factory=lambda: {0, 1})
    locked: bool = False
    manual: bool = False
    held: set[int] = field(default_factory=set)
    until: float = 0.0

    @property
    def visible(self) -> bool:
        return bool(self.enabled)

    def is_visible(self, index: int) -> bool:
        return index in self.enabled

    def toggle_bar(self, index: int) -> None:
        if index in self.enabled:
            self.enabled.remove(index)
        else:
            self.enabled.add(index)
        self.held.discard(index)
        self.restore = {0, 1}
        if not self.visible:
            self.manual = False
            self.held.clear()
            self.until = 0.0

    def reveal(self, now: float, seconds: int) -> None:
        self.until = now + seconds

    def is_clear(self, index: int, now: float) -> bool:
        return self.is_visible(index) and (self.manual or index in self.held or now < self.until)

    def toggle_visible(self) -> None:
        if self.visible:
            self.restore = self.enabled.copy()
            self.enabled.clear()
        else:
            self.enabled = self.restore.copy()
        self.manual = False
        self.held.clear()
        self.until = 0.0

    def toggle_lock(self) -> None:
        self.locked = not self.locked
        self.held.clear()


@dataclass(frozen=True)
class Focus:
    hwnd: int
    pid: int
    child: int
    fullscreen: bool

    @property
    def window(self) -> tuple[int, int]:
        return self.hwnd, self.pid


@dataclass
class Rewind:
    """Queue one Left press until physical modifiers are up. Never steal focus."""
    pinned: tuple[int, int] | None = None
    pending: Focus | None = None
    deadline: float = 0.0
    peek: bool = False

    def pin(self, target: Focus) -> None:
        self.cancel()
        self.pinned = None if self.pinned == target.window else target.window

    def cancel(self) -> None:
        self.pending = None

    def start(self, target: Focus | None, now: float, peek: bool) -> bool:
        self.cancel()
        if target is None:
            return False
        if self.pinned is None:
            if not target.fullscreen:
                return False
        elif self.pinned != target.window:
            return False
        self.pending = target
        self.deadline = now + 1.5
        self.peek = peek
        return True

    def ready(self, target: Focus | None, now: float, modifiers_down: bool) -> bool:
        if self.pending is None or now >= self.deadline or target != self.pending:
            self.cancel()
            return False
        if modifiers_down:
            return False
        self.cancel()
        return True
