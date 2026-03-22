# panel_left.py
"""左侧面板：联系人库（上） + 分组管理（下）"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from constants import FONT_BOLD, FONT_SMALL, FONT_NORMAL
from widgets import PlaceholderEntry, ScrollFrame


class LeftPanel(tk.Frame):
    """
    事件通知接口（由 App 注入回调）：
        on_group_changed()   → 分组成员有变动，通知右侧刷新
    """

    def __init__(self, master, ds, theme, on_group_changed, **kw):
        """
        ds    : DataStore 实例
        theme : ThemeManager 实例（提供 _reg / C）
        """
        c = theme.C
        super().__init__(master, bg=c["surface"], **kw)
        self.ds  = ds
        self.tm  = theme
        self.on_group_changed = on_group_changed

        self._sel_contact_id: str | None = None
        self._sel_group_id:   str | None = None
        self._member_check_widgets: list[tk.Checkbutton] = []

        self._build(c)
        # 注册动态 checkbox 池到主题系统
        self.tm._dyn_check_pools.append(self._member_check_widgets)

    # ════════════════════════════════════════════════
    #  构建
    # ════════════════════════════════════════════════

    def _build(self, c):
        self.tm._reg(self, "surface")
        self._build_contacts(c)
        ttk.Separator(self, orient="horizontal").pack(fill="x", pady=2)
        self._build_groups(c)

    def _build_contacts(self, c):
        # 标题行
        hdr = tk.Frame(self, bg=c["card"])
        self.tm._reg(hdr, "card")
        hdr.pack(fill="x")
        self.tm._reg(
            tk.Label(hdr, text="联系人库", bg=c["card"], fg=c["text"],
                     font=FONT_BOLD, padx=10, pady=6), "card"
        ).pack(side="left")
        for txt, cmd in [("＋", self._ct_add), ("✎", self._ct_edit),
                         ("－", self._ct_del), ("📋", self._ct_batch)]:
            self.tm._reg(
                tk.Button(hdr, text=txt, command=cmd, bg=c["card"],
                          fg=c["muted"], font=FONT_SMALL, relief="flat",
                          padx=6, pady=4, cursor="hand2"), "muted_card"
            ).pack(side="right")

        # 搜索框（PlaceholderEntry 修复 placeholder_text 问题）
        sf = tk.Frame(self, bg=c["surface"])
        self.tm._reg(sf, "surface")
        sf.pack(fill="x", padx=6, pady=(4, 2))
        self.ent_search = PlaceholderEntry(
            sf, placeholder="搜索联系人…",
            ph_fg=c["muted"],
            bg=c["input_bg"], fg=c["text"],
            insertbackground=c["text"],
            font=FONT_SMALL, relief="flat"
        )
        self.tm._reg(self.ent_search, "input")
        self.ent_search.pack(fill="x", ipady=4)
        self.ent_search.bind("<KeyRelease>", lambda _: self.refresh_contacts())

        # 联系人列表
        lf = tk.Frame(self, bg=c["surface"])
        self.tm._reg(lf, "surface")
        lf.pack(fill="both", expand=True, padx=6, pady=(0, 4))
        self.ct_lb = self.tm._reg(
            tk.Listbox(lf, bg=c["card"], fg=c["text"],
                       selectbackground=c["sel_bg"], selectforeground=c["sel_fg"],
                       font=FONT_NORMAL, relief="flat", bd=0,
                       activestyle="none", highlightthickness=0), "listbox"
        )
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.ct_lb.yview)
        self.ct_lb.configure(yscrollcommand=sb.set)
        self.ct_lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.ct_lb.bind("<<ListboxSelect>>", self._on_ct_select)
        self.ct_lb.bind("<Double-1>", self._ct_edit)

    def _build_groups(self, c):
        # 标题行
        ghdr = tk.Frame(self, bg=c["card"])
        self.tm._reg(ghdr, "card")
        ghdr.pack(fill="x")
        self.tm._reg(
            tk.Label(ghdr, text="分组", bg=c["card"], fg=c["text"],
                     font=FONT_BOLD, padx=10, pady=6), "card"
        ).pack(side="left")
        for txt, cmd in [("＋", self._grp_add),
                         ("✎", self._grp_rename),
                         ("－", self._grp_del)]:
            self.tm._reg(
                tk.Button(ghdr, text=txt, command=cmd, bg=c["card"],
                          fg=c["muted"], font=FONT_SMALL, relief="flat",
                          padx=6, pady=4, cursor="hand2"), "muted_card"
            ).pack(side="right")

        # 分组 Listbox
        gl_row = tk.Frame(self, bg=c["surface"])
        self.tm._reg(gl_row, "surface")
        gl_row.pack(fill="x", padx=6, pady=(4, 0))
        self.grp_lb = self.tm._reg(
            tk.Listbox(gl_row, bg=c["card"], fg=c["text"],
                       selectbackground=c["sel_bg"], selectforeground=c["sel_fg"],
                       font=FONT_NORMAL, relief="flat", bd=0,
                       activestyle="none", highlightthickness=0, height=4),
            "listbox"
        )
        sb2 = ttk.Scrollbar(gl_row, orient="vertical", command=self.grp_lb.yview)
        self.grp_lb.configure(yscrollcommand=sb2.set)
        self.grp_lb.pack(side="left", fill="both", expand=True)
        sb2.pack(side="right", fill="y")
        self.grp_lb.bind("<<ListboxSelect>>", self._on_grp_select)

        # 成员展开面板
        self.member_frame = tk.Frame(self, bg=c["surface"])
        self.tm._reg(self.member_frame, "surface")
        # 不 pack，等选中分组后再展开

        mhdr = tk.Frame(self.member_frame, bg=c["card"])
        self.tm._reg(mhdr, "card")
        mhdr.pack(fill="x")
        self.lbl_mem_title = self.tm._reg(
            tk.Label(mhdr, text="成员", bg=c["card"], fg=c["muted"],
                     font=FONT_SMALL, padx=10, pady=4), "muted_card"
        )
        self.lbl_mem_title.pack(side="left")
        self.tm._reg(
            tk.Label(mhdr, text="勾选即加入分组", bg=c["card"], fg=c["muted"],
                     font=("Microsoft YaHei", 8), padx=4), "muted_card"
        ).pack(side="right")

        self.mem_scroll = ScrollFrame(self.member_frame, bg=c["surface"],
                                       height=110)
        self.tm._reg(self.mem_scroll, "surface")
        self.mem_scroll.pack(fill="both", expand=True, padx=6, pady=(2, 4))

    # ════════════════════════════════════════════════
    #  联系人库
    # ════════════════════════════════════════════════

    def _filtered(self) -> list[dict]:
        kw = self.ent_search.get_real().strip().lower()
        if not kw:
            return self.ds.contacts
        return [c for c in self.ds.contacts
                if kw in c["name"].lower() or kw in c.get("greet", "").lower()]

    def _ct_id_at(self, idx: int) -> str | None:
        filt = self._filtered()
        return filt[idx]["id"] if 0 <= idx < len(filt) else None

    def refresh_contacts(self):
        sel_id = self._sel_contact_id
        self.ct_lb.delete(0, "end")
        for ct in self._filtered():
            label = f"  {ct['name']}"
            if ct.get("greet"):
                label += f"  ({ct['greet']})"
            self.ct_lb.insert("end", label)
        for i, ct in enumerate(self._filtered()):
            if ct["id"] == sel_id:
                self.ct_lb.selection_set(i)
                break

    def _on_ct_select(self, _=None):
        sel = self.ct_lb.curselection()
        self._sel_contact_id = self._ct_id_at(sel[0]) if sel else None

    def _ct_add(self, _=None):
        name = simpledialog.askstring("新建联系人", "姓名（微信昵称）：",
                                      parent=self.winfo_toplevel())
        if not name or not name.strip():
            return
        greet = simpledialog.askstring("新建联系人",
                                       "称呼前缀（如：张哥，可留空）：",
                                       initialvalue="",
                                       parent=self.winfo_toplevel()) or ""
        self.ds.new_contact(name, greet)
        self.refresh_contacts()
        self.refresh_member_panel()

    def _ct_edit(self, _=None):
        sel = self.ct_lb.curselection()
        if not sel:
            messagebox.showinfo("提示", "请先选择联系人")
            return
        cid = self._ct_id_at(sel[0])
        ct  = self.ds.get_contact(cid)
        if not ct:
            return
        name = simpledialog.askstring("编辑", "姓名：",
                                      initialvalue=ct["name"],
                                      parent=self.winfo_toplevel())
        if name is None:
            return
        greet = simpledialog.askstring("编辑", "称呼前缀：",
                                       initialvalue=ct.get("greet", ""),
                                       parent=self.winfo_toplevel())
        if greet is None:
            return
        self.ds.update_contact(cid, name, greet)
        self.refresh_contacts()
        self.refresh_member_panel()
        self.on_group_changed()

    def _ct_del(self, _=None):
        sel = self.ct_lb.curselection()
        if not sel:
            messagebox.showinfo("提示", "请先选择联系人")
            return
        cid = self._ct_id_at(sel[0])
        ct  = self.ds.get_contact(cid)
        if not ct:
            return
        if not messagebox.askyesno("确认",
                f"删除联系人「{ct['name']}」？\n该联系人将从所有分组中移除"):
            return
        self.ds.delete_contact(cid)
        self._sel_contact_id = None
        self.refresh_contacts()
        self.refresh_groups()
        self.refresh_member_panel()
        self.on_group_changed()

    def _ct_batch(self, _=None):
        """每行一个姓名，批量粘贴"""
        try:
            text = self.winfo_toplevel().clipboard_get()
        except Exception:
            messagebox.showinfo("提示", "剪贴板为空")
            return
        names = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
        if not names:
            return
        for name in names:
            self.ds.new_contact(name, "")
        self.refresh_contacts()
        self.refresh_member_panel()
        messagebox.showinfo("完成",
            f"已添加 {len(names)} 人\n称呼前缀为空，可逐一双击编辑")

    # ════════════════════════════════════════════════
    #  分组
    # ════════════════════════════════════════════════

    def _grp_id_at(self, idx: int) -> str | None:
        return self.ds.groups[idx]["id"] if 0 <= idx < len(self.ds.groups) else None

    def refresh_groups(self):
        sel_id = self._sel_group_id
        self.grp_lb.delete(0, "end")
        for g in self.ds.groups:
            n = len(g.get("contact_ids", []))
            self.grp_lb.insert("end", f"  {g['name']}  ({n}人)")
        for i, g in enumerate(self.ds.groups):
            if g["id"] == sel_id:
                self.grp_lb.selection_set(i)
                break

    def _on_grp_select(self, _=None):
        sel = self.grp_lb.curselection()
        if not sel:
            return
        gid = self._grp_id_at(sel[0])
        self._sel_group_id = gid
        self.member_frame.pack(fill="x", padx=0, pady=(0, 4))
        self.refresh_member_panel()

    def refresh_member_panel(self):
        """重建分组成员 checkbox"""
        self.mem_scroll.clear()
        self._member_check_widgets.clear()

        g = self.ds.get_group(self._sel_group_id) if self._sel_group_id else None
        if g is None:
            return

        self.lbl_mem_title.configure(text=f"「{g['name']}」成员")
        c  = self.tm.C
        in_ids = set(g.get("contact_ids", []))

        for ct in self.ds.contacts:
            var = tk.BooleanVar(value=(ct["id"] in in_ids))
            lbl = ct["name"] + (f"  ({ct['greet']})" if ct.get("greet") else "")
            cid = ct["id"]

            def _toggle(cid=cid, var=var):
                self.ds.toggle_member(self._sel_group_id, cid, var.get())
                self.refresh_groups()
                self.on_group_changed()

            cb = tk.Checkbutton(
                self.mem_scroll.inner, text=lbl, variable=var,
                command=_toggle,
                bg=c["surface"], fg=c["text"],
                selectcolor=c["chk_sel"],
                activebackground=c["surface"], activeforeground=c["text"],
                font=FONT_SMALL, anchor="w", pady=2
            )
            cb.pack(fill="x", padx=4)
            self._member_check_widgets.append(cb)

        self.mem_scroll._on_inner_cfg()

    def _grp_add(self):
        name = simpledialog.askstring("新建分组", "分组名称：",
                                      parent=self.winfo_toplevel())
        if not name or not name.strip():
            return
        self.ds.new_group(name)
        self.refresh_groups()
        self.on_group_changed()

    def _grp_rename(self):
        sel = self.grp_lb.curselection()
        if not sel:
            messagebox.showinfo("提示", "请先选择分组")
            return
        gid = self._grp_id_at(sel[0])
        g   = self.ds.get_group(gid)
        if not g:
            return
        name = simpledialog.askstring("重命名", "新名称：",
                                      initialvalue=g["name"],
                                      parent=self.winfo_toplevel())
        if not name or not name.strip():
            return
        self.ds.rename_group(gid, name)
        self.refresh_groups()
        self.on_group_changed()
        if self._sel_group_id == gid:
            self.lbl_mem_title.configure(text=f"「{name.strip()}」成员")

    def _grp_del(self):
        sel = self.grp_lb.curselection()
        if not sel:
            messagebox.showinfo("提示", "请先选择分组")
            return
        gid = self._grp_id_at(sel[0])
        g   = self.ds.get_group(gid)
        if not g:
            return
        if not messagebox.askyesno("确认",
                f"删除分组「{g['name']}」？\n（不会删除联系人库中的联系人）"):
            return
        self.ds.delete_group(gid)
        if self._sel_group_id == gid:
            self._sel_group_id = None
            self.member_frame.pack_forget()
        self.refresh_groups()
        self.on_group_changed()
