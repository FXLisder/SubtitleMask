# SubtitleMask

[**Download the portable Windows app**](https://github.com/FXLisder/SubtitleMask/releases/latest/download/SubtitleMask.exe) · [Releases and checksums](https://github.com/FXLisder/SubtitleMask/releases/latest) · [简体中文](README.md)

Practice listening before reading. Cover two subtitle lines independently, even when captions are baked into a video. Reveal a single line or toggle both lines.

![Two covered lines, one line revealed, both lines revealed](docs/guide.svg)

## Start in a minute

1. Download **SubtitleMask.exe** on Windows 10 version 1703 or later or Windows 11, x64. Double-click it. No installer, Python or elevated privileges required.
2. Drag the black bars over your subtitles. Resize from the lower right. Press **Alt + 1** or **Alt + 2** to hide the corresponding bar without moving it.
3. Hold the right mouse button on an unlocked bar to peek. **Alt + L** locks the bars and lets clicks reach the player.
4. Use your player’s own rewind controls when needed.

Click the tray icon to change shortcuts, switch languages, reset positions or quit.

| Shortcut | Action |
| --- | --- |
| Alt + X | Toggle persistent reveal |
| Alt + 1 | Hide or show bar 1 (initially upper) |
| Alt + 2 | Hide or show bar 2 (initially lower) |
| Alt + H | Hide all or restore the previous visible bars. When all are hidden, the reveal shortcut pauses |
| Alt + L | Toggle lock and click-through |
| Ctrl + Shift + Q | Save and exit |

## Troubleshooting and privacy

Hide the bars when switching tasks. Use borderless mode if exclusive full screen covers the bars. Change conflicting shortcuts via the tray. Shortcuts pause while the settings window is open.

The app runs offline. It registers specific hotkeys, never injects keystrokes into other apps, and never captures audio or screen content. These bars are a learning aid and cannot guarantee redaction in recordings. Settings and logs live in `%LOCALAPPDATA%\SubtitleMask`. Quit and delete the EXE to uninstall. Delete the settings folder to reset all preferences.

Binaries are unsigned. Compare `Get-FileHash .\SubtitleMask.exe -Algorithm SHA256` against SHA256SUMS.txt from the same release.

## Development

Use 64-bit Python 3.12 on Windows. Run `py -3.12 -m subtitle_mask` from the repository root. Double-click **build.cmd** for an isolated build, automated tests and a standalone EXE in **dist**.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE)
