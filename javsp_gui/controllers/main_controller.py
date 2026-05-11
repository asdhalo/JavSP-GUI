"""
主控制器 - 协调视图和服务
"""

import logging
import os
import shutil
from pathlib import Path
from javsp_gui.services.javsp_engine import JavSpEngine
from javsp_gui.services.image_service import ImageService
from javsp_gui.models.movie_model import MovieModel
from javsp_gui.utils.thread_pool import ThreadPoolManager
from javsp_gui.utils.event_bus import event_bus

logger = logging.getLogger(__name__)


class MainController:
    """主控制器：协调视图和服务"""

    def __init__(self, app):
        self.app = app
        self.engine = JavSpEngine()  # 业务引擎
        self.movie_list = []  # 影片列表
        self.thread_pool = ThreadPoolManager(max_workers=3)  # 线程池
        self._config_cache = {}  # 配置缓存
        self.output_directory = None  # 输出目录

        # 视图引用（延迟初始化）
        self.main_view = None

    def setup_views(self):
        """初始化所有视图"""
        from javsp_gui.views.main_window import MainWindowView

        self.main_view = MainWindowView(self.app, self)
        self.main_view.pack(fill="both", expand=True)

    def _load_config(self):
        """加载配置文件（带缓存）"""
        if self._config_cache:
            return self._config_cache
        
        import yaml
        import sys
        
        # 优先从 PyInstaller 打包后的临时目录查找，再回退到当前工作目录
        candidates = ["config.yml"]
        if hasattr(sys, '_MEIPASS'):
            candidates.insert(0, os.path.join(sys._MEIPASS, "config.yml"))
        
        config_path = None
        for p in candidates:
            if os.path.exists(p):
                config_path = p
                break
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                self._config_cache = yaml.safe_load(f) or {}
        except Exception as e:
            logger.warning(f"加载配置文件失败: {e}")
            self._config_cache = {}
        
        return self._config_cache

    def start_scanning(self, directory: str, output_directory: str = None):
        """启动扫描任务"""
        logger.info(f"开始扫描目录: {directory}")
        self.main_view.append_log(f"开始扫描: {directory}", "info")
        
        # 保存输出目录
        self.output_directory = output_directory
        if output_directory:
            self.main_view.append_log(f"输出目录: {output_directory}", "info")

        # 清空现有列表
        for item in self.main_view.movie_tree.get_children():
            self.main_view.movie_tree.delete(item)

        # 委托给 Service 层执行
        self.engine.scan_directory(directory, callback=self._on_scan_progress)

    def _on_scan_progress(self, progress: dict):
        """扫描进度回调（在后台线程中调用）"""
        # 使用 after 方法切换到主线程更新 UI
        self.app.after(0, lambda: self._update_scan_progress(progress))

    def _update_scan_progress(self, progress: dict):
        """在主线程中更新扫描进度"""
        status = progress.get('status', '')

        if status == 'scanning':
            movie = progress.get('movie', {})
            dvdid = movie.get('dvdid', '')
            filename = movie.get('filename', '')

            # 添加到影片列表
            movie_model = MovieModel(dvdid=dvdid, title="")
            self.movie_list.append(movie_model)

            # 更新 UI
            self.main_view.movie_tree.insert("", "end", values=(dvdid, filename, "待刮削", ""))

        elif status == 'completed':
            total = progress.get('total', 0)
            self.main_view.append_log(f"扫描完成，共发现 {total} 部影片", "info")
            self.main_view.toolbar.set_scanning_state(False)

            # 自动开始刮削
            self._start_scraping()

        elif status == 'error':
            message = progress.get('message', '未知错误')
            self.main_view.append_log(f"扫描出错: {message}", "error")
            self.main_view.toolbar.set_scanning_state(False)

    def _start_scraping(self):
        """开始刮削元数据"""
        self.main_view.append_log("开始刮削元数据...", "info")

        for movie_model in self.movie_list:
            # 从引擎缓存中获取完整的影片信息（包含原始对象）
            movie_dict = None
            for cached_movie in self.engine.get_movies_cache():
                if cached_movie['dvdid'] == movie_model.dvdid:
                    movie_dict = cached_movie
                    break

            if not movie_dict:
                # 如果缓存中没有，创建基本字典
                movie_dict = {
                    'dvdid': movie_model.dvdid,
                    'filename': '',
                    'path': '',
                    'obj': None
                }

            # 提交刮削任务
            self.thread_pool.submit(
                self._scrape_single_movie,
                movie_dict,
                movie_model
            )

    def _scrape_single_movie(self, movie_dict: dict, movie_model: MovieModel):
        """
        刮削单部影片（包装方法，用于线程池）

        Args:
            movie_dict: 影片字典
            movie_model: 影片模型
        """
        # 更新状态为刮削中
        self.app.after(0, lambda: self.main_view.update_movie_status(movie_model.dvdid, "刮削中"))

        # 定义回调函数
        def on_complete(result):
            self.app.after(0, lambda: self._on_scrape_complete(result, movie_model))

        def on_error(error):
            self.app.after(0, lambda: self._on_scrape_error(error, movie_model))

        # 调用引擎的刮削方法
        self.engine.scrape_movie(movie_dict, callback=lambda r: on_complete(r))

    def _on_scrape_complete(self, result: dict, movie_model: MovieModel):
        """刮削完成的回调（在主线程中执行）"""
        cfg = self._load_config()
        
        if result['status'] == 'success':
            info = result['info']
            movie_model.title = info.get('title', '')
            movie_model.status = "completed"
            movie_model.info = info

            # 更新 UI 显示
            self.main_view.update_movie_detail(
                dvdid=movie_model.dvdid,
                title=movie_model.title,
                status="已完成"
            )
            # 更新树视图状态
            self.main_view.update_movie_status(movie_model.dvdid, "已完成")

            # 下载并显示封面
            cover_url = info.get('cover', '') or info.get('big_cover', '')
            if cover_url:
                movie_model.cover_url = cover_url
                self.main_view.update_cover_from_url(cover_url, movie_model.dvdid)

            # 下载剧照（仅在配置启用时）
            if cfg.get('summarizer', {}).get('extra_fanarts', {}).get('enabled', False):
                preview_pics = info.get('preview_pics', [])
                if preview_pics:
                    self._download_extra_fanarts(preview_pics, movie_model.dvdid, info)

            # 整理文件（移动/重命名）
            self._organize_files(movie_model, info)

            self.main_view.append_log(f"✅ 刮削成功: {movie_model.dvdid} - {movie_model.title}", "info")
        else:
            movie_model.status = "failed"
            error = result.get('error', '未知错误')
            self.main_view.append_log(f"❌ 刮削失败: {movie_model.dvdid} - {error}", "error")
            # 更新树视图状态
            self.main_view.update_movie_status(movie_model.dvdid, "刮削失败")

    def _download_extra_fanarts(self, preview_pics: list, dvdid: str, info: dict = None):
        """下载剧照（仅在配置启用时调用）"""
        cfg = self._load_config()
        
        # 再次检查是否启用剧照下载
        if not cfg.get('summarizer', {}).get('extra_fanarts', {}).get('enabled', False):
            logger.debug(f"剧照下载已禁用，跳过: {dvdid}")
            return
        
        # 获取输出目录 - 使用与文件整理相同的路径逻辑
        summarizer = cfg.get('summarizer', {})
        path_cfg = summarizer.get('path', {})
        output_pattern = path_cfg.get('output_folder_pattern', '{actress}/[{num}] {title}')
        
        # 构建用于格式化的字典
        d = {}
        if info:
            d['num'] = dvdid
            d['title'] = info.get('title', '#未知标题')
            actress_list = info.get('actress', [])
            max_count = path_cfg.get('max_actress_count', 10)
            if actress_list and len(actress_list) > max_count:
                actress_list = actress_list[:max_count] + ['…']
            d['actress'] = ','.join(actress_list) if actress_list else summarizer.get('default', {}).get('actress', '#未知女优')
        else:
            d['num'] = dvdid
            d['title'] = dvdid
            d['actress'] = summarizer.get('default', {}).get('actress', '#未知女优')
        
        # 清理非法字符
        import re
        illegal_char_pattern = re.compile(r'[<>:"/\\|?*\x00-\x08\x0b-\x0c\x0e-\x1f]')
        for k, v in d.items():
            if isinstance(v, str):
                d[k] = illegal_char_pattern.sub('', v.strip())
        
        # 获取输出目录根目录
        root_output_dir = self.output_directory
        if not root_output_dir:
            root_output_dir = cfg.get('summarizer', {}).get('output_directory', None)
        if not root_output_dir:
            # 回退到输入目录
            root_output_dir = cfg.get('scanner', {}).get('input_directory', None)
            if not root_output_dir:
                # 尝试从缓存中获取原始文件路径
                for cached in self.engine.get_movies_cache():
                    if cached.get('dvdid') == dvdid:
                        root_output_dir = os.path.dirname(cached.get('path', ''))
                        break
            if not root_output_dir:
                root_output_dir = os.getcwd()
        
        # 生成实际路径
        relative_save_dir = output_pattern.format(**d).strip()
        save_dir = os.path.join(root_output_dir, relative_save_dir)
        save_dir = os.path.normpath(save_dir)
        
        # 确保目录存在
        os.makedirs(save_dir, exist_ok=True)
        
        logger.info(f"开始下载剧照到: {save_dir}")
        
        # 下载剧照
        for idx, pic_url in enumerate(preview_pics, 1):
            pic_path = os.path.join(save_dir, f"{dvdid}-p{idx}.jpg")
            if os.path.exists(pic_path):
                logger.debug(f"剧照已存在，跳过: {pic_path}")
                continue
            
            def download_pic(url, path):
                try:
                    success = ImageService.download_cover(url, path)
                    if success:
                        logger.info(f"剧照下载成功: {path}")
                    else:
                        logger.warning(f"剧照下载失败: {url}")
                except Exception as e:
                    logger.error(f"剧照下载出错: {e}")
            
            self.thread_pool.submit(download_pic, pic_url, pic_path)
    
    def _organize_files(self, movie_model: MovieModel, info: dict):
        """整理文件（移动/重命名 + 生成 NFO + 下载封面）"""
        cfg = self._load_config()
        
        summarizer = cfg.get('summarizer', {})
        
        # 检查是否启用文件移动
        if not summarizer.get('move_files', True):
            logger.info(f"文件移动已禁用，跳过整理: {movie_model.dvdid}")
            return
        
        # 获取原始文件路径
        movie_path = ''
        # 尝试从引擎缓存中查找
        for cached in self.engine.get_movies_cache():
            if cached.get('dvdid') == movie_model.dvdid:
                movie_path = cached.get('path', '')
                break
        
        # 如果还是没有找到，尝试从 movie_model 本身的属性获取
        if not movie_path and hasattr(movie_model, 'filepath'):
            movie_path = movie_model.filepath
        
        # 检查文件是否存在
        file_exists = movie_path and os.path.exists(movie_path)
        if not file_exists:
            logger.warning(f"未找到影片文件: {movie_model.dvdid}，将仅生成元数据文件")
        
        logger.info(f"原始文件路径: {movie_path}, 存在: {file_exists}")
        
        # 根据原项目逻辑生成文件名和目录结构
        # 构建用于格式化的字典
        d = {}
        d['num'] = movie_model.dvdid
        d['title'] = info.get('title', summarizer.get('default', {}).get('title', '#未知标题'))
        d['rawtitle'] = info.get('ori_title', '') or d['title']
        
        # 处理女优
        actress_list = info.get('actress', [])
        max_count = summarizer.get('path', {}).get('max_actress_count', 10)
        if actress_list and len(actress_list) > max_count:
            actress_list = actress_list[:max_count] + ['…']
        d['actress'] = ','.join(actress_list) if actress_list else summarizer.get('default', {}).get('actress', '#未知女优')
        
        # 其他字段
        d['score'] = info.get('score', '0')
        censor_options = summarizer.get('censor_options_representation', ['无码', '有码', '打码情况未知'])
        d['censor'] = censor_options[1 if info.get('uncensored') else 0]
        d['serial'] = info.get('serial', '') or summarizer.get('default', {}).get('series', '#未知系列')
        d['director'] = info.get('director', '') or summarizer.get('default', {}).get('director', '#未知导演')
        d['producer'] = info.get('producer', '') or summarizer.get('default', {}).get('producer', '#未知制作商')
        d['publisher'] = info.get('publisher', '') or summarizer.get('default', {}).get('publisher', '#未知发行商')
        d['date'] = info.get('publish_date', '0000-00-00')
        d['year'] = d['date'].split('-')[0] if d['date'] else '0000'
        
        # 番号标签
        num_items = d['num'].split('-')
        d['label'] = num_items[0] if len(num_items) > 1 else '---'
        
        # 类型
        genre_list = info.get('genre_norm', []) or info.get('genre', [])
        d['genre'] = ','.join(genre_list) if genre_list else ''
        
        # 清理非法字符
        import re
        illegal_char_pattern = re.compile(r'[<>:"/\\|?*\x00-\x08\x0b-\x0c\x0e-\x1f]')
        for k, v in d.items():
            if isinstance(v, str):
                d[k] = illegal_char_pattern.sub('', v.strip())
        
        # 添加番号属性（如-C, -U等）
        copyd = d.copy()
        # 原项目中这里会添加属性字符串，这里简化处理
        
        # 获取输出目录根目录
        root_output_dir = self.output_directory
        if not root_output_dir:
            root_output_dir = cfg.get('summarizer', {}).get('output_directory', None)
        if not root_output_dir:
            # 回退到输入目录
            root_output_dir = self.engine.get_scan_directory() or cfg.get('scanner', {}).get('input_directory', None)
            if not root_output_dir:
                # 如果配置中没有指定输入目录，则使用原始文件所在的目录
                if file_exists:
                    root_output_dir = os.path.dirname(movie_path)
                else:
                    # 如果文件不存在，使用当前工作目录
                    root_output_dir = os.getcwd()
        
        logger.info(f"输出根目录: {root_output_dir}")
        
        # 生成保存目录和文件名 - 使用输出目录作为根目录
        output_pattern = summarizer.get('path', {}).get('output_folder_pattern', '{actress}/[{num}] {title}')
        basename_pattern = summarizer.get('path', {}).get('basename_pattern', '{num}')
        
        # 使用输出目录作为根目录
        relative_save_dir = output_pattern.format(**copyd).strip()
        save_dir = os.path.join(root_output_dir, relative_save_dir)
        save_dir = os.path.normpath(save_dir)
        
        # 计算文件基础名
        basename = os.path.normpath(basename_pattern.format(**copyd)).strip()
        
        logger.info(f"目标目录: {save_dir}")
        logger.info(f"目标文件名: {basename}")
        
        # 创建目标目录
        os.makedirs(save_dir, exist_ok=True)
        
        # 生成各种文件路径
        nfo_basename = summarizer.get('nfo', {}).get('basename_pattern', 'movie')
        cover_basename = summarizer.get('cover', {}).get('basename_pattern', 'poster')
        fanart_basename = summarizer.get('fanart', {}).get('basename_pattern', 'fanart')
        
        nfo_file = os.path.join(save_dir, f"{nfo_basename}.nfo")
        poster_file = os.path.join(save_dir, f"{cover_basename}.jpg")
        fanart_file = os.path.join(save_dir, f"{fanart_basename}.jpg")
        
        # 移动/复制影片文件（仅当文件存在时）
        if file_exists:
            ext = os.path.splitext(movie_path)[1]
            new_movie_path = os.path.join(save_dir, f"{basename}{ext}")
            
            try:
                hard_link = summarizer.get('path', {}).get('hard_link', False)
                if hard_link:
                    os.link(movie_path, new_movie_path)
                    logger.info(f"硬链接创建成功: {new_movie_path}")
                else:
                    shutil.move(movie_path, new_movie_path)
                    logger.info(f"文件移动成功: {os.path.basename(movie_path)} -> {os.path.basename(new_movie_path)}")
                    
                    # 同步字幕文件
                    self._sync_subtitles(movie_path, os.path.join(save_dir, basename))
                    
                    # 删除空目录
                    video_dir = os.path.dirname(movie_path)
                    if os.path.exists(video_dir) and len(os.listdir(video_dir)) == 0:
                        try:
                            os.rmdir(video_dir)
                            logger.info(f"删除空目录: {video_dir}")
                        except Exception:
                            pass
            except Exception as e:
                # 如果移动失败，尝试复制
                try:
                    shutil.copy2(movie_path, new_movie_path)
                    logger.info(f"文件复制成功: {new_movie_path}")
                    
                    # 即使复制成功，也尝试同步字幕
                    self._sync_subtitles(movie_path, os.path.join(save_dir, basename))
                except Exception as e2:
                    logger.error(f"文件整理失败: {e2}")
                    # 即使文件移动失败，也要继续生成其他文件
        else:
            logger.info(f"影片文件不存在，跳过移动/复制: {movie_model.dvdid}")
        
        # 下载封面
        cover_url = info.get('cover', '') or info.get('big_cover', '')
        if cover_url:
            try:
                success = ImageService.download_cover(cover_url, poster_file)
                if success:
                    logger.info(f"封面下载成功: {poster_file}")
                    # 如果开启了高清封面，也下载到 fanart_file
                    if summarizer.get('cover', {}).get('highres', True):
                        success = ImageService.download_cover(cover_url, fanart_file)
                        if success:
                            logger.info(f"高清封面下载成功: {fanart_file}")
            except Exception as e:
                logger.error(f"封面下载失败: {e}")
        
        # 生成 NFO
        nfo_cfg = summarizer.get('nfo', {})
        if nfo_cfg.get('enabled', True):
            try:
                self._generate_nfo(info, movie_model.dvdid, nfo_file, nfo_cfg, d['title'])
            except Exception as e:
                logger.error(f"NFO 生成失败: {e}")
        
        self.main_view.append_log(f"📁 文件整理完成: {save_dir}", "info")
    
    def _sync_subtitles(self, video_src: str, video_dst_base: str):
        """扫描并同步整理配套字幕"""
        video_dir = os.path.dirname(video_src)
        video_name_no_ext = os.path.splitext(os.path.basename(video_src))[0].lower()
        sub_exts = {'.srt', '.ass', '.ssa', '.vtt', '.sub', '.idx'}
        
        try:
            for f in os.listdir(video_dir):
                f_name, f_ext = os.path.splitext(f)
                if f_ext.lower() in sub_exts and f_name.lower() == video_name_no_ext:
                    sub_src = os.path.join(video_dir, f)
                    sub_dst = video_dst_base + f_ext
                    if os.path.exists(sub_src):
                        shutil.move(sub_src, sub_dst)
                        logger.info(f"移动字幕: {f} -> {os.path.basename(sub_dst)}")
        except Exception as e:
            logger.warning(f"整理字幕时出错: {e}")
    
    def _generate_nfo(self, info: dict, dvdid: str, nfo_path: str, nfo_cfg: dict, nfo_title: str):
        """生成 NFO 文件"""
        from datetime import datetime
        
        nfo_basename = nfo_cfg.get('basename_pattern', 'movie')
        title_pattern = nfo_cfg.get('title_pattern', '{num} {title}')
        
        # 使用传递过来的 nfo_title
        nfo_title = title_pattern.replace('{num}', dvdid).replace('{title}', nfo_title)
        
        # 构建 NFO 内容（Emby/Jellyfin 格式）
        nfo_content = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<movie>
  <title>{nfo_title}</title>
  <originaltitle>{info.get('ori_title', '')}</originaltitle>
  <plot>{info.get('plot', '')}</plot>
  <runtime>{info.get('duration', '')}</runtime>
  < premiered>{info.get('publish_date', '')}</premiered>
  <tagline>{','.join(info.get('genre', []))}</tagline>
"""
        
        # 添加女优
        for actress in info.get('actress', []):
            nfo_content += f"  <actor>\n    <name>{actress}</name>\n  </actor>\n"
        
        # 添加类型
        for genre in info.get('genre', []):
            nfo_content += f"  <genre>{genre}</genre>\n"
        
        # 添加制作商/发行商
        if info.get('producer'):
            nfo_content += f"  <studio>{info['producer']}</studio>\n"
        if info.get('publisher'):
            nfo_content += f"  <publisher>{info['publisher']}</publisher>\n"
        if info.get('director'):
            nfo_content += f"  <director>{info['director']}</director>\n"
        
        nfo_content += """</movie>
"""
        
        # 写入文件
        with open(nfo_path, 'w', encoding='utf-8') as f:
            f.write(nfo_content)
        
        logger.info(f"NFO 生成成功: {nfo_path}")

    def _on_scrape_error(self, error: Exception, movie_model: MovieModel):
        """错误处理"""
        movie_model.status = "error"
        self.main_view.append_log(f"⚠️ 刮削异常: {movie_model.dvdid} - {str(error)}", "error")
        # 更新树视图状态
        self.main_view.update_movie_status(movie_model.dvdid, "刮削异常")

    def stop_scanning(self):
        """停止扫描"""
        logger.info("用户请求停止扫描")
        self.engine.stop()
        self.thread_pool.shutdown(wait=False, cancel_futures=True)
        self.main_view.append_log("已停止扫描", "warning")

    def stop_all_tasks(self):
        """停止所有任务（窗口关闭时调用）"""
        logger.info("停止所有任务")
        self.engine.stop()
        self.thread_pool.shutdown(wait=False, cancel_futures=True)
