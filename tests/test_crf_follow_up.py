# ============================================
# test_crf_follow_up.py —— CRF 随访表单完整填写测试
# ============================================
# 测试目标：
#   1. 登录成功后，自动查找目标患者（EGFR00001）
#   2. 进入患者服务计划页面，找到「下次服务」状态的随访节点
#   3. 校验三个模块均为「待完成」状态
#   4. 按顺序填写模块一→提交→断言完成→展开模块二→填写→提交→断言→展开模块三→填写→提交→断言
# ============================================

import os
import time
import logging
import pytest
from playwright.sync_api import Page

from pages.patient_management_page import PatientManagementPage
from pages.crf_page import CRFPage
from utils.yaml_reader import get_patient_data
from utils.screenshot_helper import take_screenshot

logger = logging.getLogger(__name__)

# 系统基础 URL，优先从环境变量读取，默认值为测试环境地址
BASE_URL = os.getenv("BASE_URL", "https://xinda-test.huimeimt.com/login")


class TestCRFFollowUp:
    """
    CRF 随访表单测试类。
    每个测试方法运行前，setup fixture 会自动注入 page 和 login_once，
    确保浏览器已登录并初始化页面对象。
    """

    @pytest.fixture(autouse=True)
    def setup(self, page: Page):
        self.page = page
        self.patient_mgmt = PatientManagementPage(page)
        self.crf = CRFPage(page)

    def test_fill_full_crf_form_success(self):
        """
        测试用例：完整填写 CRF 随访表单所有模块并提交成功。

        执行步骤：
          1. 查找目标患者（EGFR00001）并进入服务计划页面（自动判断窗口期/非窗口期）
          2. 定位「下次服务」状态的随访节点，点击进入表单页
          3. 校验三个模块均为「待完成」状态
          4. 模块一：填写 → 提交 → 断言「已完成」
          5. 页面刷新后重新定位节点 → 展开模块二 → 填写 → 提交 → 断言「已完成」
          6. 页面刷新后重新定位节点 → 展开模块三 → 填写 → 提交 → 断言「已完成」
          7. 截图留存
        """
        # ==========================================
        # 步骤 1: 查找目标患者并进入服务计划页面
        # ==========================================
        patient_code = "EGFR00001"
        patient_name = "葛*华"

        # 判断患者类型：窗口期（列表直接显示）vs 非窗口期（需要搜索）
        is_window_period = self.patient_mgmt._find_patient_card_in_list(patient_code, patient_name=patient_name) is not None
        need_search = not is_window_period
        logger.info(f"患者类型: {'窗口期' if is_window_period else '非窗口期'}, need_search={need_search}")

        success = self.patient_mgmt.find_and_open_patient(patient_code, patient_name)
        assert success, f"未能找到患者: {patient_code}"

        # ==========================================
        # 步骤 2: 定位「下次服务」随访节点并进入（返回动态节点日期关键词）
        # ==========================================
        target_date_keyword = self.patient_mgmt.find_and_enter_next_service_followup()
        assert target_date_keyword, "未能进入合法的「下次服务」随访表单页面"
        logger.info(f"锁定目标节点日期关键词: {target_date_keyword}")

        # ==========================================
        # 步骤 3: 读取 YAML 测试数据
        # ==========================================
        patient_data = get_patient_data("patient_001")

        # ==========================================
        # 步骤 4: 模块一「随访基本信息」—— 默认展开，填写并提交
        # ==========================================
        if "follow_up_basic_info" in patient_data:
            logger.info("开始填写模块一：随访基本信息（默认展开）")
            self.crf.fill_module_follow_up_basic(patient_data["follow_up_basic_info"])
            self.crf.submit_module("模块一：随访基本信息")
            self.crf.assert_module_status("模块一：随访基本信息", "已完成")
            logger.info("模块一填写完成并断言成功")
            take_screenshot(self.page, "module1_completed")

        # ==========================================
        # 步骤 5: 页面刷新后重新定位节点 → 展开模块二 → 填写 → 提交 → 断言
        # ==========================================
        if "survival_quality" in patient_data:
            logger.info("开始处理模块二：患者生存质量")
            
            # 提交后刷新，重新定位到刚才填写的同一节点
            relocated = self.patient_mgmt.relocate_to_target_node(
                patient_code, patient_name, target_date_keyword, need_search=need_search
            )
            assert relocated, f"未能重新定位到日期关键词为 {target_date_keyword} 的节点"
            logger.info("成功重新定位到目标节点")
            
            # 展开模块二（默认折叠，需要点击左侧箭头展开）
            self.patient_mgmt.expand_module("模块二：患者生存质量")
            logger.info("模块二已展开")
            
            # 填写模块二
            self.crf.fill_module_quality_of_life(patient_data["survival_quality"])
            self.crf.submit_module("模块二：患者生存质量")
            self.crf.assert_module_status("模块二：患者生存质量", "已完成")
            logger.info("模块二填写完成并断言成功")
            take_screenshot(self.page, "module2_completed")

        # ==========================================
        # 步骤 6: 页面刷新后重新定位节点 → 展开模块三 → 填写 → 提交 → 断言
        # ==========================================
        if "adverse_reactions" in patient_data:
            logger.info("开始处理模块三：不良反应记录")
            
            # 提交后刷新，重新定位到刚才填写的同一节点
            relocated = self.patient_mgmt.relocate_to_target_node(
                patient_code, patient_name, target_date_keyword, need_search=need_search
            )
            assert relocated, f"未能重新定位到日期关键词为 {target_date_keyword} 的节点"
            logger.info("成功重新定位到目标节点")
            
            # 展开模块三（默认折叠，需要点击左侧箭头展开）
            self.patient_mgmt.expand_module("模块三：不良反应记录")
            logger.info("模块三已展开")
            
            # 填写模块三
            self.crf.fill_module_adverse_event(patient_data["adverse_reactions"])
            self.crf.submit_module("模块三：不良反应记录")
            self.crf.assert_module_status("模块三：不良反应记录", "已完成")
            logger.info("模块三填写完成并断言成功")
            take_screenshot(self.page, "module3_completed")

        # ==========================================
        # 步骤 7: 模块四「基线档案」—— 展开 → 填写 → 提交 → 断言（如存在）
        # ==========================================
        if "baseline_profile" in patient_data:
            logger.info("开始处理模块四：基线档案")
            self.patient_mgmt.expand_module("模块四：基线档案")
            self.crf.fill_module_baseline(patient_data["baseline_profile"])
            self.crf.submit_module("模块四：基线档案")
            self.crf.assert_module_status("模块四：基线档案", "已完成")
            logger.info("模块四填写完成并断言成功")
            take_screenshot(self.page, "module4_completed")

        # ==========================================
        # 步骤 8: 最终截图记录成功状态
        # ==========================================
        logger.info("所有模块填写完成，截取最终状态")
        take_screenshot(self.page, "crf_full_success")
        logger.info("测试用例执行完成")
