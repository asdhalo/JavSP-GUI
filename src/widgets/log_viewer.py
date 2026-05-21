"""
widgets/log_viewer.py - 日志显示组件

带颜色高亮的滚动文本区域，支持自动滚动和行数限制。
"""

import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *


class LogViewer(ttk.Frame):
    """
    日志显示组件。
    
    提供带颜色标签的日志文本显示区域，支持自动滚动和行数限制。
    """
    
    def __init__(self, master, max_lines=1000, **kwargs):
        """
        初始化日志查看器。
        
        Args:
            master: 父窗口
            max_lines: 最大保留行数，超过后自动删除旧行
            **kwargs: 传递给 ttk.Frame 的其他参数
        """
        super().__init__(master, **kwargs)
        
        self.max_lines = max_lines
        
        # 创建文本组件和滚动条
        self._create_widgets()
        
        # 配置颜色标签
        self._configure_tags()
    
    def _create_widgets(self):
        """创建文本组件和滚动条。"""
        # 滚动条
        self.scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 文本区域
        self.text = tk.Text(
            self,
            wrap=tk.WORD,
            yscrollcommand=self.scrollbar.set,
            font=("Consolas", 10),
            background="#1e1e1e",
            foreground="#ffffff",
            insertbackground="white",
            relief=tk.FLAT,
            state=tk.DISABLED
        )
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 绑定滚动条
        self.scrollbar.config(command=self.text.yview)
    
    def _configure_tags(self):
        """配置不同日志级别的颜色标签。"""
        # 使用 darkly 主题建议的颜色
        self.text.tag_config("info", foreground="#ffffff")       # 白色
        self.text.tag_config("error", foreground="#f44336")      # 红色
        self.text.tag_config("success", foreground="#4caf50")    # 绿色
        self.text.tag_config("warning", foreground="#ff9800")     # 橙色
        self.text.tag_config("debug", foreground="#9e9e9e")      # 灰色
    
    def append(self, text, level="info"):
        """
        在末尾插入一行日志文本。
        
        Args:
            text: 日志文本内容
            level: 日志级别，可选 "info"/"error"/"success"/"warning"/"debug"
        """
        # 确保 level 有效
        if level not in ("info", "error", "success", "warning", "debug"):
            level = "info"
        
        # 启用文本编辑
        self.text.config(state=tk.NORMAL)
        
        # 插入文本
        self.text.insert(tk.END, text + "\n", level)
        
        # 检查并限制行数
        self._trim_lines()
        
        # 自动滚动到末尾
        self.text.see(tk.END)
        
        # 禁用文本编辑
        self.text.config(state=tk.DISABLED)
    
    def _trim_lines(self):
        """删除超过最大行数的旧行。"""
        count = int(self.text.index('end-1c').split('.')[0])
        if count > self.max_lines:
            lines_to_delete = count - self.max_lines
            self.text.delete("1.0", f"{lines_to_delete}.0")
    
    def clear(self):
        """清空所有日志内容。"""
        self.text.config(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.config(state=tk.DISABLED)
