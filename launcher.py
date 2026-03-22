"""
MyToolbox Launcher  —  PySide6 版
==================================
python launcher.py

工具扫描规则：
  tools/<n>/__init__.py   须含 TOOL_INFO 字典
  tools/<n>/app.py        tkinter 工具含 launch(root)
                          PySide6 工具额外含 launch_pyside(parent)
                          并在 TOOL_INFO 里设置 "pyside": True

工具启动策略：
  - tkinter 工具  → subprocess 独立进程（避免两个 GUI 框架冲突）
  - PySide6 工具  → 同进程 QDialog 内嵌
"""

import os, sys, subprocess, importlib, importlib.util
from typing import Optional

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QDialog,
    QHBoxLayout, QVBoxLayout, QGridLayout,
    QLabel, QPushButton, QScrollArea,
    QFrame, QSizePolicy, QMessageBox,
)
from PySide6.QtCore  import Qt, QThread, Signal, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui   import QFont

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.join(BASE_DIR, "tools")
sys.path.insert(0, BASE_DIR)

from shared_ui.theme   import apply_theme, get_palette, ThemeMode
from shared_ui.widgets import ToolCard, SearchBar, SidebarItem, Divider, Toast, IconButton


# ══════════════════════════════════════════════
#  工具扫描
# ══════════════════════════════════════════════

def scan_tools() -> list[dict]:
    tools = []
    if not os.path.isdir(TOOLS_DIR):
        return tools
    for folder in sorted(os.listdir(TOOLS_DIR)):
        if folder.startswith(("_", ".")):
            continue
        tool_dir  = os.path.join(TOOLS_DIR, folder)
        init_file = os.path.join(tool_dir, "__init__.py")
        app_file  = os.path.join(tool_dir, "app.py")
        if not (os.path.isdir(tool_dir) and
                os.path.exists(init_file) and os.path.exists(app_file)):
            continue
        try:
            spec = importlib.util.spec_from_file_location(f"tools.{folder}", init_file)
            mod  = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            info = getattr(mod, "TOOL_INFO", {})
            if not info.get("name"):
                continue
            tools.append({
                "folder":  folder,
                "name":    info.get("name", folder),
                "desc":    info.get("desc", ""),
                "icon":    info.get("icon", "🔧"),
                "version": info.get("version", ""),
                "tags":    info.get("tags", []),
                "pyside":  info.get("pyside", False),
                "path":    tool_dir,
            })
        except Exception as e:
            print(f"[launcher] 加载 {folder} 失败：{e}")
    return tools


# ══════════════════════════════════════════════
#  侧边栏
# ══════════════════════════════════════════════

class Sidebar(QWidget):
    category_changed = Signal(str)

    def __init__(self, tools: list[dict], palette, parent=None):
        super().__init__(parent)
        self.setFixedWidth(200)
        self._palette = palette
        self._items: dict[str, SidebarItem] = {}
        self._active  = "all"
        self._build(tools)

    def _build(self, tools):
        self._update_bg()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 14, 8, 12)
        lay.setSpacing(2)

        # 分类标题
        lbl = QLabel("工具分类")
        lbl.setStyleSheet(
            f"color:{self._palette.muted};font-size:10px;"
            f"font-weight:bold;letter-spacing:1px;"
            f"padding:0 8px 8px 8px;background:transparent;")
        lay.addWidget(lbl)

        # 统计 tag
        tag_count: dict[str, int] = {}
        for t in tools:
            for tag in t.get("tags", []):
                tag_count[tag] = tag_count.get(tag, 0) + 1

        self._add_item(lay, "all", "🗂️", "全部工具", str(len(tools)))
        icons = {"自动化":"⚙️","数据处理":"📊","办公效率":"📝",
                 "微信":"💬","Excel":"📗","催收":"📋"}
        for tag, cnt in sorted(tag_count.items(), key=lambda x: -x[1]):
            self._add_item(lay, tag, icons.get(tag,"🔧"), tag, str(cnt))

        lay.addStretch()
        lay.addWidget(Divider())
        # 设置项（预留）
        setting = SidebarItem("settings","⚙️","设置",palette=self._palette)
        lay.addWidget(setting)
        self._set_active("all")

    def _add_item(self, lay, key, icon, label, badge=""):
        item = SidebarItem(key, icon, label, badge, self._palette)
        item.clicked.connect(self._on_click)
        lay.addWidget(item)
        self._items[key] = item

    def _on_click(self, key: str):
        self._set_active(key)
        self.category_changed.emit(key)

    def _set_active(self, key: str):
        if self._active in self._items:
            self._items[self._active].setActive(False)
        self._active = key
        if key in self._items:
            self._items[key].setActive(True)

    def _update_bg(self):
        p = self._palette
        self.setStyleSheet(
            f"QWidget{{background:{p.surface};"
            f"border-right:1px solid {p.border};}}")

    def update_palette(self, palette):
        self._palette = palette
        self._update_bg()
        for item in self._items.values():
            item._palette = palette
            item.setActive(item._active)


# ══════════════════════════════════════════════
#  工具网格
# ══════════════════════════════════════════════

class ToolGrid(QScrollArea):
    tool_launched = Signal(str)

    def __init__(self, tools: list[dict], palette, parent=None):
        super().__init__(parent)
        self._all_tools = tools
        self._palette   = palette
        self._cards: list[ToolCard] = []

        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("QScrollArea{border:none;background:transparent;}")

        self._container = QWidget()
        self._container.setStyleSheet(f"background:{palette.bg};")
        self._grid = QGridLayout(self._container)
        self._grid.setSpacing(14)
        self._grid.setContentsMargins(18, 16, 18, 16)
        self.setWidget(self._container)
        self._render(tools)

    def filter(self, keyword: str = "", category: str = "all"):
        kw = keyword.strip().lower()
        result = []
        for t in self._all_tools:
            if category != "all" and category not in t.get("tags", []):
                continue
            if kw and not (kw in t["name"].lower() or
                           kw in t["desc"].lower() or
                           any(kw in tag.lower() for tag in t["tags"])):
                continue
            result.append(t)
        self._render(result)

    def _render(self, tools: list[dict]):
        # 清空
        while self._grid.count():
            w = self._grid.takeAt(0).widget()
            if w:
                w.deleteLater()
        self._cards.clear()

        if not tools:
            lbl = QLabel("没有匹配的工具\n\n复制 _template 目录开始创建新工具")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(f"color:{self._palette.muted};font-size:14px;")
            self._grid.addWidget(lbl, 0, 0, 1, 3)
            return

        COLS = 3
        for i, tool in enumerate(tools):
            row, col = divmod(i, COLS)
            card = ToolCard(tool, self._palette)
            card.clicked.connect(self.tool_launched.emit)
            self._grid.addWidget(card, row, col)
            self._cards.append(card)

        # 空格补位
        rem = len(tools) % COLS
        if rem:
            for i in range(COLS - rem):
                sp = QWidget()
                sp.setStyleSheet("background:transparent;")
                self._grid.addWidget(sp, len(tools) // COLS, rem + i)

        for c in range(COLS):
            self._grid.setColumnStretch(c, 1)

    def update_palette(self, palette):
        self._palette = palette
        self._container.setStyleSheet(f"background:{palette.bg};")


# ══════════════════════════════════════════════
#  启动线程（subprocess 方式）
# ══════════════════════════════════════════════

class LaunchThread(QThread):
    done  = Signal(str)
    error = Signal(str)

    def __init__(self, tool: dict):
        super().__init__()
        self._tool = tool

    def run(self):
        app_path = os.path.join(self._tool["path"], "app.py")
        try:
            kwargs = {}
            if sys.platform == "win32":
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            proc = subprocess.Popen(
                [sys.executable, app_path],
                cwd=self._tool["path"],
                **kwargs
            )
            try:
                proc.wait(timeout=3)
                if proc.returncode not in (None, 0):
                    self.error.emit(f"启动失败（退出码 {proc.returncode}）")
                    return
            except subprocess.TimeoutExpired:
                pass   # 正常运行
            self.done.emit(self._tool["name"])
        except Exception as e:
            self.error.emit(str(e))


# ══════════════════════════════════════════════
#  主窗口
# ══════════════════════════════════════════════

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._mode: ThemeMode = "dark"
        self._palette = get_palette("dark")
        self._tools   = scan_tools()
        self._category = "all"
        self._threads: list[LaunchThread] = []

        self.setWindowTitle("我的工具箱")
        self.resize(900, 620)
        self.setMinimumSize(720, 500)
        self._build()
        self._refresh_style()

    # ── 构建 ────────────────────────────────

    def _build(self):
        p = self._palette

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # 顶栏
        self._hdr = self._make_header()
        root.addWidget(self._hdr)

        # 主体
        body     = QWidget()
        body_lay = QHBoxLayout(body)
        body_lay.setSpacing(0)
        body_lay.setContentsMargins(0, 0, 0, 0)

        self._sidebar = Sidebar(self._tools, p)
        self._sidebar.category_changed.connect(self._on_category)
        body_lay.addWidget(self._sidebar)

        # 右侧（搜索 + 网格）
        right     = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setSpacing(0)
        right_lay.setContentsMargins(0, 0, 0, 0)

        # 搜索栏
        self._search_wrap = QWidget()
        self._search_wrap.setFixedHeight(56)
        sw = QHBoxLayout(self._search_wrap)
        sw.setContentsMargins(18, 10, 18, 10)
        sw.setSpacing(12)
        self._search = SearchBar("搜索工具名称、描述或标签…")
        self._search.textChanged.connect(self._on_search)
        sw.addWidget(self._search)
        self._lbl_count = QLabel(f"{len(self._tools)} 个工具")
        self._lbl_count.setFixedWidth(80)
        self._lbl_count.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        sw.addWidget(self._lbl_count)
        right_lay.addWidget(self._search_wrap)

        # 工具网格
        self._grid = ToolGrid(self._tools, p)
        self._grid.tool_launched.connect(self._on_launch)
        right_lay.addWidget(self._grid)

        body_lay.addWidget(right, 1)
        root.addWidget(body, 1)

        # 状态栏
        self._sb = self.statusBar()
        self._sb.showMessage("就绪  ·  点击卡片启动工具")

    def _make_header(self) -> QWidget:
        p   = self._palette
        hdr = QWidget()
        hdr.setFixedHeight(52)
        lay = QHBoxLayout(hdr)
        lay.setContentsMargins(18, 0, 12, 0)
        lay.setSpacing(10)

        logo = QLabel("🧰")
        logo.setStyleSheet("font-size:22px;background:transparent;")
        lay.addWidget(logo)

        self._lbl_title = QLabel("我的工具箱")
        lay.addWidget(self._lbl_title)
        lay.addStretch()

        self._btn_theme = IconButton(
            "🌙" if self._mode == "dark" else "☀️", "切换主题", 36)
        self._btn_theme.clicked.connect(self._toggle_theme)
        lay.addWidget(self._btn_theme)
        return hdr

    # ── 事件 ────────────────────────────────

    def _on_search(self, text: str):
        self._grid.filter(text, self._category)

    def _on_category(self, key: str):
        self._category = key
        self._grid.filter(self._search.text(), key)

    def _on_launch(self, folder: str):
        tool = next((t for t in self._tools if t["folder"] == folder), None)
        if not tool:
            return
        self._sb.showMessage(f"正在启动 {tool['name']}…")
        if tool.get("pyside"):
            self._launch_pyside(tool)
        else:
            self._launch_subprocess(tool)

    def _launch_subprocess(self, tool: dict):
        t = LaunchThread(tool)
        t.done.connect(lambda n: self._sb.showMessage(f"已启动：{n}"))
        t.error.connect(lambda m: QMessageBox.critical(self, "启动失败", m))
        t.finished.connect(lambda: self._threads.remove(t)
                           if t in self._threads else None)
        self._threads.append(t)
        t.start()
        Toast(f"正在启动 {tool['name']}…", self.centralWidget())

    def _launch_pyside(self, tool: dict):
        app_path = os.path.join(tool["path"], "app.py")
        if tool["path"] not in sys.path:
            sys.path.insert(0, tool["path"])
        try:
            spec = importlib.util.spec_from_file_location(
                f"tools.{tool['folder']}.app", app_path)
            mod  = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            dlg  = QDialog(self)
            dlg.setWindowTitle(tool["name"])
            dlg.resize(900, 640)
            mod.launch_pyside(dlg)
            dlg.exec()
        except Exception:
            import traceback
            QMessageBox.critical(self, "启动失败", traceback.format_exc())
        finally:
            if tool["path"] in sys.path:
                sys.path.remove(tool["path"])
        self._sb.showMessage(f"已关闭：{tool['name']}")

    # ── 主题 ────────────────────────────────

    def _toggle_theme(self):
        self._mode    = "light" if self._mode == "dark" else "dark"
        self._palette = apply_theme(QApplication.instance(), self._mode)
        self._refresh_style()

    def _refresh_style(self):
        p = self._palette
        apply_theme(QApplication.instance(), self._mode)

        self._hdr.setStyleSheet(
            f"background:{p.surface}; border-bottom:1px solid {p.border};")
        self._lbl_title.setStyleSheet(
            f"font-size:15px;font-weight:bold;"
            f"color:{p.accent};background:transparent;")
        self._btn_theme.setText("🌙" if self._mode == "dark" else "☀️")

        self._search_wrap.setStyleSheet(
            f"background:{p.bg}; border-bottom:1px solid {p.border};")
        self._lbl_count.setStyleSheet(
            f"color:{p.muted};font-size:12px;background:transparent;")

        self._sb.setStyleSheet(
            f"background:{p.surface};color:{p.muted};"
            f"border-top:1px solid {p.border};")

        self._sidebar.update_palette(p)
        self._grid.update_palette(p)
        self._grid.filter(self._search.text(), self._category)


# ══════════════════════════════════════════════
#  入口
# ══════════════════════════════════════════════

def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("MyToolbox")

    font = QFont("Microsoft YaHei", 10)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    app.setFont(font)

    apply_theme(app, "dark")

    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
