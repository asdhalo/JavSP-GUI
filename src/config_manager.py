"""
config_manager.py - 配置管理模块

管理 JavSP 的 config.yaml 文件，支持 GUI 控件与配置的双向绑定。
"""

import os
import yaml


DEFAULT_CONFIG = {
    "scanner": {
        "ignored_id_pattern": [
            "(144|240|360|480|720|1080)[Pp]",
            "[24][Kk]",
            "\\w+2048\\.com",
            "Carib(beancom)?",
            "[^a-z\\d](f?hd|lt)[^a-z\\d]"
        ],
        "input_directory": None,
        "filename_extensions": [".3gp", ".avi", ".f4v", ".flv", ".iso", ".m2ts", ".m4v", ".mkv", ".mov", ".mp4", ".mpeg", ".rm", ".rmvb", ".ts", ".vob", ".webm", ".wmv", ".strm", ".mpg"],
        "ignored_folder_name_pattern": ["^\\.", "^#recycle$", "^#整理完成$", "^#不要扫描$"],
        "minimum_size": "232MiB",
        "skip_nfo_dir": True,
        "manual": False
    },
    "network": {
        "proxy_server": None,
        "proxy_free": {
            "avsox": "https://avsox.host",
            "javbus": "https://www.javbus.com",
            "javdb": "https://javdb.com",
            "javlib": "https://www.javlibrary.com"
        },
        "retry": 3,
        "timeout": "PT10S"
    },
    "crawler": {
        "selection": {
            "normal": ["airav", "avsox", "javbus", "javdb", "javlib", "jav321", "mgstage", "prestige"],
            "fc2": ["fc2", "avsox", "javdb", "javmenu", "fc2ppvdb"],
            "cid": ["fanza"],
            "getchu": ["dl_getchu"],
            "gyutto": ["gyutto"]
        },
        "required_keys": ["cover", "title"],
        "hardworking": True,
        "respect_site_avid": True,
        "fc2fan_local_path": None,
        "sleep_after_scraping": "PT1S",
        "use_javdb_cover": "fallback",
        "normalize_actress_name": True
    },
    "summarizer": {
        "move_files": True,
        "path": {
            "output_folder_pattern": "#整理完成/{actress}/[{num}] {title}",
            "basename_pattern": "{num}",
            "length_maximum": 250,
            "length_by_byte": True,
            "max_actress_count": 10,
            "hard_link": False
        },
        "title": {
            "remove_trailing_actor_name": True
        },
        "default": {
            "title": "#未知标题",
            "actress": "#未知女优",
            "series": "#未知系列",
            "director": "#未知导演",
            "producer": "#未知制作商",
            "publisher": "#未知发行商"
        },
        "nfo": {
            "basename_pattern": "movie",
            "title_pattern": "{num} {title}",
            "custom_genres_fields": ["{genre}", "{censor}"],
            "custom_tags_fields": ["{genre}", "{censor}"]
        },
        "censor_options_representation": ["无码", "有码", "打码情况未知"],
        "cover": {
            "basename_pattern": "poster",
            "highres": True,
            "add_label": False,
            "crop": {
                "on_id_pattern": [
                    "^\\d{6}[-_]\\d{3}$",
                    "^ARA",
                    "^SIRO",
                    "^GANA",
                    "^MIUM",
                    "^HHL"
                ],
                "engine": None
            }
        },
        "fanart": {
            "basename_pattern": "fanart"
        },
        "extra_fanarts": {
            "enabled": True,
            "scrap_interval": "PT1.5S"
        }
    },
    "translator": {
        "engine": None,
        "fields": {
            "title": True,
            "plot": True
        }
    },
    "other": {
        "interactive": False,
        "check_update": True,
        "auto_update": False
    }
}


def get_resource_path(relative_path):
    """获取资源文件的绝对路径，兼容 PyInstaller 打包后的资源路径。"""
    import sys
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


class ConfigManager:

    def __init__(self, config_path=None, output_path=None):
        if config_path is None:
            config_path = get_resource_path("tools/config.yml")
        self.config_path = config_path
        if output_path is None:
            output_path = get_resource_path("javsp_gui_config.yml")
        self.output_path = output_path
        self._ensure_config_exists()

    def _ensure_config_exists(self):
        """确保配置文件存在。
        如果 tools/config.yml 存在则直接使用（不修改），
        否则后续操作使用内置默认配置（也不写入 tools/ 目录）。"""
        # tools/config.yml 由 JavSP 自行管理，GUI 只读不写
        pass

    def load(self):
        """
        读取 YAML 文件。

        Returns:
            dict: 嵌套字典，若文件不存在返回空字典
        """
        if not os.path.exists(self.config_path):
            return {}

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except Exception:
            return {}

    def get_generated_config_path(self):
        """获取生成的配置文件路径（外部文件，不影响原始 tools/config.yml）"""
        return self.output_path

    def save(self, data):
        """
        将嵌套字典写入外部配置文件。
        原始 tools/config.yml 不会被修改。

        Args:
            data: 嵌套字典
        """
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

        with open(self.output_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, allow_unicode=True, sort_keys=False)

    def get_default(self):
        """返回硬编码的默认配置字典。"""
        import copy
        return copy.deepcopy(DEFAULT_CONFIG)