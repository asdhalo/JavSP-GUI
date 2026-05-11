"""
JavSP GUI 程序入口点
"""

import sys
import os

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


def main():
    """主函数"""
    from javsp_gui.app import JavSpApp

    # 创建并运行应用
    app = JavSpApp()
    app.run()


if __name__ == "__main__":
    main()
