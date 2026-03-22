# tools/_template/__init__.py
"""
复制整个 _template 目录，重命名为你的工具名（英文小写+下划线）。
修改 TOOL_INFO，然后在 app.py 里实现功能。
"""

TOOL_INFO = {
    "name":    "工具名称",           # 显示在工具箱卡片上的名字
    "desc":    "一句话描述这个工具做什么",
    "icon":    "🔧",                  # emoji 图标，显示在卡片上
    "version": "0.1.0",
    "tags":    ["示例"],              # 搜索标签，方便过滤
}
