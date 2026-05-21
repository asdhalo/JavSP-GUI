"""
runner.py - JavSP 子进程封装（核心引擎）

封装对 JavSP 命令行的调用，提供线程安全的运行与停止能力。
"""

import os
import sys
import re
import subprocess
import threading


def get_resource_path(relative_path):
    """获取资源文件的绝对路径，兼容 PyInstaller 打包后的资源路径。"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


def _needs_ascii_path(path):
    """检查路径是否包含非ASCII字符（会导致JavSP在中文系统上编码崩溃）"""
    try:
        path.encode('ascii')
        return False
    except UnicodeEncodeError:
        return True


def _create_junction(target_dir, junction_dir):
    """在Windows上创建目录 junction"""
    if os.name != 'nt':
        return False
    target = os.path.abspath(target_dir)
    junction = os.path.abspath(junction_dir)
    if os.path.exists(junction):
        subprocess.run(['cmd', '/c', 'rmdir', junction],
                       capture_output=True, timeout=10)
    result = subprocess.run(
        ['cmd', '/c', 'mklink', '/J', junction, target],
        capture_output=True, text=True, timeout=10
    )
    return result.returncode == 0


def _remove_junction(junction_dir):
    """删除Windows junction"""
    if os.path.exists(junction_dir):
        subprocess.run(['cmd', '/c', 'rmdir', junction_dir],
                       capture_output=True, timeout=10)


class JavSPRunner(threading.Thread):
    """
    JavSP 子进程运行器。
    
    在独立线程中执行 JavSP 命令，通过回调函数向 GUI 推送日志和状态更新。
    """
    
    def __init__(self, log_callback, status_callback):
        """
        初始化运行器。
        
        Args:
            log_callback: 接收 (line_text, level) 的回调，level 为 "info"/"error"/"warning"/"debug"
            status_callback: 接收状态字符串的回调，如 "running"/"finished"/"stopped"/"error"
        """
        super().__init__(daemon=True)
        self.log_callback = log_callback
        self.status_callback = status_callback
        self.process = None
        self._junction_dir = None
        self._stop_event = threading.Event()
    
    def run_task(self, target_dir, config_path, extra_args=None):
        """
        准备任务参数。实际执行在 run() 方法中进行。
        
        Args:
            target_dir: 影片目录路径
            config_path: 配置文件路径
            extra_args: 额外的命令行参数列表
        """
        if extra_args is None:
            extra_args = []
        
        self._junction_dir = None
        actual_dir = target_dir
        
        try:
            # 获取 JavSP 可执行文件路径
            exe_path = get_resource_path("tools/javsp.exe")
            
            # 如果路径含非ASCII字符，创建 junction 避免编码问题
            if _needs_ascii_path(target_dir):
                try:
                    junction_base = get_resource_path("tools/javsp_junctions")
                    os.makedirs(junction_base, exist_ok=True)
                    junction_dir = os.path.join(junction_base, "target")
                    if _create_junction(target_dir, junction_dir):
                        self._junction_dir = junction_dir
                        actual_dir = junction_dir
                    else:
                        self.log_callback("警告：创建 junction 失败，使用原始路径", "warning")
                except Exception as e:
                    self.log_callback(f"警告：创建 junction 异常 - {e}", "warning")
            
            # 清理 JavSP 自动生成的 override.yml（不影响我们的 config 文件）
            try:
                p = get_resource_path("tools/override.yml")
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass
            
            # 组装命令
            self.cmd = [exe_path, "-i", actual_dir, "-c", config_path] + extra_args
            self._stop_event.clear()
        except Exception:
            self._cleanup_junction()
            raise
    
    def _cleanup_junction(self):
        """清理 junction（线程安全）"""
        if self._junction_dir:
            try:
                _remove_junction(self._junction_dir)
            except Exception:
                pass
            self._junction_dir = None
        
    def stop_task(self):
        """
        停止正在运行的任务。
        优先 terminate()，等待 2 秒后若仍未退出，再 kill()。
        """
        if self.process is None:
            return
        
        try:
            self.process.terminate()
            # 等待 2 秒
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                # 未退出，强制 kill
                self.process.kill()
                self.process.wait()
        except Exception:
            pass  # 忽略终止过程中的错误
    
    def run(self):
        """
        重写 Thread.run，在独立线程中执行子进程。
        禁止外部直接调用，应使用 run_task() 方法。
        """
        try:
            self.status_callback("running")
            self.log_callback("正在启动 JavSP...", "info")
            self.log_callback(f"执行命令: {' '.join(self.cmd)}", "debug")
            
            # 创建子进程
            self.process = subprocess.Popen(
                self.cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors='replace',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
                cwd=os.path.dirname(self.cmd[0])  # 设置工作目录为 JavSP 所在目录
            )
            
            # 添加额外调试信息
            self.log_callback("=" * 50, "info")
            self.log_callback("开始执行刮削任务...", "info")
            self.log_callback("=" * 50, "info")
            
            # 逐行读取输出
            for line in iter(self.process.stdout.readline, ''):
                if self._stop_event.is_set():
                    break
                if not line:
                    break
                line = line.rstrip()
                level = self._parse_level(line)
                self.log_callback(line, level)
            
            # 等待进程结束
            self.process.wait()
            
            # 检查是否被停止
            if self._stop_event.is_set():
                self.log_callback("任务已停止", "warning")
                self.status_callback("stopped")
            elif self.process.returncode == 0:
                self.log_callback(f"JavSP 执行完成（返回码: {self.process.returncode}）", "success")
                self.status_callback("finished")
            else:
                self.log_callback(f"JavSP 执行出错（返回码: {self.process.returncode}）", "error")
                self.status_callback("error")
                
        except FileNotFoundError:
            self.log_callback("错误：找不到 tools/javsp.exe，请确认文件存在！", "error")
            self.status_callback("error")
        except Exception as e:
            self.log_callback(f"执行过程中发生错误：{str(e)}", "error")
            self.status_callback("error")
        finally:
            self.process = None
            self._cleanup_junction()
    
    @staticmethod
    def _parse_level(line):
        """
        解析日志级别。
        
        Args:
            line: 日志行文本
            
        Returns:
            level 字符串："error"/"warning"/"info"/"debug"
        """
        line_upper = line.upper()
        
        # 错误级别
        if re.search(r'\b(ERROR|TRACEBACK|CRITICAL|FATAL)\b', line_upper):
            return "error"
        
        # 警告级别
        if re.search(r'\bWARNING\b', line_upper):
            return "warning"
        
        # 成功信息（可选）
        if re.search(r'\b(SUCCESS|COMPLETE|DONE|完成)\b', line_upper):
            return "success"
        
        # 默认信息级别
        return "info"
