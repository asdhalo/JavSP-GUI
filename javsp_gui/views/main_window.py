"""
主窗口视图
"""

import os
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import logging

from javsp_gui.views.toolbar import ToolbarView

logger = logging.getLogger(__name__)


class MainWindowView(ttk.Frame):
    """主窗口视图"""

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self._current_cover_photo = None  # 保持封面图片引用

        self._build_ui()

    def _build_ui(self):
        """构建主界面 UI"""
        # 顶部工具栏（Pack）
        self.toolbar = ToolbarView(self, self.controller)
        self.toolbar.pack(side="top", fill="x", padx=5, pady=5)

        # 中央区域（Grid）
        central_frame = ttk.Frame(self)
        central_frame.pack(side="top", fill="both", expand=True, padx=5, pady=5)

        # 左侧文件列表（Grid row=0, col=0）
        self._create_file_panel(central_frame)

        # 右侧详情面板（Grid row=0, col=1）
        self._create_detail_panel(central_frame)

        # 设置权重使两列可伸缩
        central_frame.grid_columnconfigure(0, weight=3)  # 左侧占 3/4
        central_frame.grid_columnconfigure(1, weight=1)  # 右侧占 1/4
        central_frame.grid_rowconfigure(0, weight=1)

        # 底部状态栏和日志面板（Pack）
        self._create_status_bar()
        self._create_log_panel()

    def _create_file_panel(self, parent):
        """创建文件列表面板"""
        panel = ttk.Labelframe(parent, text="影片列表", padding=5)
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        # 创建表格
        columns = ("番号", "文件名", "状态", "标题")
        self.movie_tree = ttk.Treeview(
            panel,
            columns=columns,
            show="headings",
            height=15
        )

        # 定义列标题和宽度 - 优化列宽分配
        self.movie_tree.heading("番号", text="番号", anchor="center")
        self.movie_tree.column("番号", width=100, anchor="center", minwidth=80)
        
        self.movie_tree.heading("文件名", text="文件名", anchor="w")
        self.movie_tree.column("文件名", width=180, anchor="w", minwidth=150)
        
        self.movie_tree.heading("状态", text="状态", anchor="center")
        self.movie_tree.column("状态", width=80, anchor="center", minwidth=70)
        
        self.movie_tree.heading("标题", text="标题", anchor="w")
        self.movie_tree.column("标题", width=250, anchor="w", minwidth=200)

        # 添加滚动条
        scrollbar = ttk.Scrollbar(panel, orient="vertical", command=self.movie_tree.yview)
        self.movie_tree.configure(yscrollcommand=scrollbar.set)

        self.movie_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _create_detail_panel(self, parent):
        """创建详情面板"""
        panel = ttk.Labelframe(parent, text="详细信息", padding=5)
        panel.grid(row=0, column=1, sticky="nsew")
        
        # 创建可滚动容器
        detail_canvas = ttk.Canvas(panel, highlightthickness=0)
        detail_scrollbar = ttk.Scrollbar(panel, orient="vertical", command=detail_canvas.yview)
        scrollable_detail = ttk.Frame(detail_canvas)
        
        # 配置滚动
        scrollable_detail.bind(
            "<Configure>",
            lambda e: detail_canvas.configure(scrollregion=detail_canvas.bbox("all"))
        )
        
        detail_canvas.create_window((0, 0), window=scrollable_detail, anchor="nw")
        detail_canvas.configure(yscrollcommand=detail_scrollbar.set)
        
        # 鼠标滚轮支持
        def _on_mousewheel(event):
            detail_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        detail_canvas.bind("<MouseWheel>", _on_mousewheel)

        # 封面预览区域
        cover_frame = ttk.Frame(scrollable_detail)
        cover_frame.pack(fill="x", pady=(0, 10))
        
        # 固定封面显示区域大小
        self.cover_label = ttk.Label(cover_frame, text="封面预览", anchor="center", 
                                     width=280, relief="groove")
        self.cover_label.pack(fill="x", expand=False)

        # 元数据显示区域 - 使用更紧凑的布局
        info_frame = ttk.Frame(scrollable_detail)
        info_frame.pack(fill="x", pady=5)

        # 标题 - 支持换行
        ttk.Label(info_frame, text="标题:", font=("", 9, "bold")).grid(row=0, column=0, sticky="nw", pady=3, padx=5)
        self.title_var = ttk.StringVar(value="")
        title_label = ttk.Label(info_frame, textvariable=self.title_var, wraplength=250, justify="left")
        title_label.grid(row=0, column=1, sticky="w", pady=3)

        # 番号
        ttk.Label(info_frame, text="番号:", font=("", 9, "bold")).grid(row=1, column=0, sticky="nw", pady=3, padx=5)
        self.dvdid_var = ttk.StringVar(value="")
        ttk.Label(info_frame, textvariable=self.dvdid_var, font=("", 9, "bold")).grid(row=1, column=1, sticky="w", pady=3)

        # 状态
        ttk.Label(info_frame, text="状态:", font=("", 9, "bold")).grid(row=2, column=0, sticky="nw", pady=3, padx=5)
        self.status_var = ttk.StringVar(value="")
        ttk.Label(info_frame, textvariable=self.status_var).grid(row=2, column=1, sticky="w", pady=3)
        
        # 布局滚动组件
        detail_canvas.pack(side="left", fill="both", expand=True)
        detail_scrollbar.pack(side="right", fill="y")

    def _create_status_bar(self):
        """创建状态栏"""
        status_frame = ttk.Frame(self)
        status_frame.pack(side="bottom", fill="x", padx=5, pady=(5, 0))

        # 进度条
        self.progress = ttk.Progressbar(
            status_frame,
            bootstyle="success-striped",
            maximum=100,
            value=0
        )
        self.progress.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # 状态标签
        self.status_label = ttk.Label(status_frame, text="就绪", bootstyle="secondary")
        self.status_label.pack(side="right")

    def _create_log_panel(self):
        """创建日志面板"""
        log_frame = ttk.Labelframe(self, text="日志", padding=5)
        log_frame.pack(side="bottom", fill="both", expand=False, padx=5, pady=5)

        # 日志文本框
        self.log_text = ttk.Text(
            log_frame,
            height=6,
            wrap="word",
            state="disabled",
            font=("Consolas", 9)
        )

        # 配置标签样式
        self.log_text.tag_config("error", foreground="red")
        self.log_text.tag_config("warning", foreground="orange")
        self.log_text.tag_config("info", foreground="blue")
        self.log_text.tag_config("debug", foreground="gray")

        # 添加滚动条
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="both", expand=True)

    def update_progress(self, progress_data: dict):
        """更新进度"""
        status = progress_data.get('status', '')

        if status == 'scanning':
            current = progress_data.get('current', 0)
            total = progress_data.get('total', 1)
            percentage = int((current / total) * 100)

            self.progress['value'] = percentage
            self.status_label.config(text=f"扫描中: {current}/{total}")

            # 添加到表格
            movie = progress_data.get('movie', {})
            dvdid = movie.get('dvdid', '')
            filename = movie.get('filename', '')

            self.movie_tree.insert("", "end", values=(dvdid, filename, "扫描中", ""))

        elif status == 'completed':
            self.progress['value'] = 100
            self.status_label.config(text=f"扫描完成，共 {progress_data.get('total', 0)} 部影片")
            self.toolbar.set_scanning_state(False)

        elif status == 'error':
            self.status_label.config(text="扫描出错")
            self.toolbar.set_scanning_state(False)
            self.append_log(f"错误: {progress_data.get('message', '未知错误')}", "error")

    def append_log(self, message: str, level: str = "info"):
        """追加日志"""
        self.log_text.config(state="normal")

        # 根据级别设置颜色标签
        if level == "error":
            tag = "error"
        elif level == "warning":
            tag = "warning"
        elif level == "info":
            tag = "info"
        else:
            tag = "debug"

        self.log_text.insert("end", f"{message}\n", tag)
        self.log_text.see("end")  # 自动滚动到底部

        # 限制日志行数（保留最近 500 行）
        lines = int(self.log_text.index('end-1c').split('.')[0])
        if lines > 500:
            self.log_text.delete("1.0", f"{lines-500}.0")

        self.log_text.config(state="disabled")

    def update_movie_status(self, dvdid: str, status: str):
        """更新影片状态"""
        for item in self.movie_tree.get_children():
            current_dvdid = self.movie_tree.item(item)['values'][0]
            if current_dvdid == dvdid:
                self.movie_tree.item(item, values=(current_dvdid, self.movie_tree.item(item)['values'][1], status, self.movie_tree.item(item)['values'][3]))
                break

    def update_cover(self, image_path: str):
        """
        更新封面显示

        Args:
            image_path: 封面图片路径
        """
        try:
            from javsp_gui.services.image_service import ImageService

            if not image_path or not os.path.exists(image_path):
                self.cover_label.config(text="无封面", image="")
                self._current_cover_photo = None
                return

            # 加载并缩放图片 - 使用更合适的尺寸
            photo = ImageService.load_and_resize(image_path, max_width=280, max_height=400)

            # 更新标签
            self.cover_label.config(image=photo, text="")
            self._current_cover_photo = photo  # 保持引用防止垃圾回收

            logger.debug(f"封面显示成功: {image_path}")

        except FileNotFoundError:
            self.cover_label.config(text="文件不存在", image="")
            self._current_cover_photo = None
        except Exception as e:
            logger.error(f"封面加载失败: {image_path} - {e}", exc_info=True)
            self.cover_label.config(text=f"加载失败\n{str(e)[:30]}", image="")
            self._current_cover_photo = None

    def update_cover_from_url(self, url: str, dvdid: str, cover_dir: str = "covers"):
        """
        从 URL 下载并显示封面

        Args:
            url: 封面图片 URL
            dvdid: 影片番号
            cover_dir: 封面保存目录
        """
        from javsp_gui.services.image_service import ImageService

        # 确保封面目录存在
        ImageService.ensure_cover_dir(cover_dir)

        # 生成保存路径
        save_path = ImageService.get_cover_save_path(dvdid, cover_dir)

        # 如果已存在，直接显示
        if os.path.exists(save_path):
            self.update_cover(save_path)
            return

        # 异步下载（在后台线程中执行）
        import threading

        def download_and_show():
            success = ImageService.download_cover(url, save_path)
            if success:
                # 在主线程中更新 UI
                self.after(0, lambda: self.update_cover(save_path))
            else:
                self.after(0, lambda: self.cover_label.config(text="下载失败", image=""))

        thread = threading.Thread(target=download_and_show, daemon=True)
        thread.start()

    def clear_cover(self):
        """清除封面显示"""
        self.cover_label.config(text="封面预览", image="")
        self._current_cover_photo = None

    def update_movie_detail(self, dvdid: str, title: str, status: str):
        """
        更新影片详细信息

        Args:
            dvdid: 番号
            title: 标题
            status: 状态
        """
        self.dvdid_var.set(dvdid)
        self.title_var.set(title)
        self.status_var.set(status)
