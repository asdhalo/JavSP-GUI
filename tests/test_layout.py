"""
test_layout.py - 测试GUI布局是否正常显示
"""
import tkinter as tk
try:
    from src.main import MainWindow
except ImportError:
    import sys
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
    from main import MainWindow
import ttkbootstrap as ttk

def test_layout():
    """测试布局是否正常"""
    # 创建主窗口
    app = ttk.Window(themename="darkly")
    
    # 创建主窗口实例
    window = MainWindow(app)
    
    # 打印一些调试信息
    print("窗口标题:", app.title())
    print("窗口大小:", app.geometry())
    print("是否可调整大小:", app.resizable())
    
    # 检查各个组件是否存在
    components = [
        "title_label",
        "folder_selector", 
        "options_frame",
        "log_viewer",
        "task_panel"
    ]
    
    for comp in components:
        if hasattr(window, comp):
            print(f"✓ {comp} 存在")
        else:
            print(f"✗ {comp} 不存在")
    
    print("\n布局测试完成！请手动检查界面是否显示完整。")
    print("可以尝试调整窗口大小来测试响应式布局。")

if __name__ == "__main__":
    test_layout()