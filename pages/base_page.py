# base_page.py —— 基础操作层
import os
import time
import logging
from datetime import datetime
from pathlib import Path
from playwright.sync_api import Page, Locator

logger = logging.getLogger(__name__)


class BasePage:
    def __init__(self, page: Page):
        self.page = page

    # ── 导航 ──
    def navigate_to(self, url_path: str):
        self.page.goto(url_path)
        self.page.wait_for_load_state("networkidle")
        time.sleep(1)

    # ── 元素定位 ──
    def _find(self, selector: str) -> Locator:
        return self.page.locator(selector).first

    def count_elements(self, selector: str) -> int:
        return self.page.locator(selector).count()

    def is_visible(self, selector: str, timeout: int = 3000) -> bool:
        try:
            self.page.locator(selector).first.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            return False

    def get_text(self, selector: str) -> str:
        try:
            return self.page.locator(selector).first.inner_text()
        except Exception:
            return ""

    # ── 容器解析（兼容 .section:has-text('xxx') 这种旧写法）──
    def _resolve_container(self, selector: str) -> Locator:
        """
        将 .section:has-text('随访基本信息') 这种旧 selector
        转换成通过 get_by_text 向上找父容器的方式。
        """
        if ":has-text(" in selector:
            # 提取 has-text 里的文字
            start = selector.find(":has-text('") + 11
            end = selector.find("')", start)
            text = selector[start:end] if start > 10 and end > start else selector

            # 1. 先通过文字找元素
            elem = self.page.get_by_text(text, exact=False).first
            if elem.count() > 0:
                # 向上找 5 层，找包含 input 的父容器
                for _ in range(5):
                    parent = elem.locator("xpath=..")
                    if parent.count() == 0:
                        break
                    if parent.locator("input, textarea, select, .ant-form-item, .el-form-item").count() > 0:
                        return parent
                    elem = parent

            # 2. 兜底：找包含该文字的 div
            return self.page.locator("div").filter(has_text=text).first

        # 普通 selector，直接返回
        return self.page.locator(selector).first

    # ── 输入 ──
    def fill_text(self, selector: str, value: str):
        """支持复合 selector（如 .section:has-text('xxx') input[name='yy']）"""
        if ":has-text(" in selector and (" " in selector or ">>" in selector):
            # 分离容器和子选择器
            parts = selector.replace(" >> ", " ").split(" ", 1)
            container_sel = parts[0]
            input_sel = parts[1] if len(parts) > 1 else "input"

            container = self._resolve_container(container_sel)
            locator = container.locator(input_sel).first
        else:
            locator = self.page.locator(selector).first

        if locator.count() == 0:
            raise RuntimeError(f"fill_text 找不到元素: {selector}")

        locator.wait_for(state="visible", timeout=10000)
        locator.click()
        locator.fill("")
        locator.fill(value)
        time.sleep(0.3)

    def pick_date(self, selector: str, date_str: str):
        """填写日期选择器。selector 传模块标题（如'随访基本信息'）或旧 CSS 选择器"""
        container = self._resolve_container(selector)

        # 在容器内找日期 input
        date_input = container.locator(
            "input[placeholder*='日期'], input[placeholder*='date'], "
            ".ant-picker-input input, .el-date-editor input, input[type='date']"
        ).first

        if date_input.count() == 0:
            # 兜底：全局找第一个可见的日期 input
            date_input = self.page.locator(
                "input[placeholder*='日期'], .ant-picker-input input, .el-date-editor input"
            ).first

        if date_input.count() == 0:
            raise RuntimeError(f"pick_date 找不到日期输入框: {selector}")

        date_input.wait_for(state="visible", timeout=10000)
        date_input.click()
        date_input.fill("")
        date_input.fill(date_str)
        self.page.keyboard.press("Enter")
        time.sleep(0.5)

    def select_radio(self, selector: str, option_text: str):
        """选择单选。selector 传模块标题或旧 CSS 选择器"""
        container = self._resolve_container(selector)

        option = container.locator(
            f".ant-radio-wrapper:has-text('{option_text}'), "
            f"label:has-text('{option_text}'), "
            f".el-radio:has-text('{option_text}'), "
            f"span:has-text('{option_text}')"
        ).first

        if option.count() == 0:
            # 兜底：全局搜索
            option = self.page.locator(
                f".ant-radio-wrapper:has-text('{option_text}'), "
                f"label:has-text('{option_text}'), "
                f".el-radio:has-text('{option_text}')"
            ).first

        if option.count() == 0:
            raise RuntimeError(f"select_radio 找不到选项: {option_text} (in {selector})")

        option.click()
        time.sleep(0.3)

    def select_checkbox(self, selector: str, labels: list):
        """勾选多选框。selector 传模块标题或旧 CSS 选择器"""
        if isinstance(labels, str):
            labels = [labels]

        container = self._resolve_container(selector)

        for label in labels:
            checkbox = container.locator(
                f".ant-checkbox-wrapper:has-text('{label}'), "
                f"label:has-text('{label}'), "
                f".el-checkbox:has-text('{label}')"
            ).first

            if checkbox.count() == 0:
                checkbox = self.page.locator(
                    f".ant-checkbox-wrapper:has-text('{label}'), label:has-text('{label}')"
                ).first

            if checkbox.count() > 0:
                checkbox.click()
                time.sleep(0.2)

    # ── 模块/折叠 ──
    def expand_module(self, module_name: str):
        header = self.page.locator(
            f".module-header:has-text('{module_name}'), "
            f".collapse-header:has-text('{module_name}'), "
            f".ant-collapse-header:has-text('{module_name}')"
        ).first

        if header.count() == 0:
            header = self.page.get_by_text(module_name, exact=False).first

        if header.count() == 0:
            return

        try:
            cls = header.get_attribute("class") or ""
            parent_cls = header.locator("xpath=..").get_attribute("class") or ""
            if any(k in cls + parent_cls for k in ["active", "open", "expanded", "ant-collapse-item-active"]):
                return
        except Exception:
            pass

        header.click()
        time.sleep(0.5)

    # ── 等待 ──
    def wait_for_selector(self, selector: str, timeout: int = 15000):
        self.page.locator(selector).first.wait_for(state="visible", timeout=timeout)

    def wait_for_load(self):
        self.page.wait_for_load_state("networkidle")

    def wait_for_timeout(self, ms: float):
        time.sleep(ms / 1000)

    # ── 截图 ──
    def take_screenshot(self, name: str):
        base_dir = Path(__file__).parent.parent
        screenshot_dir = base_dir / "screenshots"
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = screenshot_dir / f"{name}_{ts}.png"
        self.page.screenshot(path=str(path))
        logger.info(f"Screenshot: {path}")

    # ── 按钮点击 ──
    def click_button(self, text: str):
        self.page.locator(f"button:has-text('{text}')").first.click()

    def click_by_text(self, text: str):
        self.page.get_by_text(text).first.click()