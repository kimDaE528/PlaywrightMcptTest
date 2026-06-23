# ============================================
# tests/test_login.py —— 登录功能测试
# ============================================
# 用途说明：
#   1. 验证新项目的登录功能是否正常
#   2. 确保 conftest.py 中的登录逻辑正确
#   3. 为后续测试提供基础验证
# ============================================

import logging
import time
import pytest

logger = logging.getLogger(__name__)


class TestLogin:
    """登录功能测试类"""

    def test_login_success(self, page):
        """
        测试用例：验证登录成功
        
        步骤：
          1. conftest.py 的 session fixture 已经自动完成登录
          2. 验证当前页面不是登录页
          3. 截图保存登录后的状态
        """
        # 等待页面加载完成
        page.wait_for_load_state("networkidle")
        time.sleep(2)

        # 验证不在登录页
        assert "login" not in page.url.lower(), f"仍在登录页，URL: {page.url}"
        
        # 截图保存
        page.screenshot(path="screenshots/login_success.png", full_page=True)
        
        logger.info(f"登录成功，当前页面: {page.url}")
        logger.info(f"页面标题: {page.title()}")

    def test_check_homepage_elements(self, page):
        """
        测试用例：检查登录后主页面的关键元素
        
        目的：
          - 确认登录后能看到预期的页面元素
          - 为后续测试识别可用的定位器
        """
        time.sleep(2)
        
        # 截图
        page.screenshot(path="screenshots/homepage_overview.png", full_page=True)
        
        # 获取页面标题和 URL
        logger.info(f"当前 URL: {page.url}")
        logger.info(f"页面标题: {page.title()}")
        
        # 尝试查找常见的导航元素（根据实际页面调整）
        # 这里只是示例，需要根据实际页面结构调整
        try:
            # 查找侧边栏菜单
            sidebar = page.locator(".sidebar, .ant-layout-sider, nav").first
            if sidebar.count() > 0:
                logger.info("找到侧边栏菜单")
                
            # 查找顶部导航
            header = page.locator(".header, .ant-layout-header").first
            if header.count() > 0:
                logger.info("找到顶部导航")
                
        except Exception as e:
            logger.warning(f"检查页面元素时出错: {e}")
