# excel_tracker.py
"""
Excel 催收进度追踪器

Excel 格式约定：
  第一行  表头
  第一列  用户名（匹配联系人 name 字段）
  其余列  各期任务（如「第1期」「第2期」…）
          单元格值以「完成」开头 → 视为已完成，发送时跳过

特性：
  - 绑定固定文件路径，持久化到 config.json（由外部 DataStore 管理）
  - 后台线程每 5 秒轮询文件 mtime，文件更新自动重读并触发回调
  - 支持多任务列，下拉切换当前关注列，切换后列名持久化
  - mark_done() 写回 Excel，值格式：「完成 YYYY-MM-DD HH:MM」
    写入后更新内部 mtime，避免触发误重读
"""

import os
import threading
from datetime import datetime

try:
    import openpyxl
    OPENPYXL_OK = True
except ImportError:
    OPENPYXL_OK = False

_POLL_INTERVAL = 5   # 秒


class ExcelTracker:
    """
    使用流程：
        tracker = ExcelTracker(on_reloaded=callback)
        tracker.start_watching(tk_root)   # 开启后台监听
        tracker.bind("path/to/file.xlsx") # 绑定路径并首次加载
        ...
        tracker.stop_watching()           # 退出时停止
    """

    def __init__(self, on_reloaded=None):
        """
        on_reloaded(ok: bool, msg: str) —— 文件自动重读后在主线程调用
        """
        self.file_path:    str | None = None
        self.task_columns: list[str]  = []
        self.active_col:   str | None = None
        self.enabled:      bool       = False

        self._wb                     = None
        self._ws                     = None
        self._col_idx: dict[str, int] = {}
        self._name_col               = 1            # 用户名固定第一列
        self._mtime:   float | None  = None         # 上次成功读取的 mtime

        self._on_reloaded = on_reloaded
        self._tk          = None                    # tk widget，用于 after()
        self._stop_evt    = threading.Event()
        self._watch_th: threading.Thread | None = None

    # ════════════════════════════════════════════════
    #  文件绑定 & 加载
    # ════════════════════════════════════════════════

    def bind(self, path: str) -> tuple[bool, str]:
        """
        绑定文件路径并立即尝试加载。
        路径为空 → 清除绑定。
        文件暂不存在 → 记录路径等待监听线程发现。
        """
        path = path.strip() if path else ""
        self.file_path = path or None
        if not path:
            self._ws = self._wb = None
            self.task_columns = []
            self.active_col   = None
            self._mtime       = None
            return True, "已清除绑定"
        if not os.path.exists(path):
            return False, f"文件暂不存在，后台监听中：{os.path.basename(path)}"
        return self._load()

    def reload(self) -> tuple[bool, str]:
        """手动重新读取"""
        if not self.file_path:
            return False, "尚未绑定文件"
        if not os.path.exists(self.file_path):
            return False, f"文件不存在：{self.file_path}"
        return self._load()

    def select_column(self, col_name: str):
        self.active_col = col_name

    def _load(self) -> tuple[bool, str]:
        if not OPENPYXL_OK:
            return False, "缺少依赖：请执行 pip install openpyxl"
        try:
            wb = openpyxl.load_workbook(self.file_path, data_only=True)
            self._wb   = wb
            self._ws   = wb.active
            self._mtime = os.path.getmtime(self.file_path)
            self._parse_header()
            n    = len(self.task_columns)
            name = os.path.basename(self.file_path)
            col_hint = f"，当前列：{self.active_col}" if self.active_col else ""
            return True, f"已加载「{name}」，{n} 个任务列{col_hint}"
        except Exception as e:
            return False, f"读取失败：{e}"

    def _parse_header(self):
        prev = self.active_col
        self._col_idx    = {}
        self.task_columns = []
        if not self._ws:
            return
        for i, cell in enumerate(self._ws[1]):
            if cell.value is None:
                continue
            name = str(cell.value).strip()
            self._col_idx[name] = i + 1   # 1-based
            if i > 0:
                self.task_columns.append(name)

        # 优先恢复上次选择；否则默认最后一列
        if prev and prev in self.task_columns:
            self.active_col = prev
        elif self.task_columns:
            self.active_col = self.task_columns[-1]
        else:
            self.active_col = None

    # ════════════════════════════════════════════════
    #  后台文件监听
    # ════════════════════════════════════════════════

    def start_watching(self, tk_widget=None):
        """启动后台轮询线程（daemon，程序退出自动终止）"""
        if self._watch_th and self._watch_th.is_alive():
            return
        self._stop_evt.clear()
        self._tk = tk_widget
        self._watch_th = threading.Thread(
            target=self._watch_loop, name="excel-watcher", daemon=True)
        self._watch_th.start()

    def stop_watching(self):
        self._stop_evt.set()

    def _watch_loop(self):
        while not self._stop_evt.wait(timeout=_POLL_INTERVAL):
            if not self.file_path:
                continue
            if not os.path.exists(self.file_path):
                # 文件消失后恢复时会在下一轮被检测到
                self._mtime = None
                continue
            try:
                mtime = os.path.getmtime(self.file_path)
            except OSError:
                continue

            # 首次发现文件，或 mtime 更新
            if self._mtime is None or mtime > self._mtime:
                ok, msg = self._load()
                if self._on_reloaded and self._tk:
                    try:
                        self._tk.after(0, lambda ok=ok, msg=msg:
                                       self._on_reloaded(ok, msg))
                    except Exception:
                        pass

    # ════════════════════════════════════════════════
    #  过滤逻辑
    # ════════════════════════════════════════════════

    def filter_targets(
        self, targets: list[dict]
    ) -> tuple[list[dict], list[str]]:
        """
        过滤当前任务列中已完成（值以「完成」开头）的联系人。
        targets : [{name, greet}, ...]
        returns : (保留列表, 跳过名字列表)
        """
        if not self.enabled or not self._ws or not self.active_col:
            return targets, []

        col_idx = self._col_idx.get(self.active_col)
        if col_idx is None:
            return targets, []

        # 建立 用户名 → 行号 映射
        name_row: dict[str, int] = {}
        for row in self._ws.iter_rows(min_row=2):
            v = row[self._name_col - 1].value
            if v is not None:
                name_row[str(v).strip()] = row[0].row

        kept, skipped = [], []
        for t in targets:
            rn = name_row.get(t["name"])
            if rn is None:
                kept.append(t)    # 不在表中 → 正常发
                continue
            cell_val = str(
                self._ws.cell(row=rn, column=col_idx).value or ""
            ).strip()
            if cell_val.startswith("完成"):
                skipped.append(t["name"])
            else:
                kept.append(t)
        return kept, skipped

    # ════════════════════════════════════════════════
    #  写回 Excel
    # ════════════════════════════════════════════════

    def mark_done(self, name: str) -> tuple[bool, str]:
        """
        标记指定用户在当前任务列为「完成 YYYY-MM-DD HH:MM」并写回文件。
        写入后同步内部 mtime，防止监听线程误触发重读。
        """
        if not self._ws or not self.active_col or not self.file_path:
            return False, "未加载文件或未选择任务列"
        col_idx = self._col_idx.get(self.active_col)
        if col_idx is None:
            return False, f"找不到列：{self.active_col}"

        for row in self._ws.iter_rows(min_row=2):
            v = row[self._name_col - 1].value
            if v and str(v).strip() == name:
                ts = datetime.now().strftime("%Y-%m-%d %H:%M")
                self._ws.cell(row=row[0].row, column=col_idx,
                              value=f"完成 {ts}")
                try:
                    self._wb.save(self.file_path)
                    # 更新 mtime，避免下一轮轮询把自己写的改动当成外部更新
                    self._mtime = os.path.getmtime(self.file_path)
                    return True, f"已标记「{name}」→ 完成 {ts}"
                except PermissionError:
                    return False, "写入失败：文件被 Excel 锁定，请先关闭 Excel"
                except Exception as e:
                    return False, f"写入失败：{e}"

        return False, f"Excel 中未找到用户：{name}"

    # ════════════════════════════════════════════════
    #  状态查询
    # ════════════════════════════════════════════════

    def summary(self) -> dict:
        return {
            "file_path":  self.file_path or "",
            "file":       os.path.basename(self.file_path) if self.file_path else "",
            "active_col": self.active_col or "",
            "columns":    self.task_columns,
            "enabled":    self.enabled,
            "loaded":     self._ws is not None,
        }

    def get_status_for(self, name: str) -> str:
        """返回某联系人在当前任务列的原始状态文字"""
        if not self._ws or not self.active_col:
            return ""
        col_idx = self._col_idx.get(self.active_col)
        if col_idx is None:
            return ""
        for row in self._ws.iter_rows(min_row=2):
            v = row[self._name_col - 1].value
            if v and str(v).strip() == name:
                return str(
                    self._ws.cell(row=row[0].row, column=col_idx).value or ""
                ).strip()
        return ""
