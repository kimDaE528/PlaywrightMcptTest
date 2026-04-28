# ============================================
# assertions.py —— CRF 页面断言工具类
# ============================================
# 职责：
#   封装 CRF 系统中常用的页面断言方法，包括：
#     - 文本可见性断言
#     - 输入框值断言
#     - 复选框/单选框状态断言
#     - Toast 消息断言（成功 / 错误）
#   使用 Playwright 的 expect API，支持自动重试与超时控制。
# ============================================

from playwright.sync_api import Page, expect


class CRFAssertions:
    """
    CRF 系统专用断言类。

    属性：
        page: Playwright Page 实例，用于定位页面元素
    """

    def __init__(self, page: Page):
        self.page = page

    def assert_text_visible(self, text: str, timeout: int = 10000):
        """
        断言页面上存在指定文本且可见。

        Args:
            text:    要查找的文本内容
            timeout: 最大等待时间（毫秒），默认 10 秒
        """
        locator = self.page.get_by_text(text)
        expect(locator).to_be_visible(timeout=timeout)

    def assert_value(self, selector: str, expected: str):
        """
        断言指定输入框的当前值等于期望值。

        Args:
            selector: 输入框元素的选择器
            expected: 期望的 value 值
        """
        locator = self.page.locator(selector)
        expect(locator).to_have_value(expected)

    def assert_checked(self, selector: str, checked: bool = True):
        """
        断言指定复选框/单选框的选中状态。

        Args:
            selector: 目标元素选择器
            checked:  期望状态，True 为已选中，False 为未选中
        """
        locator = self.page.locator(selector)
        if checked:
            expect(locator).to_be_checked()
        else:
            expect(locator).not_to_be_checked()

    def assert_no_error_toast(self):
        """
        断言页面上不存在错误 Toast 消息。

        兼容 Element UI（el-message--error）、Ant Design（ant-message-error）和通用 toast-error。
        """
        error_locator = self.page.locator(".el-message--error, .ant-message-error, .toast-error")
        expect(error_locator).to_have_count(0)

    def assert_success_toast(self, message: str = ""):
        """
        断言页面上出现成功 Toast 消息。

        兼容 Element UI（el-message--success）、Ant Design（ant-message-success）和通用 toast-success。

        Args:
            message: 可选，断言 Toast 中包含指定文本
        """
        success = self.page.locator(".el-message--success, .ant-message-success, .toast-success")
        expect(success.first).to_be_visible(timeout=10000)
        if message:
            expect(success.first).to_contain_text(message)
