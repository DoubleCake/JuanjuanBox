# panel_send.py
"""右侧发送 Tab：目标选择 / Excel 过滤 / 消息 / 发送模式 / 日志"""

import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from constants import (FONT_BOLD, FONT_SMALL, FONT_NORMAL,
                       FONT_LARGE, FONT_MONO, CAL_KEYS)
from excel_tracker import ExcelTracker
import wechat
import pyautogui


class SendPanel(tk.Frame):
    """
    回调：
        get_groups()     → list[dict]  (来自 DataStore)
        get_contact(cid) → dict|None
        get_status(msg)  → 更新底部状态栏
    """

    def __init__(self, master, ds, theme, get_status, **kw):
        c = theme.C
        super().__init__(master, bg=c["surface"], **kw)
        self.ds         = ds
        self.tm         = theme
        self.get_status = get_status
        self.sending    = False

        self._send_vars:          list[tuple[str, tk.BooleanVar]] = []
        self._send_check_widgets: list[tk.Checkbutton]            = []

        # Excel 追踪器：文件自动重读时回调通知 UI
        self.tracker = ExcelTracker(on_reloaded=self._on_excel_reloaded)

        self.tm._reg(self, "surface")
        self.tm._dyn_check_pools.append(self._send_check_widgets)

        self._build(c)

        # 启动后台文件监听，并从持久化配置恢复状态
        self.tracker.start_watching(self)
        self._restore_excel_settings()

    # ════════════════════════════════════════════════
    #  构建
    # ════════════════════════════════════════════════

    def _build(self, c):
        # 滚动容器
        self._canvas = tk.Canvas(self, bg=c["surface"], highlightthickness=0)
        self.tm._reg(self._canvas, "surface")
        vscroll = ttk.Scrollbar(self, orient="vertical",
                                command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=vscroll.set)
        self._canvas.pack(side="left", fill="both", expand=True)
        vscroll.pack(side="right", fill="y")

        self._inner = tk.Frame(self._canvas, bg=c["surface"])
        self.tm._reg(self._inner, "surface")
        self._win_id = self._canvas.create_window(
            (0, 0), window=self._inner, anchor="nw")

        self._canvas.bind("<Configure>",
                          lambda e: self._canvas.itemconfig(
                              self._win_id, width=e.width))
        self._inner.bind("<Configure>",
                         lambda _: self._canvas.configure(
                             scrollregion=self._canvas.bbox("all")))
        self._canvas.bind_all("<MouseWheel>",
                              lambda e: self._canvas.yview_scroll(
                                  int(-1 * e.delta / 120), "units"))

        P = self._inner
        self._build_targets(P, c)
        self._build_excel(P, c)
        self._build_message(P, c)
        self._build_mode(P, c)
        self._build_send_btn(P, c)
        self._build_log(P, c)

    def _sec(self, parent, title: str, c: dict) -> tk.LabelFrame:
        f = tk.LabelFrame(parent, text=f"  {title}  ",
                          bg=c["surface"], fg=c["muted"],
                          font=FONT_SMALL, bd=1, relief="groove")
        self.tm._reg(f, "labelframe")
        f.pack(fill="x", padx=12, pady=6)
        return f

    def _build_targets(self, P, c):
        sec = self._sec(P, "发送目标（选择分组）", c)

        btn_row = tk.Frame(sec, bg=c["surface"])
        self.tm._reg(btn_row, "surface")
        btn_row.pack(fill="x", padx=8, pady=(6, 2))

        for txt, cmd in [("全选", self._sel_all), ("全不选", self._sel_none)]:
            self.tm._reg(
                tk.Button(btn_row, text=txt, command=cmd,
                          bg=c["card"], fg=c["muted"], font=FONT_SMALL,
                          relief="flat", padx=6, pady=1, cursor="hand2"),
                "muted_btn"
            ).pack(side="left", padx=(0, 4))

        self.lbl_count = self.tm._reg(
            tk.Label(btn_row, text="已选 0 人", bg=c["surface"],
                     fg=c["cyan"], font=FONT_BOLD), "cyan_fg"
        )
        self.lbl_count.pack(side="right")

        self.chk_frame = tk.Frame(sec, bg=c["surface"])
        self.tm._reg(self.chk_frame, "surface")
        self.chk_frame.pack(fill="x", padx=8, pady=(0, 6))

    def _build_excel(self, P, c):
        sec = self._sec(P, "催收进度过滤（Excel）", c)

        # ── 拖拽 / 点击导入区 ──
        self.drop_zone = tk.Label(
            sec,
            text="📂  将 Excel 文件拖入此处，或点击选择",
            bg=c["card"], fg=c["muted"],
            font=FONT_SMALL, relief="flat",
            cursor="hand2", pady=10, anchor="center"
        )
        self.tm._reg(self.drop_zone, "muted_card")
        self.drop_zone.pack(fill="x", padx=8, pady=(8, 4))
        self.drop_zone.bind("<Button-1>", lambda _: self._excel_browse())

        # 尝试注册系统级拖拽（需要 tkinterdnd2，可选）
        self._try_register_drop(self.drop_zone)

        # ── 路径输入 + 绑定按钮（辅助手动输入） ──
        path_row = tk.Frame(sec, bg=c["surface"])
        self.tm._reg(path_row, "surface")
        path_row.pack(fill="x", padx=8, pady=(0, 2))

        self.ent_excel_path = self.tm._reg(
            tk.Entry(path_row, bg=c["input_bg"], fg=c["text"],
                     insertbackground=c["text"],
                     font=FONT_SMALL, relief="flat"),
            "input"
        )
        self.ent_excel_path.pack(side="left", fill="x", expand=True,
                                  ipady=3, padx=(0, 4))
        self.ent_excel_path.bind("<Return>", lambda _: self._excel_bind())

        self.tm._reg(
            tk.Button(path_row, text="绑定", command=self._excel_bind,
                      bg=c["accent"], fg=c["btn_fg"], font=FONT_SMALL,
                      relief="flat", padx=8, pady=2, cursor="hand2"),
            "accent_btn"
        ).pack(side="right")

        # ── 状态行 ──
        ctrl_row = tk.Frame(sec, bg=c["surface"])
        self.tm._reg(ctrl_row, "surface")
        ctrl_row.pack(fill="x", padx=8, pady=(2, 0))

        self.lbl_excel_status = self.tm._reg(
            tk.Label(ctrl_row, text="未绑定", bg=c["surface"],
                     fg=c["muted"], font=FONT_SMALL, anchor="w"),
            "muted"
        )
        self.lbl_excel_status.pack(side="left", fill="x", expand=True)

        self.tm._reg(
            tk.Button(ctrl_row, text="重新读取", command=self._excel_reload,
                      bg=c["card"], fg=c["muted"], font=FONT_SMALL,
                      relief="flat", padx=6, pady=1, cursor="hand2"),
            "muted_btn"
        ).pack(side="right")

        # ── 任务列 + 启用开关 ──
        col_row = tk.Frame(sec, bg=c["surface"])
        self.tm._reg(col_row, "surface")
        col_row.pack(fill="x", padx=8, pady=(4, 0))

        self.tm._reg(
            tk.Label(col_row, text="当前任务列：", bg=c["surface"],
                     fg=c["text"], font=FONT_SMALL),
            "surface"
        ).pack(side="left")

        self.col_var = tk.StringVar(value="—")
        self.col_menu = ttk.Combobox(col_row, textvariable=self.col_var,
                                      state="readonly", width=14,
                                      font=FONT_SMALL)
        self.col_menu.pack(side="left", padx=(4, 12))
        self.col_menu.bind("<<ComboboxSelected>>", self._on_col_change)

        self.excel_enabled = tk.BooleanVar(value=False)
        self.tm._reg(
            tk.Checkbutton(col_row, text="启用过滤（已完成自动跳过）",
                           variable=self.excel_enabled,
                           command=self._on_excel_toggle,
                           bg=c["surface"], fg=c["text"],
                           selectcolor=c["chk_sel"],
                           activebackground=c["surface"],
                           font=FONT_SMALL),
            "check"
        ).pack(side="left")

        # ── 标记完成按钮 ──
        mark_row = tk.Frame(sec, bg=c["surface"])
        self.tm._reg(mark_row, "surface")
        mark_row.pack(fill="x", padx=8, pady=(6, 8))

        self.tm._reg(
            tk.Button(mark_row, text="✅  标记完成…",
                      command=self._open_mark_done_dialog,
                      bg=c["green"], fg=c["btn_fg"],
                      font=FONT_SMALL, relief="flat",
                      padx=10, pady=4, cursor="hand2"),
            "green_btn"
        ).pack(side="left")

        self.tm._reg(
            tk.Label(mark_row,
                     text="选择已完成的联系人，自动写入 Excel",
                     bg=c["surface"], fg=c["muted"],
                     font=("Microsoft YaHei", 8)),
            "muted"
        ).pack(side="left", padx=(10, 0))

        # 格式提示
        self.tm._reg(
            tk.Label(sec,
                     text="格式：第1列=用户名，其余列=任务期；"
                          "值以「完成」开头则跳过；每5秒自动检测文件更新",
                     bg=c["surface"], fg=c["muted"],
                     font=("Microsoft YaHei", 8)),
            "muted"
        ).pack(anchor="w", padx=8, pady=(0, 6))

    def _build_message(self, P, c):
        sec = self._sec(P, "消息内容", c)

        greet_row = tk.Frame(sec, bg=c["surface"])
        self.tm._reg(greet_row, "surface")
        greet_row.pack(fill="x", padx=10, pady=(8, 4))
        self.tm._reg(
            tk.Label(greet_row, text="称呼后缀：", bg=c["surface"],
                     fg=c["text"], font=FONT_NORMAL),
            "surface"
        ).pack(side="left")
        self.ent_suffix = self.tm._reg(
            tk.Entry(greet_row, bg=c["input_bg"], fg=c["text"],
                     insertbackground=c["text"],
                     font=FONT_NORMAL, relief="flat", width=12),
            "input"
        )
        self.ent_suffix.pack(side="left", ipady=4, padx=(0, 8))
        self.tm._reg(
            tk.Label(greet_row, text="如：哥/姐/总，留空则用各人称呼前缀",
                     bg=c["surface"], fg=c["muted"],
                     font=("Microsoft YaHei", 8)),
            "muted"
        ).pack(side="left")

        self.tm._reg(
            tk.Label(sec, text="消息正文：", bg=c["surface"],
                     fg=c["text"], font=FONT_NORMAL),
            "surface"
        ).pack(anchor="w", padx=10, pady=(2, 2))
        self.txt_msg = self.tm._reg(
            tk.Text(sec, bg=c["input_bg"], fg=c["text"],
                    insertbackground=c["text"],
                    font=FONT_NORMAL, relief="flat",
                    wrap="word", height=5, padx=6, pady=6),
            "input"
        )
        self.txt_msg.pack(fill="x", padx=10, pady=(0, 8))

    def _build_mode(self, P, c):
        sec = self._sec(P, "发送模式", c)
        row = tk.Frame(sec, bg=c["surface"])
        self.tm._reg(row, "surface")
        row.pack(fill="x", padx=10, pady=8)
        self.mode_var = tk.StringVar(value="shortcut")
        for txt, val in [("⌨️ 快捷键（Ctrl+F → 回车）", "shortcut"),
                         ("🎯 坐标点击（需先校准）",      "click")]:
            self.tm._reg(
                tk.Radiobutton(row, text=txt, variable=self.mode_var, value=val,
                               bg=c["surface"], fg=c["text"],
                               selectcolor=c["card"],
                               activebackground=c["surface"],
                               font=FONT_NORMAL,
                               command=self._on_mode_change),
                "radio"
            ).pack(side="left", padx=(0, 16))

    def _build_send_btn(self, P, c):
        self._btn_send = self.tm._reg(
            tk.Button(P, text="🚀  开始发送", command=self._start_send,
                      bg=c["green"], fg=c["btn_fg"],
                      font=FONT_LARGE, relief="flat", pady=10,
                      cursor="hand2"),
            "green_btn"
        )
        self._btn_send.pack(fill="x", padx=12, pady=6)

    def _build_log(self, P, c):
        sec = self._sec(P, "发送日志", c)
        self.txt_log = self.tm._reg(
            tk.Text(sec, bg=c["input_bg"], fg=c["text"],
                    font=FONT_MONO, relief="flat",
                    wrap="word", state="disabled", height=6),
            "input"
        )
        lsb = ttk.Scrollbar(sec, orient="vertical", command=self.txt_log.yview)
        self.txt_log.configure(yscrollcommand=lsb.set)
        self.txt_log.pack(side="left", fill="both", expand=True,
                          padx=4, pady=4)
        lsb.pack(side="right", fill="y", padx=(0, 4), pady=4)

    # ════════════════════════════════════════════════
    #  发送目标 Checkbox
    # ════════════════════════════════════════════════

    def refresh_targets(self):
        """由外部在分组变动后调用，重建 checkbox 列表"""
        checked = {gid for gid, var in self._send_vars if var.get()}

        for w in self.chk_frame.winfo_children():
            w.destroy()
        self._send_vars.clear()
        self._send_check_widgets.clear()

        c = self.tm.C
        for g in self.ds.groups:
            ids = g.get("contact_ids", [])
            n   = len(ids)
            names = []
            for cid in ids[:3]:
                ct = self.ds.get_contact(cid)
                if ct:
                    names.append(ct["name"])
            preview = "、".join(names) + ("…" if n > 3 else "")
            label_txt = f"{g['name']}（{n}人）"
            if preview:
                label_txt += f"  —  {preview}"

            var = tk.BooleanVar(value=(g["id"] in checked))
            var.trace_add("write", lambda *_: self._update_count())

            cb = tk.Checkbutton(
                self.chk_frame, text=label_txt, variable=var,
                bg=c["surface"], fg=c["text"],
                selectcolor=c["chk_sel"],
                activebackground=c["surface"], activeforeground=c["text"],
                font=FONT_NORMAL, anchor="w", pady=2
            )
            cb.pack(fill="x", padx=2)
            self._send_vars.append((g["id"], var))
            self._send_check_widgets.append(cb)

        self._update_count()

    def _sel_all(self):
        for _, var in self._send_vars:
            var.set(True)

    def _sel_none(self):
        for _, var in self._send_vars:
            var.set(False)

    def _update_count(self):
        total = 0
        for gid, var in self._send_vars:
            if var.get():
                g = self.ds.get_group(gid)
                if g:
                    total += len(g.get("contact_ids", []))
        self.lbl_count.configure(text=f"已选 {total} 人")

    # ════════════════════════════════════════════════
    #  Excel 催收进度
    # ════════════════════════════════════════════════

    # ════════════════════════════════════════════════
    #  Excel 操作
    # ════════════════════════════════════════════════

    def _restore_excel_settings(self):
        """启动时从 ds.settings 恢复 Excel 绑定状态"""
        s = self.ds.settings
        path = s.get("excel_path", "")
        if path:
            self.ent_excel_path.delete(0, "end")
            self.ent_excel_path.insert(0, path)
            ok, msg = self.tracker.bind(path)
            self._sync_excel_ui()
            self._log(f"📊 {msg}")

        col = s.get("active_col", "")
        if col and col in self.tracker.task_columns:
            self.tracker.select_column(col)
            self.col_var.set(col)

        enabled = s.get("excel_enabled", False)
        self.excel_enabled.set(enabled)
        self.tracker.enabled = enabled

    def _excel_browse(self):
        path = filedialog.askopenfilename(
            title="选择 Excel 文件",
            filetypes=[("Excel 文件", "*.xlsx *.xlsm"), ("所有文件", "*.*")])
        if path:
            self.ent_excel_path.delete(0, "end")
            self.ent_excel_path.insert(0, path)
            self._excel_bind()

    def _excel_bind(self):
        """绑定路径输入框中的路径并立即加载"""
        path = self.ent_excel_path.get().strip()
        ok, msg = self.tracker.bind(path)
        self._sync_excel_ui()
        self._log(f"📊 {msg}")
        self.get_status(msg if ok else f"⚠️ {msg}")
        # 持久化
        self.ds.settings["excel_path"]   = path
        self.ds.settings["active_col"]   = self.tracker.active_col or ""
        self.ds.save_settings()

    def _excel_reload(self):
        ok, msg = self.tracker.reload()
        self._sync_excel_ui()
        self._log(f"📊 {msg}")
        self.get_status(msg if ok else f"⚠️ {msg}")

    def _on_excel_reloaded(self, ok: bool, msg: str):
        """后台监听线程检测到文件更新，在主线程刷新 UI"""
        self._sync_excel_ui()
        self._log(f"📊 [自动重读] {msg}")
        self.get_status(f"📊 {'已更新' if ok else '读取失败'}")

    def _on_col_change(self, _=None):
        col = self.col_var.get()
        if col and col != "—":
            self.tracker.select_column(col)
            self.ds.settings["active_col"] = col
            self.ds.save_settings()

    def _on_excel_toggle(self):
        self.tracker.enabled = self.excel_enabled.get()
        self.ds.settings["excel_enabled"] = self.tracker.enabled
        self.ds.save_settings()
        state = "启用" if self.tracker.enabled else "关闭"
        col_hint = (f"，当前列：{self.tracker.active_col}"
                    if self.tracker.enabled and self.tracker.active_col else "")
        self._log(f"📊 Excel 过滤已{state}{col_hint}")

    def _sync_excel_ui(self):
        """将 tracker 当前状态同步到 UI 控件"""
        info = self.tracker.summary()
        c    = self.tm.C

        # 状态标签
        if not info["file_path"]:
            status_txt = "未绑定"
            status_fg  = c["muted"]
        elif not info["loaded"]:
            status_txt = f"⚠️ 等待文件：{info['file']}"
            status_fg  = c["orange"]
        else:
            status_txt = f"✅ {info['file']}"
            status_fg  = c["green"]
        self.lbl_excel_status.configure(text=status_txt, fg=status_fg)

        # 任务列下拉
        cols = info["columns"]
        if cols:
            self.col_menu.configure(values=cols)
            active = info["active_col"]
            self.col_var.set(active if active in cols else cols[-1])
        else:
            self.col_menu.configure(values=[])
            self.col_var.set("—")

    # ════════════════════════════════════════════════
    #  拖拽 & 标记完成
    # ════════════════════════════════════════════════

    def _try_register_drop(self, widget):
        """
        尝试注册 tkinterdnd2 拖拽事件（可选依赖）。
        未安装时静默跳过，用户仍可点击选择文件。
        安装方式：pip install tkinterdnd2
        """
        try:
            from tkinterdnd2 import DND_FILES
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_file_drop)
        except Exception:
            pass   # tkinterdnd2 未安装，忽略

    def _on_file_drop(self, event):
        """接收拖入的文件路径（tkinterdnd2 回调）"""
        # event.data 可能带花括号和多个路径，取第一个
        raw = event.data.strip()
        if raw.startswith("{"):
            raw = raw[1:raw.index("}")]
        path = raw.split("\n")[0].strip()
        if path:
            self.ent_excel_path.delete(0, "end")
            self.ent_excel_path.insert(0, path)
            self._excel_bind()

    def _open_mark_done_dialog(self):
        """
        弹出「标记完成」对话框：
          - 列出当前已勾选分组的所有联系人（去重）
          - 显示各人在当前任务列的现有状态
          - 多选后点击「写入完成」，批量调用 tracker.mark_done()
        """
        if not self.tracker.file_path or not self.tracker._ws:
            messagebox.showwarning("未绑定", "请先绑定并成功加载 Excel 文件")
            return
        if not self.tracker.active_col:
            messagebox.showwarning("未选列", "请先选择当前任务列")
            return

        targets = self._collect_targets()
        if not targets:
            messagebox.showinfo("无目标", "请先在「发送目标」中勾选分组")
            return

        # ── 构建弹窗 ──
        dlg = tk.Toplevel(self.winfo_toplevel())
        dlg.title("标记完成")
        dlg.resizable(False, False)
        dlg.grab_set()

        c = self.tm.C

        dlg.configure(bg=c["surface"])

        # 标题
        tk.Label(dlg,
                 text=f"当前任务列：{self.tracker.active_col}",
                 bg=c["surface"], fg=c["accent"],
                 font=("Microsoft YaHei", 10, "bold"),
                 pady=6).pack(fill="x", padx=14)
        tk.Label(dlg,
                 text="勾选需要标记为「完成」的联系人：",
                 bg=c["surface"], fg=c["muted"],
                 font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)

        # 联系人列表（滚动）
        list_frame = tk.Frame(dlg, bg=c["surface"])
        list_frame.pack(fill="both", expand=True, padx=14, pady=(4, 0))

        canvas = tk.Canvas(list_frame, bg=c["surface"],
                           highlightthickness=0, height=240)
        sb = ttk.Scrollbar(list_frame, orient="vertical",
                           command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        inner = tk.Frame(canvas, bg=c["surface"])
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win_id, width=e.width))
        inner.bind("<Configure>",
                   lambda _: canvas.configure(
                       scrollregion=canvas.bbox("all")))
        canvas.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(
                        int(-1 * e.delta / 120), "units"))

        vars_list: list[tuple[str, tk.BooleanVar]] = []   # (name, var)

        for t in targets:
            name   = t["name"]
            status = self.tracker.get_status_for(name)
            done   = status.startswith("完成")

            row = tk.Frame(inner, bg=c["surface"])
            row.pack(fill="x", pady=1)

            var = tk.BooleanVar(value=False)
            vars_list.append((name, var))

            chk = tk.Checkbutton(
                row, variable=var,
                bg=c["surface"], fg=c["text"],
                selectcolor=c["chk_sel"],
                activebackground=c["surface"],
                font=("Microsoft YaHei", 9),
                anchor="w"
            )
            chk.pack(side="left")

            # 姓名
            tk.Label(row, text=name, bg=c["surface"],
                     fg=c["text"] if not done else c["muted"],
                     font=("Microsoft YaHei", 9),
                     width=12, anchor="w").pack(side="left")

            # 状态标签
            if done:
                status_txt = status
                status_fg  = c["green"]
            elif status:
                status_txt = status
                status_fg  = c["orange"]
            else:
                status_txt = "—（未记录）"
                status_fg  = c["muted"]

            tk.Label(row, text=status_txt, bg=c["surface"],
                     fg=status_fg,
                     font=("Consolas", 8), anchor="w").pack(
                         side="left", padx=(4, 0))

        # ── 全选 / 全不选 ──
        btn_sel = tk.Frame(dlg, bg=c["surface"])
        btn_sel.pack(fill="x", padx=14, pady=(6, 0))
        tk.Button(btn_sel, text="全选未完成",
                  bg=c["card"], fg=c["muted"],
                  font=("Microsoft YaHei", 8), relief="flat",
                  padx=6, pady=1, cursor="hand2",
                  command=lambda: [
                      var.set(True)
                      for name, var in vars_list
                      if not self.tracker.get_status_for(name).startswith("完成")
                  ]).pack(side="left", padx=(0, 4))
        tk.Button(btn_sel, text="全不选",
                  bg=c["card"], fg=c["muted"],
                  font=("Microsoft YaHei", 8), relief="flat",
                  padx=6, pady=1, cursor="hand2",
                  command=lambda: [var.set(False) for _, var in vars_list]
                  ).pack(side="left")

        # ── 底部按钮 ──
        def _do_mark():
            chosen = [name for name, var in vars_list if var.get()]
            if not chosen:
                messagebox.showinfo("提示", "请至少勾选一人", parent=dlg)
                return
            results = []
            for name in chosen:
                ok, msg = self.tracker.mark_done(name)
                results.append(f"{'✅' if ok else '❌'} {msg}")
                self._log(f"{'✅' if ok else '❌'} 标记完成：{msg}")

            # 刷新弹窗内状态
            dlg.destroy()
            self.get_status(f"已标记 {len(chosen)} 人")
            # 写入后更新弹窗（直接重开以刷新状态）
            self._open_mark_done_dialog() if len(chosen) < len(targets) else None

        bottom = tk.Frame(dlg, bg=c["surface"])
        bottom.pack(fill="x", padx=14, pady=10)
        tk.Button(bottom, text="✅  写入完成",
                  command=_do_mark,
                  bg=c["green"], fg=c["btn_fg"],
                  font=("Microsoft YaHei", 10, "bold"),
                  relief="flat", padx=14, pady=6,
                  cursor="hand2").pack(side="left")
        tk.Button(bottom, text="取消",
                  command=dlg.destroy,
                  bg=c["card"], fg=c["muted"],
                  font=("Microsoft YaHei", 9),
                  relief="flat", padx=10, pady=6,
                  cursor="hand2").pack(side="left", padx=(8, 0))

        # 居中
        dlg.update_idletasks()
        root = self.winfo_toplevel()
        rx = root.winfo_x() + root.winfo_width()  // 2 - dlg.winfo_width()  // 2
        ry = root.winfo_y() + root.winfo_height() // 2 - dlg.winfo_height() // 2
        dlg.geometry(f"+{rx}+{ry}")

    # ════════════════════════════════════════════════
    #  模式 & 发送
    # ════════════════════════════════════════════════

    def _on_mode_change(self):
        pass  # 状态栏更新由 app 层处理

    def _collect_targets(self) -> list[dict]:
        """去重后的目标列表 [{name, greet}, ...]"""
        seen: set[str] = set()
        targets: list[dict] = []
        for gid, var in self._send_vars:
            if not var.get():
                continue
            g = self.ds.get_group(gid)
            if not g:
                continue
            for cid in g.get("contact_ids", []):
                if cid in seen:
                    continue
                seen.add(cid)
                ct = self.ds.get_contact(cid)
                if ct:
                    targets.append({"name": ct["name"],
                                    "greet": ct.get("greet", "")})
        return targets

    def _start_send(self):
        raw_targets = self._collect_targets()
        if not raw_targets:
            messagebox.showwarning("无目标", "请至少勾选一个有成员的分组")
            return

        message = self.txt_msg.get("1.0", "end").strip()
        if not message:
            messagebox.showwarning("空消息", "请输入消息内容")
            return

        suffix = self.ent_suffix.get().strip()
        mode   = self.mode_var.get()

        if mode == "click":
            if not (CAL_KEYS <= set(self.ds.coords.keys())):
                messagebox.showwarning("未校准", "坐标模式需先完成校准")
                return
            try:
                wechat.find_wechat()
            except Exception as e:
                messagebox.showerror("找不到微信", str(e))
                return

        # Excel 过滤
        targets, skipped = self.tracker.filter_targets(raw_targets)

        skip_info = ""
        if skipped:
            skip_info = f"\n\n⏭ 已跳过（Excel 已完成）：\n" + "、".join(skipped)

        if not targets:
            messagebox.showinfo("全部已完成",
                f"所有联系人在当前任务列均已标记完成，无需发送。{skip_info}")
            return

        # 预览确认
        t0   = targets[0]
        gs   = (f"{t0['name']}{suffix}，" if suffix
                else (f"{t0['greet']}，" if t0["greet"] else ""))
        prev = f"{gs}{message}"

        if not messagebox.askyesno(
            "确认发送",
            f"将发送给 {len(targets)} 位联系人"
            f"（共 {len(raw_targets)} 人{skip_info}）\n"
            f"模式：{'快捷键' if mode == 'shortcut' else '坐标点击'}\n\n"
            f"预览（第1条）：\n{prev[:80]}{'…' if len(prev) > 80 else ''}\n\n"
            f"⚠️ 鼠标移至屏幕左上角可紧急中断"
        ):
            return

        self.sending = True
        self._log_clear()
        if skipped:
            self._log(f"⏭ 跳过 {len(skipped)} 人（已完成）："
                      + "、".join(skipped))
            self._log("─" * 28)

        threading.Thread(
            target=self._send_thread,
            args=(targets, message, suffix, mode),
            daemon=True
        ).start()

    def _send_thread(self, targets, message, suffix, mode):
        total, ok_cnt = len(targets), 0
        try:
            for i, t in enumerate(targets):
                if not self.sending:
                    break
                name, greet = t["name"], t["greet"]
                gs   = (f"{name}{suffix}，" if suffix
                        else (f"{greet}，" if greet else ""))
                full = f"{gs}{message}"

                self.after(0, lambda i=i, n=name:
                    self.get_status(f"📤 [{i+1}/{total}] → {n}"))
                self.after(0, lambda i=i, n=name, m=full:
                    self._log(f"[{i+1}/{total}] {n}: {m[:50]}…"))

                success = (wechat.send_shortcut(name, full)
                           if mode == "shortcut"
                           else wechat.send_click(name, full,
                                                  self.ds.coords))

                if success:
                    ok_cnt += 1
                    self.after(0, lambda: self._log("  ✅"))
                else:
                    self.after(0, lambda: self._log("  ❌"))

                if i < total - 1:
                    import time; time.sleep(3)

            self.after(0, lambda: self._log(
                f"\n{'─'*28}\n完成 {ok_cnt}/{total}"))
            self.after(0, lambda: self.get_status(f"✅ {ok_cnt}/{total}"))
            self.after(0, lambda: messagebox.showinfo(
                "完成", f"发送完毕\n成功 {ok_cnt} / {total}"))

        except pyautogui.FailSafeException:
            self.after(0, lambda: self._log("⚠️ 紧急中断！"))
            self.after(0, lambda: self.get_status("⚠️ 已中断"))
        except Exception as e:
            self.after(0, lambda e=e: self._log(f"❌ {e}"))
        finally:
            self.sending = False

    # ════════════════════════════════════════════════
    #  日志
    # ════════════════════════════════════════════════

    def _log(self, msg: str):
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", msg + "\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def _log_clear(self):
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.configure(state="disabled")
