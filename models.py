# models.py
"""数据模型与持久化（JSON）"""

import json
import os
import uuid


class DataStore:
    """
    负责 contacts / groups / settings / coords 的读写与 v2 迁移。

    contacts: [{id, name, greet}, ...]
    groups:   [{id, name, contact_ids: [...]}, ...]
    coords:   {key: (rx, ry), ...}   ← 校准坐标，存 state.json
    settings: {
        excel_path:    str   绑定的 Excel 路径
        active_col:    str   当前任务列列名
        excel_enabled: bool  是否启用过滤
    }
    """

    _DEFAULT_SETTINGS: dict = {
        "excel_path":    "",
        "active_col":    "",
        "excel_enabled": False,
    }

    def __init__(self, base_dir: str):
        self.base_dir    = base_dir
        self.data_file   = os.path.join(base_dir, "data_v3.json")
        self.state_file  = os.path.join(base_dir, "state.json")
        self.config_file = os.path.join(base_dir, "config.json")

        self.contacts: list[dict] = []
        self.groups:   list[dict] = []
        self.coords:   dict       = {}
        self.settings: dict       = self._DEFAULT_SETTINGS.copy()

        self.load()

    # ── 公共接口 ──────────────────────────────────────

    def save(self):
        with open(self.data_file, "w", encoding="utf-8") as f:
            json.dump({"contacts": self.contacts, "groups": self.groups},
                      f, ensure_ascii=False, indent=2)

    def save_state(self):
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(self.coords, f, indent=2)

    def save_settings(self):
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)

    def new_contact(self, name: str, greet: str = "") -> dict:
        ct = {"id": str(uuid.uuid4()), "name": name.strip(),
              "greet": greet.strip()}
        self.contacts.append(ct)
        self.save()
        return ct

    def update_contact(self, cid: str, name: str, greet: str):
        ct = self.get_contact(cid)
        if ct:
            ct["name"]  = name.strip()
            ct["greet"] = greet.strip()
            self.save()

    def delete_contact(self, cid: str):
        self.contacts = [c for c in self.contacts if c["id"] != cid]
        for g in self.groups:
            g["contact_ids"] = [x for x in g["contact_ids"] if x != cid]
        self.save()

    def new_group(self, name: str) -> dict:
        g = {"id": str(uuid.uuid4()), "name": name.strip(), "contact_ids": []}
        self.groups.append(g)
        self.save()
        return g

    def rename_group(self, gid: str, name: str):
        g = self.get_group(gid)
        if g:
            g["name"] = name.strip()
            self.save()

    def delete_group(self, gid: str):
        self.groups = [g for g in self.groups if g["id"] != gid]
        self.save()

    def toggle_member(self, gid: str, cid: str, add: bool):
        g = self.get_group(gid)
        if g is None:
            return
        if add and cid not in g["contact_ids"]:
            g["contact_ids"].append(cid)
        elif not add:
            g["contact_ids"] = [x for x in g["contact_ids"] if x != cid]
        self.save()

    def get_contact(self, cid: str) -> dict | None:
        return next((c for c in self.contacts if c["id"] == cid), None)

    def get_group(self, gid: str) -> dict | None:
        return next((g for g in self.groups if g["id"] == gid), None)

    def group_members(self, gid: str) -> list[dict]:
        g = self.get_group(gid)
        if not g:
            return []
        return [c for c in self.contacts
                if c["id"] in g["contact_ids"]]

    # ── 内部 ─────────────────────────────────────────

    def load(self):
        # 主数据
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, "r", encoding="utf-8") as f:
                    d = json.load(f)
                self.contacts = d.get("contacts", [])
                self.groups   = d.get("groups",   [])
            except Exception:
                pass
        else:
            self._try_migrate_v2()

        # 校准坐标
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    d = json.load(f)
                self.coords = {k: tuple(v) for k, v in d.items()} if d else {}
            except Exception:
                pass

        # 配置（Excel 绑定路径等）
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    d = json.load(f)
                # 合并，保留缺省值兜底
                for k, v in self._DEFAULT_SETTINGS.items():
                    self.settings[k] = d.get(k, v)
            except Exception:
                pass

    def _try_migrate_v2(self):
        old = os.path.join(self.base_dir, "groups.json")
        if not os.path.exists(old):
            return
        try:
            with open(old, "r", encoding="utf-8") as f:
                old_data = json.load(f)
        except Exception:
            return
        if not isinstance(old_data, list):
            return

        ct_map: dict[str, str] = {}
        for g in old_data:
            dg = g.get("default_greet", "")
            for oc in g.get("contacts", []):
                n = oc.get("name", "").strip()
                if n and n not in ct_map:
                    cid = str(uuid.uuid4())
                    ct_map[n] = cid
                    greet = oc.get("greet", "") or dg
                    self.contacts.append({"id": cid, "name": n,
                                          "greet": greet.strip()})
        for g in old_data:
            cids = []
            for oc in g.get("contacts", []):
                n = oc.get("name", "").strip()
                if n in ct_map:
                    cids.append(ct_map[n])
            self.groups.append({"id": str(uuid.uuid4()),
                                 "name": g.get("name", "未命名"),
                                 "contact_ids": cids})
        self.save()
