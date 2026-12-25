# Contributing

Run the standard library suite on Python 3.12 with `python -m unittest discover -s tests -v`. Tests exercise geometry, shortcut conversion, registration rollback, configuration and focus changes. Keep these tests independent of the Windows desktop.

Windows contributors should run `python -m subtitle_mask --self-test` and **build.cmd**. The smoke test creates native windows, briefly shows and independently hides both non-activating overlays, reads the shortcut controls and checks click-through styles without registering shortcuts, writing preferences or sending input.

## Manual checks before recommending a build

- Start twice and check that only one tray icon remains.
- Move and resize both bars independently. Switch monitors at different scaling factors, disconnect the second display and restart.
- Test hold-to-reveal, timed reveal, lock, individual visibility, hide all, restoration and reset. Check clicks reach a paused player when locked.
- Try full-screen and pinned playback. Switch focus while holding Alt. Confirm that the other window receives no Left key.
- Try an unavailable shortcut and a duplicate. Cancel, then save a different combination and relaunch.
- Check both interface languages and exit via the tray.

## Code map

- **model.py** handles geometry, reveal state and focus policy.
- **keys.py** validates bindings and tracks native registrations.
- **config.py** stores per-user settings with atomic replacement.
- **app.py** owns windows, timers, the tray and its single message loop.
- **win32.py** contains Windows API signatures and input helpers.

## Maintainer releases

Update the version in subtitle_mask/__init__.py, CHANGELOG.md and docs/release.md. A main-branch commit starting with `Release v` or a manual Windows workflow run on main publishes the tested artifact in the upstream repository. Existing releases are never replaced. Ordinary pushes and pull requests only build and test.
