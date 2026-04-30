# ============================================
# pages/base_page.py —— 基础页面对象层（所有 PO 的父类）
# ============================================
# 用途说明：
#   1. 封装 Playwright 的常用操作方法
#   2. 提供统一的元素定位、输入、等待、截图接口
#   3. 所有具体页面对象（CRFPage、PatientManagementPage）都继承此类
#   4. 实现 PO 模式（Page Object Pattern）的基础设施
#
# PO 模式优势：
#   - 页面元素定位逻辑与测试用例分离
#   - 页面结构变化时只需修改 PO 类，不需要修改测试用例
#   - 提高代码复用性和可维护性
# ============================================

import os
import time
import logging
from datetime import datetime
from pathlib import Path
from playwright.sync_api import Page, Locator

logger = logging.getLogger(__name__)


class BasePage:
    """
    基础页面对象类
    
    职责：
      - 提供通用的浏览器操作方法
      - 封装 Playwright API，简化调用
      - 提供兼容旧选择器格式的转换逻辑
    """
    
    def __init__(self, page: Page):
        """
        初始化
        
        Args:
            page: Playwright Page 对象（由 conftest.py 的 fixture 注入）
        """
        self.page = page

    # ==========================================
    # 导航方法
    # ==========================================
    
    def navigate_to(self, url_path: str):
        """
        用途：导航到指定 URL
        
        Args:
            url_path: 完整 URL 或相对路径
        """
        self.page.goto(url_path)
        self.page.wait_for_load_state("networkidle")
        time.sleep(1)

    # ==========================================
    # 元素定位方法
    # ==========================================
    
    def _find(self, selector: str) -> Locator:
        """
        用途：查找元素（内部使用）
        
        Args:
            selector: CSS 选择器或 Playwright 选择器
        
        Returns:
            Locator 对象（指向第一个匹配的元素）
        """
        return self.page.locator(selector).first

    def count_elements(self, selector: str) -> int:
        """
        用途：统计匹配元素的数量
        
        Args:
            selector: CSS 选择器
        
        Returns:
            匹配元素的数量
        """
        return self.page.locator(selector).count()

    def is_visible(self, selector: str, timeout: int = 3000) -> bool:
        """
        用途：检查元素是否可见
        
        Args:
            selector: CSS 选择器
            timeout: 超时时间（毫秒）
        
        Returns:
            True=可见，False=不可见或超时
        """
        try:
            self.page.locator(selector).first.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            return False

    def get_text(self, selector: str) -> str:
        """
        用途：获取元素的文本内容
        
        Args:
            selector: CSS 选择器
        
        Returns:
            元素文本，如果找不到则返回空字符串
        """
        try:
            return self.page.locator(selector).first.inner_text()
        except Exception:
            return ""

    # ==========================================
    # 容器解析方法（兼容旧选择器格式）
    # ==========================================
    
    def _resolve_container(self, selector: str) -> Locator:
        """
        用途：将旧格式的选择器（如 .section:has-text('xxx')）转换为通过文本查找的方式
        
        为什么需要：
          - 早期代码使用 CSS 伪类 :has-text()
          - Playwright 新版本推荐使用 get_by_text()
          - 此方法提供向后兼容性
        
        Args:
            selector: 旧格式或新格式的选择器
        
        Returns:
            容器元素的 Locator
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

    # ==========================================
    # 输入操作方法
    # ==========================================
    
    def fill_text(self, selector: str, value: str):
        """
        用途：填写文本输入框
        
        支持的选择器格式：
          - 新格式：CSS 选择器，如 "input[name='username']"
          - 旧格式：.section:has-text('xxx') input[name='yy']
        
        Args:
            selector: 选择器
            value: 要填写的文本值
        """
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
        """
        用途：填写日期选择器
        
        操作步骤：
          1. 找到日期输入框
          2. 点击打开日期面板
          3. 清空并填写日期
          4. 按 Enter 确认
        
        Args:
            selector: 模块标题（如'随访基本信息'）或旧 CSS 选择器
            date_str: 日期字符串，格式 YYYY-MM-DD
        """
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
        """
        用途：选择单选按钮
        
        Args:
            selector: 模块标题或旧 CSS 选择器
            option_text: 选项文本（如"是"、"0分"）
        """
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
        """
        用途：勾选多选框
        
        Args:
            selector: 模块标题或旧 CSS 选择器
            labels: 要勾选的选项列表（如["选项1", "选项2"]）
        """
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

    # ==========================================
    # 模块/折叠面板操作
    # ==========================================
    
    def expand_module(self, module_name: str):
        """
        用途：展开折叠面板（模块）
        
        逻辑：
          1. 查找模块标题
          2. 检查是否已展开（通过 class 判断）
          3. 如果未展开，点击展开
        
        Args:
            module_name: 模块名称（如"模块一：随访基本信息"）
        """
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
            # 检查是否已展开
            cls = header.get_attribute("class") or ""
            parent_cls = header.locator("xpath=..").get_attribute("class") or ""
            if any(k in cls + parent_cls for k in ["active", "open", "expanded", "ant-collapse-item-active"]):
                return  # 已展开，无需操作
        except Exception:
            pass

        header.click()
        time.sleep(0.5)

    # ==========================================
    # 等待方法
    # ==========================================
    
    def wait_for_selector(self, selector: str, timeout: int = 15000):
        """
        用途：等待元素出现
        
        Args:
            selector: CSS 选择器
            timeout: 超时时间（毫秒）
        """
        self.page.locator(selector).first.wait_for(state="visible", timeout=timeout)

    def wait_for_load(self):
        """用途：等待页面加载完成"""
        self.page.wait_for_load_state("networkidle")

    def wait_for_timeout(self, ms: float):
        """
        用途：强制等待（不推荐滥用，仅在必要时使用）
        
        Args:
            ms: 等待时间（毫秒）
        """
        time.sleep(ms / 1000)

    # ==========================================
    # 截图方法
    # ==========================================
    
    def take_screenshot(self, name: str):
        """
        用途：截取当前页面
        
        Args:
            name: 截图文件名（不含扩展名）
        """
        base_dir = Path(__file__).parent.parent
        screenshot_dir = base_dir / "screenshots"
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = screenshot_dir / f"{name}_{ts}.png"
        self.page.screenshot(path=str(path))
        logger.info(f"Screenshot: {path}")

    # ==========================================
    # 按钮点击方法
    # ==========================================
    
    def click_button(self, text: str):
        """
        用途：点击按钮
        
        Args:
            text: 按钮文本
        """
        self.page.locator(f"button:has-text('{text}')").first.click()

    def click_by_text(self, text: str):
        """
        用途：点击包含指定文本的元素
        
        Args:
            text: 元素文本
        """
        self.page.get_by_text(text).first.click()
