"""
字典生成器 - GUI程序入口
"""
import sys
import os

# 添加当前路径到sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from gui.main_window import run_gui

if __name__ == "__main__":
    run_gui() 