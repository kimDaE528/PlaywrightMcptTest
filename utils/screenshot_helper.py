# ============================================
# screenshot_helper.py —— 截图辅助工具
# ============================================
# 职责：
#   提供测试过程中的截图功能，包括：
#     - 按时间戳命名保存截图到 screenshots/ 目录
#     - 支持 Allure 报告附件集成（若已安装 allure-pytest）
# ============================================

import os
from datetime import datetime
from pathlib import Path
from playwright.sync_api import Page

# 截图保存根目录：项目根目录下的 screenshots/ 文件夹
BASE_SCREENSHOT_DIR = Path(__file__).parent.parent / "screenshots"


def take_screenshot(page: Page, name: str = "", full_page: bool = True) -> str:
    """
    对当前页面进行截图并保存。

    文件名格式：
      - 若提供 name：{name}_{时间戳}.png
      - 若未提供：screenshot_{时间戳}.png

    Args:
        page:       Playwright Page 实例
        name:       截图名称前缀，用于标识场景
        full_page:  是否截取完整页面，默认 True
    Returns:
        截图文件的绝对路径字符串
    """
    BASE_SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"{name}_{ts}.png" if name else f"screenshot_{ts}.png"
    path = BASE_SCREENSHOT_DIR / filename
    page.screenshot(path=str(path), full_page=full_page)
    return str(path)


def attach_screenshot_to_allure(page: Page, name: str = "screenshot"):
    """
    截图并附加到 Allure 测试报告中。

    若当前环境未安装 allure-pytest，则静默跳过，不抛异常。

    Args:
        page: Playwright Page 实例
        name: Allure 附件名称
    """
    try:
        import allure
        path = take_screenshot(page, name)
        allure.attach.file(path, name=name, attachment_type=allure.attachment_type.PNG)
    except ImportError:
        pass
