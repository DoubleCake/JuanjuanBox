# tools/wechat_reminder/app.py
"""
微信群发提醒工具
================
launcher 调用 launch(root)，
也可以直接 python app.py 单独运行。

实际代码在同目录下的各模块文件中：
  app_main.py   ← 原 app.py（主类 App）
  constants.py
  theme.py
  models.py
  widgets.py
  wechat.py
  excel_tracker.py
  panel_left.py
  panel_send.py
  panel_cal.py
"""

import os
import sys
import tkinter as tk

# 把本工具目录加入 path，让内部 import 正常工作
_TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
if _TOOL_DIR not in sys.path:
    sys.path.insert(0, _TOOL_DIR)


def launch(root: tk.Toplevel | tk.Tk):
    """launcher 调用入口"""
    # 把原来 wechat_reminder 的 App 类嵌入 root 窗口
    from app_main import App
    root.title("微信群发提醒")
    root.geometry("920x640")
    root.minsize(820, 540)
    App(root)


# 单独运行（分发版）
if __name__ == "__main__":
    root = tk.Tk()
    launch(root)
    root.mainloop()
