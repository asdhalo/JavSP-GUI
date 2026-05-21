"""
widgets/task_panel.py - 任务控制面板组件

包含开始/停止按钮、进度条、状态标签。
"""

import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *


class TaskPanel(ttk.Frame):
    """
    任务控制面板。
    
    提供开始/停止按钮、进度条和状态标签。
    """
    
    def __init__(self, master, on_start, on_stop, **kwargs):
        """
        初始化任务面板。
        
        Args:
            master: 父窗口
            on_start: 点击"开始"时的回调函数，无参数
            on_stop: 点击"停止"时的回调函数，无参数
            **kwargs: 传递给 ttk.Frame 的其他参数
        """
        super().__init__(master, **kwargs)
        
        self.on_start = on_start
        self.on_stop = on_stop
        
        self._create_widgets()
    
    def _create_widgets(self):
        """创建状态标签、进度条和按钮。"""
        # 创建容器框架
        self.container = ttk.Frame(self)
        self.container.pack(fill=tk.X, expand=True)
        
        # 状态标签 - 设置最小宽度
        self.status_label = ttk.Label(
            self.container,
            text="就绪",
            font=("Microsoft YaHei", 10),
            width=8
        )
        self.status_label.pack(side=tk.LEFT, padx=(0, 10))
        
        # 进度条框架（占据中间空间）
        progress_frame = ttk.Frame(self.container)
        progress_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 15))
        
        # 进度条 - 允许扩展
        self.progressbar = ttk.Progressbar(
            progress_frame,
            mode="indeterminate"
        )
        self.progressbar.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 按钮框架
        button_frame = ttk.Frame(self.container)
        button_frame.pack(side=tk.RIGHT)
        
        # 开始按钮
        self.start_btn = ttk.Button(
            button_frame,
            text="开始",
            command=self.on_start,
            bootstyle=SUCCESS,
            width=8
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # 停止按钮（初始禁用）
        self.stop_btn = ttk.Button(
            button_frame,
            text="停止",
            command=self.on_stop,
            bootstyle=DANGER,
            width=8,
            state=DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT)
    
    def set_running(self, is_running):
        """
        设置运行状态。
        
        Args:
            is_running: True 表示正在运行，False 表示停止
        """
        if is_running:
            # 正在运行
            self.start_btn.config(state=DISABLED)
            self.stop_btn.config(state=NORMAL)
            self.progressbar.start(10)
            self.status_label.config(text="正在刮削...")
        else:
            # 停止
            self.start_btn.config(state=NORMAL)
            self.stop_btn.config(state=DISABLED)
            self.progressbar.stop()
            self.status_label.config(text="就绪")
    
    def set_status(self, status_text):
        """
        设置状态标签文本。
        
        Args:
            status_text: 状态文本
        """
        self.status_label.config(text=status_text)
    
    def set_progress(self, mode="indeterminate"):
        """
        设置进度条模式。
        
        Args:
            mode: "indeterminate" 无限循环动画，或 "determinate" 百分比模式
        """
        if mode == "indeterminate":
            self.progressbar.config(mode="indeterminate")
            self.progressbar.start(10)
        else:
            self.progressbar.stop()
            self.progressbar.config(mode="determinate")
    
    def set_progress_value(self, value):
        """
        设置进度条值（determinate 模式下使用）。
        
        Args:
            value: 0-100 之间的数值
        """
        self.progressbar.config(mode="determinate")
        self.progressbar.step(value)