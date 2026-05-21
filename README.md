# JavSP-GUI

为命令行工具 **JavSP**（AV 元数据刮削器）开发的 Windows 图形界面外壳。

## 功能特性

- 简洁易用的图形界面，现代化深色主题
- 文件夹选择器，直观选择影片目录
- 实时日志显示（带颜色高亮：成功/错误/警告/信息）
- 常用选项配置：整理文件、翻译标题/剧情、裁剪封面
- 任务控制：开始 / 停止
- 自动处理中文路径编码问题（Windows 中文系统）
- 兼容 JavSP 完整配置（代理、刮削源等）

## 环境要求

- Windows 7+
- Python 3.10+（仅开发时需要）

## 快速开始

### 从源码运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行
python run.py
```

### 使用便携版（无需 Python）

下载 `dist/JavSP-GUI/` 文件夹，直接运行 `JavSP-GUI.exe` 即可。

## 使用说明

1. **选择影片目录** — 点击"浏览..."选择包含影片文件的文件夹（支持含中文的路径）
2. **配置选项** — 根据需要勾选：
   - **整理文件**：将刮削后的影片按规则整理到 `#整理完成/` 目录
   - **翻译**：启用 Google 翻译（标题/剧情）
   - **裁剪封面**：自动裁剪封面图片
3. **开始刮削** — 点击"开始"按钮启动任务
4. **查看日志** — 实时查看刮削进度和结果
5. **停止任务** — 如需中断，点击"停止"按钮

## 配置说明

- **JavSP 完整配置**：`tools/config.yml` — 包含代理、刮削源等完整设置，GUI 只读不写
- **GUI 生成配置**：运行后自动生成 `javsp_gui_config.yml` — 仅包含 GUI 中修改的选项（整理文件、翻译、裁剪），与 JavSP 完整配置合并后传入 JavSP

如需配置代理或刮削源，编辑 `tools/config.yml` 中的 `network` 和 `crawler` 部分。

## 构建发行版

```bash
# 安装 PyInstaller
pip install pyinstaller

# 构建
pyinstaller --clean --name JavSP-GUI ^
    --add-data "assets;assets" ^
    --add-data "tools;tools" ^
    --hidden-import yaml ^
    --hidden-import ttkbootstrap ^
    --hidden-import tkinter.filedialog ^
    --hidden-import tkinter.messagebox ^
    --exclude-module matplotlib ^
    --exclude-module numpy ^
    --exclude-module pandas ^
    --exclude-module scipy ^
    --exclude-module cv2 ^
    --exclude-module IPython ^
    --exclude-module jupyter ^
    --exclude-module qtpy ^
    --exclude-module PyQt5 ^
    --exclude-module PySide6 ^
    --windowed ^
    --noconfirm ^
    src/main.py
```

输出在 `dist/JavSP-GUI/` 目录下。

## 项目结构

```
javsp-gui/
├── src/                       # 源代码
│   ├── main.py                # 主窗口，GUI 组件组装
│   ├── runner.py              # JavSP 子进程封装（核心引擎）
│   ├── config_manager.py      # 配置读写与界面映射
│   └── widgets/               # GUI 组件
│       ├── folder_selector.py # 文件夹选择器
│       ├── log_viewer.py      # 日志显示（颜色标签）
│       └── task_panel.py      # 控制按钮 + 进度条
├── assets/                    # 资源文件
├── tools/                     # JavSP 可执行文件与配置
│   ├── javsp.exe              # JavSP 主程序
│   └── config.yml             # JavSP 完整配置（代理、刮削源等）
├── tests/                     # 测试
├── run.py                     # 启动脚本
├── requirements.txt           # Python 依赖
└── README.md                  # 本文件
```

## 注意事项

- JavSP 运行在独立线程中，不会阻塞 GUI
- 如果影片路径包含中文，程序会自动创建 Windows junction 以避免编码问题
- 日志输出使用系统默认编码显示，中文正常
- `tools/config.yml` 不会被 GUI 修改，请放心编辑代理和刮削源设置
