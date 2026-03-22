# widgets.py
"""可复用 UI 控件"""

import tkinter as tk
from tkinter import ttk
import time
from constants import CAL_TARGETS, CAL_DEFAULTS, FONT_SMALL


# ════════════════════════════════════════════════════
#  PlaceholderEntry：原生 Entry + placeholder 模拟
# ════════════════════════════════════════════════════

class PlaceholderEntry(tk.Entry):
    """
    原生 tk.Entry，支持 placeholder_text 参数。
    placeholder 文字在失焦且为空时自动显示（灰色），
    获得焦点后自动清除。
    """

    def __init__(self, master, placeholder: str = "", ph_fg: str = "#888888",
                 **kwargs):
        super().__init__(master, **kwargs)
        self._ph_text = placeholder
        self._ph_fg   = ph_fg
        self._real_fg = kwargs.get("fg", "")
        self._showing_ph = False

        self.bind("<FocusIn>",  self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self._show_placeholder()

    def _show_placeholder(self):
        if not self.get():
            self.insert(0, self._ph_text)
            self.configure(fg=self._ph_fg)
            self._showing_ph = True

    def _on_focus_in(self, _=None):
        if self._showing_ph:
            self.delete(0, "end")
            self.configure(fg=self._real_fg or self.cget("fg"))
            self._showing_ph = False

    def _on_focus_out(self, _=None):
        if not self.get():
            self._show_placeholder()

    def get_real(self) -> str:
        """返回真实输入值（排除 placeholder）"""
        return "" if self._showing_ph else self.get()

    def set_fg(self, fg: str):
        """主题切换时同步更新真实前景色"""
        self._real_fg = fg
        if not self._showing_ph:
            self.configure(fg=fg)


# ════════════════════════════════════════════════════
#  ScrollFrame：带滚动条的 Frame 容器
# ════════════════════════════════════════════════════

class ScrollFrame(tk.Frame):
    """
    垂直滚动容器，child widgets 放入 self.inner。
    支持鼠标滚轮。
    """

    def __init__(self, master, bg: str = "white", height: int = 120, **kw):
        super().__init__(master, bg=bg, **kw)
        self._bg = bg

        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0,
                                height=height)
        self.sb = ttk.Scrollbar(self, orient="vertical",
                                command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.sb.pack(side="right", fill="y")

        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner,
                                              anchor="nw")
        self.inner.bind("<Configure>", self._on_inner_cfg)
        self.canvas.bind("<Configure>", self._on_canvas_cfg)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.inner.bind("<MouseWheel>", self._on_wheel)

    def _on_inner_cfg(self, _=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_cfg(self, ev):
        self.canvas.itemconfig(self._win, width=ev.width)

    def _on_wheel(self, ev):
        self.canvas.yview_scroll(int(-1 * (ev.delta / 120)), "units")

    def set_bg(self, bg: str):
        self._bg = bg
        self.configure(bg=bg)
        self.canvas.configure(bg=bg)
        self.inner.configure(bg=bg)

    def clear(self):
        for w in self.inner.winfo_children():
            w.destroy()


# ════════════════════════════════════════════════════
#  CalOverlay：校准蒙层
# ════════════════════════════════════════════════════

class CalOverlay:
    def __init__(self, parent: tk.Tk, rect: dict, callback):
        self.rect, self.cb = rect, callback
        self.step, self.res, self._job = 0, {}, None
        w, h = rect["width"], rect["height"]

        self.win = tk.Toplevel(parent)
        self.win.overrideredirect(True)
        self.win.geometry(f"{w}x{h}+{rect['left']}+{rect['top']}")
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.35)
        self.win.configure(bg="black")

        self.cv = tk.Canvas(self.win, width=w, height=h,
                            bg="black", highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self._draw(w, h)
        self.cv.bind("<Button-1>", self._click)
        self.win.protocol("WM_DELETE_WINDOW", self._close)

    def _draw(self, w, h):
        self.cv.create_rectangle(2, 2, w-2, h-2,
                                  outline="#6c63ff", width=2, dash=(8, 4))
        self._t_instr = self.cv.create_text(
            w//2, 46, fill="white", font=("Microsoft YaHei", 13, "bold"),
            text="👆 请依次点击 5 个标记位置")
        self._t_hint = self.cv.create_text(
            w//2, 72, fill="#ccc", font=("Microsoft YaHei", 11),
            text=CAL_TARGETS[0]["hint"])
        self._t_prog = self.cv.create_text(
            w//2, h-28, fill="#888", font=("Consolas", 11), text="进度 0/5")
        self._mk: dict[str, tuple] = {}

        for i, t in enumerate(CAL_TARGETS):
            rx, ry = CAL_DEFAULTS[t["key"]]
            cx, cy = int(w * rx), int(h * ry)
            col = t["color"]
            o = self.cv.create_oval(cx-38, cy-38, cx+38, cy+38,
                                    outline=col, width=2, dash=(4, 3))
            n = self.cv.create_oval(cx-20, cy-20, cx+20, cy+20,
                                    outline=col, width=2)
            self.cv.create_line(cx-12, cy, cx+12, cy, fill=col, width=1)
            self.cv.create_line(cx, cy-12, cx, cy+12, fill=col, width=1)
            self.cv.create_oval(cx+22, cy-30, cx+44, cy-8,
                                fill=col, outline=col)
            self.cv.create_text(cx+33, cy-19, text=str(i+1),
                                fill="white", font=("Consolas", 9, "bold"))
            lb = self.cv.create_text(
                cx, cy-50, text=t["label"],
                fill=col, font=("Microsoft YaHei", 11, "bold"))
            cd = self.cv.create_text(
                cx, cy+50, text="(待点击)", fill="#555",
                font=("Consolas", 10))
            self._mk[t["key"]] = (o, n, lb, cd)

    def _click(self, ev):
        if self.step >= len(CAL_TARGETS):
            return
        w, h = self.rect["width"], self.rect["height"]
        rx, ry = round(ev.x / w, 4), round(ev.y / h, 4)
        key = CAL_TARGETS[self.step]["key"]
        self.res[key] = (rx, ry)

        o, n, lb, cd = self._mk[key]
        for it in (o, n):
            self.cv.itemconfig(it, outline="#2ecc71", width=3, dash=())
        self.cv.itemconfig(lb,
            text=CAL_TARGETS[self.step]["label"] + " ✅", fill="#2ecc71")
        self.cv.itemconfig(cd, text=f"({rx:.3f}, {ry:.3f})", fill="#2ecc71")

        self.step += 1
        self.cv.itemconfig(self._t_prog, text=f"进度 {self.step}/5")

        if self.step < len(CAL_TARGETS):
            nxt = CAL_TARGETS[self.step]
            self.cv.itemconfig(self._t_instr,
                text=f"✅ 已记录，下一步：{nxt['label']}")
            self.cv.itemconfig(self._t_hint, text=nxt["hint"])
        else:
            self.cv.itemconfig(self._t_instr, text="✅ 全部完成！即将关闭…")
            self._job = self.win.after(1400, self._close)

    def _close(self):
        if self._job:
            try:
                self.win.after_cancel(self._job)
            except Exception:
                pass
        try:
            if self.win.winfo_exists():
                self.win.destroy()
        except Exception:
            pass
        if self.res:
            self.cb(self.res)
