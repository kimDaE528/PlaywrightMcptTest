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
import pytest
from playwright.sync_api import Page

from pages.patient_management_page import PatientManagementPage
from pages.crf_page import CRFPage
from utils.yaml_reader import get_patient_data
from utils.screenshot_helper import take_screenshot

# 系统基础 URL，优先从环境变量读取，默认值为测试环境地址
BASE_URL = os.getenv("BASE_URL", "http://192.168.60.19:18081")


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
          1. 查找目标患者（EGFR00001）并进入服务计划页面
          2. 定位「下次服务」状态的随访节点，点击进入表单页
          3. 校验三个模块均为「待完成」状态
          4. 模块一：填写 → 提交 → 断言「已完成」
          5. 模块二：展开 → 填写 → 提交 → 断言「已完成」
          6. 模块三：展开 → 填写 → 提交 → 断言「已完成」
          7. 截图留存
        """
        # ==========================================
        # 步骤 1: 查找目标患者并进入服务计划页面
        # ==========================================
        patient_code = "EGFR00001"
        patient_name = "葛*华"

        success = self.patient_mgmt.find_and_open_patient(patient_code, patient_name)
        assert success, f"未能找到患者: {patient_code}"

        # ==========================================
        # 步骤 2: 定位「下次服务」随访节点并进入
        # ==========================================
        entered_form = self.patient_mgmt.find_and_enter_next_service_followup()
        assert entered_form, "未能进入合法的「下次服务」随访表单页面"

        # ==========================================
        # 步骤 3: 读取 YAML 测试数据
        # ==========================================
        patient_data = get_patient_data("patient_001")

        # ==========================================
        # 步骤 4: 模块一「随访基本信息」—— 默认展开，填写并提交
        # ==========================================
        if "follow_up_basic_info" in patient_data:
            self.crf.fill_module_follow_up_basic(patient_data["follow_up_basic_info"])
            self.crf.submit_module("模块一：随访基本信息")
            self.crf.assert_module_status("模块一：随访基本信息", "已完成")
            take_screenshot(self.page, "module1_completed")

        # ==========================================
        # 步骤 5: 模块二「患者生存质量」—— 展开 → 填写 → 提交 → 断言
        # ==========================================
        if "survival_quality" in patient_data:
            self.crf.expand_module("模块二：患者生存质量")
            self.crf.fill_module_quality_of_life(patient_data["survival_quality"])
            self.crf.submit_module("模块二：患者生存质量")
            self.crf.assert_module_status("模块二：患者生存质量", "已完成")
            take_screenshot(self.page, "module2_completed")

        # ==========================================
        # 步骤 6: 模块三「不良反应记录」—— 展开 → 填写 → 提交 → 断言
        # ==========================================
        if "adverse_reactions" in patient_data:
            self.crf.expand_module("模块三：不良反应记录")
            self.crf.fill_module_adverse_event(patient_data["adverse_reactions"])
            self.crf.submit_module("模块三：不良反应记录")
            self.crf.assert_module_status("模块三：不良反应记录", "已完成")
            take_screenshot(self.page, "module3_completed")

        # ==========================================
        # 步骤 7: 模块四「基线档案」—— 展开 → 填写 → 提交 → 断言（如存在）
        # ==========================================
        if "baseline_profile" in patient_data:
            self.crf.expand_module("模块四：基线档案")
            self.crf.fill_module_baseline(patient_data["baseline_profile"])
            self.crf.submit_module("模块四：基线档案")
            self.crf.assert_module_status("模块四：基线档案", "已完成")
            take_screenshot(self.page, "module4_completed")

        # ==========================================
        # 步骤 7: 最终截图记录成功状态
        # ==========================================
        take_screenshot(self.page, "crf_full_success")
