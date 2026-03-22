# MyToolbox — 我的工具箱

工具箱启动器 + 各工具完全独立的 Python 桌面工具平台。

## 目录结构

```
mytoolbox/
├── launcher.py              ← 工具箱主窗口，双击运行
├── shared_ui/               ← 可选共享库（主题/控件）
│   └── __init__.py
├── tools/
│   ├── _template/           ← 新工具模板，复制此目录开始
│   │   ├── __init__.py      ← TOOL_INFO（名称、图标、描述）
│   │   └── app.py           ← launch(root) 函数
│   └── wechat_reminder/     ← 微信群发提醒（已完成）
│       ├── __init__.py
│       ├── app.py           ← launch 入口
│       ├── app_main.py      ← 主类（原 app.py）
│       ├── constants.py
│       ├── theme.py
│       ├── models.py
│       ├── widgets.py
│       ├── wechat.py
│       ├── excel_tracker.py
│       ├── panel_left.py
│       ├── panel_send.py
│       └── panel_cal.py
└── README.md
```

## 运行

```bash
# 安装依赖（工具箱本身无依赖，各工具按需安装）
pip install pyautogui pyperclip openpyxl   # 微信提醒需要

# 启动工具箱
python launcher.py

# 或直接启动某个工具
python tools/wechat_reminder/app.py
```

## 添加新工具（3 步）

**第一步：复制模板**
```bash
cp -r tools/_template tools/my_new_tool
```

**第二步：填写工具信息**

编辑 `tools/my_new_tool/__init__.py`：
```python
TOOL_INFO = {
    "name":    "我的新工具",
    "desc":    "这个工具做什么",
    "icon":    "🎯",
    "version": "0.1.0",
    "tags":    ["分类标签"],
}
```

**第三步：实现功能**

编辑 `tools/my_new_tool/app.py`，在 `launch(root)` 里写你的 UI：
```python
def launch(root):
    root.title("我的新工具")
    root.geometry("800x600")
    # ... 你的代码
```

重启 launcher，新工具卡片自动出现。

## 打包策略

### 整体打包（自用）
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name 工具箱 launcher.py
```

### 单工具打包（分发给别人）
进入工具目录，单独打包：
```bash
cd tools/wechat_reminder
pyinstaller --onefile --windowed --name 微信群发提醒 app.py
```

工具的 `app.py` 末尾已有 `if __name__ == "__main__"` 块，
打包后可以完全独立运行，不依赖 launcher。

### 缩小体积（推荐）
```bash
pip install nuitka
nuitka --onefile --windows-disable-console app.py
```

## 工具之间完全独立

- 每个工具有自己的依赖、数据文件、配置
- 工具 A 崩溃不影响 launcher 和其他工具
- 可以单独给别人一个工具目录，`python app.py` 直接跑

## 共享 UI（可选）

如果多个工具想用同一套主题样式，可以把样式放在 `shared_ui/`：
```python
# 在工具里引用
from shared_ui.theme import ThemeManager
```

不想用的话忽略这个目录，工具自己带一套样式也完全没问题。
