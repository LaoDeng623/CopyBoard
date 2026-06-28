# CopyBoard

CopyBoard 是一个 Windows 边缘悬浮复制板。它停靠在屏幕边缘，鼠标移到窄条上会展开面板；点击一个文本块后，对应文本会立刻复制到剪贴板。

Vibe Coding by: Codex. C神无敌了你们知道吗。

首次做类似的项目，不完善之处还请列位诸公指正。

## 功能

- 文本块可命名，方便区分密码、链接、账号名等常用内容。
- 每条文本块都可以单独设置内容是否在卡片中可见。
- 文本内容长期保存在本地，重启电脑后仍然存在。
- 文本内容使用 Windows 当前用户账号加密保存，不上传网络。
- 支持浅色、深色、跟随系统主题，也可以选择预设配色方案。
- 支持选择停靠屏幕，以及停靠左侧或右侧。
- 可拖动标题区域调整位置，松手后会自动吸附到最近屏幕的左/右边缘。

## 项目结构

```text
src/copyboard/__main__.py  程序入口和 smoke test
src/copyboard/app.py       界面、停靠、拖动、主题
src/copyboard/storage.py   本地保存和 Windows 用户加密
src/copyboard/monitors.py  多屏识别和 DPI 处理
build.ps1                  打包脚本
run.ps1                    从源码运行
```

## 直接运行源码

需要 Windows 和 Python 3.10 或更高版本。在项目目录打开 PowerShell，运行：

```powershell
.\run.ps1
```

也可以直接双击：

```text
run_source.bat
```

## 打包成 exe

在项目目录打开 PowerShell，运行：

```powershell
.\build.ps1
```

打包完成后，成品在：

```text
dist\CopyBoard.exe
```

## 快速检查

可以运行内置 smoke test，确认本地加密、保存、更新和删除流程可用：

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m copyboard --smoke-test
```

命令正常结束且没有输出，表示检查通过。

## 使用方法

1. 运行 `CopyBoard.exe` 或源码入口。
2. 屏幕边缘会出现一个很窄的 `COPY` 把手。
3. 鼠标移到把手上，面板会展开。
4. 点击 `+ 新增文本` 后，在面板内输入文本内容，标题可不填。
5. 点击文本卡片任意空白处或文字区域即可复制内容。
6. 每条卡片的 `显示内容/隐藏内容` 可以单独控制是否露出内容。
7. 点击 `设置` 可以切换主题、配色、停靠屏幕和停靠方向。
8. 点击 `固定/取消固定` 可以切换自动收起和固定展开。
9. 点击 `退出` 可以直接退出程序。
10. 拖动 `CopyBoard` 标题区域可以移动到另一块屏幕或另一侧边缘。
11. 拖动面板边框可以调整宽度和高度。
12. 添加文本内容时，可以按`Enter`跳转至标题，按`Shift + Enter`可以正常换行。写标题内容时，可以按`Enter`快速保存。

## 数据保存位置

数据文件默认保存在：

```text
%APPDATA%\CopyBoard\data.json
```

其中标题是明文，文本内容是加密后的内容。加密依赖当前 Windows 用户账号；换到其他 Windows 用户或其他电脑通常无法解密。
