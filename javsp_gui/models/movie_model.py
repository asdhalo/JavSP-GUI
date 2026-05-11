"""
影片数据模型
"""

from typing import Callable, List


class Observable:
    """可观察对象基类"""

    def __init__(self):
        self._observers: List[Callable] = []

    def add_observer(self, callback: Callable):
        self._observers.append(callback)

    def notify(self, data=None):
        for observer in self._observers:
            try:
                observer(data)
            except Exception as e:
                import logging
                logging.error(f"Observer error: {e}")


class MovieModel(Observable):
    """影片数据模型"""

    def __init__(self, dvdid: str = "", title: str = ""):
        super().__init__()
        self._dvdid = dvdid
        self._title = title
        self._status = "pending"  # pending/scraping/completed/failed
        self._cover_path = ""
        self._info = {}

    @property
    def dvdid(self) -> str:
        return self._dvdid

    @dvdid.setter
    def dvdid(self, value: str):
        self._dvdid = value
        self.notify({'field': 'dvdid', 'value': value})

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value
        self.notify({'field': 'title', 'value': value})

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str):
        self._status = value
        self.notify({'field': 'status', 'value': value})

    @property
    def cover_path(self) -> str:
        return self._cover_path

    @cover_path.setter
    def cover_path(self, value: str):
        self._cover_path = value
        self.notify({'field': 'cover_path', 'value': value})

    @property
    def info(self) -> dict:
        return self._info

    @info.setter
    def info(self, value: dict):
        self._info = value
        self.notify({'field': 'info', 'value': value})

    def to_dict(self) -> dict:
        return {
            'dvdid': self._dvdid,
            'title': self._title,
            'status': self._status,
            'cover_path': self._cover_path,
            'info': self._info
        }

    def from_dict(self, data: dict):
        self._dvdid = data.get('dvdid', '')
        self._title = data.get('title', '')
        self._status = data.get('status', 'pending')
        self._cover_path = data.get('cover_path', '')
        self._info = data.get('info', {})
