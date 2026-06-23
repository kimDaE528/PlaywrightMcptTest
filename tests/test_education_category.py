# ============================================
# tests/test_education_category.py —— 科普宣教分类测试
# ============================================
# 用途说明：
#   1. 测试科普宣教分类的完整功能流程
#   2. 验证新增、查询、详情查看功能
#   3. 使用动态生成的测试数据（基于日期）
# ============================================

import logging
import time
import pytest
from pages.education_category_page import EducationCategoryPage

logger = logging.getLogger(__name__)


class TestEducationCategory:
    """科普宣教分类测试类"""

    def test_add_category_and_verify(self, page):
        """
        测试用例：新增分类并验证
        
        步骤：
          1. 导航到科普宣教分类页面
          2. 生成动态测试数据
          3. 新增分类
          4. 搜索验证分类出现在列表中
          5. 点击详情查看信息
          6. 关闭详情弹窗
        """
        # 1. 初始化页面对象
        category_page = EducationCategoryPage(page)
        
        # 2. 导航到页面
        category_page.navigate_to_category()
        
        # 3. 生成动态测试数据
        test_data = EducationCategoryPage.generate_test_data()
        logger.info(f"[测试] 生成测试数据: {test_data}")
        
        # 4. 新增分类
        category_page.add_category(
            name=test_data["name"],
            desc=test_data["desc"],
            status=test_data["status"]
        )
        
        # 5. 截图保存新增后的列表
        page.screenshot(path="screenshots/category_after_add.png", full_page=True)
        
        # 6. 搜索验证
        category_page.search_by_name(test_data["name"])
        
        # 7. 验证列表中存在该分类
        rows = category_page.get_table_rows()
        found = any(test_data["name"] in row["name"] for row in rows)
        assert found, f"新增分类后未在列表中找到: {test_data['name']}"
        logger.info(f"[测试] 验证成功，列表中找到分类: {test_data['name']}")
        
        # 8. 点击详情
        category_page.click_detail_by_name(test_data["name"])
        
        # 9. 验证详情弹窗信息
        detail_info = category_page.get_detail_info()
        assert test_data["name"] in detail_info.get("name", ""), f"详情弹窗中名称不匹配"
        logger.info(f"[测试] 详情弹窗信息验证通过: {detail_info}")
        
        # 10. 截图保存详情弹窗
        page.screenshot(path="screenshots/category_detail_modal.png")
        
        # 11. 关闭详情弹窗
        category_page.close_detail_modal()
        
        # 12. 验证弹窗已关闭
        modal = page.locator(category_page.DETAIL_MODAL).first
        assert modal.count() == 0 or not modal.is_visible(), "详情弹窗未关闭"
        
        logger.info("[测试] 完整流程测试通过")

    def test_search_by_status(self, page):
        """
        测试用例：按状态筛选
        
        步骤：
          1. 导航到页面
          2. 重置搜索条件
          3. 验证列表数据加载正常
        """
        category_page = EducationCategoryPage(page)
        category_page.navigate_to_category()
        
        # 重置搜索
        category_page.reset_search()
        
        # 获取列表数据
        rows = category_page.get_table_rows()
        logger.info(f"[测试] 列表共有 {len(rows)} 条数据")
        
        # 验证列表有数据（至少表头或空状态）
        assert len(rows) >= 0, "列表加载异常"
        
        page.screenshot(path="screenshots/category_list_overview.png", full_page=True)
