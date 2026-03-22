# panel_cal.py
"""校准 Tab"""

import time
import tkinter as tk
from tkinter import messagebox
from constants import CAL_TARGETS, CAL_KEYS, FONT_NORMAL, FONT_SMALL, FONT_LARGE
from widgets import CalOverlay
import wechat


class CalPanel(tk.Frame):
    def __init__(self, master, ds, theme, get_status, **kw):
        c = theme.C
        super().__init__(master, bg=c["surface"], **kw)
        self.ds         = ds
        self.tm         = theme
        self.get_status = get_status

        self.tm._reg(self, "surface")
        self._cal_lbls: dict[str, tk.Label] = {}
        self._build(c)
        self._refresh_lbls()

    def _build(self, c):
        self.tm._reg(
            tk.Label(self, bg=c["surface"], fg=c["muted"],
                     text="「坐标点击」模式使用前需要校准。\n"
                          "快捷键模式正常时无需操作此页。",
                     font=FONT_NORMAL, justify="left"),
            "muted"
        ).pack(anchor="w", padx=14, pady=(14, 10))

        for t in CAL_TARGETS:
            row = tk.Frame(self, bg=c["surface"])
            self.tm._reg(row, "surface")
            row.pack(fill="x", padx=14, pady=1)
            tk.Label(row, text=t["label"], bg=c["surface"], fg=t["color"],
                     font=FONT_NORMAL, width=12, anchor="w").pack(side="left")
            lbl = tk.Label(row, text="⬜ 未标记", bg=c["surface"],
                           fg=c["muted"], font=("Consolas", 9), anchor="w")
            lbl.pack(side="left", fill="x", expand=True)
            self._cal_lbls[t["key"]] = lbl

        self.tm._reg(
            tk.Button(self, text="🎯  开始校准", command=self._start,
                      bg=c["orange"], fg=c["btn_fg"], font=FONT_LARGE,
                      relief="flat", pady=8, cursor="hand2"),
            "orange_btn"
        ).pack(fill="x", padx=14, pady=(16, 6))

        self.tm._reg(
            tk.Button(self, text="清除校准数据", command=self._clear,
                      bg=c["card"], fg=c["muted"], font=FONT_SMALL,
                      relief="flat", pady=4, cursor="hand2"),
            "muted_btn"
        ).pack(padx=14)

    def _refresh_lbls(self):
        c = self.tm.C
        for t in CAL_TARGETS:
            lbl = self._cal_lbls.get(t["key"])
            if lbl is None:
                continue
            if t["key"] in self.ds.coords:
                rx, ry = self.ds.coords[t["key"]]
                lbl.configure(text=f"✅  ({rx:.3f}, {ry:.3f})", fg=c["green"])
            else:
                lbl.configure(text="⬜ 未标记", fg=c["muted"])

    def _start(self):
        self.get_status("查找微信窗口…")
        try:
            rect = wechat.find_wechat()
        except Exception as e:
            messagebox.showerror("找不到微信", str(e))
            return
        self.get_status(f"微信 {rect['width']}×{rect['height']}")
        root = self.winfo_toplevel()
        root.iconify()
        time.sleep(0.8)
        CalOverlay(root, rect, self._on_done)

    def _on_done(self, results: dict):
        self.ds.coords = results
        self.ds.save_state()
        self._refresh_lbls()
        root = self.winfo_toplevel()
        root.deiconify()
        root.lift()
        self.get_status("✅ 校准完成")

    def _clear(self):
        if messagebox.askyesno("确认", "清除所有校准数据？"):
            self.ds.coords = {}
            self.ds.save_state()
            self._refresh_lbls()

    # 供主题切换后调用
    def on_theme_applied(self):
        self._refresh_lbls()
