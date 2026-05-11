"""
JavSP 业务逻辑封装类

集成原 JavSP 项目的核心刮削功能
"""

import sys
import os
import time
import threading
from queue import Queue
from typing import Callable, Optional, List, Dict
import logging

# 添加原 JavSP 项目路径到 Python 路径
# 使用环境变量或默认路径（支持 PyInstaller 打包后的环境）
if hasattr(sys, '_MEIPASS'):
    # PyInstaller 单文件 exe 运行时，资源解压到 _MEIPASS 临时目录
    base_path = sys._MEIPASS
else:
    # 开发模式：取当前文件的上两级目录（项目根目录）
    base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

JAVSP_PROJECT_PATH = os.environ.get('JAVSP_PATH')
if not JAVSP_PROJECT_PATH:
    # 优先查找同级的 JavSP-master
    candidate = os.path.join(base_path, 'JavSP-master')
    if os.path.exists(candidate):
        JAVSP_PROJECT_PATH = candidate
    else:
        # 回退到原始默认路径
        JAVSP_PROJECT_PATH = r"C:\Users\Administrator\Desktop\JavSP-master"

if JAVSP_PROJECT_PATH not in sys.path:
    sys.path.insert(0, JAVSP_PROJECT_PATH)

logger = logging.getLogger(__name__)


class JavSpEngine:
    """JavSP 业务逻辑封装类"""

    def __init__(self):
        self._is_running = False
        self._task_queue = Queue()
        self._result_callback: Optional[Callable] = None
        self._movies_cache: List = []  # 缓存扫描到的影片列表
        self._scan_directory: Optional[str] = None  # 存储扫描目录

    def scan_directory(
        self,
        directory: str,
        callback: Callable[[dict], None]
    ):
        """记录扫描目录"""
        self._scan_directory = directory
        """
        异步扫描目录中的影片文件

        Args:
            directory: 待扫描的目录路径
            callback: 进度回调函数，接收 {'current': int, 'total': int, 'movie': dict}
        """
        self._is_running = True
        self._movies_cache = []

        def worker():
            try:
                # 导入 JavSP 核心模块
                from javsp.config import Cfg
                from javsp.file import scan_movies

                logger.info(f"加载 JavSP 配置...")
                Cfg()  # 初始化配置

                logger.info(f"开始扫描目录: {directory}")
                movies = scan_movies(directory)  # 返回 Movie 对象列表

                total = len(movies)
                logger.info(f"扫描完成，找到 {total} 部影片")

                for idx, movie_obj in enumerate(movies, 1):
                    if not self._is_running:
                        break

                    # 将 JavSP Movie 对象转换为字典格式
                    # JavSP 的 Movie 类使用 files 列表存储影片路径，而非 filepath 属性
                    files = getattr(movie_obj, 'files', [])
                    movie_dict = {
                        'dvdid': getattr(movie_obj, 'dvdid', ''),
                        'cid': getattr(movie_obj, 'cid', ''),
                        'filename': getattr(movie_obj, 'basename', ''),
                        'path': files[0] if files else '',
                        'files': files,
                        'obj': movie_obj  # 保留原始对象引用
                    }

                    self._movies_cache.append(movie_dict)

                    # 通知进度
                    callback({
                        'current': idx,
                        'total': total,
                        'movie': movie_dict,
                        'status': 'scanning'
                    })

                callback({'status': 'completed', 'total': len(self._movies_cache), 'movies': self._movies_cache})

            except ImportError as e:
                error_msg = f"无法导入 JavSP 模块: {e}\n请确认 JavSP 项目路径正确: {JAVSP_PROJECT_PATH}"
                logger.error(error_msg, exc_info=True)
                callback({'status': 'error', 'message': error_msg})

            except Exception as e:
                logger.error(f"Scan error: {e}", exc_info=True)
                callback({'status': 'error', 'message': str(e)})

        # 在后台线程中执行
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

    def scrape_movie(self, movie: dict, callback: Callable[[dict], None]):
        """
        刮削单部影片的元数据

        Args:
            movie: Movie 字典对象（包含 'obj' 字段指向原始 Movie 对象）
            callback: 结果回调函数
        """
        def worker():
            try:
                import requests
                import threading
                from javsp.config import Cfg
                from javsp.web import CRAWLER_MAP
                from javsp.datatype import MovieInfo
                from javsp.web.exceptions import CrawlerError, WebsiteError

                # 获取原始 Movie 对象
                movie_obj = movie.get('obj')
                if not movie_obj:
                    from javsp.datatype import Movie
                    movie_obj = Movie(dvdid=movie.get('dvdid', ''))
                    movie_obj.basename = movie.get('filename', '')
                    movie_obj.filepath = movie.get('path', '')
                    if movie.get('path'):
                        movie_obj.files = [movie.get('path')]

                dvdid = movie.get('dvdid', 'Unknown')
                logger.info(f"开始刮削: {dvdid}")
                logger.debug(f"Movie 对象: dvdid={movie_obj.dvdid}, cid={getattr(movie_obj, 'cid', '')}")
                logger.debug(f"数据源: {getattr(movie_obj, 'data_src', 'normal')}")
                
                # 确保 dvdid 已设置
                if not movie_obj.dvdid:
                    movie_obj.dvdid = dvdid

                # 获取配置
                cfg = Cfg()
                data_src = getattr(movie_obj, 'data_src', 'normal')
                
                # 将 data_src 转换为字符串键
                if hasattr(data_src, 'value'):
                    data_src_key = data_src.value
                else:
                    data_src_key = str(data_src)
                
                logger.debug(f"数据源键: {data_src_key}")
                
                # 获取爬虫列表
                try:
                    crawler_mods = cfg.crawler.selection[data_src_key]
                except KeyError:
                    logger.warning(f"数据源 '{data_src_key}' 不存在，使用 'normal'")
                    data_src_key = 'normal'
                    crawler_mods = cfg.crawler.selection.normal
                
                # 转换为字符串列表
                crawler_keys = []
                for m in crawler_mods:
                    if hasattr(m, 'value'):
                        crawler_keys.append(m.value)
                    else:
                        crawler_keys.append(str(m))
                
                logger.info(f"使用爬虫列表: {crawler_keys}")
                retry_count = cfg.network.retry
                
                # 并行爬虫
                all_info = {}
                thread_pool = []
                lock = threading.Lock()
                
                def wrapper(parser, mod_name, info, retry):
                    for cnt in range(retry):
                        try:
                            parser(info)
                            setattr(info, 'success', True)
                            logger.debug(f"{mod_name}: 抓取完成")
                            # 存储成功结果
                            with lock:
                                all_info[mod_name] = info
                            break
                        except Exception as e:
                            logger.debug(f"{mod_name}: 第{cnt+1}次尝试失败: {e}")
                            if isinstance(e, requests.exceptions.RequestException):
                                continue
                            break
                
                for mod_id in crawler_mods:
                    mod_key = mod_id.value if hasattr(mod_id, 'value') else str(mod_id)
                    if mod_key not in CRAWLER_MAP:
                        logger.warning(f"爬虫 {mod_key} 未注册，跳过")
                        continue
                    
                    mod = CRAWLER_MAP[mod_key]
                    parser = getattr(mod, 'parse_data')
                    info = MovieInfo(movie_obj)
                    
                    th = threading.Thread(
                        target=wrapper,
                        name=mod_key,
                        args=(parser, mod_key, info, retry_count)
                    )
                    th.start()
                    thread_pool.append(th)
                
                # 等待所有爬虫完成
                try:
                    timeout = retry_count * cfg.network.timeout.total_seconds() if hasattr(cfg.network.timeout, 'total_seconds') else retry_count * 10
                except (AttributeError, TypeError):
                    timeout = retry_count * 10
                for th in thread_pool:
                    th.join(timeout=timeout)
                
                # 收集成功的结果
                all_info = {k: v for k, v in all_info.items() if hasattr(v, 'success')}
                
                if not all_info:
                    error_msg = f"所有数据源均无法获取番号 '{dvdid}' 的信息\n\n"
                    error_msg += "可能原因：\n"
                    error_msg += "1. 番号格式无法识别或不存在\n"
                    error_msg += "2. 数据源网站无法访问（检查代理设置）\n"
                    error_msg += "3. 爬虫选择配置不当\n\n"
                    error_msg += "建议：\n"
                    error_msg += "- 在网络设置中测试数据源连接\n"
                    error_msg += "- 检查爬虫优先级配置\n"
                    error_msg += "- 手动访问数据源网站确认番号是否存在"
                    
                    logger.error(f"{dvdid}: {error_msg}")
                    callback({
                        'status': 'failed',
                        'movie': movie,
                        'error': error_msg
                    })
                    return

                # 合并信息
                final_info = MovieInfo(movie_obj)
                attrs = [i for i in dir(final_info) if not i.startswith('_')]
                covers, big_covers = [], []
                
                for data in all_info.values():
                    for attr in attrs:
                        incoming = getattr(data, attr)
                        current = getattr(final_info, attr)
                        if attr == 'cover' and incoming and incoming not in covers:
                            covers.append(incoming)
                        elif attr == 'big_cover' and incoming and incoming not in big_covers:
                            big_covers.append(incoming)
                        elif not current and incoming:
                            setattr(final_info, attr, incoming)
                
                # JavDB 封面策略
                javdb_cover = getattr(all_info.get('javdb'), 'cover', None)
                if javdb_cover:
                    use_policy = cfg.crawler.use_javdb_cover
                    if use_policy == 'fallback':
                        if javdb_cover in covers:
                            covers.remove(javdb_cover)
                            covers.append(javdb_cover)
                    elif use_policy == 'no':
                        if javdb_cover in covers:
                            covers.remove(javdb_cover)
                
                setattr(final_info, 'covers', covers)
                setattr(final_info, 'big_covers', big_covers)
                if covers:
                    final_info.cover = covers[0]
                if big_covers:
                    final_info.big_cover = big_covers[0]
                if final_info.genre is None:
                    final_info.genre = []
                
                # 检查必需字段
                required_keys = cfg.crawler.required_keys
                for attr in required_keys:
                    if not getattr(final_info, attr, None):
                        error_msg = f"刮削结果不完整：缺少必需字段 '{attr}'\n\n"
                        error_msg += f"番号: {dvdid}\n"
                        error_msg += f"已获取字段: {[a for a in required_keys if getattr(final_info, a, None)]}\n"
                        error_msg += f"缺失字段: {[a for a in required_keys if not getattr(final_info, a, None)]}\n\n"
                        error_msg += "可能原因：数据源返回了不完整的元数据"
                        
                        logger.error(f"{dvdid}: {error_msg}")
                        callback({
                            'status': 'failed',
                            'movie': movie,
                            'error': error_msg
                        })
                        return

                # 女优艺名统一
                if cfg.crawler.normalize_actress_name:
                    try:
                        import json
                        from javsp.lib import resource_path
                        actress_alias_file = resource_path("data/actress_alias.json")
                        with open(actress_alias_file, "r", encoding="utf-8") as f:
                            alias_map = json.load(f)
                        
                        def resolve_alias(name):
                            for fixed_name, aliases in alias_map.items():
                                if name in aliases:
                                    return fixed_name
                            return name
                        
                        final_info.actress = [resolve_alias(a) for a in final_info.actress]
                    except Exception as e:
                        logger.debug(f"加载女优别名失败: {e}")

                # 转换为字典
                info_dict = self._movieinfo_to_dict(final_info)
                
                logger.info(f"刮削成功: {dvdid} - {info_dict.get('title', '')}")
                logger.debug(f"获取到信息: 标题={info_dict.get('title')}, 封面={bool(info_dict.get('cover'))}, 女优={len(info_dict.get('actress', []))}人, 类型={len(info_dict.get('genre', []))}个")

                callback({
                    'status': 'success',
                    'movie': movie,
                    'info': info_dict
                })

            except ImportError as e:
                error_msg = f"无法导入 JavSP 模块: {e}"
                logger.error(error_msg, exc_info=True)
                callback({
                    'status': 'failed',
                    'movie': movie,
                    'error': error_msg
                })

            except Exception as e:
                error_type = type(e).__name__
                error_details = str(e)
                logger.error(f"Scrape error for {movie.get('dvdid')}: {error_type}: {error_details}", exc_info=True)
                
                detailed_error = f"刮削过程发生异常\n\n"
                detailed_error += f"异常类型: {error_type}\n"
                detailed_error += f"异常信息: {error_details}\n\n"
                detailed_error += "可能原因：\n"
                detailed_error += "- 网络连接问题\n"
                detailed_error += "- 数据源网站结构变化\n"
                detailed_error += "- 番号识别错误\n\n"
                detailed_error += "详细错误信息（技术）：\n"
                detailed_error += f"{error_type}: {error_details}"
                
                callback({
                    'status': 'failed',
                    'movie': movie,
                    'error': detailed_error
                })

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

    def organize_movie(self, movie: dict, info: dict, callback: Callable[[dict], None]):
        """
        整理影片文件（移动文件、下载封面、生成NFO）

        Args:
            movie: Movie 字典对象
            info: 刮削到的元数据信息
            callback: 进度回调函数
        """
        def worker():
            try:
                from javsp.config import Cfg
                from javsp.image import valid_pic
                from javsp.web.base import download
                from javsp.nfo import write_nfo
                from javsp.cropper import get_cropper
                from javsp.lib import resource_path
                from javsp.file import replace_illegal_chars
                import shutil
                from PIL import Image
                
                cfg = Cfg()
                dvdid = movie.get('dvdid', 'Unknown')
                logger.info(f"开始整理文件: {dvdid}")
                
                # 1. 生成文件名和路径
                info_obj = self._dict_to_movieinfo(movie, info)
                d = {
                    'num': getattr(info_obj, 'dvdid', '') or getattr(info_obj, 'cid', ''),
                    'title': getattr(info_obj, 'title', ''),
                    'ori_title': getattr(info_obj, 'ori_title', '') or '',
                    'actress': ','.join(getattr(info_obj, 'actress', [])) or cfg.summarizer.default.actress,
                    'score': getattr(info_obj, 'score', ''),
                    'censor': 'uncensored' if getattr(info_obj, 'uncensored', False) else 'censored',
                    'serial': getattr(info_obj, 'serial', ''),
                    'director': getattr(info_obj, 'director', ''),
                    'producer': getattr(info_obj, 'producer', ''),
                    'publisher': getattr(info_obj, 'publisher', ''),
                    'label': getattr(info_obj, 'label', '').upper(),
                    'year': getattr(info_obj, 'publish_date', '')[:4] if getattr(info_obj, 'publish_date', '') else '',
                    'date': getattr(info_obj, 'publish_date', ''),
                }
                
                # 清理非法字符
                for k, v in d.items():
                    if isinstance(v, str):
                        d[k] = replace_illegal_chars(v.strip())
                
                # 生成输出目录和文件名
                copyd = d.copy()
                copyd['num'] = copyd['num'] + movie.get('attr_str', '')
                save_dir = os.path.normpath(cfg.summarizer.path.output_folder_pattern.format(**copyd)).strip()
                basename = os.path.normpath(cfg.summarizer.path.basename_pattern.format(**copyd)).strip()
                
                # 生成各种文件路径
                nfo_file = os.path.join(save_dir, cfg.summarizer.nfo.basename_pattern.format(**copyd) + '.nfo')
                fanart_file = os.path.join(save_dir, cfg.summarizer.fanart.basename_pattern.format(**copyd) + '.jpg')
                poster_file = os.path.join(save_dir, cfg.summarizer.cover.basename_pattern.format(**copyd) + '.jpg')
                
                logger.info(f"目标目录: {save_dir}")
                logger.info(f"目标文件名: {basename}")
                
                # 2. 创建输出目录
                if not os.path.exists(save_dir):
                    os.makedirs(save_dir, exist_ok=True)
                    logger.info(f"创建目录: {save_dir}")
                
                callback({'status': 'organizing', 'step': 'downloading_cover', 'movie': movie})
                
                # 3. 下载封面
                cover_url = info.get('cover', '') or info.get('big_cover', '')
                if cover_url and cfg.summarizer.cover.highres:
                    try:
                        logger.info(f"下载封面: {cover_url}")
                        download(cover_url, fanart_file)
                        if valid_pic(fanart_file):
                            logger.info("封面下载成功")
                        else:
                            logger.warning("封面验证失败")
                    except Exception as e:
                        logger.error(f"封面下载失败: {e}")
                
                callback({'status': 'organizing', 'step': 'cropping_poster', 'movie': movie})
                
                # 4. 裁剪封面生成海报
                if os.path.exists(fanart_file):
                    try:
                        cropper = get_cropper(cfg.summarizer.cover.crop.engine)
                        img = Image.open(fanart_file)
                        cropper.crop(img).save(poster_file)
                        logger.info("海报裁剪成功")
                    except Exception as e:
                        logger.error(f"海报裁剪失败: {e}")
                
                callback({'status': 'organizing', 'step': 'writing_nfo', 'movie': movie})
                
                # 5. 写入 NFO
                try:
                    # 设置 NFO 标题
                    nfo_title = cfg.summarizer.nfo.title_pattern.format(**d)
                    setattr(info_obj, 'nfo_title', nfo_title)
                    
                    # 创建临时 Movie 对象用于写入 NFO
                    from javsp.datatype import Movie
                    temp_movie = Movie(dvdid=dvdid)
                    temp_movie.info = info_obj
                    temp_movie.nfo_file = nfo_file
                    
                    write_nfo(info_obj, nfo_file)
                    logger.info("NFO 写入成功")
                except Exception as e:
                    logger.error(f"NFO 写入失败: {e}")
                
                callback({'status': 'organizing', 'step': 'moving_files', 'movie': movie})
                
                # 6. 移动文件
                if cfg.summarizer.move_files:
                    try:
                        video_file = movie.get('path', '')
                        if video_file and os.path.exists(video_file):
                            ext = os.path.splitext(video_file)[1]
                            new_video_path = os.path.join(save_dir, basename + ext)
                            
                            # 检查目标文件是否已存在
                            if os.path.exists(new_video_path):
                                logger.warning(f"目标文件已存在，跳过: {os.path.basename(new_video_path)}")
                            else:
                                # 移动视频文件
                                if cfg.summarizer.path.hard_link:
                                    os.link(video_file, new_video_path)
                                    logger.info(f"创建硬链接: {os.path.basename(video_file)} -> {os.path.basename(new_video_path)}")
                                else:
                                    shutil.move(video_file, new_video_path)
                                    logger.info(f"移动文件: {os.path.basename(video_file)} -> {os.path.basename(new_video_path)}")
                                
                                # 同步字幕文件
                                self._sync_subtitles(video_file, os.path.join(save_dir, basename))
                                
                                # 删除空目录
                                video_dir = os.path.dirname(video_file)
                                if os.path.exists(video_dir) and len(os.listdir(video_dir)) == 0:
                                    os.rmdir(video_dir)
                                    logger.info(f"删除空目录: {video_dir}")
                    except Exception as e:
                        logger.error(f"文件移动失败: {e}", exc_info=True)
                
                logger.info(f"整理完成: {save_dir}")
                callback({
                    'status': 'organized',
                    'movie': movie,
                    'save_dir': save_dir,
                    'nfo_file': nfo_file,
                    'poster_file': poster_file,
                    'fanart_file': fanart_file
                })
                
            except ImportError as e:
                error_msg = f"无法导入 JavSP 模块: {e}"
                logger.error(error_msg, exc_info=True)
                callback({'status': 'error', 'movie': movie, 'error': error_msg})
            
            except Exception as e:
                error_msg = f"文件整理失败: {str(e)}"
                logger.error(error_msg, exc_info=True)
                callback({'status': 'error', 'movie': movie, 'error': error_msg})
        
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
    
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
    
    def _dict_to_movieinfo(self, movie: dict, info_dict: dict):
        """将字典转换为 MovieInfo 对象"""
        from javsp.datatype import MovieInfo, Movie
        
        # 创建 Movie 对象
        movie_obj = Movie(dvdid=movie.get('dvdid', ''))
        movie_obj.basename = movie.get('filename', '')
        movie_obj.filepath = movie.get('path', '')
        if movie.get('path'):
            movie_obj.files = [movie.get('path')]
        
        # 创建 MovieInfo 对象
        info_obj = MovieInfo(movie_obj)
        
        # 填充属性
        for key, value in info_dict.items():
            if hasattr(info_obj, key):
                setattr(info_obj, key, value)
        
        return info_obj

    async def scrape_movie_async(self, movie: dict):
        """
        异步刮削单部影片（用于 asyncio 集成）

        Args:
            movie: Movie 字典对象

        Returns:
            刮削结果字典
        """
        import asyncio
        from concurrent.futures import ThreadPoolExecutor

        def sync_scrape():
            """同步包装器"""
            result = {}
            def callback(r):
                result['data'] = r

            self.scrape_movie(movie, callback)

            # 等待结果（最多 60 秒）
            for _ in range(120):  # 120 * 0.5s = 60s
                if result:
                    return result['data']
                time.sleep(0.5)

            raise TimeoutError("Scraping timeout")

        # 在线程池中运行
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            return await loop.run_in_executor(executor, sync_scrape)

    def _movieinfo_to_dict(self, info) -> dict:
        """
        将 JavSP MovieInfo 对象转换为字典

        Args:
            info: MovieInfo 对象或字典

        Returns:
            标准化的信息字典
        """
        if isinstance(info, dict):
            return info

        # 提取 MovieInfo 对象的属性
        return {
            'dvdid': getattr(info, 'dvdid', ''),
            'cid': getattr(info, 'cid', ''),
            'url': getattr(info, 'url', ''),
            'title': getattr(info, 'title', ''),
            'ori_title': getattr(info, 'ori_title', ''),
            'plot': getattr(info, 'plot', ''),
            'cover': getattr(info, 'cover', ''),
            'big_cover': getattr(info, 'big_cover', ''),
            'genre': getattr(info, 'genre', []),
            'genre_norm': getattr(info, 'genre_norm', []),
            'actress': getattr(info, 'actress', []),
            'actress_pics': getattr(info, 'actress_pics', {}),
            'director': getattr(info, 'director', ''),
            'producer': getattr(info, 'producer', ''),
            'publisher': getattr(info, 'publisher', ''),
            'serial': getattr(info, 'serial', ''),
            'score': getattr(info, 'score', ''),
            'duration': getattr(info, 'duration', ''),
            'publish_date': getattr(info, 'publish_date', ''),
            'preview_pics': getattr(info, 'preview_pics', []),
            'preview_video': getattr(info, 'preview_video', ''),
            'magnet': getattr(info, 'magnet', []),
            'uncensored': getattr(info, 'uncensored', False)
        }

    def get_movies_cache(self) -> List[dict]:
        """获取缓存的影片列表"""
        return self._movies_cache.copy()

    def get_scan_directory(self) -> Optional[str]:
        """获取扫描目录"""
        return self._scan_directory

    def stop(self):
        """停止所有正在执行的任务"""
        self._is_running = False
        logger.info("Engine stopped")
