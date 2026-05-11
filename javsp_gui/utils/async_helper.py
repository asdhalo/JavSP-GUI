"""
Asyncio 与 Tkinter 集成助手
允许在 Tkinter 应用中安全地运行 async/await 代码
"""

import asyncio
import threading
from typing import Callable, Awaitable, Optional


class AsyncTkHelper:
    """
    asyncio 与 Tkinter 集成助手

    允许在 Tkinter 应用中安全地运行 async/await 代码
    """

    def __init__(self, app):
        self.app = app
        self._loop = None
        self._thread = None

    def start_async_loop(self):
        """在后台线程中启动 asyncio 事件循环"""
        def run_loop():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._loop.run_forever()

        self._thread = threading.Thread(target=run_loop, daemon=True)
        self._thread.start()

    def run_coroutine(self, coro: Awaitable, callback: Callable = None):
        """
        在 asyncio 事件中运行协程，并在完成后回调

        Args:
            coro: 要运行的协程
            callback: 完成后的回调函数（在主线程中执行）
        """
        if not self._loop:
            raise RuntimeError("Async loop not started")

        async def wrapper():
            try:
                result = await coro
                if callback:
                    # 切换到主线程执行回调
                    self.app.after(0, lambda: callback(result))
            except Exception as e:
                if callback:
                    self.app.after(0, lambda: callback(None, e))

        asyncio.run_coroutine_threadsafe(wrapper(), self._loop)

    def stop(self):
        """停止异步事件循环"""
        if self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._thread:
            self._thread.join(timeout=2)
