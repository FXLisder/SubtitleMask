# SubtitleMask · 字幕遮挡

[**下载 Windows 免安装版 ↓**](https://github.com/FXLisder/SubtitleMask/releases/latest/download/SubtitleMask.exe)　[版本与校验文件](https://github.com/FXLisder/SubtitleMask/releases/latest)　[English](README.en.md)

练听力时，先听一句，再决定要不要看字幕。把两条黑色遮挡条分别拖到双语字幕上，按住鼠标右键就能单独查看其中一行。内嵌在画面里的字幕也能遮住。

![遮住双语字幕，按住右键只看一行，或切换显示两行的示意图](docs/guide.svg)

## 第一次使用

1. 在 **Windows 10 1703 及以上版本或 Windows 11（x64）** 下载上面的 **SubtitleMask.exe**，放在任意个人文件夹，双击运行。无需安装 Python 或管理员权限。
2. 打开视频。拖动黑条移动，拖右下角的小横线调整大小。只用一条时，按 **Alt + 1** 或 **Alt + 2** 隐藏另一条，位置不会改变。
3. 按 **Alt + L** 锁定。此时点击黑条会穿透到播放器。按 **Alt + X** 看字幕，再按一次重新遮住。
4. 想重听时，使用播放器自带的回退功能。

找不到黑条时，展开任务栏右侧的隐藏图标，点击 SubtitleMask 图标，选择 **重置两条位置**。英文系统可在同一菜单切换为简体中文。

## 操作速查

| 操作 | 效果 |
| --- | --- |
| 按住某条上的鼠标右键 | 临时看这一行，松开恢复。锁定时请先解锁 |
| Alt + X | 持续显示两行或恢复遮挡 |
| Alt + 1 | 显示或隐藏遮挡条 1（初始为上方） |
| Alt + 2 | 显示或隐藏遮挡条 2（初始为下方） |
| Alt + H | 全部隐藏或恢复上次显示的遮挡条。全部隐藏时暂停查看快捷键 |
| Alt + L | 锁定或解锁。锁定时鼠标可以穿透 |
| Ctrl + Shift + Q | 保存配置并退出。也可以从托盘退出 |

## 常见问题

**快捷键冲突？** 在托盘打开“快捷键设置”，点击对应输入框，按新组合并保存。设置期间暂停本程序的全局快捷键。启动时若某个组合已被占用，其余可用组合仍能使用。避免选择常用打字或复制快捷键。

**全屏时不显示？** 部分独占全屏应用可能覆盖置顶窗口。请使用浏览器全屏或无边框窗口模式。

**系统提示发布者未知？** 目前提供未签名的程序。请从本仓库的 Releases 下载。可在文件所在目录用 PowerShell 执行 `Get-FileHash .\SubtitleMask.exe -Algorithm SHA256`，与同一版本的 SHA256SUMS.txt 核对。不一致时请勿运行。

## 隐私和卸载

程序在本机运行，无需账号，不联网、不截屏、不录音。它只注册指定的遮挡控制快捷键，不向播放器发送模拟按键。遮挡只是视觉辅助，不能用于隐私打码或保证录屏隐藏字幕。

位置、语言和快捷键保存在 `%LOCALAPPDATA%\SubtitleMask\config.json`。退出后删除 EXE 即可卸载。如需清除设置和日志，再删除该目录。更新时退出旧版并替换 EXE。

## 开发与贡献

使用 Windows x64 和 Python 3.12，克隆仓库后在根目录运行以下命令。源码运行只依赖标准库。

```powershell
py -3.12 -m subtitle_mask
py -3.12 -m unittest discover -s tests -v
py -3.12 -m subtitle_mask --self-test
```

双击 **build.cmd** 会创建独立环境、安装打包工具、运行测试并生成 `dist/SubtitleMask.exe` 和校验文件。[贡献与手动测试](CONTRIBUTING.md) · [变更记录](CHANGELOG.md) · [安全说明](SECURITY.md) · [MIT 许可证](LICENSE)
