# shared_ui/theme.py
"""
主题系统
========
统一管理深色/浅色两套配色，生成 QSS 样式字符串。
所有工具通过 apply_theme(app, theme) 套用风格。
"""

from dataclasses import dataclass
from typing import Literal

ThemeMode = Literal["dark", "light"]


@dataclass(frozen=True)
class Palette:
    bg:        str   # 窗口背景
    surface:   str   # 面板/卡片背景
    card:      str   # 内嵌卡片
    border:    str   # 边框
    accent:    str   # 强调色（紫）
    accent2:   str   # 强调色悬停
    green:     str
    red:       str
    orange:    str
    cyan:      str
    text:      str   # 主文字
    muted:     str   # 次要文字
    input_bg:  str   # 输入框背景
    hover:     str   # 悬停背景
    selected:  str   # 选中背景


DARK = Palette(
    bg       = "#0f0f1a",
    surface  = "#1a1a2e",
    card     = "#22223a",
    border   = "#2a2a44",
    accent   = "#6c63ff",
    accent2  = "#7b73ff",
    green    = "#2ecc71",
    red      = "#e74c3c",
    orange   = "#f39c12",
    cyan     = "#48dbfb",
    text     = "#e8e8f0",
    muted    = "#8888aa",
    input_bg = "#2a2a44",
    hover    = "#22223a",
    selected = "#2d2b50",
)

LIGHT = Palette(
    bg       = "#f0f0f5",
    surface  = "#ffffff",
    card     = "#e8e8f0",
    border   = "#d0d0e0",
    accent   = "#5a52e0",
    accent2  = "#6c63ff",
    green    = "#27ae60",
    red      = "#c0392b",
    orange   = "#e67e22",
    cyan     = "#2980b9",
    text     = "#1a1a2e",
    muted    = "#666680",
    input_bg = "#e0e0ea",
    hover    = "#e8e8f2",
    selected = "#dcdcf0",
)


def get_palette(mode: ThemeMode) -> Palette:
    return DARK if mode == "dark" else LIGHT


def make_qss(p: Palette) -> str:
    """根据 Palette 生成全局 QSS"""
    return f"""
/* ── 全局 ── */
QWidget {{
    background: {p.bg};
    color: {p.text};
    font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif;
    font-size: 13px;
    border: none;
    outline: none;
}}

/* ── 主窗口 ── */
QMainWindow, QDialog {{
    background: {p.bg};
}}

/* ── 工具提示 ── */
QToolTip {{
    background: {p.card};
    color: {p.text};
    border: 1px solid {p.border};
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 12px;
}}

/* ── 滚动条 ── */
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {p.border};
    border-radius: 3px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {p.muted};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 6px;
}}
QScrollBar::handle:horizontal {{
    background: {p.border};
    border-radius: 3px;
    min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {p.muted};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ── 输入框 ── */
QLineEdit, QTextEdit, QPlainTextEdit {{
    background: {p.input_bg};
    color: {p.text};
    border: 1px solid {p.border};
    border-radius: 8px;
    padding: 6px 10px;
    selection-background-color: {p.accent};
    selection-color: white;
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border-color: {p.accent};
}}
QLineEdit:hover, QTextEdit:hover {{
    border-color: {p.muted};
}}

/* ── 按钮 ── */
QPushButton {{
    background: {p.card};
    color: {p.text};
    border: 1px solid {p.border};
    border-radius: 8px;
    padding: 7px 16px;
    font-size: 13px;
}}
QPushButton:hover {{
    background: {p.hover};
    border-color: {p.muted};
}}
QPushButton:pressed {{
    background: {p.border};
}}
QPushButton:disabled {{
    color: {p.muted};
    background: {p.surface};
    border-color: {p.border};
}}

/* Accent 按钮 */
QPushButton[accent="true"] {{
    background: {p.accent};
    color: white;
    border: none;
}}
QPushButton[accent="true"]:hover {{
    background: {p.accent2};
}}
QPushButton[accent="true"]:pressed {{
    background: {p.accent};
    opacity: 0.8;
}}

/* 危险按钮 */
QPushButton[danger="true"] {{
    background: {p.red};
    color: white;
    border: none;
}}

/* 成功按钮 */
QPushButton[success="true"] {{
    background: {p.green};
    color: white;
    border: none;
}}

/* 幽灵按钮 */
QPushButton[ghost="true"] {{
    background: transparent;
    color: {p.muted};
    border: none;
    padding: 4px 8px;
}}
QPushButton[ghost="true"]:hover {{
    color: {p.text};
    background: {p.hover};
    border-radius: 6px;
}}

/* ── 下拉框 ── */
QComboBox {{
    background: {p.input_bg};
    color: {p.text};
    border: 1px solid {p.border};
    border-radius: 8px;
    padding: 6px 10px;
    min-width: 80px;
}}
QComboBox:hover {{ border-color: {p.muted}; }}
QComboBox:focus {{ border-color: {p.accent}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{
    image: none;
    width: 0; height: 0;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {p.muted};
}}
QComboBox QAbstractItemView {{
    background: {p.card};
    color: {p.text};
    border: 1px solid {p.border};
    border-radius: 8px;
    selection-background-color: {p.accent};
    selection-color: white;
    padding: 4px;
}}

/* ── CheckBox / RadioButton ── */
QCheckBox, QRadioButton {{
    background: transparent;
    color: {p.text};
    spacing: 8px;
}}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 16px;
    height: 16px;
    border: 2px solid {p.border};
    border-radius: 4px;
    background: {p.input_bg};
}}
QCheckBox::indicator:hover {{ border-color: {p.accent}; }}
QCheckBox::indicator:checked {{
    background: {p.accent};
    border-color: {p.accent};
    image: none;
}}
QRadioButton::indicator {{ border-radius: 8px; }}
QRadioButton::indicator:checked {{
    background: {p.accent};
    border-color: {p.accent};
}}

/* ── 列表 / 树 ── */
QListWidget, QTreeWidget, QTableWidget {{
    background: {p.surface};
    border: 1px solid {p.border};
    border-radius: 8px;
    alternate-background-color: {p.card};
}}
QListWidget::item, QTreeWidget::item {{
    padding: 6px 8px;
    border-radius: 6px;
}}
QListWidget::item:hover, QTreeWidget::item:hover {{
    background: {p.hover};
}}
QListWidget::item:selected, QTreeWidget::item:selected {{
    background: {p.accent};
    color: white;
}}
QHeaderView::section {{
    background: {p.card};
    color: {p.muted};
    border: none;
    border-right: 1px solid {p.border};
    padding: 6px 10px;
    font-weight: bold;
    font-size: 11px;
}}

/* ── Tab ── */
QTabWidget::pane {{
    border: 1px solid {p.border};
    border-radius: 0 8px 8px 8px;
    background: {p.surface};
}}
QTabBar::tab {{
    background: {p.card};
    color: {p.muted};
    border: 1px solid {p.border};
    border-bottom: none;
    padding: 8px 18px;
    border-radius: 6px 6px 0 0;
    margin-right: 2px;
}}
QTabBar::tab:selected {{
    background: {p.surface};
    color: {p.text};
    border-bottom: 2px solid {p.accent};
}}
QTabBar::tab:hover:!selected {{
    background: {p.hover};
    color: {p.text};
}}

/* ── Splitter ── */
QSplitter::handle {{
    background: {p.border};
    width: 1px;
    height: 1px;
}}
QSplitter::handle:hover {{
    background: {p.accent};
}}

/* ── 状态栏 ── */
QStatusBar {{
    background: {p.surface};
    color: {p.muted};
    border-top: 1px solid {p.border};
    font-size: 11px;
    padding: 0 12px;
}}

/* ── 菜单 ── */
QMenu {{
    background: {p.card};
    color: {p.text};
    border: 1px solid {p.border};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{
    padding: 7px 28px 7px 14px;
    border-radius: 6px;
}}
QMenu::item:selected {{
    background: {p.accent};
    color: white;
}}
QMenu::separator {{
    height: 1px;
    background: {p.border};
    margin: 4px 8px;
}}

/* ── Label ── */
QLabel {{
    background: transparent;
    color: {p.text};
}}
QLabel[muted="true"] {{ color: {p.muted}; font-size: 12px; }}
QLabel[title="true"] {{ font-size: 15px; font-weight: bold; color: {p.accent}; }}
QLabel[section="true"] {{
    font-size: 10px;
    font-weight: bold;
    color: {p.muted};
    letter-spacing: 1px;
}}

/* ── GroupBox ── */
QGroupBox {{
    border: 1px solid {p.border};
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 10px;
    font-weight: bold;
    color: {p.muted};
    font-size: 11px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 6px;
    background: {p.bg};
}}

/* ── 进度条 ── */
QProgressBar {{
    background: {p.card};
    border: 1px solid {p.border};
    border-radius: 4px;
    height: 6px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    background: {p.accent};
    border-radius: 4px;
}}
"""


def apply_theme(app, mode: ThemeMode = "dark"):
    """对 QApplication 应用主题"""
    p = get_palette(mode)
    app.setStyleSheet(make_qss(p))
    return p
