"""
设置对话框视图

提供配置管理界面，支持编辑 config.yml 各项参数
"""

import os
import yaml
import threading
import time
import urllib.request
import urllib.error
import socket
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import filedialog, messagebox, Canvas, Scrollbar


class SettingsDialog(ttk.Toplevel):
    """设置对话框"""

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.title("JavSP 设置")
        
        # 设置窗口大小
        self.minsize(800, 600)
        self.geometry("900x700")
        
        # 加载当前配置
        self.config_data = self._load_config()
        self.original_config = self._deep_copy(self.config_data)

        # 构建 UI
        self._build_ui()

        # 居中显示
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (900 // 2)
        y = (self.winfo_screenheight() // 2) - (700 // 2)
        self.geometry(f"+{x}+{y}")
        
        # 确保窗口在最前面
        self.lift()
        self.focus_force()

    def _deep_copy(self, data):
        """深拷贝配置数据"""
        if isinstance(data, dict):
            return {k: self._deep_copy(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._deep_copy(item) for item in data]
        return data

    def _load_config(self) -> dict:
        """加载配置文件"""
        import sys
        candidates = ["config.yml"]
        if hasattr(sys, '_MEIPASS'):
            candidates.append(os.path.join(sys._MEIPASS, "config.yml"))
        
        for config_path in candidates:
            if os.path.exists(config_path):
                try:
                    with open(config_path, 'r', encoding='utf-8') as f:
                        return yaml.safe_load(f) or {}
                except Exception as e:
                    print(f"加载配置失败: {e}")
                    return {}
        return {}

    def _save_config(self) -> bool:
        """保存配置文件"""
        try:
            config_path = "config.yml"
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.config_data, f, allow_unicode=True, default_flow_style=False)
            return True
        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败: {e}")
            return False

    def _build_ui(self):
        """构建 UI"""
        # 创建主容器框架
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 创建画布和滚动条
        canvas = Canvas(main_frame)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        # 将滚动区域窗口添加到画布
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        # 配置滚动
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        # 绑定鼠标滚轮事件
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind("<MouseWheel>", _on_mousewheel)
        
        # 配置画布滚动
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 创建 Notebook（选项卡）- 放入滚动区域
        notebook = ttk.Notebook(scrollable_frame)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # 添加各个选项卡
        self._create_scanner_tab(notebook)
        self._create_datasource_tab(notebook)
        self._create_network_tab(notebook)
        self._create_crawler_tab(notebook)
        self._create_summarizer_tab(notebook)
        self._create_other_tab(notebook)
        
        # 填充主框架 - 滚动区域
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 底部按钮 - 放在主框架外部，确保始终可见
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill="x", side="bottom", padx=5, pady=5)

        # 使用 grid 布局确保按钮居右对齐
        btn_frame.grid_columnconfigure(0, weight=1)  # 左侧空间可扩展
        
        # 重置按钮
        reset_btn = ttk.Button(
            btn_frame,
            text="重置",
            bootstyle="warning",
            command=self._on_reset
        )
        reset_btn.grid(row=0, column=1, padx=5, sticky="e")
        
        # 取消按钮
        cancel_btn = ttk.Button(
            btn_frame,
            text="取消",
            bootstyle="secondary",
            command=self.destroy
        )
        cancel_btn.grid(row=0, column=2, padx=5, sticky="e")
        
        # 保存按钮
        save_btn = ttk.Button(
            btn_frame,
            text="保存",
            bootstyle="primary",
            command=self._on_save
        )
        save_btn.grid(row=0, column=3, padx=5, sticky="e")

    def _create_scanner_tab(self, notebook):
        """创建扫描器选项卡"""
        frame = ttk.Frame(notebook, padding=10)
        notebook.add(frame, text="扫描器")

        scanner = self.config_data.get('scanner', {})
        
        # 输入目录
        ttk.Label(frame, text="输入目录:").grid(row=0, column=0, sticky="w", pady=5)
        self.input_dir_var = ttk.StringVar(value=scanner.get('input_directory') or '')
        entry = ttk.Entry(frame, textvariable=self.input_dir_var, width=40)
        entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ttk.Button(frame, text="浏览...", command=self._browse_input_dir).grid(row=0, column=2, pady=5)

        # 最小文件大小
        ttk.Label(frame, text="最小文件大小 (MB):").grid(row=1, column=0, sticky="w", pady=5)
        min_size = scanner.get('minimum_size', '232MiB')
        # 解析大小字符串
        if isinstance(min_size, str):
            if 'MiB' in min_size:
                min_size_mb = int(min_size.replace('MiB', '').strip())
            elif 'GiB' in min_size:
                min_size_mb = int(float(min_size.replace('GiB', '').strip()) * 1024)
            else:
                min_size_mb = 232
        else:
            min_size_mb = min_size / (1024 * 1024)
        self.min_size_var = ttk.DoubleVar(value=min_size_mb)
        ttk.Spinbox(frame, from_=0, to=10000, increment=10, textvariable=self.min_size_var, width=15).grid(row=1, column=1, sticky="w", pady=5)

        # 跳过 NFO 目录
        self.skip_nfo_var = ttk.BooleanVar(value=scanner.get('skip_nfo_dir', True))
        ttk.Checkbutton(frame, text="跳过已有 NFO 的目录", variable=self.skip_nfo_var).grid(row=2, column=0, columnspan=2, sticky="w", pady=5)

        # 手动模式
        self.manual_var = ttk.BooleanVar(value=scanner.get('manual', False))
        ttk.Checkbutton(frame, text="启用手动模式", variable=self.manual_var).grid(row=3, column=0, columnspan=2, sticky="w", pady=5)

        # 文件扩展名
        ttk.Label(frame, text="文件扩展名:").grid(row=4, column=0, sticky="nw", pady=5)
        extensions = scanner.get('filename_extensions', ['.mp4', '.avi', '.mkv'])
        self.extensions_text = ttk.Text(frame, height=5, width=40)
        self.extensions_text.insert("1.0", "\n".join(extensions))
        self.extensions_text.grid(row=4, column=1, columnspan=2, padx=5, pady=5, sticky="ew")

        frame.grid_columnconfigure(1, weight=1)

    def _create_datasource_tab(self, notebook):
        """创建数据源选项卡"""
        frame = ttk.Frame(notebook, padding=10)
        notebook.add(frame, text="数据源")

        network = self.config_data.get('network', {})
        proxy_free = network.get('proxy_free', {})

        # 数据源列表容器
        ttk.Label(frame, text="数据源网址配置", font=('Arial', 12, 'bold')).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        # 表头
        headers_frame = ttk.Frame(frame)
        headers_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=5)
        ttk.Label(headers_frame, text="名称", width=12, font=('Arial', 9, 'bold')).pack(side="left", padx=5)
        ttk.Label(headers_frame, text="网址", font=('Arial', 9, 'bold')).pack(side="left", padx=5, fill="x", expand=True)
        ttk.Label(headers_frame, text="操作", width=12, font=('Arial', 9, 'bold')).pack(side="left", padx=5)

        # 数据源列表滚动区域
        list_frame = ttk.Frame(frame)
        list_frame.grid(row=2, column=0, columnspan=3, sticky="nsew", pady=5)

        canvas = Canvas(list_frame, height=300)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=800)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # 存储数据源条目的字典
        self.datasource_entries = {}

        # 添加现有数据源
        row_idx = 0
        for name, url in proxy_free.items():
            self._add_datasource_row(scrollable_frame, name, url, row_idx)
            row_idx += 1

        # 添加新数据源按钮
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=3, pady=10, sticky="w")

        ttk.Button(
            btn_frame,
            text="+ 添加数据源",
            bootstyle="success",
            command=lambda: self._add_datasource_row(scrollable_frame, "", "", len(self.datasource_entries))
        ).pack(side="left", padx=5)

        ttk.Button(
            btn_frame,
            text="🔄 测试所有数据源",
            bootstyle="info",
            command=lambda: self._test_all_datasources(scrollable_frame)
        ).pack(side="left", padx=5)

        # 测试结果显示
        ttk.Label(frame, text="测试结果:", font=('Arial', 9, 'bold')).grid(row=4, column=0, sticky="nw", pady=(10, 5))
        self.datasource_test_result = ttk.Text(frame, height=10, width=80, state="disabled")
        self.datasource_test_result.grid(row=5, column=0, columnspan=3, padx=5, pady=5, sticky="ew")

        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(2, weight=1)

    def _add_datasource_row(self, parent, name, url, row_idx):
        """添加数据源行"""
        row_frame = ttk.Frame(parent)
        row_frame.pack(fill="x", pady=2, padx=5)

        # 名称输入
        name_var = ttk.StringVar(value=name)
        name_entry = ttk.Entry(row_frame, textvariable=name_var, width=12)
        name_entry.pack(side="left", padx=5)

        # 网址输入
        url_var = ttk.StringVar(value=url)
        url_entry = ttk.Entry(row_frame, textvariable=url_var)
        url_entry.pack(side="left", padx=5, fill="x", expand=True)

        # 操作按钮
        test_btn = ttk.Button(
            row_frame,
            text="测试",
            bootstyle="info",
            width=5,
            command=lambda: self._test_single_datasource(name_var.get(), url_var.get())
        )
        test_btn.pack(side="left", padx=2)

        delete_btn = ttk.Button(
            row_frame,
            text="删除",
            bootstyle="danger",
            width=5,
            command=lambda: self._delete_datasource_row(row_frame, row_idx)
        )
        delete_btn.pack(side="left", padx=2)

        # 存储引用
        self.datasource_entries[row_idx] = {
            'frame': row_frame,
            'name_var': name_var,
            'url_var': url_var
        }

    def _delete_datasource_row(self, row_frame, row_idx):
        """删除数据源行"""
        if row_idx in self.datasource_entries:
            del self.datasource_entries[row_idx]
            row_frame.destroy()

    def _test_single_datasource(self, name, url):
        """测试单个数据源连接"""
        if not name or not url:
            self.datasource_test_result.config(state="normal")
            self.datasource_test_result.insert("end", "⚠️ 请先填写数据源名称和网址\n")
            self.datasource_test_result.config(state="disabled")
            return

        self.datasource_test_result.config(state="normal")
        self.datasource_test_result.insert("end", f"🔄 正在测试 {name}...\n")
        self.datasource_test_result.config(state="disabled")
        self.update()

        def test_worker():
            proxy = self.proxy_var.get().strip()
            timeout = self.timeout_var.get()

            try:
                # 设置代理（如果有）
                if proxy:
                    proxy_handler = urllib.request.ProxyHandler({
                        'http': proxy,
                        'https': proxy
                    })
                    opener = urllib.request.build_opener(proxy_handler)
                else:
                    opener = urllib.request.build_opener()

                opener.addheaders = [('User-Agent', 'Mozilla/5.0')]

                start_time = time.time()
                response = opener.open(url, timeout=timeout)
                elapsed = time.time() - start_time

                status = "✅" if response.status == 200 else "⚠️"
                result = f"{status} {name}\n"
                result += f"   网址: {url}\n"
                result += f"   状态码: {response.status}\n"
                result += f"   响应时间: {elapsed:.2f}秒\n\n"

                self.datasource_test_result.config(state="normal")
                self.datasource_test_result.insert("end", result)
                self.datasource_test_result.see("end")
                self.datasource_test_result.config(state="disabled")

            except urllib.error.URLError as e:
                result = f"❌ {name}\n"
                result += f"   网址: {url}\n"
                result += f"   连接失败: {str(e.reason)}\n\n"

                self.datasource_test_result.config(state="normal")
                self.datasource_test_result.insert("end", result)
                self.datasource_test_result.see("end")
                self.datasource_test_result.config(state="disabled")

            except Exception as e:
                result = f"❌ {name}\n"
                result += f"   网址: {url}\n"
                result += f"   错误: {str(e)}\n\n"

                self.datasource_test_result.config(state="normal")
                self.datasource_test_result.insert("end", result)
                self.datasource_test_result.see("end")
                self.datasource_test_result.config(state="disabled")

        thread = threading.Thread(target=test_worker, daemon=True)
        thread.start()

    def _test_all_datasources(self, parent_frame):
        """测试所有数据源连接"""
        data_sources = {}
        for idx, entry in self.datasource_entries.items():
            name = entry['name_var'].get().strip()
            url = entry['url_var'].get().strip()
            if name and url:
                data_sources[name] = url

        if not data_sources:
            self.datasource_test_result.config(state="normal")
            self.datasource_test_result.delete("1.0", "end")
            self.datasource_test_result.insert("end", "⚠️ 未配置任何数据源地址\n")
            self.datasource_test_result.config(state="disabled")
            return

        self.datasource_test_result.config(state="normal")
        self.datasource_test_result.delete("1.0", "end")
        self.datasource_test_result.insert("end", f"🔄 正在测试 {len(data_sources)} 个数据源...\n\n")
        self.datasource_test_result.config(state="disabled")
        self.update()

        def test_worker():
            proxy = self.proxy_var.get().strip()
            timeout = self.timeout_var.get()
            results = []

            # 设置代理（如果有）
            if proxy:
                proxy_handler = urllib.request.ProxyHandler({
                    'http': proxy,
                    'https': proxy
                })
                opener = urllib.request.build_opener(proxy_handler)
            else:
                opener = urllib.request.build_opener()

            opener.addheaders = [('User-Agent', 'Mozilla/5.0')]

            for name, url in data_sources.items():
                try:
                    start_time = time.time()
                    response = opener.open(url, timeout=timeout)
                    elapsed = time.time() - start_time

                    status = "✅" if response.status == 200 else "⚠️"
                    result = f"{status} {name}: {url}\n"
                    result += f"   状态码: {response.status} | 响应时间: {elapsed:.2f}秒\n\n"
                    results.append(result)

                except urllib.error.URLError as e:
                    result = f"❌ {name}: {url}\n"
                    result += f"   连接失败: {str(e.reason)}\n\n"
                    results.append(result)

                except Exception as e:
                    result = f"❌ {name}: {url}\n"
                    result += f"   错误: {str(e)}\n\n"
                    results.append(result)

            # 更新UI
            self.datasource_test_result.config(state="normal")
            self.datasource_test_result.delete("1.0", "end")

            summary = f"📊 测试完成: {len(data_sources)} 个数据源\n"
            success_count = sum(1 for r in results if '✅' in r)
            summary += f"成功: {success_count} | 失败: {len(data_sources) - success_count}\n\n"

            self.datasource_test_result.insert("end", summary)
            self.datasource_test_result.insert("end", "="*50 + "\n\n")

            for result in results:
                self.datasource_test_result.insert("end", result)

            self.datasource_test_result.config(state="disabled")

        thread = threading.Thread(target=test_worker, daemon=True)
        thread.start()

    def _create_network_tab(self, notebook):
        """创建网络选项卡"""
        frame = ttk.Frame(notebook, padding=10)
        notebook.add(frame, text="网络")

        network = self.config_data.get('network', {})
        
        # 代理服务器
        ttk.Label(frame, text="代理服务器:").grid(row=0, column=0, sticky="w", pady=5)
        self.proxy_var = ttk.StringVar(value=network.get('proxy_server') or '')
        ttk.Entry(frame, textvariable=self.proxy_var, width=40).grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ttk.Label(frame, text="(留空表示禁用代理)", foreground="gray").grid(row=0, column=2, padx=5, pady=5, sticky="w")

        # 重试次数
        ttk.Label(frame, text="重试次数:").grid(row=1, column=0, sticky="w", pady=5)
        self.retry_var = ttk.IntVar(value=network.get('retry', 3))
        ttk.Spinbox(frame, from_=0, to=10, textvariable=self.retry_var, width=10).grid(row=1, column=1, sticky="w", pady=5)

        # 超时时间 (解析 ISO 8601 格式)
        ttk.Label(frame, text="超时时间 (秒):").grid(row=2, column=0, sticky="w", pady=5)
        timeout_str = network.get('timeout', 'PT10S')
        if isinstance(timeout_str, str) and timeout_str.startswith('PT'):
            timeout_sec = int(timeout_str[2:-1])
        else:
            timeout_sec = 10
        self.timeout_var = ttk.IntVar(value=timeout_sec)
        ttk.Spinbox(frame, from_=1, to=300, textvariable=self.timeout_var, width=10).grid(row=2, column=1, sticky="w", pady=5)

        # 免代理地址
        ttk.Label(frame, text="免代理地址:").grid(row=3, column=0, sticky="nw", pady=5)
        proxy_free = network.get('proxy_free', {})
        self.proxy_free_text = ttk.Text(frame, height=6, width=40)
        proxy_free_lines = [f"{k}: {v}" for k, v in proxy_free.items()]
        self.proxy_free_text.insert("1.0", "\n".join(proxy_free_lines))
        self.proxy_free_text.grid(row=3, column=1, columnspan=2, padx=5, pady=5, sticky="ew")
        ttk.Label(frame, text="格式: 站点: URL (每行一个)", foreground="gray").grid(row=4, column=1, sticky="w", pady=2)

        # 测试连接按钮
        test_btn_frame = ttk.Frame(frame)
        test_btn_frame.grid(row=5, column=0, columnspan=3, pady=10, sticky="w")

        ttk.Button(
            test_btn_frame,
            text="🔍 测试代理连接",
            bootstyle="info",
            command=self._test_proxy_connection
        ).pack(side="left", padx=5)

        ttk.Button(
            test_btn_frame,
            text="🌐 测试数据源连接",
            bootstyle="success",
            command=self._test_data_sources
        ).pack(side="left", padx=5)

        # 测试结果显示
        ttk.Label(frame, text="测试结果:", font=('Arial', 9, 'bold')).grid(row=6, column=0, sticky="nw", pady=(10, 5))
        self.test_result_text = ttk.Text(frame, height=8, width=40, state="disabled")
        self.test_result_text.grid(row=7, column=0, columnspan=3, padx=5, pady=5, sticky="ew")

        frame.grid_columnconfigure(1, weight=1)

    def _create_crawler_tab(self, notebook):
        """创建爬虫选项卡"""
        frame = ttk.Frame(notebook, padding=10)
        notebook.add(frame, text="爬虫")

        crawler = self.config_data.get('crawler', {})
        
        # 普通番号爬虫
        ttk.Label(frame, text="普通番号爬虫 (每行一个,优先级从上到下):").grid(row=0, column=0, sticky="nw", pady=5)
        selection = crawler.get('selection', {})
        normal_crawlers = selection.get('normal', ['airav', 'avsox', 'javbus', 'javdb', 'javlib', 'jav321', 'mgstage', 'prestige'])
        self.normal_crawler_text = ttk.Text(frame, height=6, width=35)
        self.normal_crawler_text.insert("1.0", "\n".join(normal_crawlers))
        self.normal_crawler_text.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        # FC2 爬虫
        ttk.Label(frame, text="FC2 爬虫:").grid(row=1, column=0, sticky="nw", pady=5)
        fc2_crawlers = selection.get('fc2', ['fc2', 'avsox', 'javdb', 'javmenu', 'fc2ppvdb'])
        self.fc2_crawler_text = ttk.Text(frame, height=4, width=35)
        self.fc2_crawler_text.insert("1.0", "\n".join(fc2_crawlers))
        self.fc2_crawler_text.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        # 必需字段
        ttk.Label(frame, text="成功必需字段:").grid(row=2, column=0, sticky="w", pady=5)
        required_keys = crawler.get('required_keys', ['cover', 'title'])
        self.required_keys_var = ttk.StringVar(value=', '.join(required_keys))
        ttk.Entry(frame, textvariable=self.required_keys_var, width=35).grid(row=2, column=1, padx=5, pady=5, sticky="ew")

        # 深度刮削
        self.hardworking_var = ttk.BooleanVar(value=crawler.get('hardworking', True))
        ttk.Checkbutton(frame, text="启用深度刮削模式", variable=self.hardworking_var).grid(row=3, column=0, columnspan=2, sticky="w", pady=5)

        # 尊重站点番号
        self.respect_avid_var = ttk.BooleanVar(value=crawler.get('respect_site_avid', True))
        ttk.Checkbutton(frame, text="使用网站番号作为最终番号", variable=self.respect_avid_var).grid(row=4, column=0, columnspan=2, sticky="w", pady=5)

        # JavDB 封面使用策略
        ttk.Label(frame, text="JavDB 封面策略:").grid(row=5, column=0, sticky="w", pady=5)
        self.javdb_cover_var = ttk.StringVar(value=crawler.get('use_javdb_cover', 'fallback'))
        ttk.Combobox(frame, textvariable=self.javdb_cover_var, values=['fallback', 'yes', 'no'], state="readonly", width=15).grid(row=5, column=1, sticky="w", pady=5)
        ttk.Label(frame, text="(fallback:优先使用其他站点)", foreground="gray").grid(row=5, column=2, padx=5, pady=5, sticky="w")

        # 统一女优艺名
        self.normalize_actress_var = ttk.BooleanVar(value=crawler.get('normalize_actress_name', True))
        ttk.Checkbutton(frame, text="统一女优艺名", variable=self.normalize_actress_var).grid(row=6, column=0, columnspan=2, sticky="w", pady=5)

        # 刮削后等待时间
        ttk.Label(frame, text="刮削后等待 (秒):").grid(row=7, column=0, sticky="w", pady=5)
        sleep_str = crawler.get('sleep_after_scraping', 'PT1S')
        if isinstance(sleep_str, str) and sleep_str.startswith('PT'):
            sleep_sec = float(sleep_str[2:-1].replace('S', ''))
        else:
            sleep_sec = 1.0
        self.sleep_var = ttk.DoubleVar(value=sleep_sec)
        ttk.Spinbox(frame, from_=0, to=10, increment=0.5, textvariable=self.sleep_var, width=10).grid(row=7, column=1, sticky="w", pady=5)

        frame.grid_columnconfigure(1, weight=1)

    def _create_summarizer_tab(self, notebook):
        """创建整理选项卡"""
        frame = ttk.Frame(notebook, padding=10)
        notebook.add(frame, text="整理")

        summarizer = self.config_data.get('summarizer', {})

        # 移动文件
        self.move_files_var = ttk.BooleanVar(value=summarizer.get('move_files', True))
        ttk.Checkbutton(frame, text="刮削后移动文件", variable=self.move_files_var).grid(row=0, column=0, columnspan=2, sticky="w", pady=5)

        # 输出路径模板
        path_config = summarizer.get('path', {})
        ttk.Label(frame, text="输出目录模板:").grid(row=1, column=0, sticky="w", pady=5)
        self.path_template_var = ttk.StringVar(value=path_config.get('output_folder_pattern', '#整理完成/{actress}/[{num}] {title}'))
        ttk.Entry(frame, textvariable=self.path_template_var, width=40).grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        # 文件名模板
        ttk.Label(frame, text="文件名模板:").grid(row=2, column=0, sticky="w", pady=5)
        self.basename_var = ttk.StringVar(value=path_config.get('basename_pattern', '{num}'))
        ttk.Entry(frame, textvariable=self.basename_var, width=40).grid(row=2, column=1, padx=5, pady=5, sticky="ew")

        # 路径最大长度
        ttk.Label(frame, text="路径最大长度:").grid(row=3, column=0, sticky="w", pady=5)
        self.max_length_var = ttk.IntVar(value=path_config.get('length_maximum', 250))
        ttk.Spinbox(frame, from_=100, to=500, textvariable=self.max_length_var, width=10).grid(row=3, column=1, sticky="w", pady=5)

        # 最多女优数量
        ttk.Label(frame, text="最多女优数量:").grid(row=4, column=0, sticky="w", pady=5)
        self.max_actress_var = ttk.IntVar(value=path_config.get('max_actress_count', 10))
        ttk.Spinbox(frame, from_=1, to=50, textvariable=self.max_actress_var, width=10).grid(row=4, column=1, sticky="w", pady=5)

        # 硬链接
        self.hard_link_var = ttk.BooleanVar(value=path_config.get('hard_link', False))
        ttk.Checkbutton(frame, text="使用硬链接", variable=self.hard_link_var).grid(row=5, column=0, columnspan=2, sticky="w", pady=5)

        # 删除尾部女优名
        title_config = summarizer.get('title', {})
        self.remove_actor_var = ttk.BooleanVar(value=title_config.get('remove_trailing_actor_name', True))
        ttk.Checkbutton(frame, text="删除标题尾部女优名", variable=self.remove_actor_var).grid(row=6, column=0, columnspan=2, sticky="w", pady=5)

        # NFO 配置
        ttk.Label(frame, text="--- NFO 配置 ---", font=('Arial', 10, 'bold')).grid(row=7, column=0, columnspan=2, sticky="w", pady=(10, 5))
        nfo = summarizer.get('nfo', {})
        ttk.Label(frame, text="NFO 文件名:").grid(row=8, column=0, sticky="w", pady=5)
        self.nfo_basename_var = ttk.StringVar(value=nfo.get('basename_pattern', 'movie'))
        ttk.Entry(frame, textvariable=self.nfo_basename_var, width=30).grid(row=8, column=1, padx=5, pady=5, sticky="w")

        ttk.Label(frame, text="NFO 标题格式:").grid(row=9, column=0, sticky="w", pady=5)
        self.nfo_title_var = ttk.StringVar(value=nfo.get('title_pattern', '{num} {title}'))
        ttk.Entry(frame, textvariable=self.nfo_title_var, width=40).grid(row=9, column=1, padx=5, pady=5, sticky="ew")

        # 封面配置
        ttk.Label(frame, text="--- 封面配置 ---", font=('Arial', 10, 'bold')).grid(row=10, column=0, columnspan=2, sticky="w", pady=(10, 5))
        cover = summarizer.get('cover', {})
        ttk.Label(frame, text="封面文件名:").grid(row=11, column=0, sticky="w", pady=5)
        self.cover_basename_var = ttk.StringVar(value=cover.get('basename_pattern', 'poster'))
        ttk.Entry(frame, textvariable=self.cover_basename_var, width=30).grid(row=11, column=1, padx=5, pady=5, sticky="w")

        self.highres_cover_var = ttk.BooleanVar(value=cover.get('highres', True))
        ttk.Checkbutton(frame, text="下载高清封面", variable=self.highres_cover_var).grid(row=12, column=0, columnspan=2, sticky="w", pady=5)

        self.add_label_var = ttk.BooleanVar(value=cover.get('add_label', False))
        ttk.Checkbutton(frame, text="封面添加水印标签", variable=self.add_label_var).grid(row=13, column=0, columnspan=2, sticky="w", pady=5)

        # 剧照配置
        ttk.Label(frame, text="--- 剧照配置 ---", font=('Arial', 10, 'bold')).grid(row=14, column=0, columnspan=2, sticky="w", pady=(10, 5))
        extra_fanarts = summarizer.get('extra_fanarts', {})
        self.extra_fanarts_var = ttk.BooleanVar(value=extra_fanarts.get('enabled', True))
        ttk.Checkbutton(frame, text="下载剧照", variable=self.extra_fanarts_var).grid(row=15, column=0, columnspan=2, sticky="w", pady=5)

        frame.grid_columnconfigure(1, weight=1)

    def _create_other_tab(self, notebook):
        """创建其他选项卡"""
        frame = ttk.Frame(notebook, padding=10)
        notebook.add(frame, text="其他")

        other = self.config_data.get('other', {})

        # 交互模式
        self.interactive_var = ttk.BooleanVar(value=other.get('interactive', True))
        ttk.Checkbutton(frame, text="启用命令行交互模式", variable=self.interactive_var).grid(row=0, column=0, columnspan=2, sticky="w", pady=5)

        # 检查更新
        self.check_update_var = ttk.BooleanVar(value=other.get('check_update', True))
        ttk.Checkbutton(frame, text="启动时检查更新", variable=self.check_update_var).grid(row=1, column=0, columnspan=2, sticky="w", pady=5)

        # 自动更新
        self.auto_update_var = ttk.BooleanVar(value=other.get('auto_update', False))
        ttk.Checkbutton(frame, text="自动下载更新", variable=self.auto_update_var).grid(row=2, column=0, columnspan=2, sticky="w", pady=5)

        # GUI 主题
        ttk.Label(frame, text="GUI 主题:").grid(row=3, column=0, sticky="w", pady=5)
        self.theme_var = ttk.StringVar(value=other.get('gui_theme', 'flatly'))
        themes = ['flatly', 'darkly', 'cosmo', 'journal', 'litera', 'lumen', 'minty', 'pulse', 'sandstone', 'united', 'yeti', 'cyborg', 'solar', 'superhero', 'vapor']
        ttk.Combobox(frame, textvariable=self.theme_var, values=themes, state="readonly", width=20).grid(row=3, column=1, sticky="w", pady=5)

        # 翻译配置
        ttk.Label(frame, text="--- 翻译配置 ---", font=('Arial', 10, 'bold')).grid(row=4, column=0, columnspan=2, sticky="w", pady=(15, 5))
        translator = self.config_data.get('translator', {})
        
        ttk.Label(frame, text="翻译引擎:").grid(row=5, column=0, sticky="w", pady=5)
        engine_config = translator.get('engine')
        engine_name = ''
        if engine_config:
            if isinstance(engine_config, dict):
                engine_name = engine_config.get('name', '')
            elif isinstance(engine_config, str):
                engine_name = engine_config
        self.translator_engine_var = ttk.StringVar(value=engine_name)
        engines = ['', 'google', 'baidu', 'bing', 'claude', 'openai']
        ttk.Combobox(frame, textvariable=self.translator_engine_var, values=engines, state="readonly", width=20).grid(row=5, column=1, sticky="w", pady=5)

        # 翻译字段
        fields = translator.get('fields', {})
        self.translate_title_var = ttk.BooleanVar(value=fields.get('title', True))
        ttk.Checkbutton(frame, text="翻译标题", variable=self.translate_title_var).grid(row=6, column=0, columnspan=2, sticky="w", pady=5)

        self.translate_plot_var = ttk.BooleanVar(value=fields.get('plot', True))
        ttk.Checkbutton(frame, text="翻译剧情简介", variable=self.translate_plot_var).grid(row=7, column=0, columnspan=2, sticky="w", pady=5)

    def _browse_input_dir(self):
        """浏览输入目录"""
        directory = filedialog.askdirectory(title="选择影片目录")
        if directory:
            self.input_dir_var.set(directory)

    def _on_save(self):
        """保存按钮点击"""
        # 扫描器配置
        self.config_data.setdefault('scanner', {})
        self.config_data['scanner']['input_directory'] = self.input_dir_var.get() or None
        self.config_data['scanner']['minimum_size'] = f"{int(self.min_size_var.get())}MiB"
        self.config_data['scanner']['skip_nfo_dir'] = self.skip_nfo_var.get()
        self.config_data['scanner']['manual'] = self.manual_var.get()
        self.config_data['scanner']['filename_extensions'] = [
            ext.strip() for ext in self.extensions_text.get("1.0", "end-1c").split("\n") if ext.strip()
        ]

        # 网络配置
        self.config_data.setdefault('network', {})
        self.config_data['network']['proxy_server'] = self.proxy_var.get() or None
        self.config_data['network']['retry'] = self.retry_var.get()
        self.config_data['network']['timeout'] = f"PT{self.timeout_var.get()}S"
        # 从数据源选项卡读取数据源配置
        proxy_free = {}
        if hasattr(self, 'datasource_entries'):
            for idx, entry in self.datasource_entries.items():
                name = entry['name_var'].get().strip()
                url = entry['url_var'].get().strip()
                if name and url:
                    proxy_free[name] = url
        else:
            # 兼容旧版本：从 proxy_free_text 读取
            proxy_free_lines = self.proxy_free_text.get("1.0", "end-1c").split("\n")
            for line in proxy_free_lines:
                line = line.strip()
                if ':' in line and line:
                    key, value = line.split(':', 1)
                    proxy_free[key.strip()] = value.strip()
        self.config_data['network']['proxy_free'] = proxy_free

        # 爬虫配置
        self.config_data.setdefault('crawler', {})
        self.config_data['crawler']['selection'] = {
            'normal': [line.strip() for line in self.normal_crawler_text.get("1.0", "end-1c").split("\n") if line.strip()],
            'fc2': [line.strip() for line in self.fc2_crawler_text.get("1.0", "end-1c").split("\n") if line.strip()],
            'cid': ['fanza'],
            'getchu': ['dl_getchu'],
            'gyutto': ['gyutto']
        }
        self.config_data['crawler']['required_keys'] = [
            key.strip() for key in self.required_keys_var.get().split(',') if key.strip()
        ]
        self.config_data['crawler']['hardworking'] = self.hardworking_var.get()
        self.config_data['crawler']['respect_site_avid'] = self.respect_avid_var.get()
        self.config_data['crawler']['use_javdb_cover'] = self.javdb_cover_var.get()
        self.config_data['crawler']['normalize_actress_name'] = self.normalize_actress_var.get()
        self.config_data['crawler']['sleep_after_scraping'] = f"PT{self.sleep_var.get()}S"

        # 整理配置
        self.config_data.setdefault('summarizer', {})
        self.config_data['summarizer']['move_files'] = self.move_files_var.get()
        
        self.config_data['summarizer'].setdefault('path', {})
        self.config_data['summarizer']['path']['output_folder_pattern'] = self.path_template_var.get()
        self.config_data['summarizer']['path']['basename_pattern'] = self.basename_var.get()
        self.config_data['summarizer']['path']['length_maximum'] = self.max_length_var.get()
        self.config_data['summarizer']['path']['length_by_byte'] = True
        self.config_data['summarizer']['path']['max_actress_count'] = self.max_actress_var.get()
        self.config_data['summarizer']['path']['hard_link'] = self.hard_link_var.get()

        self.config_data['summarizer'].setdefault('title', {})
        self.config_data['summarizer']['title']['remove_trailing_actor_name'] = self.remove_actor_var.get()

        self.config_data['summarizer'].setdefault('nfo', {})
        self.config_data['summarizer']['nfo']['basename_pattern'] = self.nfo_basename_var.get()
        self.config_data['summarizer']['nfo']['title_pattern'] = self.nfo_title_var.get()

        self.config_data['summarizer'].setdefault('cover', {})
        self.config_data['summarizer']['cover']['basename_pattern'] = self.cover_basename_var.get()
        self.config_data['summarizer']['cover']['highres'] = self.highres_cover_var.get()
        self.config_data['summarizer']['cover']['add_label'] = self.add_label_var.get()

        self.config_data['summarizer'].setdefault('extra_fanarts', {})
        self.config_data['summarizer']['extra_fanarts']['enabled'] = self.extra_fanarts_var.get()
        self.config_data['summarizer']['extra_fanarts']['scrap_interval'] = 'PT1.5S'

        # 其他配置
        self.config_data.setdefault('other', {})
        self.config_data['other']['interactive'] = self.interactive_var.get()
        self.config_data['other']['check_update'] = self.check_update_var.get()
        self.config_data['other']['auto_update'] = self.auto_update_var.get()
        self.config_data['other']['gui_theme'] = self.theme_var.get()

        # 翻译配置
        self.config_data.setdefault('translator', {})
        engine_name = self.translator_engine_var.get()
        if engine_name:
            self.config_data['translator']['engine'] = {'name': engine_name}
        else:
            self.config_data['translator']['engine'] = None
        self.config_data['translator']['fields'] = {
            'title': self.translate_title_var.get(),
            'plot': self.translate_plot_var.get()
        }

        # 保存到文件
        if self._save_config():
            messagebox.showinfo("成功", "配置已保存！")
            self.destroy()

    def _on_reset(self):
        """重置按钮点击"""
        if messagebox.askyesno("确认", "确定要重置所有设置为默认值吗？"):
            self.config_data = self._deep_copy(self.original_config)
            # 重新加载 UI
            self._reload_ui()
            messagebox.showinfo("提示", "已重置为上次保存的配置")

    def _reload_ui(self):
        """重新加载 UI（简化版：关闭并重新打开）"""
        self.destroy()
        # 在实际应用中，应该刷新各个控件的值
        # 这里为了简化，直接关闭对话框

    def _test_proxy_connection(self):
        """测试代理服务器连接"""
        proxy = self.proxy_var.get().strip()
        
        self.test_result_text.config(state="normal")
        self.test_result_text.delete("1.0", "end")
        
        if not proxy:
            self.test_result_text.insert("end", "⚠️ 代理服务器未配置（留空表示直连）\n")
            self.test_result_text.config(state="disabled")
            return
        
        self.test_result_text.insert("end", f"🔄 正在测试代理连接: {proxy}\n")
        self.test_result_text.config(state="disabled")
        self.update()
        
        def test_worker():
            try:
                # 设置代理
                proxy_handler = urllib.request.ProxyHandler({
                    'http': proxy,
                    'https': proxy
                })
                opener = urllib.request.build_opener(proxy_handler)
                opener.addheaders = [('User-Agent', 'Mozilla/5.0')]
                
                # 测试连接
                timeout = self.timeout_var.get()
                start_time = time.time()
                response = opener.open('https://www.google.com', timeout=timeout)
                elapsed = time.time() - start_time
                
                result = f"✅ 代理连接成功！\n"
                result += f"   状态码: {response.status}\n"
                result += f"   响应时间: {elapsed:.2f}秒\n"
                result += f"   代理地址: {proxy}\n"
                
                self.test_result_text.config(state="normal")
                self.test_result_text.delete("1.0", "end")
                self.test_result_text.insert("end", result)
                self.test_result_text.config(state="disabled")
                
            except urllib.error.URLError as e:
                error_msg = f"❌ 代理连接失败\n"
                error_msg += f"   代理地址: {proxy}\n"
                error_msg += f"   错误信息: {str(e.reason)}\n"
                
                self.test_result_text.config(state="normal")
                self.test_result_text.delete("1.0", "end")
                self.test_result_text.insert("end", error_msg)
                self.test_result_text.config(state="disabled")
                
            except Exception as e:
                error_msg = f"❌ 测试过程出错\n"
                error_msg += f"   错误信息: {str(e)}\n"
                
                self.test_result_text.config(state="normal")
                self.test_result_text.delete("1.0", "end")
                self.test_result_text.insert("end", error_msg)
                self.test_result_text.config(state="disabled")
        
        thread = threading.Thread(target=test_worker, daemon=True)
        thread.start()

    def _test_data_sources(self):
        """测试数据源（免代理地址）连接"""
        # 解析免代理地址
        proxy_free_lines = self.proxy_free_text.get("1.0", "end-1c").split("\n")
        data_sources = {}
        
        for line in proxy_free_lines:
            line = line.strip()
            if ':' in line and line:
                key, value = line.split(':', 1)
                data_sources[key.strip()] = value.strip()
        
        if not data_sources:
            self.test_result_text.config(state="normal")
            self.test_result_text.delete("1.0", "end")
            self.test_result_text.insert("end", "⚠️ 未配置任何数据源地址\n")
            self.test_result_text.config(state="disabled")
            return
        
        self.test_result_text.config(state="normal")
        self.test_result_text.delete("1.0", "end")
        self.test_result_text.insert("end", f"🔄 正在测试 {len(data_sources)} 个数据源...\n\n")
        self.test_result_text.config(state="disabled")
        self.update()
        
        def test_worker():
            proxy = self.proxy_var.get().strip()
            timeout = self.timeout_var.get()
            results = []
            
            # 设置代理（如果有）
            if proxy:
                proxy_handler = urllib.request.ProxyHandler({
                    'http': proxy,
                    'https': proxy
                })
                opener = urllib.request.build_opener(proxy_handler)
            else:
                opener = urllib.request.build_opener()
            
            opener.addheaders = [('User-Agent', 'Mozilla/5.0')]
            
            for name, url in data_sources.items():
                try:
                    start_time = time.time()
                    response = opener.open(url, timeout=timeout)
                    elapsed = time.time() - start_time
                    
                    status = "✅" if response.status == 200 else "⚠️"
                    result = f"{status} {name}: {url}\n"
                    result += f"   状态码: {response.status} | 响应时间: {elapsed:.2f}秒\n\n"
                    results.append(result)
                    
                except urllib.error.URLError as e:
                    result = f" {name}: {url}\n"
                    result += f"   连接失败: {str(e.reason)}\n\n"
                    results.append(result)
                    
                except Exception as e:
                    result = f"❌ {name}: {url}\n"
                    result += f"   错误: {str(e)}\n\n"
                    results.append(result)
            
            # 更新UI
            self.test_result_text.config(state="normal")
            self.test_result_text.delete("1.0", "end")
            
            summary = f"📊 测试完成: {len(data_sources)} 个数据源\n"
            success_count = sum(1 for r in results if '✅' in r)
            summary += f"成功: {success_count} | 失败: {len(data_sources) - success_count}\n\n"
            
            self.test_result_text.insert("end", summary)
            self.test_result_text.insert("end", "="*50 + "\n\n")
            
            for result in results:
                self.test_result_text.insert("end", result)
            
            self.test_result_text.config(state="disabled")
        
        thread = threading.Thread(target=test_worker, daemon=True)
        thread.start()