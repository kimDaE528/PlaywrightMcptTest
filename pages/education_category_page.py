# ============================================
# pages/education_category_page.py —— 科普宣教分类页面对象
# ============================================
# 用途说明：
#   1. 封装科普宣教分类页面的所有操作
#   2. 提供导航、查询、新增、查看详情、关闭弹窗等方法
#   3. 兼容 Element UI 和 Ant Design 的 DOM 结构（双兜底）
# ============================================

import time
import logging
from datetime import datetime
from playwright.sync_api import Page, Locator
from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class EducationCategoryPage(BasePage):
    """科普宣教分类页面"""

    # ==========================================
    # 页面 URL 和菜单路径
    # ==========================================
    PAGE_URL = "/hm-admin-web/education/category"

    # ==========================================
    # 选择器定义（兼容 Element UI / Ant Design）
    # ==========================================
    # 左侧菜单
    MENU_PLATFORM_TEMPLATE = "text=平台模板管理"
    MENU_EDUCATION_LIB = "text=科普宣教库"
    MENU_CATEGORY = "text=科普宣教分类"

    # 查询区域
    SEARCH_NAME_INPUT = "input[placeholder*='分类名称'], .search-form input[type='text']"
    SEARCH_STATUS_SELECT = ".el-select, .ant-select"
    SEARCH_BTN = "button:has-text('查询'), .el-button:has-text('查询'), .ant-btn:has-text('查询')"
    RESET_BTN = "button:has-text('重置'), .el-button:has-text('重置'), .ant-btn:has-text('重置')"

    # 操作按钮
    ADD_BTN = "button:has-text('新增分类'), .el-button:has-text('新增分类'), .ant-btn:has-text('新增分类')"
    BATCH_DELETE_BTN = "button:has-text('批量删除'), .el-button:has-text('批量删除'), .ant-btn:has-text('批量删除')"

    # 表格
    TABLE_ROW = ".el-table__row, .ant-table-row"
    TABLE_CELL_NAME = "td:nth-child(2), .ant-table-cell:nth-child(2)"
    TABLE_CELL_STATUS = "td:nth-child(4), .ant-table-cell:nth-child(4)"
    TABLE_CELL_ACTION = "td:nth-child(5), .ant-table-cell:nth-child(5)"
    DETAIL_LINK = "text=详情"

    # 弹窗 - 新增/编辑
    MODAL = ".el-dialog, .ant-modal, .dialog-wrapper"
    MODAL_TITLE = ".el-dialog__title, .ant-modal-title, .dialog-title"
    MODAL_CLOSE = ".el-dialog__close, .ant-modal-close, .dialog-close, .el-icon-close"

    # 弹窗表单
    FORM_NAME_INPUT = ".el-dialog input[type='text'], .ant-modal input[type='text'], .el-form-item input"
    FORM_DESC_TEXTAREA = ".el-dialog textarea, .ant-modal textarea, .el-form-item textarea"
    FORM_STATUS_ENABLED = "label:has-text('启用'), .el-radio:has-text('启用'), .ant-radio-wrapper:has-text('启用')"
    FORM_STATUS_DISABLED = "label:has-text('禁用'), .el-radio:has-text('禁用'), .ant-radio-wrapper:has-text('禁用')"
    FORM_CONFIRM_BTN = "button:has-text('确定'), .el-button:has-text('确定'), .ant-btn:has-text('确定')"
    FORM_CANCEL_BTN = "button:has-text('取消'), .el-button:has-text('取消'), .ant-btn:has-text('取消')"

    # 弹窗 - 详情（只读）
    DETAIL_MODAL = ".el-dialog, .ant-modal"
    DETAIL_NAME_TEXT = ".el-form-item:has-text('分类名称') .el-form-item__content, .ant-form-item:has-text('分类名称') .ant-form-item-control"
    DETAIL_DESC_TEXT = ".el-form-item:has-text('分类描述') .el-form-item__content, .ant-form-item:has-text('分类描述') .ant-form-item-control"
    DETAIL_STATUS_TEXT = ".el-form-item:has-text('状态') .el-form-item__content, .ant-form-item:has-text('状态') .ant-form-item-control"
    DETAIL_CLOSE_BTN = "button:has-text('关闭'), .el-button:has-text('关闭'), .ant-btn:has-text('关闭')"

    # ==========================================
    # 初始化
    # ==========================================
    def __init__(self, page: Page):
        super().__init__(page)

    # ==========================================
    # 导航方法
    # ==========================================
    def navigate_to_category(self):
        """
        用途：通过左侧菜单导航到科普宣教分类页面
        
        步骤：
          1. 点击"平台模板管理"菜单
          2. 点击"科普宣教库"子菜单
          3. 点击"科普宣教分类"三级菜单
          4. 等待页面加载
        """
        logger.info("[导航] 开始点击菜单...")

        # 1. 展开"平台模板管理"菜单
        platform_menu = self.page.locator(self.MENU_PLATFORM_TEMPLATE).first
        if platform_menu.count() > 0:
            platform_menu.click()
            time.sleep(1)

        # 2. 点击"科普宣教库"
        education_lib = self.page.locator(self.MENU_EDUCATION_LIB).first
        if education_lib.count() > 0:
            education_lib.click()
            time.sleep(1)

        # 3. 点击"科普宣教分类"
        category_menu = self.page.locator(self.MENU_CATEGORY).first
        if category_menu.count() > 0:
            category_menu.click()
            time.sleep(1)

        # 4. 等待页面加载
        self.page.wait_for_load_state("networkidle")
        time.sleep(2)

        # 验证页面 URL
        if self.PAGE_URL not in self.page.url:
            logger.warning(f"[导航] 当前 URL 不匹配: {self.page.url}")
        else:
            logger.info(f"[导航] 成功到达科普宣教分类页面")

    # ==========================================
    # 查询方法
    # ==========================================
    def search_by_name(self, name: str):
        """
        用途：按分类名称搜索
        
        Args:
            name: 要搜索的分类名称
        """
        logger.info(f"[查询] 按名称搜索: {name}")

        # 1. 填写搜索框
        name_input = self.page.locator(self.SEARCH_NAME_INPUT).first
        if name_input.count() == 0:
            # 兜底：找包含"分类名称"标签的输入框
            name_input = self.page.locator("label:has-text('分类名称') + input, label:has-text('分类名称') ~ input").first
        
        if name_input.count() > 0:
            name_input.click()
            name_input.fill("")
            name_input.fill(name)
            time.sleep(0.5)
        else:
            logger.warning("[查询] 找不到分类名称输入框")

        # 2. 点击查询按钮
        search_btn = self.page.locator(self.SEARCH_BTN).first
        if search_btn.count() > 0:
            search_btn.click()
            time.sleep(2)
        else:
            logger.warning("[查询] 找不到查询按钮")

        self.page.wait_for_load_state("networkidle")
        time.sleep(1)

    def reset_search(self):
        """用途：重置搜索条件"""
        reset_btn = self.page.locator(self.RESET_BTN).first
        if reset_btn.count() > 0:
            reset_btn.click()
            time.sleep(2)
            self.page.wait_for_load_state("networkidle")

    # ==========================================
    # 新增分类方法
    # ==========================================
    def add_category(self, name: str, desc: str, status: str = "启用"):
        """
        用途：新增科普宣教分类
        
        Args:
            name: 分类名称
            desc: 分类描述
            status: 状态（启用/禁用），默认启用
        
        步骤：
          1. 点击"新增分类"按钮
          2. 等待弹窗出现并锁定弹窗容器
          3. 填写分类名称（限定在弹窗内）
          4. 填写分类描述（限定在弹窗内）
          5. 选择状态（限定在弹窗内）
          6. 点击确定
        """
        logger.info(f"[新增] 开始新增分类: {name}")

        # 1. 点击新增按钮
        add_btn = self.page.locator(self.ADD_BTN).first
        if add_btn.count() == 0:
            # 兜底：找包含"新增"的按钮
            add_btn = self.page.locator("button:has-text('新增')").first
        
        if add_btn.count() > 0:
            add_btn.click()
            time.sleep(1)
        else:
            raise RuntimeError("[新增] 找不到新增分类按钮")

        # 2. 等待弹窗出现并锁定弹窗容器（通过标题"新增"过滤）
        # 先等待通用弹窗出现
        self.page.wait_for_selector(self.MODAL, timeout=10000)
        time.sleep(0.5)
        
        # 锁定弹窗容器：优先通过 filter(has_text="新增") 精确匹配
        modal = self.page.locator(self.MODAL).filter(has_text="新增").first
        if modal.count() == 0:
            # 兜底：直接使用第一个弹窗
            modal = self.page.locator(self.MODAL).first

        # 3. 填写分类名称（必须在弹窗内查找）
        name_input = self._find_form_field_in_modal(modal, "分类名称", "input")
        if name_input:
            name_input.click()
            name_input.fill("")
            name_input.fill(name)
            time.sleep(0.5)
        else:
            raise RuntimeError("[新增] 找不到分类名称输入框")

        # 4. 填写分类描述（必须在弹窗内查找）
        desc_input = self._find_form_field_in_modal(modal, "分类描述", "textarea")
        if desc_input:
            desc_input.click()
            desc_input.fill("")
            desc_input.fill(desc)
            time.sleep(0.5)
        else:
            logger.warning("[新增] 找不到分类描述输入框，跳过填写")

        # 5. 选择状态（必须在弹窗内查找）
        status_radio = self._find_status_radio_in_modal(modal, status)
        if status_radio:
            status_radio.click()
            time.sleep(0.3)
        else:
            logger.warning(f"[新增] 找不到状态单选按钮: {status}")

        # 6. 点击确定（在弹窗内查找）
        # 策略1：弹窗底部的主按钮（蓝色 primary 按钮）- 最精确
        confirm_btn = modal.locator(".el-dialog__footer button.el-button--primary:has-text('确定')").first
        if confirm_btn.count() == 0:
            # 策略2：Ant Design 的 footer + primary 按钮
            confirm_btn = modal.locator(".ant-modal-footer button.ant-btn-primary:has-text('确定')").first
        if confirm_btn.count() == 0:
            # 策略3：弹窗内所有按钮中匹配文本
            confirm_btn = modal.locator("button").filter(has_text="确定").first
        
        if confirm_btn.count() > 0:
            try:
                # 等待按钮真正可交互（不使用 force=True，避免副作用）
                confirm_btn.wait_for(state="visible", timeout=5000)
                confirm_btn.click()
                logger.info(f"[新增] 点击确定，提交分类: {name}")
            except Exception as e:
                raise RuntimeError(f"[新增] 点击确定按钮失败: {e}")
        else:
            # 调试信息：输出弹窗内的所有按钮
            try:
                all_buttons = modal.locator("button").all()
                btn_texts = [btn.inner_text() for btn in all_buttons]
                logger.error(f"[新增] 弹窗内所有按钮: {btn_texts}")
            except Exception:
                pass
            raise RuntimeError("[新增] 找不到确定按钮")

        # 7. 等待弹窗关闭和页面刷新
        time.sleep(2)
        self.page.wait_for_load_state("networkidle")

    # ==========================================
    # 表格操作方法
    # ==========================================
    def get_table_rows(self) -> list:
        """
        用途：获取表格所有行数据
        
        Returns:
            行数据列表，每行包含名称、状态、操作
        """
        rows = self.page.locator(self.TABLE_ROW).all()
        data = []
        for row in rows:
            try:
                name = row.locator(self.TABLE_CELL_NAME).first.inner_text()
                status = row.locator(self.TABLE_CELL_STATUS).first.inner_text()
                data.append({"name": name, "status": status})
            except Exception:
                pass
        return data

    def find_row_by_name(self, name: str) -> Locator:
        """
        用途：根据分类名称查找表格行
        
        Args:
            name: 分类名称
        
        Returns:
            匹配的行 Locator，找不到返回 count=0 的 Locator
        """
        rows = self.page.locator(self.TABLE_ROW).all()
        for row in rows:
            try:
                cell_text = row.locator(self.TABLE_CELL_NAME).first.inner_text()
                if name in cell_text:
                    return row
            except Exception:
                pass
        return self.page.locator(".no-match").first

    def click_detail_by_name(self, name: str):
        """
        用途：根据分类名称点击对应的详情按钮
        
        Args:
            name: 分类名称
        """
        logger.info(f"[详情] 查找分类: {name}")
        
        row = self.find_row_by_name(name)
        if row.count() == 0:
            raise RuntimeError(f"[详情] 找不到分类: {name}")
        
        # 在行内点击"详情"链接
        detail_link = row.locator(self.DETAIL_LINK).first
        if detail_link.count() > 0:
            detail_link.click()
            logger.info(f"[详情] 点击详情按钮")
            time.sleep(1)
        else:
            raise RuntimeError("[详情] 找不到详情按钮")

    # ==========================================
    # 详情弹窗方法
    # ==========================================
    def get_detail_info(self) -> dict:
        """
        用途：获取详情弹窗中的信息
        
        Returns:
            包含分类名称、描述、状态的字典
        """
        info = {}
        
        # 等待弹窗出现
        self.page.wait_for_selector(self.DETAIL_MODAL, timeout=10000)
        time.sleep(0.5)

        # 获取分类名称
        name_elem = self.page.locator(self.DETAIL_NAME_TEXT).first
        if name_elem.count() > 0:
            info["name"] = name_elem.inner_text()
        
        # 获取分类描述
        desc_elem = self.page.locator(self.DETAIL_DESC_TEXT).first
        if desc_elem.count() > 0:
            info["desc"] = desc_elem.inner_text()
        
        # 获取状态
        status_elem = self.page.locator(self.DETAIL_STATUS_TEXT).first
        if status_elem.count() > 0:
            info["status"] = status_elem.inner_text()
        
        logger.info(f"[详情] 获取到信息: {info}")
        return info

    def close_detail_modal(self):
        """用途：关闭详情弹窗"""
        logger.info("[详情] 关闭弹窗")
        
        # 尝试点击关闭按钮
        close_btn = self.page.locator(self.DETAIL_CLOSE_BTN).first
        if close_btn.count() > 0:
            close_btn.click()
        else:
            # 兜底：点击弹窗的 X 按钮
            close_x = self.page.locator(self.MODAL_CLOSE).first
            if close_x.count() > 0:
                close_x.click()
            else:
                # 兜底：按 ESC 键
                self.page.keyboard.press("Escape")
        
        time.sleep(1)
        self.page.wait_for_load_state("networkidle")

    # ==========================================
    # 动态数据生成
    # ==========================================
    @staticmethod
    def generate_test_data() -> dict:
        """
        用途：生成测试数据
        
        Returns:
            包含分类名称、描述、状态的字典
            格式：
              - 名称: auto_当前日期（如 auto_0617）
              - 描述: 自动化测试_当前日期（如 自动化测试_0617）
              - 状态: 启用
        """
        today = datetime.now().strftime("%m%d")
        return {
            "name": f"auto_{today}",
            "desc": f"自动化测试_{today}",
            "status": "启用"
        }

    # ==========================================
    # 私有辅助方法：弹窗内字段定位
    # ==========================================
    def _find_form_field_in_modal(self, modal: Locator, label_text: str, field_type: str) -> Locator:
        """
        用途：在弹窗内根据 label 文本定位表单字段
        
        Args:
            modal: 已锁定的弹窗容器
            label_text: 字段标签文本（如"分类名称"、"分类描述"）
            field_type: 字段类型（"input" 或 "textarea"）
        
        Returns:
            字段的 Locator，找不到返回 None
        """
        max_parent_levels = 5
        
        # 策略1：通过 label 文本向上遍历父级，找到 el-form-item 或 ant-form-item 容器
        for level in range(max_parent_levels):
            xpath = "xpath=.." * level
            parent_selector = f"label:has-text('{label_text}') >> {xpath}"
            
            try:
                parent_count = modal.locator(parent_selector).count()
            except Exception as e:
                logger.debug(f"[定位] 层级 {level} 计数失败: {e}")
                continue
            
            if parent_count == 0:
                continue
            
            # 检查是否是表单项容器
            form_item = modal.locator(f"{parent_selector}.el-form-item, {parent_selector}.ant-form-item").first
            try:
                if form_item.count() > 0:
                    # 在容器内查找字段
                    field = form_item.locator(field_type).first
                    if field.count() > 0:
                        logger.debug(f"[定位] 成功找到 '{label_text}' (层级={level})")
                        return field
            except Exception as e:
                logger.debug(f"[定位] 层级 {level} 字段查找失败: {e}")
                continue
        
        # 策略2：直接在弹窗内通过 label + 兄弟元素查找
        try:
            sibling_selector = f"label:has-text('{label_text}') ~ {field_type}, label:has-text('{label_text}') + div {field_type}"
            field = modal.locator(sibling_selector).first
            if field.count() > 0:
                logger.debug(f"[定位] 通过兄弟元素找到 '{label_text}'")
                return field
        except Exception as e:
            logger.debug(f"[定位] 兄弟元素查找失败: {e}")
        
        # 策略3：兜底 - 直接使用原始选择器（限定在弹窗内）
        try:
            if field_type == "input":
                selector = self.FORM_NAME_INPUT if label_text == "分类名称" else f"{self.MODAL} {field_type}"
            else:
                selector = self.FORM_DESC_TEXTAREA if label_text == "分类描述" else f"{self.MODAL} {field_type}"
            
            field = modal.locator(selector).first
            if field.count() > 0:
                logger.debug(f"[定位] 通过兜底选择器找到 '{label_text}'")
                return field
        except Exception as e:
            logger.debug(f"[定位] 兜底选择器失败: {e}")
        
        logger.warning(f"[定位] 未找到字段: {label_text} ({field_type})")
        return None

    def _find_status_radio_in_modal(self, modal: Locator, status: str) -> Locator:
        """
        用途：在弹窗内根据状态文本定位 radio 按钮
        
        Args:
            modal: 已锁定的弹窗容器
            status: 状态文本（"启用" 或 "禁用"）
        
        Returns:
            Radio 按钮的 Locator，找不到返回 None
        """
        # 策略1：通过 label 文本直接查找
        if status == "启用":
            radio_selector = self.FORM_STATUS_ENABLED
        else:
            radio_selector = self.FORM_STATUS_DISABLED
        
        try:
            radio = modal.locator(radio_selector).first
            if radio.count() > 0:
                logger.debug(f"[定位] 成功找到状态 radio: {status}")
                return radio
        except Exception as e:
            logger.debug(f"[定位] 状态 radio 查找失败: {e}")
        
        # 策略2：兜底 - 通过文本内容查找
        try:
            fallback_selector = f"label:has-text('{status}'), .el-radio:has-text('{status}'), .ant-radio-wrapper:has-text('{status}')"
            radio = modal.locator(fallback_selector).first
            if radio.count() > 0:
                logger.debug(f"[定位] 通过兜底选择器找到状态 radio: {status}")
                return radio
        except Exception as e:
            logger.debug(f"[定位] 兜底状态 radio 查找失败: {e}")
        
        logger.warning(f"[定位] 未找到状态 radio: {status}")
        return None
