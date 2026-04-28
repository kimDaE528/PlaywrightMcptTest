import logging
from typing import Dict, Any, List

from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from utils.assertions import CRFAssertions

logger = logging.getLogger(__name__)


class CRFFollowupPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self.assertion = CRFAssertions(page)

    # ---------- 模块展开 ----------
    def expand_module(self, module_title: str):
        """展开模块，如 模块一：随访基本信息"""
        toggle = self.page.locator(".module-title, .panel-title, .el-collapse-item__header").filter(has_text=module_title)
        if toggle.count():
            toggle.first.click()
            self.page.wait_for_timeout(300)
            logger.info(f"Expanded module: {module_title}")
        else:
            self.click_by_text(module_title)

    # ---------- 模块一：随访记录 ----------
    def fill_visit_record(self, data: Dict[str, Any]):
        """填写随访记录表单"""
        # 随访时间（日期选择器）
        visit_time = data.get("visit_time", "")
        if visit_time:
            self.pick_date("text=随访时间 >> .. >> input", visit_time)

        # 患者生存状态（单选）
        survival_status = data.get("survival_status", "")
        if survival_status:
            self.select_radio_by_label(survival_status)

        # 是否持续用药
        continuous_medication = data.get("continuous_medication", "")
        if continuous_medication:
            self.select_radio_by_label(continuous_medication)

        # 是否有剂量调整
        dose_adjustment = data.get("dose_adjustment", "")
        if dose_adjustment:
            self.select_radio_by_label(dose_adjustment)

        # 剂量调整方式
        adjustment_type = data.get("adjustment_type", "")
        if adjustment_type:
            self.select_radio_by_label(adjustment_type)

        # 使用频次
        frequency = data.get("frequency", "")
        if frequency:
            self.fill_text("text=使用频次 >> .. >> input", str(frequency))

        # 使用剂量
        dosage = data.get("dosage", "")
        if dosage:
            self.fill_text("text=使用剂量 >> .. >> input", str(dosage))

        # 调整原因（多选）
        reasons = data.get("adjustment_reasons", [])
        for reason in reasons:
            self.select_checkbox_by_label(reason, checked=True)

        logger.info("模块一：随访记录 填写完成")

    # ---------- 模块二：患者生存质量 ----------
    def fill_quality_of_life(self, data: Dict[str, Any]):
        """填写患者生存质量评分"""
        # ECOG 评分（单选）
        ecog_score = data.get("ecog_score", "")
        if ecog_score:
            self.select_radio_by_label(f"{ecog_score}分")

        # 排便次数
        stool_frequency = data.get("stool_frequency", "")
        if stool_frequency:
            self.fill_text("text=排便 >> .. >> input", str(stool_frequency))

        # 布里斯托粪便分型
        bristol_type = data.get("bristol_type", "")
        if bristol_type:
            self.select_radio_by_label(f"{bristol_type}型")

        # 营养状况
        nutrition_status = data.get("nutrition_status", "")
        if nutrition_status:
            self.select_radio_by_label(nutrition_status)

        # 是否开具营养评估
        nutrition_assessment = data.get("nutrition_assessment", "")
        if nutrition_assessment:
            self.select_radio_by_label(nutrition_assessment)

        # 评估时间
        assessment_time = data.get("assessment_time", "")
        if assessment_time:
            self.pick_date("text=评估时间 >> .. >> input", assessment_time)

        # 评估结果（多选）
        results = data.get("assessment_results", [])
        for result in results:
            self.select_checkbox_by_label(result, checked=True)

        logger.info("模块二：患者生存质量 填写完成")

    # ---------- 模块三：不良反应记录 ----------
    def fill_adverse_events(self, data: Dict[str, Any]):
        """填写不良反应记录"""
        # 是否发生不良反应
        has_ae = data.get("has_ae", "")
        if has_ae:
            self.select_radio_by_label(has_ae)

        # 不良反应症状（多选）
        symptoms = data.get("symptoms", [])
        for symptom in symptoms:
            self.select_checkbox_by_label(symptom, checked=True)

        # 血液系统反应（子项多选）
        blood_symptoms = data.get("blood_symptoms", [])
        for bs in blood_symptoms:
            self.select_checkbox_by_label(bs, checked=True)

        # AE开始时间（单选：确定时间/不详）
        ae_start_certainty = data.get("ae_start_certainty", "")
        if ae_start_certainty:
            self.select_radio_by_label(ae_start_certainty)

        # AE开始时间（日期）
        ae_start_date = data.get("ae_start_date", "")
        if ae_start_date:
            self.pick_date("text=AE开始时间 >> .. >> input", ae_start_date)

        # AE严重程度分级
        ae_severity = data.get("ae_severity", "")
        if ae_severity:
            self.select_radio_by_label(f"{ae_severity}级")

        # 采取措斀（多选）
        measures = data.get("measures", [])
        for measure in measures:
            self.select_checkbox_by_label(measure, checked=True)

        # 对治疗方案影响
        treatment_impact = data.get("treatment_impact", "")
        if treatment_impact:
            self.select_radio_by_label(treatment_impact)

        # AE结局
        ae_outcome = data.get("ae_outcome", "")
        if ae_outcome:
            self.select_radio_by_label(ae_outcome)

        # 缓解/消失时间
        ae_resolve_date = data.get("ae_resolve_date", "")
        if ae_resolve_date:
            self.pick_date("text=缓解/消失时间 >> .. >> input", ae_resolve_date)

        logger.info("模块三：不良反应记录 填写完成")

    # ---------- 完整表单填写 ----------
    def fill_complete_followup(self, data: Dict[str, Any]):
        """填写完整随访表单"""
        if "visit_record" in data:
            self.expand_module("模块一")
            self.fill_visit_record(data["visit_record"])

        if "quality_of_life" in data:
            self.expand_module("模块二")
            self.fill_quality_of_life(data["quality_of_life"])

        if "adverse_events" in data:
            self.expand_module("模块三")
            self.fill_adverse_events(data["adverse_events"])

        logger.info("完整随访表单填写完成")

    # ---------- 保存与提交 ----------
    def save_form(self):
        self.click_button("保存")
        self.page.wait_for_timeout(500)

    def submit_form(self):
        self.click_button("提交")
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_timeout(500)

    def assert_submit_success(self):
        """断言提交成功"""
        self.assertion.assert_success_toast()
        self.assertion.assert_no_error_toast()
