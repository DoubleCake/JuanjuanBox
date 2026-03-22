# theme.py
"""主题系统：角色注册 → 一次性刷色，无颜色反查"""

import tkinter as tk
from tkinter import ttk
from constants import DARK, LIGHT, FONT_SMALL, FONT_NORMAL

# 角色 → 配色函数映射
ROLE_MAP: dict[str, callable] = {
    "bg":         lambda c: dict(bg=c["bg"]),
    "surface":    lambda c: dict(bg=c["surface"], fg=c["text"]),
    "card":       lambda c: dict(bg=c["card"],    fg=c["text"]),
    "input":      lambda c: dict(bg=c["input_bg"], fg=c["text"],
                                  insertbackground=c["text"]),
    "muted":      lambda c: dict(bg=c["surface"], fg=c["muted"]),
    "muted_card": lambda c: dict(bg=c["card"],    fg=c["muted"]),
    "accent_fg":  lambda c: dict(bg=c["surface"], fg=c["accent"]),
    "cyan_fg":    lambda c: dict(bg=c["surface"], fg=c["cyan"]),
    "green_btn":  lambda c: dict(bg=c["green"],   fg=c["btn_fg"],
                                  activebackground=c["green"]),
    "orange_btn": lambda c: dict(bg=c["orange"],  fg=c["btn_fg"],
                                  activebackground=c["orange"]),
    "red_btn":    lambda c: dict(bg=c["red"],     fg=c["btn_fg"],
                                  activebackground=c["red"]),
    "accent_btn": lambda c: dict(bg=c["accent"],  fg=c["btn_fg"],
                                  activebackground=c["accent2"]),
    "card_btn":   lambda c: dict(bg=c["card"],    fg=c["text"],
                                  activebackground=c["accent"]),
    "muted_btn":  lambda c: dict(bg=c["card"],    fg=c["muted"],
                                  activebackground=c["accent"]),
    "theme_btn":  lambda c: dict(bg=c["surface"], fg=c["text"],
                                  activebackground=c["card"]),
    "radio":      lambda c: dict(bg=c["surface"], fg=c["text"],
                                  selectcolor=c["card"],
                                  activebackground=c["surface"],
                                  activeforeground=c["text"]),
    "check":      lambda c: dict(bg=c["surface"], fg=c["text"],
                                  selectcolor=c["chk_sel"],
                                  activebackground=c["surface"],
                                  activeforeground=c["text"]),
    "labelframe": lambda c: dict(bg=c["surface"], fg=c["muted"]),
    "listbox":    lambda c: dict(bg=c["card"],    fg=c["text"],
                                  selectbackground=c["sel_bg"],
                                  selectforeground=c["sel_fg"]),
    "paned":      lambda c: dict(bg=c["bg"]),
}


class ThemeManager:
    """混入类：提供 _reg / _apply_theme / _toggle_theme"""

    def _theme_init(self):
        self._theme_name: str = "dark"
        self._C: dict = DARK.copy()
        self._tw: list[tuple] = []          # [(widget, role)]
        self._dyn_check_pools: list[list]   = []   # 动态 checkbox 池列表

    @property
    def C(self) -> dict:
        return self._C

    def _reg(self, w, role: str):
        self._tw.append((w, role))
        return w

    def _apply_theme(self):
        self._C = DARK.copy() if self._theme_name == "dark" else LIGHT.copy()
        c = self._C

        s = ttk.Style()
        s.theme_use("clam")
        s.configure("Treeview",
                     background=c["card"], foreground=c["text"],
                     fieldbackground=c["card"], borderwidth=0,
                     rowheight=24, font=FONT_NORMAL)
        s.configure("Treeview.Heading",
                     background=c["surface"], foreground=c["muted"],
                     borderwidth=0, font=FONT_SMALL)
        s.configure("TNotebook",     background=c["bg"], borderwidth=0)
        s.configure("TNotebook.Tab", background=c["card"], foreground=c["muted"],
                     padding=[10, 4], font=FONT_NORMAL)
        s.configure("TScrollbar",    background=c["card"],
                     troughcolor=c["bg"], borderwidth=0)
        s.map("Treeview",
              background=[("selected", c["sel_bg"])],
              foreground=[("selected", c["sel_fg"])])
        s.map("TNotebook.Tab",
              background=[("selected", c["surface"])],
              foreground=[("selected", c["text"])])

        try:
            self.root.configure(bg=c["bg"])
        except AttributeError:
            pass

        for w, role in self._tw:
            try:
                if not w.winfo_exists():
                    continue
            except Exception:
                continue
            kw = ROLE_MAP.get(role, lambda _: {})(c)
            if kw:
                try:
                    w.configure(**kw)
                except tk.TclError:
                    pass

        # 动态 checkbox 池刷色
        chk_kw = dict(bg=c["surface"], fg=c["text"],
                      selectcolor=c["chk_sel"],
                      activebackground=c["surface"],
                      activeforeground=c["text"])
        for pool in self._dyn_check_pools:
            for cb in pool:
                try:
                    cb.configure(**chk_kw)
                except tk.TclError:
                    pass

        # 子类钩子
        self._on_theme_applied()

    def _on_theme_applied(self):
        """子类覆写以处理额外刷新逻辑（如 canvas、特殊控件）"""

    def _toggle_theme(self):
        self._theme_name = "light" if self._theme_name == "dark" else "dark"
        self._apply_theme()
        try:
            self.btn_theme.configure(
                text="☀️" if self._theme_name == "light" else "🌙")
        except AttributeError:
            pass
