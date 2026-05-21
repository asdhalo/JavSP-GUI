"""
main.py - JavSP GUI 主窗口

唯一入口，初始化主题、组装各组件、处理跨线程回调、管理全局状态。
"""

import os
import sys
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

# 导入项目模块
try:
    # 当作为包运行时
    from src.runner import JavSPRunner, get_resource_path
    from src.config_manager import ConfigManager
    from src.widgets.folder_selector import FolderSelector
    from src.widgets.log_viewer import LogViewer
    from src.widgets.task_panel import TaskPanel
except ImportError:
    # 当直接运行时
    from runner import JavSPRunner, get_resource_path
    from config_manager import ConfigManager
    from widgets.folder_selector import FolderSelector
    from widgets.log_viewer import LogViewer
    from widgets.task_panel import TaskPanel


class MainWindow:
    """
    主窗口类。
    
    组装所有组件，处理用户交互和线程回调。
    """
    
    def __init__(self, root):
        """
        初始化主窗口。
        
        Args:
            root: ttk.Window 主窗口实例
        """
        self.root = root
        self.current_runner = None
        
        # 初始化配置管理器
        self.config_manager = ConfigManager()
        
        # 加载配置
        config = self.config_manager.load()
        if not config:
            # 首次运行，使用默认配置
            config = self.config_manager.get_default()
            self.config_manager.save(config)
        
        # 初始化界面
        self._setup_window()
        self._create_widgets()
        self._layout_widgets()
        
        # 加载配置到界面
        self._load_config_to_ui(config)
    
    def _setup_window(self):
        """设置窗口属性。"""
        self.root.title("JavSP GUI - AV 元数据刮削器")
        
        # 设置最小窗口大小
        min_width = 800
        min_height = 600
        self.root.minsize(min_width, min_height)
        
        # 初始窗口大小
        window_width = 920
        window_height = 900
        self.root.geometry(f"{window_width}x{window_height}")
        
        # 允许窗口调整大小
        self.root.resizable(True, True)
        
        # 窗口居中显示
        self._center_window(window_width, window_height)
        
        # 尝试加载图标
        self._load_icon()
    
    def _center_window(self, width, height):
        """
        将窗口居中显示在屏幕上。
        
        Args:
            width: 窗口宽度
            height: 窗口高度
        """
        # 获取屏幕尺寸
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # 计算居中位置
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        
        # 设置窗口位置
        self.root.geometry(f"{width}x{height}+{x}+{y}")
    
    def _load_icon(self):
        """加载窗口图标。"""
        icon_path = get_resource_path("assets/icon.png")
        if os.path.exists(icon_path):
            try:
                self.root.iconphoto(True, tk.PhotoImage(file=icon_path))
            except Exception:
                pass  # 图标加载失败不影响程序运行
    
    def _create_widgets(self):
        """创建所有组件。"""
        # 标题
        self.title_label = ttk.Label(
            self.root,
            text="JavSP GUI - AV 元数据刮削器",
            font=("Microsoft YaHei", 16, "bold")
        )
        
        # 文件夹选择器
        self.folder_selector = FolderSelector(
            self.root,
            label_text="影片目录："
        )
        
        # 选项面板
        self.options_frame = ttk.Labelframe(
            self.root,
            text="选项",
            padding=10
        )
        self._create_options()
        
        # 日志显示区
        self.log_viewer = LogViewer(self.root, max_lines=1000)
        
        # 任务控制面板
        self.task_panel = TaskPanel(
            self.root,
            on_start=self.on_start,
            on_stop=self.on_stop
        )
    
    def _create_options(self):
        """创建选项面板中的控件。"""
        # 第一行选项
        row1 = ttk.Frame(self.options_frame)
        row1.pack(fill=tk.X, pady=2)
        
        self.scraper_files_var = tk.BooleanVar(value=True)
        self.scraper_files_cb = ttk.Checkbutton(
            row1,
            text="整理文件",
            variable=self.scraper_files_var
        )
        self.scraper_files_cb.pack(side=tk.LEFT, padx=(0, 15))
        
        self.translate_var = tk.BooleanVar(value=False)
        self.translate_cb = ttk.Checkbutton(
            row1,
            text="翻译",
            variable=self.translate_var
        )
        self.translate_cb.pack(side=tk.LEFT, padx=(0, 15))
        
        # 第二行选项
        row2 = ttk.Frame(self.options_frame)
        row2.pack(fill=tk.X, pady=2)
        
        self.translate_title_var = tk.BooleanVar(value=False)
        self.translate_title_cb = ttk.Checkbutton(
            row2,
            text="翻译标题",
            variable=self.translate_title_var
        )
        self.translate_title_cb.pack(side=tk.LEFT, padx=(0, 15))
        
        self.translate_plot_var = tk.BooleanVar(value=False)
        self.translate_plot_cb = ttk.Checkbutton(
            row2,
            text="翻译剧情",
            variable=self.translate_plot_var
        )
        self.translate_plot_cb.pack(side=tk.LEFT, padx=(0, 15))
        
        self.crop_var = tk.BooleanVar(value=False)
        self.crop_cb = ttk.Checkbutton(
            row2,
            text="裁剪封面",
            variable=self.crop_var
        )
        self.crop_cb.pack(side=tk.LEFT, padx=(0, 15))
    
    def _layout_widgets(self):
        """布局所有组件。"""
        # 标题
        self.title_label.pack(pady=(15, 10), fill=tk.X)
        
        # 文件夹选择器
        self.folder_selector.pack(
            fill=tk.X,
            padx=15,
            pady=(5, 10)
        )
        
        # 选项面板
        self.options_frame.pack(
            fill=tk.X,
            padx=15,
            pady=(5, 10)
        )
        
        # 日志显示区（在任务面板上方）
        self.log_viewer.pack(
            fill=tk.BOTH,
            expand=True,
            padx=15,
            pady=(5, 5)
        )
        
        # 任务控制面板（固定在底部，不压缩）
        self.task_panel.pack(
            fill=tk.X,
            padx=15,
            pady=(5, 15),
            side=tk.BOTTOM
        )
    
    def _load_config_to_ui(self, config):
        """
        将配置加载到界面控件。

        Args:
            config: 配置字典
        """
        summarizer = config.get("summarizer", {})
        translator = config.get("translator", {})

        self.scraper_files_var.set(summarizer.get("move_files", True))
        self.translate_var.set(translator.get("engine") is not None)
        self.translate_title_var.set(translator.get("fields", {}).get("title", True))
        self.translate_plot_var.set(translator.get("fields", {}).get("plot", True))

        crop_engine = summarizer.get("cover", {}).get("crop", {}).get("engine")
        self.crop_var.set(crop_engine is not None)

    def _get_ui_config(self, config):
        """
        从界面控件获取配置。

        Args:
            config: 现有配置字典

        Returns:
            dict: 配置字典
        """
        translator_engine = "google" if self.translate_var.get() else None

        config.setdefault("scanner", {})["manual"] = False
        config.setdefault("summarizer", {})["move_files"] = self.scraper_files_var.get()
        translator = config.setdefault("translator", {})
        translator["engine"] = translator_engine
        translator.setdefault("fields", {})["title"] = self.translate_title_var.get()
        translator["fields"]["plot"] = self.translate_plot_var.get()

        cover = config.setdefault("summarizer", {}).setdefault("cover", {})
        crop = cover.setdefault("crop", {})
        if self.crop_var.get():
            crop["engine"] = {"name": "slimeface"}
        else:
            crop["engine"] = None

        return config
    
    def on_start(self):
        """开始任务的回调函数。"""
        # 获取影片目录
        target_dir = self.folder_selector.get()
        
        # 验证目录
        if not target_dir:
            messagebox.showerror("错误", "请选择影片目录！")
            return
        
        if not os.path.isdir(target_dir):
            messagebox.showerror("错误", "选择的路径不是有效的目录！")
            return
        
        # 保存当前配置
        try:
            existing_config = self.config_manager.load()
            if not existing_config:
                existing_config = self.config_manager.get_default()
            config_data = self._get_ui_config(existing_config)
            self.config_manager.save(config_data)
        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败：{str(e)}")
            return
        
        # 清空日志
        self.log_viewer.clear()
        self.log_viewer.append("=" * 50, "info")
        self.log_viewer.append("开始 JavSP 刮削任务", "info")
        self.log_viewer.append(f"影片目录：{target_dir}", "info")
        self.log_viewer.append("=" * 50, "info")
        
        # 创建并启动运行器
        runner = JavSPRunner(
            log_callback=self.on_log,
            status_callback=self.on_status
        )
        runner.run_task(target_dir, self.config_manager.get_generated_config_path(), extra_args=[])
        runner.start()
        
        # 保存引用
        self.current_runner = runner
        
        # 更新界面状态
        self.task_panel.set_running(True)
    
    def on_stop(self):
        """停止任务的回调函数。"""
        if self.current_runner and self.current_runner.is_alive():
            self.log_viewer.append("正在停止任务...", "warning")
            self.current_runner.stop_task()
    
    def on_log(self, line, level):
        """
        日志回调函数（线程安全）。
        
        Args:
            line: 日志文本
            level: 日志级别
        """
        self.root.after(0, lambda: self.log_viewer.append(line, level))
    
    def on_status(self, status):
        """
        状态回调函数（线程安全）。
        
        Args:
            status: 状态字符串
        """
        def update_status():
            self.task_panel.set_running(False)
            
            if status == "finished":
                self.log_viewer.append("=" * 50, "info")
                self.log_viewer.append("任务执行完成！", "success")
                self.log_viewer.append("=" * 50, "info")
                self.task_panel.set_status("已完成")
            elif status == "error":
                self.log_viewer.append("=" * 50, "info")
                self.log_viewer.append("任务执行出错！", "error")
                self.log_viewer.append("=" * 50, "info")
                self.task_panel.set_status("出错")
            elif status == "stopped":
                self.log_viewer.append("=" * 50, "info")
                self.log_viewer.append("任务已停止", "warning")
                self.log_viewer.append("=" * 50, "info")
                self.task_panel.set_status("已停止")
        
        self.root.after(0, update_status)


def main():
    """程序入口函数。"""
    # 创建主窗口
    app = ttk.Window(themename="darkly")
    
    # 创建主窗口实例
    MainWindow(app)
    
    # 启动主循环
    app.mainloop()


if __name__ == "__main__":
    main()
