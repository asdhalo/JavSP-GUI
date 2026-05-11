"""
事件总线模块 - 用于模块间通信
"""

from collections import defaultdict
from typing import Callable, Dict, List
import logging

logger = logging.getLogger(__name__)


class EventBus:
    """轻量级事件总线（2026 优化版）"""

    def __init__(self):
        self._listeners: Dict[str, List[Callable]] = defaultdict(list)

    def subscribe(self, event_name: str, callback: Callable):
        """订阅事件"""
        self._listeners[event_name].append(callback)

    def unsubscribe(self, event_name: str, callback: Callable):
        """取消订阅"""
        if callback in self._listeners[event_name]:
            self._listeners[event_name].remove(callback)

    def publish(self, event_name: str, data=None):
        """发布事件"""
        for callback in self._listeners[event_name]:
            try:
                callback(data)
            except Exception as e:
                logger.error(f"Event handler error for '{event_name}': {e}", exc_info=True)

    def clear(self):
        """清空所有订阅"""
        self._listeners.clear()


# 全局实例
event_bus = EventBus()
