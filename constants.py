# constants.py
"""全局常量：主题色、校准目标、字体"""

DARK = dict(
    bg="#0f0f1a", surface="#1a1a2e", card="#22223a",
    accent="#6c63ff", accent2="#7b73ff",
    green="#2ecc71", red="#e74c3c", orange="#f39c12",
    cyan="#48dbfb", text="#e8e8f0", muted="#8888aa",
    input_bg="#2a2a44", btn_fg="white",
    sel_bg="#6c63ff", sel_fg="white", chk_sel="#6c63ff",
)
LIGHT = dict(
    bg="#f0f0f5", surface="#ffffff", card="#e8e8f0",
    accent="#5a52e0", accent2="#6c63ff",
    green="#27ae60", red="#c0392b", orange="#e67e22",
    cyan="#2980b9", text="#1a1a2e", muted="#666680",
    input_bg="#e0e0ea", btn_fg="white",
    sel_bg="#5a52e0", sel_fg="white", chk_sel="#5a52e0",
)

CAL_TARGETS = [
    {"key": "search", "label": "① 搜索框",   "hint": "点击微信搜索框",          "color": "#ff6b6b"},
    {"key": "result", "label": "② 搜索结果", "hint": "下拉第一条联系人位置",     "color": "#feca57"},
    {"key": "input",  "label": "③ 输入框",   "hint": "底部消息输入框",           "color": "#48dbfb"},
    {"key": "send",   "label": "④ 发送按钮", "hint": "发送按钮",                 "color": "#a29bfe"},
    {"key": "blank",  "label": "⑤ 空白区域", "hint": "聊天区空白处（用于失焦）",  "color": "#00cec9"},
]
CAL_DEFAULTS = {
    "search": (0.15, 0.035), "result": (0.15, 0.08),
    "input":  (0.65, 0.93),  "send":   (0.92, 0.93),
    "blank":  (0.55, 0.40),
}
CAL_KEYS = {"search", "result", "input", "send", "blank"}

FONT_NORMAL = ("Microsoft YaHei", 10)
FONT_SMALL  = ("Microsoft YaHei", 9)
FONT_BOLD   = ("Microsoft YaHei", 10, "bold")
FONT_LARGE  = ("Microsoft YaHei", 12, "bold")
FONT_TITLE  = ("Microsoft YaHei", 14, "bold")
FONT_MONO   = ("Consolas", 9)
