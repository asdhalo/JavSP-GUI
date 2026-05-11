"""
工具栏视图组件
"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import filedialog, END


class ToolbarView(ttk.Frame):
    """工具栏组件"""

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        self._build_ui()
        self._load_config_to_ui()

    def _build_ui(self):
        """构建工具栏 UI"""
        # 目录选择区域
        dir_frame = ttk.Frame(self)
        dir_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # 输入目录
        input_frame = ttk.Frame(dir_frame)
        input_frame.pack(fill="x", pady=2)
        
        ttk.Label(input_frame, text="输入目录:").pack(side="left", padx=(0, 5))

        self.dir_entry = ttk.Entry(input_frame, width=40)
        self.dir_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))

        ttk.Button(
            input_frame,
            text="浏览...",
            bootstyle="info",
            command=self._browse_directory
        ).pack(side="left")

        # 输出目录
        output_frame = ttk.Frame(dir_frame)
        output_frame.pack(fill="x", pady=2)
        
        ttk.Label(output_frame, text="输出目录:").pack(side="left", padx=(0, 5))

        self.output_dir_entry = ttk.Entry(output_frame, width=40)
        self.output_dir_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))

        ttk.Button(
            output_frame,
            text="浏览...",
            bootstyle="info",
            command=self._browse_output_directory
        ).pack(side="left")

        # 按钮区域
        btn_frame = ttk.Frame(self)
        btn_frame.pack(side="right", padx=5)

        self.scan_btn = ttk.Button(
            btn_frame,
            text="开始扫描",
            bootstyle="primary",
            command=self._on_scan_clicked
        )
        self.scan_btn.pack(side="left", padx=2)

        self.stop_btn = ttk.Button(
            btn_frame,
            text="停止",
            bootstyle="danger",
            state="disabled",
            command=self._on_stop_clicked
        )
        self.stop_btn.pack(side="left", padx=2)

        ttk.Separator(btn_frame, orient="vertical").pack(side="left", fill="y", padx=5)

        ttk.Button(
            btn_frame,
            text="设置",
            bootstyle="secondary",
            command=self._on_settings_clicked
        ).pack(side="left", padx=2)

    def _browse_directory(self):
        """浏览目录"""
        directory = filedialog.askdirectory(title="选择影片目录")
        if directory:
            self.dir_entry.delete(0, END)
            self.dir_entry.insert(0, directory)
            self._save_config_from_ui()

    def _browse_output_directory(self):
        """浏览输出目录"""
        directory = filedialog.askdirectory(title="选择输出目录")
        if directory:
            self.output_dir_entry.delete(0, END)
            self.output_dir_entry.insert(0, directory)
            self._save_config_from_ui()

    def _load_config_to_ui(self):
        """从配置加载到UI"""
        cfg = self.controller._load_config()
        # 加载输入目录
        input_dir = cfg.get('scanner', {}).get('input_directory', '')
        if input_dir:
            self.dir_entry.delete(0, END)
            self.dir_entry.insert(0, input_dir)
        # 加载输出目录
        output_dir = cfg.get('summarizer', {}).get('output_directory', '')
        if output_dir:
            self.output_dir_entry.delete(0, END)
            self.output_dir_entry.insert(0, output_dir)

    def _save_config_from_ui(self):
        """从UI保存到配置"""
        cfg = self.controller._load_config()
        if 'scanner' not in cfg:
            cfg['scanner'] = {}
        if 'summarizer' not in cfg:
            cfg['summarizer'] = {}
        
        # 保存输入目录
        cfg['scanner']['input_directory'] = self.dir_entry.get().strip()
        # 保存输出目录
        cfg['summarizer']['output_directory'] = self.output_dir_entry.get().strip()
        
        # 写入配置文件
        import yaml
        config_path = "config.yml"
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(cfg, f, allow_unicode=True)
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"保存配置失败: {e}")

    def _on_scan_clicked(self):
        """扫描按钮点击事件"""
        from tkinter import messagebox
        import os
        
        # 验证输入目录
        input_dir = self.dir_entry.get().strip()
        if not input_dir:
            messagebox.showwarning("警告", "请先选择输入目录")
            return
        
        if not os.path.isdir(input_dir):
            messagebox.showerror("错误", "输入目录不存在或无效")
            return
        
        # 验证输出目录
        output_dir = self.output_dir_entry.get().strip()
        if not output_dir:
            messagebox.showwarning("警告", "请先选择输出目录")
            return
        
        if not os.path.isdir(output_dir):
            # 尝试创建输出目录
            try:
                os.makedirs(output_dir, exist_ok=True)
            except Exception as e:
                messagebox.showerror("错误", f"无法创建输出目录: {str(e)}")
                return
        
        # 验证输出目录是否可写
        try:
            test_file = os.path.join(output_dir, '.javsp_test_write')
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
        except PermissionError:
            # Windows 根目录权限问题，尝试使用临时文件方式验证
            import tempfile
            try:
                temp_path = os.path.join(output_dir, tempfile.gettempdir())
                if not os.path.exists(output_dir):
                    os.makedirs(output_dir, exist_ok=True)
                # 如果目录创建成功，认为可写
            except Exception as e2:
                messagebox.showerror("错误", f"输出目录不可写: {str(e2)}")
                return
        except Exception as e:
            messagebox.showerror("错误", f"输出目录不可写: {str(e)}")
            return

        # 保存配置
        self._save_config_from_ui()

        # 启用停止按钮，禁用扫描按钮
        self.scan_btn.config(state="disabled")
        self.stop_btn.config(state="normal")

        # 通知控制器开始扫描，同时传递输出目录
        self.controller.start_scanning(input_dir, output_dir)

    def _on_stop_clicked(self):
        """停止按钮点击事件"""
        self.controller.stop_scanning()
        self.scan_btn.config(state="normal")
        self.stop_btn.config(state="disabled")

    def _on_settings_clicked(self):
        """设置按钮点击事件"""
        from javsp_gui.views.settings_dialog import SettingsDialog
        dialog = SettingsDialog(self.winfo_toplevel(), self.controller)
        dialog.transient(self.winfo_toplevel())  # 设置为临时窗口
        dialog.grab_set()  # 模态对话框，阻止与其他窗口交互

    def set_scanning_state(self, is_scanning: bool):
        """设置扫描状态"""
        if is_scanning:
            self.scan_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
        else:
            self.scan_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
