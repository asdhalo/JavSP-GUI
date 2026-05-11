# JavSP GUI

JavSP (Jav Scraper Package) 的图形用户界面版本，基于 Tkinter + ttkbootstrap 构建。

## 功能特性

- 🎬 自动扫描目录中的影片文件
- 🔍 智能识别番号（DVD ID）
- 🌐 多站点元数据刮削（JavDB, JavBus, JavLibrary 等）
- 📊 实时进度监控和日志显示
- 🎨 现代化 UI，支持浅色/深色主题
- 📦 轻量级打包（Nuitka 编译后约 15-25MB）

## 快速开始

### 环境要求

- Python 3.10 - 3.12
- Windows 10/11（推荐），macOS/Linux（可选支持）

### 安装步骤

1. **克隆或下载项目**
   ```bash
   cd javsp-ui
   ```

2. **创建虚拟环境**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # source .venv/bin/activate  # macOS/Linux
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

4. **运行程序**
   ```bash
   python main.py
   ```

## 打包发布

### 使用 Nuitka（推荐）

```bash
# 安装 Nuitka
pip install nuitka ordered-set zstandard

# 执行打包
python nuitka_build.py

# 输出位置: build/nuitka_output/JavSP-GUI.exe
```

### 使用 PyInstaller（备选）

```bash
# 安装 PyInstaller
pip install pyinstaller

# 执行打包
pyinstaller --onefile --windowed --name=JavSP-GUI main.py

# 输出位置: dist/JavSP-GUI.exe
```

## 项目结构

```
javsp-ui/
├── main.py                  # 程序入口点
├── requirements.txt         # 依赖清单
├── config.yml.example       # 配置文件示例
├── nuitka_build.py          # Nuitka 打包脚本
│
├── javsp_gui/               # GUI 主包
│   ├── app.py               # 应用程序主类
│   ├── views/               # 视图层
│   │   ├── main_window.py   # 主窗口
│   │   └── toolbar.py       # 工具栏
│   ├── controllers/         # 控制器层
│   │   └── main_controller.py
│   ├── models/              # 模型层
│   │   └── movie_model.py
│   ├── services/            # 业务逻辑层
│   │   └── javsp_engine.py
│   └── utils/               # 工具函数
│       ├── async_helper.py
│       ├── thread_pool.py
│       └── event_bus.py
│
└── build/                   # 构建输出
```

## 技术栈

- **GUI 框架**: Tkinter + ttkbootstrap 1.14+
- **图像处理**: Pillow 11.x
- **异步编程**: threading + asyncio
- **打包工具**: Nuitka 2.6+ / PyInstaller 6.x
- **架构模式**: MVC + Service Layer

## 开发文档

详细的技术文档请参考：`JAVSP_GUI_DEVELOPMENT_GUIDE_v2.md`

## 许可证

本项目遵循原 JavSP 项目的许可证。

## 贡献

欢迎提交 Issue 和 Pull Request！
