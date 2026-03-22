# app.py
"""
WeChat Reminder v3.1
====================
模块结构：
  app.py          主入口，组合所有模块
  constants.py    全局常量（主题色 / 字体 / 校准目标）
  theme.py        主题注册与切换（ThemeManager）
  models.py       数据模型与持久化（DataStore）
  widgets.py      可复用控件（PlaceholderEntry / ScrollFrame / CalOverlay）
  wechat.py       微信窗口检测 + 发送逻辑
  excel_tracker.py Excel 催收进度过滤
  panel_left.py   左侧面板（联系人库 + 分组）
  panel_send.py   右侧发送 Tab
  panel_cal.py    右侧校准 Tab

依赖：pip install pyautogui pyperclip openpyxl
"""

import os
import sys
import tkinter as tk
from tkinter import ttk

# ── DPI 感知（Windows）──
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# 确保同目录模块可导入
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from constants import DARK, FONT_TITLE, FONT_SMALL
from theme    import ThemeManager
from models   import DataStore
from panel_left import LeftPanel
from panel_send import SendPanel
from panel_cal  import CalPanel


class App(ThemeManager):
    def __init__(self, root: tk.Tk):
        self.root = root
        self._theme_init()          # ThemeManager 初始化
        self._dyn_check_pools = []  # 动态 checkbox 池

        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.ds  = DataStore(base_dir)

        self._build_ui()
        self._apply_theme()

        # 初始刷新
        self.left_panel.refresh_contacts()
        self.left_panel.refresh_groups()
        self.send_panel.refresh_targets()

    # ════════════════════════════════════════════════
    #  UI 骨架
    # ════════════════════════════════════════════════

    def _build_ui(self):
        c = self.C
        self.root.title("WeChat Reminder v3.1")
        self.root.geometry("960x660")
        self.root.minsize(820, 540)

        # ── 顶栏 ──
        hdr = tk.Frame(self.root, bg=c["surface"], height=44)
        self._reg(hdr, "surface")
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        self._reg(
            tk.Label(hdr, text="💬  WeChat Reminder",
                     bg=c["surface"], fg=c["accent"], font=FONT_TITLE),
            "accent_fg"
        ).pack(side="left", padx=16)

        self.btn_theme = self._reg(
            tk.Button(hdr, text="🌙", command=self._toggle_theme,
                      bg=c["surface"], fg=c["text"],
                      font=("Microsoft YaHei", 13),
                      relief="flat", cursor="hand2", bd=0, padx=6),
            "theme_btn"
        )
        self.btn_theme.pack(side="right", padx=4)

        self.lbl_status_top = self._reg(
            tk.Label(hdr, text="⌨️ 快捷键模式",
                     bg=c["surface"], fg=c["muted"], font=FONT_SMALL),
            "muted"
        )
        self.lbl_status_top.pack(side="right", padx=12)

        # ── 主体：左右 PanedWindow ──
        pw = tk.PanedWindow(self.root, orient="horizontal",
                            bg=c["bg"], sashwidth=4, sashrelief="flat")
        self._reg(pw, "paned")
        pw.pack(fill="both", expand=True, padx=6, pady=(4, 0))

        # 左侧面板
        self.left_panel = LeftPanel(
            pw, self.ds, self,
            on_group_changed=self._on_group_changed
        )
        pw.add(self.left_panel, minsize=250)

        # 右侧 Notebook
        right = tk.Frame(pw, bg=c["surface"])
        self._reg(right, "surface")
        pw.add(right, minsize=440)

        nb = ttk.Notebook(right)
        nb.pack(fill="both", expand=True, padx=6, pady=6)

        self.send_panel = SendPanel(
            nb, self.ds, self, get_status=self._status)
        nb.add(self.send_panel, text="  ✉️ 发送  ")

        self.cal_panel = CalPanel(
            nb, self.ds, self, get_status=self._status)
        nb.add(self.cal_panel, text="  🎯 校准  ")

        # ── 状态栏 ──
        self.lbl_bar = self._reg(
            tk.Label(self.root, text="就绪", anchor="w",
                     bg=c["surface"], fg=c["muted"],
                     font=FONT_SMALL, padx=8),
            "muted"
        )
        self.lbl_bar.pack(fill="x", side="bottom")

    # ════════════════════════════════════════════════
    #  事件
    # ════════════════════════════════════════════════

    def _on_group_changed(self):
        """分组有变动，刷新右侧发送目标"""
        self.send_panel.refresh_targets()

    def _status(self, msg: str):
        self.lbl_bar.configure(text=msg)
        self.root.update_idletasks()

    # ════════════════════════════════════════════════
    #  主题钩子
    # ════════════════════════════════════════════════

    def _on_theme_applied(self):
        self.cal_panel.on_theme_applied()
        # PlaceholderEntry 前景色同步
        try:
            self.left_panel.ent_search.set_fg(self.C["text"])
            self.left_panel.ent_search.configure(
                bg=self.C["input_bg"],
                insertbackground=self.C["text"])
        except Exception:
            pass
        # 成员滚动区背景
        try:
            self.left_panel.mem_scroll.set_bg(self.C["surface"])
        except Exception:
            pass


# ════════════════════════════════════════════════════
#  入口
# ════════════════════════════════════════════════════

if __name__ == "__main__":
    import pyautogui
    pyautogui.FAILSAFE = True
    root = tk.Tk()
    App(root)
    root.mainloop()
