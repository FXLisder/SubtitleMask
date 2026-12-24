"""Command-line and frozen application entry point."""

import argparse
import ctypes
import logging
import sys
from logging.handlers import RotatingFileHandler

from . import __version__
from .config import data_dir
from .strings import label


def main():
    parser = argparse.ArgumentParser(prog="SubtitleMask")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--self-test", action="store_true", help="Check Windows UI without sending keys")
    args = parser.parse_args()
    if sys.platform != "win32" or sys.maxsize <= 2**32:
        parser.error("SubtitleMask requires 64-bit Windows and 64-bit Python.")
    mutex = None
    lang = "en"
    try:
        if not args.self_test:
            folder = data_dir()
            folder.mkdir(parents=True, exist_ok=True)
            logging.basicConfig(handlers=[RotatingFileHandler(
                folder / "app.log", maxBytes=256_000, backupCount=1, encoding="utf-8"
            )], format="%(asctime)s %(levelname)s %(message)s")
        from . import win32 as api
        from .app import App

        api.prepare()
        lang = "zh" if api.kernel.GetUserDefaultUILanguage() & 1023 == 4 else "en"
        if not args.self_test:
            mutex = api.check(api.kernel.CreateMutexW(None, False, r"Local\SubtitleMask.3"))
            if ctypes.get_last_error() == 183:
                api.user.MessageBoxW(None, label(lang, "already"), "SubtitleMask", 64)
                return 0
        App(smoke=args.self_test).run()
        return 0
    except Exception:
        logging.exception("Startup or runtime failure")
        if not args.self_test:
            ctypes.windll.user32.MessageBoxW(None, label(lang, "error"), "SubtitleMask", 16)
        return 1
    finally:
        if mutex:
            api.kernel.CloseHandle(mutex)


if __name__ == "__main__":
    sys.exit(main())
