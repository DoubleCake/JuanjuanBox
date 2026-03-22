# shared_ui/widgets.py
"""
常用自定义控件
=============
所有工具可直接 from shared_ui.widgets import ... 使用。
"""

from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QLineEdit,
    QHBoxLayout, QVBoxLayout, QFrame, QGraphicsOpacityEffect,
    QSizePolicy,
)
from PySide6.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve, QSize,
    Signal, QTimer,
)
from PySide6.QtGui import QFont, QColor, QPainter, QBrush, QPen


# ══════════════════════════════════════════════
#  IconButton — 纯图标/emoji 按钮
# ══════════════════════════════════════════════

class IconButton(QPushButton):
    def __init__(self, icon: str, tooltip: str = "", size: int = 32, parent=None):
        super().__init__(icon, parent)
        self.setFixedSize(size, size)
        self.setProperty("ghost", True)
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        font = self.font()
        font.setPixelSize(int(size * 0.5))
        self.setFont(font)


# ══════════════════════════════════════════════
#  Tag / Badge — 小标签
# ══════════════════════════════════════════════

TAG_COLORS = {
    "自动化": ("#6c63ff", "#6c63ff22"),
    "数据处理": ("#2ecc71", "#2ecc7122"),
    "办公效率": ("#48dbfb", "#48dbfb22"),
    "微信":    ("#2ecc71", "#2ecc7122"),
    "催收":    ("#f39c12", "#f39c1222"),
    "Excel":   ("#2ecc71", "#2ecc7122"),
    "default": ("#8888aa", "#8888aa22"),
}


class Tag(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        fg, bg = TAG_COLORS.get(text, TAG_COLORS["default"])
        self.setStyleSheet(f"""
            QLabel {{
                background: {bg};
                color: {fg};
                border: 1px solid {fg}44;
                border-radius: 10px;
                padding: 2px 8px;
                font-size: 10px;
                font-weight: bold;
            }}
        """)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)


# ══════════════════════════════════════════════
#  Card — 工具卡片
# ══════════════════════════════════════════════

class ToolCard(QFrame):
    """工具箱卡片，点击后发出 clicked 信号"""
    clicked = Signal(str)   # 发送 folder 名

    def __init__(self, tool_info: dict, palette, parent=None):
        super().__init__(parent)
        self._folder  = tool_info["folder"]
        self._palette = palette
        self._build(tool_info)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setObjectName("ToolCard")
        self._apply_style(False)

    def _build(self, info: dict):
        lay = QVBoxLayout(self)
        lay.setSpacing(6)
        lay.setContentsMargins(16, 18, 16, 16)
        lay.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        # 图标
        icon_lbl = QLabel(info["icon"])
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f = icon_lbl.font()
        f.setPixelSize(36)
        icon_lbl.setFont(f)
        lay.addWidget(icon_lbl)

        # 名称
        name_lbl = QLabel(info["name"])
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f2 = name_lbl.font()
        f2.setPointSize(11)
        f2.setBold(True)
        name_lbl.setFont(f2)
        lay.addWidget(name_lbl)

        # 描述
        desc_lbl = QLabel(info["desc"])
        desc_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_lbl.setWordWrap(True)
        desc_lbl.setProperty("muted", True)
        desc_lbl.setStyleSheet("color: #8888aa; font-size: 11px;")
        lay.addWidget(desc_lbl)

        # 标签
        if info.get("tags"):
            tag_row = QHBoxLayout()
            tag_row.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            tag_row.setSpacing(4)
            for t in info["tags"][:2]:
                tag_row.addWidget(Tag(t))
            lay.addLayout(tag_row)

        lay.addSpacing(4)

        # 版本
        if info.get("version"):
            ver_lbl = QLabel(f"v{info['version']}")
            ver_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ver_lbl.setStyleSheet("color: #555570; font-size: 10px;")
            lay.addWidget(ver_lbl)

        # 启动按钮
        btn = QPushButton("启  动")
        btn.setProperty("accent", True)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(32)
        btn.clicked.connect(lambda: self.clicked.emit(self._folder))
        lay.addWidget(btn)
        self._btn = btn

    def _apply_style(self, hovered: bool):
        p = self._palette
        border = p.accent if hovered else p.border
        bg     = p.selected if hovered else p.surface
        self.setStyleSheet(f"""
            QFrame#ToolCard {{
                background: {bg};
                border: 1.5px solid {border};
                border-radius: 12px;
            }}
        """)

    def enterEvent(self, event):
        self._apply_style(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._apply_style(False)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self._folder)
        super().mousePressEvent(event)


# ══════════════════════════════════════════════
#  SearchBar — 带图标的搜索框
# ══════════════════════════════════════════════

class SearchBar(QLineEdit):
    def __init__(self, placeholder: str = "搜索…", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setFixedHeight(36)
        self.setStyleSheet("""
            QLineEdit {
                padding-left: 36px;
                border-radius: 10px;
                font-size: 13px;
            }
        """)
        # 搜索图标 label
        self._icon = QLabel("🔍", self)
        self._icon.setFixedSize(24, 24)
        self._icon.move(8, 6)
        self._icon.setStyleSheet("background: transparent; font-size: 14px;")


# ══════════════════════════════════════════════
#  SidebarItem — 侧边栏导航项
# ══════════════════════════════════════════════

class SidebarItem(QWidget):
    clicked = Signal(str)   # key

    def __init__(self, key: str, icon: str, label: str,
                 badge: str = "", palette=None, parent=None):
        super().__init__(parent)
        self._key     = key
        self._palette = palette
        self._active  = False

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 7, 10, 7)
        lay.setSpacing(10)

        # 圆点
        self._dot = QLabel("●")
        self._dot.setFixedSize(10, 10)
        self._dot.setStyleSheet("color: #2a2a44; font-size: 8px;")
        lay.addWidget(self._dot)

        # emoji 图标
        icon_lbl = QLabel(icon)
        icon_lbl.setFixedWidth(22)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("font-size: 15px; background: transparent;")
        lay.addWidget(icon_lbl)

        # 文字
        self._lbl = QLabel(label)
        self._lbl.setStyleSheet("font-size: 13px; background: transparent;")
        lay.addWidget(self._lbl, 1)

        # badge
        if badge:
            bdg = QLabel(badge)
            bdg.setAlignment(Qt.AlignmentFlag.AlignCenter)
            bdg.setFixedSize(24, 18)
            bdg.setStyleSheet("""
                background: #6c63ff22;
                color: #6c63ff;
                border-radius: 9px;
                font-size: 10px;
                font-weight: bold;
            """)
            lay.addWidget(bdg)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(38)
        self.setActive(False)

    def setActive(self, active: bool):
        self._active = active
        p = self._palette
        if p:
            bg     = p.selected if active else "transparent"
            color  = p.accent if active else p.muted
            dot_c  = p.accent if active else "#2a2a44"
        else:
            bg     = "#2d2b50" if active else "transparent"
            color  = "#6c63ff" if active else "#8888aa"
            dot_c  = "#6c63ff" if active else "#2a2a44"

        self.setStyleSheet(f"""
            QWidget {{
                background: {bg};
                border-radius: 8px;
            }}
        """)
        self._lbl.setStyleSheet(
            f"font-size: 13px; background: transparent; color: {color};")
        self._dot.setStyleSheet(
            f"color: {dot_c}; font-size: 8px; background: transparent;")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self._key)
        super().mousePressEvent(event)

    def enterEvent(self, event):
        if not self._active:
            self.setStyleSheet(f"""
                QWidget {{
                    background: {'#22223a'};
                    border-radius: 8px;
                }}
            """)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.setActive(self._active)
        super().leaveEvent(event)


# ══════════════════════════════════════════════
#  Divider — 分隔线
# ══════════════════════════════════════════════

class Divider(QFrame):
    def __init__(self, orientation=Qt.Orientation.Horizontal, parent=None):
        super().__init__(parent)
        if orientation == Qt.Orientation.Horizontal:
            self.setFrameShape(QFrame.Shape.HLine)
        else:
            self.setFrameShape(QFrame.Shape.VLine)
        self.setStyleSheet("color: #2a2a44;")
        self.setFixedHeight(1) if orientation == Qt.Orientation.Horizontal else None


# ══════════════════════════════════════════════
#  Toast / 通知条（底部飘入）
# ══════════════════════════════════════════════

class Toast(QLabel):
    def __init__(self, text: str, parent, duration: int = 2500):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("""
            QLabel {
                background: #6c63ff;
                color: white;
                border-radius: 8px;
                padding: 8px 20px;
                font-size: 13px;
            }
        """)
        self.adjustSize()
        self.setFixedHeight(38)
        self.setMinimumWidth(max(200, self.width() + 32))

        # 居中放在底部
        pw = parent.width()
        ph = parent.height()
        self.move((pw - self.width()) // 2, ph)
        self.show()
        self.raise_()

        # 飘入动画
        self._anim = QPropertyAnimation(self, b"pos")
        self._anim.setDuration(250)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.setStartValue(self.pos())
        self._anim.setEndValue(self.pos().__class__(
            self.pos().x(), ph - self.height() - 20))
        self._anim.start()

        QTimer.singleShot(duration, self._hide)

    def _hide(self):
        parent = self.parent()
        if not parent:
            self.deleteLater()
            return
        ph = parent.height()
        anim = QPropertyAnimation(self, b"pos")
        anim.setDuration(220)
        anim.setEasingCurve(QEasingCurve.Type.InCubic)
        anim.setStartValue(self.pos())
        anim.setEndValue(self.pos().__class__(self.pos().x(), ph + 10))
        anim.finished.connect(self.deleteLater)
        anim.start()
