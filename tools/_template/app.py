# tools/_template/app.py
"""
工具模板
========
launcher.py 会调用这里的 launch(root) 函数。
root 是 tk.Toplevel 窗口，已经创建好，直接往里塞内容。

如果这个工具要单独分发（不依赖 launcher），
在文件末尾加上 if __name__ == "__main__" 块即可独立运行。
"""

import tkinter as tk
from tkinter import ttk


# ── 可选：从共享库导入主题/控件 ──────────────
# from shared_ui.theme import ThemeManager
# from shared_ui.widgets import PlaceholderEntry


def launch(root: tk.Toplevel | tk.Tk):
    """
    launcher 调用的入口。
    root 是已创建的窗口（Toplevel 或 Tk），直接配置并填充内容。
    """
    root.title("工具名称")
    root.geometry("600x400")
    root.minsize(500, 300)

    app = _App(root)


class _App:
    """工具主类，所有 UI 和逻辑写在这里。"""

    def __init__(self, root):
        self.root = root
        self._build()

    def _build(self):
        # ── 在这里构建你的 UI ──
        frame = tk.Frame(self.root, bg="#1a1a2e")
        frame.pack(fill="both", expand=True)

        tk.Label(
            frame,
            text="这里是你的工具\n修改 app.py 开始开发",
            bg="#1a1a2e", fg="#e8e8f0",
            font=("Microsoft YaHei", 14),
            justify="center"
        ).pack(expand=True)

        tk.Button(
            frame, text="示例按钮",
            bg="#6c63ff", fg="white",
            font=("Microsoft YaHei", 10),
            relief="flat", padx=16, pady=6
        ).pack(pady=20)


# ── 支持单独运行（分发给别人时不依赖 launcher）──
if __name__ == "__main__":
    root = tk.Tk()
    launch(root)
    root.mainloop()
