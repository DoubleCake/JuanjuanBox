# wechat.py
"""微信窗口检测 + 两种发送模式（快捷键 / 坐标点击）"""

import time
import pyautogui
import pyperclip


def find_wechat() -> dict:
    """
    返回 {left, top, width, height}
    优先 uiautomation，降级 pygetwindow
    """
    try:
        import uiautomation as auto
        for cls in ["WeChatMainWndForPC", "mmui::MainWindow", None]:
            try:
                w = (auto.WindowControl(ClassName=cls) if cls
                     else auto.WindowControl(Name="微信"))
                if w.Exists(maxSearchSeconds=2):
                    r = w.BoundingRectangle
                    if r.width() > 0:
                        return dict(left=r.left, top=r.top,
                                    width=r.width(), height=r.height())
            except Exception:
                continue
    except Exception:
        pass

    try:
        import pygetwindow as gw
        wins = gw.getWindowsWithTitle("微信")
        if wins:
            w = wins[0]
            if w.isMinimized:
                w.restore()
                time.sleep(0.5)
            return dict(left=w.left, top=w.top,
                        width=w.width, height=w.height)
    except Exception:
        pass

    raise RuntimeError(
        "未找到微信窗口\n请确认微信 PC 版已登录且窗口未最小化"
    )


def focus_wechat(rect: dict | None = None) -> dict:
    """激活微信窗口，返回最新 rect"""
    r = find_wechat()
    pyautogui.click(r["left"] + r["width"] // 2, r["top"] + 15)
    time.sleep(0.3)
    return r


def _wclick(rect: dict, coords: dict, key: str):
    rx, ry = coords[key]
    x = rect["left"] + int(rect["width"] * rx)
    y = rect["top"]  + int(rect["height"] * ry)
    pyautogui.click(x, y)


def send_shortcut(name: str, message: str) -> bool:
    """快捷键模式：Ctrl+F 搜索 → 回车进入 → 粘贴发送"""
    try:
        focus_wechat()
        time.sleep(0.3)

        pyautogui.hotkey("ctrl", "f")
        time.sleep(0.4)
        pyautogui.hotkey("ctrl", "a")
        time.sleep(0.1)
        pyperclip.copy(name)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(1.8)

        pyautogui.press("enter")
        time.sleep(1.0)

        pyperclip.copy(message)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.5)
        pyautogui.press("enter")
        time.sleep(0.5)
        return True
    except pyautogui.FailSafeException:
        raise
    except Exception as e:
        print(f"[快捷键] 失败 [{name}]: {e}")
        return False


def send_click(name: str, message: str, coords: dict) -> bool:
    """坐标点击模式：点击搜索框 → 点结果 → 点输入框 → 粘贴发送"""
    try:
        rect = focus_wechat()
        time.sleep(0.3)

        _wclick(rect, coords, "blank")
        time.sleep(0.5)
        _wclick(rect, coords, "search")
        time.sleep(0.3)
        pyautogui.hotkey("ctrl", "a")
        time.sleep(0.1)
        pyperclip.copy(name)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(1.8)

        _wclick(rect, coords, "result")
        time.sleep(1.0)
        _wclick(rect, coords, "input")
        time.sleep(0.3)
        pyperclip.copy(message)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.5)
        _wclick(rect, coords, "send")
        time.sleep(0.5)
        return True
    except pyautogui.FailSafeException:
        raise
    except Exception as e:
        print(f"[坐标] 失败 [{name}]: {e}")
        return False
