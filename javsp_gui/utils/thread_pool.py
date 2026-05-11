"""
线程池管理器（2026 优化版）
"""

import concurrent.futures
from typing import Callable, Optional
import logging

logger = logging.getLogger(__name__)


class ThreadPoolManager:
    """线程池管理器（2026 优化版）"""

    def __init__(self, max_workers: int = 4, thread_name_prefix: str = "JavSPWorker"):
        self.executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix=thread_name_prefix
        )
        self._pending_futures = []

    def submit(
        self,
        fn: Callable,
        *args,
        callback: Optional[Callable] = None,
        error_callback: Optional[Callable] = None,
        **kwargs
    ) -> concurrent.futures.Future:
        """
        提交异步任务

        Args:
            fn: 要执行的函数
            *args: 位置参数
            callback: 成功后的回调函数（在主线程中执行）
            error_callback: 失败后的回调函数
            **kwargs: 关键字参数

        Returns:
            Future 对象
        """
        future = self.executor.submit(fn, *args, **kwargs)

        def done_callback(fut):
            try:
                result = fut.result()
                if callback:
                    # 需要在主线程中执行回调
                    from javsp_gui.app import get_app_instance
                    app = get_app_instance()
                    app.after(0, lambda: callback(result))
            except Exception as e:
                logger.error(f"Task failed: {e}", exc_info=True)
                if error_callback:
                    from javsp_gui.app import get_app_instance
                    app = get_app_instance()
                    app.after(0, lambda: error_callback(e))

        future.add_done_callback(done_callback)
        self._pending_futures.append(future)
        return future

    def shutdown(self, wait: bool = True, cancel_futures: bool = False):
        """
        关闭线程池

        Args:
            wait: 是否等待所有任务完成
            cancel_futures: 是否取消未开始的任务（Python 3.9+）
        """
        if cancel_futures:
            # 取消所有待执行的任务
            for future in self._pending_futures:
                future.cancel()

        self.executor.shutdown(wait=wait, cancel_futures=cancel_futures)
        self._pending_futures.clear()
