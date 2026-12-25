"""Short, user-facing labels shared by the tray and Windows settings dialog."""

TEXT = {
    "toggle_peek": ("切换双条遮挡", "Reveal or cover both"),
    "toggle_visible": ("全部隐藏或恢复", "Hide all or restore"),
    "toggle_bar_1": ("显示或隐藏遮挡条 1", "Show or hide bar 1"),
    "toggle_bar_2": ("显示或隐藏遮挡条 2", "Show or hide bar 2"),
    "toggle_lock": ("锁定并允许鼠标穿透", "Lock and pass clicks through"),
    "quit": ("退出", "Quit"),
    "reset": ("重置两条位置", "Reset both positions"),
    "preferences": ("快捷键设置", "Keyboard shortcuts"),
    "language": ("English", "简体中文"),
    "tip": ("点击输入框后按组合键。使用 Ctrl 或 Alt，也可单独使用 F1 至 F11。",
            "Click a field and press a shortcut. Use Ctrl or Alt, or F1 to F11 alone."),
    "save": ("保存", "Save"),
    "cancel": ("取消", "Cancel"),
    "defaults": ("恢复默认", "Defaults"),
    "invalid": ("请选择不同的快捷键。请用 Ctrl 或 Alt 搭配字母、数字等按键，或使用 F1 至 F11。",
                "Choose distinct shortcuts. Use Ctrl or Alt with a supported key, or F1 to F11."),
    "conflicts": ("下列快捷键不可用，请在设置里更改。", "Unavailable shortcuts. Change them in settings."),
    "first": ("拖动黑条调整位置，拖右下角调整大小。右键单击托盘图标可打开菜单。",
              "Drag a bar to move it or its lower right corner to resize it. Right-click the tray icon for options."),
    "save_failed": ("无法保存设置。请检查本地应用数据目录的写入权限。",
                    "Could not save settings. Check write access to your local app data folder."),
    "already": ("已在运行，请打开系统托盘。", "Already running. Check the system tray."),
    "error": ("程序出现错误，请检查 %LOCALAPPDATA%\\SubtitleMask 下的日志。",
              "An error occurred. Check the log under %LOCALAPPDATA%\\SubtitleMask."),
}


def label(lang: str, key: str, *args) -> str:
    return TEXT[key][0 if lang == "zh" else 1].format(*args)
