"""
widgets/folder_selector.py - 文件夹选择器组件

横向排列的标签 + 输入框 + 浏览按钮。
"""

import tkinter as tk
import ttkbootstrap as ttk
from tkinter import filedialog
from ttkbootstrap.constants import *


class FolderSelector(ttk.Frame):
    """
    文件夹选择器组件。
    
    提供标签、输入框和浏览按钮，用于选择影片目录。
    """
    
    def __init__(self, master, label_text="影片目录", **kwargs):
        """
        初始化文件夹选择器。
        
        Args:
            master: 父窗口
            label_text: 标签文本
            **kwargs: 传递给 ttk.Frame 的其他参数
        """
        super().__init__(master, **kwargs)
        
        self._create_widgets(label_text)
    
    def _create_widgets(self, label_text):
        """创建标签、输入框和浏览按钮。"""
        # 标签
        self.label = ttk.Label(self, text=label_text)
        self.label.pack(side=tk.LEFT, padx=(0, 5))
        
        # 输入框 - 设置最小宽度并允许扩展
        self.entry = ttk.Entry(self, width=40)
        self.entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 浏览按钮
        self.browse_btn = ttk.Button(
            self,
            text="浏览...",
            command=self.ask_folder,
            bootstyle=PRIMARY
        )
        self.browse_btn.pack(side=tk.LEFT, padx=5)
    
    def get(self):
        """
        获取当前输入的路径。
        
        Returns:
            str: 当前 Entry 中的路径字符串
        """
        return self.entry.get().strip()
    
    def set(self, path):
        """
        设置输入框内容。
        
        Args:
            path: 要设置的路径字符串
        """
        if path:
            self.entry.delete(0, tk.END)
            self.entry.insert(0, path)
    
    def ask_folder(self):
        """打开文件夹选择对话框，并将结果写入输入框。"""
        folder = filedialog.askdirectory(
            title="选择影片目录"
        )
        if folder:
            self.set(folder)
    
    def configure(self, **kwargs):
        """
        配置组件样式（代理到 entry）。
        
        支持设置 state, font 等属性。
        """
        self.entry.configure(**kwargs)
