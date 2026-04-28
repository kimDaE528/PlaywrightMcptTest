# crf_page.py —— CRF 随访表单页面

import logging
import time
from typing import Dict, Any
from playwright.sync_api import Page
from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class CRFPage(BasePage):
    MODULE_FOLLOW_UP_BASIC = "随访基本信息"
    MODULE_QUALITY_OF_LIFE = "患者生存质量"
    MODULE_ADVERSE_EVENT = "不良反应记录"

    def __init__(self, page: Page):
        super().__init__(page)

    # ── 模块一：随访基本信息（默认展开）──
    def fill_module_follow_up_basic(self, data: Dict[str, Any]):
        logger.info("填写模块一：随访基本信息")

        if "follow_up_date" in data:
            self.pick_date(self.MODULE_FOLLOW_UP_BASIC, data["follow_up_date"])

        if "survival_status" in data:
            self.select_radio_by_label("患者生存状态", data["survival_status"])

        if "medication_continuation" in data:
            self.select_radio_by_label("是否持续用药", data["medication_continuation"])

        if "dose_adjustment" in data:
            self.select_radio_by_label("是否有剂量调整", data["dose_adjustment"])
            time.sleep(1.5)
            self.page.evaluate("window.scrollBy(0, 200)")
            time.sleep(0.5)

        if "dose_adjustment_type" in data:
            self.select_radio_by_label("剂量调整", data["dose_adjustment_type"])

        if "usage_frequency" in data:
            self.fill_text_by_label("使用频次", str(data["usage_frequency"]))

        if "usage_dose" in data:
            self.fill_text_by_label("使用剂量", str(data["usage_dose"]))

        if "adjustment_reason" in data:
            self.select_checkbox_by_label("调整原因", data["adjustment_reason"])

        time.sleep(0.5)
        logger.info("模块一填写完成")

    # ── 模块二：患者生存质量（折叠）──
    def fill_module_quality_of_life(self, data: Dict[str, Any]):
        logger.info("填写模块二：患者生存质量")

        if "ps_score" in data:
            score_map = {0: "0分", 1: "1分", 2: "2分", 3: "3分", 4: "4分"}
            label = score_map.get(data["ps_score"], f"{data['ps_score']}分")
            self.select_radio_by_label("PS评分", label)

        if "bowel_movement" in data:
            self.fill_text_by_label("排便", str(data["bowel_movement"]))

        if "bristol_stool_scale" in data:
            self.select_radio_by_label("布里斯托粪便分型", f"{data['bristol_stool_scale']}型")

        if "nutritional_status" in data:
            score_map = {0: "0分", 1: "1分", 2: "2分", 3: "3分"}
            label = score_map.get(data["nutritional_status"], f"{data['nutritional_status']}分")
            self.select_radio_by_label("营养状况", label)

        if "efficacy_evaluation" in data:
            self.select_radio_by_label("是否开展疗效评估", data["efficacy_evaluation"])

        if "evaluation_date" in data:
            self.pick_date(self.MODULE_QUALITY_OF_LIFE, data["evaluation_date"])

        if "evaluation_result" in data:
            result_map = {"CR": "完全缓解CR", "PR": "部分缓解PR", "SD": "疾病稳定SD", "PD": "疾病进展PD"}
            label = result_map.get(data["evaluation_result"], data["evaluation_result"])
            self.select_radio_by_label("评估结果", label)

        time.sleep(0.5)
        logger.info("模块二填写完成")

    # ── 模块三：不良反应记录（折叠）──
    def fill_module_adverse_event(self, data: Dict[str, Any]):
        logger.info("填写模块三：不良反应记录")

        if "has_adverse_event" in data:
            self.select_radio_by_label("是否发生不良反应", data["has_adverse_event"])

        if "adverse_event_symptoms" in data:
            self.select_checkbox_by_label("不良反应症状", data["adverse_event_symptoms"])

        if "blood_system_reaction" in data:
            self.select_checkbox_by_label("血液系统反应", data["blood_system_reaction"])

        if "ae_start_time_type" in data:
            self.select_radio_by_label("AE开始时间", data["ae_start_time_type"])

        if "ae_start_date" in data:
            self.pick_date(self.MODULE_ADVERSE_EVENT, data["ae_start_date"])

        if "ae_severity" in data:
            self.select_radio_by_label("严重程度分级", f"{data['ae_severity']}级")

        if "taken_measures_yes_no" in data:
            self.select_radio_by_label("采取措施", data["taken_measures_yes_no"])

        if "measures_detail" in data:
            self.select_checkbox_by_label("采取措施", data["measures_detail"])

        if "treatment_plan_impact" in data:
            self.select_radio_by_label("对治疗方案影响", data["treatment_plan_impact"])

        if "ae_outcome" in data:
            self.select_radio_by_label("AE结局", data["ae_outcome"])

        if "resolution_date" in data:
            self.pick_date(self.MODULE_ADVERSE_EVENT, data["resolution_date"])

        time.sleep(0.5)
        logger.info("模块三填写完成")

    # ── 提交与断言 ──
    def submit_module(self, module_name: str):
        buttons = self.page.locator("button").all()
        for btn in buttons:
            try:
                if "提交" in btn.inner_text() and btn.is_visible():
                    btn.click()
                    time.sleep(1)
                    logger.info(f"模块「{module_name}」已提交")
                    return
            except Exception:
                continue

        for text in ["保存", "确认", "Submit"]:
            btn = self.page.locator(f"button:has-text('{text}')").first
            if btn.count() > 0 and btn.is_visible():
                btn.click()
                time.sleep(1)
                logger.info(f"模块「{module_name}」已{text}")
                return

        raise RuntimeError(f"找不到模块「{module_name}」的提交按钮")

    def assert_module_status(self, module_name: str, expected_status: str = "已完成"):
        header = self.page.get_by_text(module_name, exact=False).first
        header.wait_for(state="visible", timeout=10000)
        actual = header.inner_text()
        assert expected_status in actual, f"期望「{expected_status}」实际「{actual}」"
        logger.info(f"模块「{module_name}」状态验证通过: {expected_status}")

    # ── 精确字段定位方法 ──
    def select_radio_by_label(self, label_text: str, option_text: str):
        label_elem = self.page.get_by_text(label_text, exact=False).first
        if label_elem.count() == 0:
            raise RuntimeError(f"找不到字段标签: {label_text}")

        container = label_elem
        for _ in range(5):
            parent = container.locator("xpath=..")
            if parent.count() == 0:
                break
            if parent.locator(".ant-radio-wrapper, .el-radio, input[type='radio']").count() > 0:
                container = parent
                break
            container = parent

        option = container.locator(
            f".ant-radio-wrapper:has-text('{option_text}'), "
            f"label:has-text('{option_text}'), "
            f".el-radio:has-text('{option_text}')"
        ).first

        if option.count() == 0:
            option = label_elem.locator(
                f"xpath=following::span[contains(text(),'{option_text}')] | "
                f"xpath=following::label[contains(text(),'{option_text}')]"
            ).first

        if option.count() == 0:
            option = self.page.locator(
                f".ant-radio-wrapper:has-text('{option_text}'), "
                f"label:has-text('{option_text}')"
            ).first

        if option.count() == 0:
            raise RuntimeError(f"找不到选项: {option_text} (字段: {label_text})")

        option.scroll_into_view_if_needed()
        time.sleep(0.3)
        option.click()
        time.sleep(0.3)
        logger.info(f"Radio [{label_text}] = {option_text}")

    def fill_text_by_label(self, label_text: str, value: str):
        input_elem = self.page.locator(f"label:has-text('{label_text}') + input").first
        if input_elem.count() == 0:
            input_elem = self.page.locator(f"label:has-text('{label_text}') ~ input").first
        if input_elem.count() == 0:
            input_elem = self.page.locator(
                f".el-form-item:has(label:has-text('{label_text}')) input, "
                f".ant-form-item:has(label:has-text('{label_text}')) input"
            ).first
        if input_elem.count() == 0:
            input_elem = self.page.get_by_label(label_text, exact=False).first
        if input_elem.count() == 0:
            label = self.page.get_by_text(label_text, exact=False).first
            if label.count() > 0:
                parent = label.locator("xpath=ancestor::div[contains(@class,'item') or contains(@class,'row') or contains(@class,'field')][1]")
                if parent.count() > 0:
                    input_elem = parent.locator("input").first

        if input_elem.count() == 0:
            raise RuntimeError(f"找不到输入框: {label_text}")

        input_elem.scroll_into_view_if_needed()
        time.sleep(0.3)
        input_elem.click()
        input_elem.fill("")
        input_elem.fill(value)
        time.sleep(0.3)
        logger.info(f"Text [{label_text}] = {value}")

    def select_checkbox_by_label(self, label_text: str, labels: list):
        if isinstance(labels, str):
            labels = [labels]

        label_elem = self.page.get_by_text(label_text, exact=False).first
        container = label_elem
        for _ in range(5):
            parent = container.locator("xpath=..")
            if parent.count() == 0:
                break
            if parent.locator(".ant-checkbox-wrapper, .el-checkbox").count() > 0:
                container = parent
                break
            container = parent

        for label in labels:
            checkbox = container.locator(
                f".ant-checkbox-wrapper:has-text('{label}'), "
                f"label:has-text('{label}'), "
                f".el-checkbox:has-text('{label}')"
            ).first

            if checkbox.count() > 0:
                checkbox.click()
                time.sleep(0.2)
                logger.info(f"Checkbox [{label_text}] += {label}")