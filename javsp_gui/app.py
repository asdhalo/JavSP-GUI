"""
JavSP GUI 应用程序主类
"""

import sys
import ctypes
import logging
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%H:%M:%S'
)

logger = logging.getLogger(__name__)

# 全局应用实例引用
_app_instance = None


def get_app_instance():
    """获取全局应用实例"""
    return _app_instance


def enable_high_dpi():
    """
    启用 Windows 高 DPI 支持

    DPI Awareness 级别:
    - 0: Unaware（模糊）
    - 1: System Aware（部分清晰）
    - 2: Per-Monitor Aware（完全清晰，推荐）
    """
    if sys.platform != 'win32':
        return

    try:
        # Windows 10 1703+ 支持
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # Per-monitor v2
    except AttributeError:
        try:
            # Windows 8.1+ 支持
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # System aware
        except AttributeError:
            # Windows Vista+ 支持
            ctypes.windll.user32.SetProcessDPIAware()  # Basic awareness


class JavSpApp(ttk.Window):
    """JavSP GUI 应用程序主类"""

    def __init__(self):
        global _app_instance
        _app_instance = self

        # 启用高 DPI 支持（Windows）
        enable_high_dpi()

        super().__init__(
            themename="flatly",  # 默认主题
            title="JavSP - AV 元数据刮削器",
            size=(1200, 800),
            minsize=(800, 600)
        )

        # 初始化控制器
        from javsp_gui.controllers.main_controller import MainController
        self.controller = MainController(self)

        # 构建 UI
        self._build_ui()

        # 绑定关闭事件
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        logger.info("JavSP GUI 应用程序启动")

    def _build_ui(self):
        """构建主界面"""
        # 由 MainController 协调各子视图的创建
        self.controller.setup_views()

    def on_closing(self):
        """窗口关闭时的清理工作"""
        logger.info("应用程序关闭")
        # 停止后台任务
        self.controller.stop_all_tasks()
        self.destroy()

    def run(self):
        """启动应用"""
        logger.info("进入主事件循环")
        self.mainloop()
