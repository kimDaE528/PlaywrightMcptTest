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

    # ── 安全工具：count() 包裹异常处理 ──
    def _safe_count(self, locator) -> int:
        """安全调用 count()，异常时返回 0 不抛错。"""
        try:
            return locator.count()
        except Exception:
            return 0

    # ── 模块一：随访基本信息（默认展开）──
    def fill_module_follow_up_basic(self, data: Dict[str, Any]):
        logger.info("填写模块一：随访基本信息")

        if "follow_up_date" in data:
            self.pick_date(self.MODULE_FOLLOW_UP_BASIC, data["follow_up_date"])

        if "survival_status" in data:
            self._select_radio_safe("患者生存状态", data["survival_status"])

        if "medication_continuation" in data:
            self._select_radio_safe("是否持续用药", data["medication_continuation"])

        if "dose_adjustment" in data:
            self._select_radio_safe("是否有剂量调整", data["dose_adjustment"])
            time.sleep(1.5)
            self.page.evaluate("window.scrollBy(0, 200)")
            time.sleep(0.5)

        if "dose_adjustment_type" in data:
            self._select_radio_safe("剂量调整", data["dose_adjustment_type"])

        if "usage_frequency" in data:
            self._fill_text_safe("使用频次", str(data["usage_frequency"]))

        if "usage_dose" in data:
            self._fill_text_safe("使用剂量", str(data["usage_dose"]))

        if "adjustment_reason" in data:
            self._select_checkbox_safe("调整原因", data["adjustment_reason"])

        time.sleep(0.5)
        logger.info("模块一填写完成")

    # ── 模块二：患者生存质量（折叠）──
    def fill_module_quality_of_life(self, data: Dict[str, Any]):
        logger.info("填写模块二：患者生存质量")

        if "ps_score" in data:
            score_map = {0: "0分", 1: "1分", 2: "2分", 3: "3分", 4: "4分"}
            label = score_map.get(data["ps_score"], f"{data['ps_score']}分")
            # 匹配"目前一般状态（PS）评分"或"PS评分"
            self._select_radio_safe("目前一般状态（PS）评分", label)

        if "bowel_movement" in data:
            self._fill_text_safe("排便", str(data["bowel_movement"]))

        if "bristol_stool_scale" in data:
            self._select_radio_safe("布里斯托粪便分型", f"{data['bristol_stool_scale']}型")

        if "nutritional_status" in data:
            score_map = {0: "0分", 1: "1分", 2: "2分", 3: "3分"}
            label = score_map.get(data["nutritional_status"], f"{data['nutritional_status']}分")
            self._select_radio_safe("营养状况", label)

        if "efficacy_evaluation" in data:
            self._select_radio_safe("是否开展疗效评估", data["efficacy_evaluation"])

        if "evaluation_date" in data:
            self.pick_date(self.MODULE_QUALITY_OF_LIFE, data["evaluation_date"])

        if "evaluation_result" in data:
            result_map = {"CR": "完全缓解CR", "PR": "部分缓解PR", "SD": "疾病稳定SD", "PD": "疾病进展PD"}
            label = result_map.get(data["evaluation_result"], data["evaluation_result"])
            self._select_radio_safe("评估结果", label)

        time.sleep(0.5)
        logger.info("模块二填写完成")

    # ── 模块三：不良反应记录（折叠）──
    def fill_module_adverse_event(self, data: Dict[str, Any]):
        logger.info("填写模块三：不良反应记录")

        if "has_adverse_event" in data:
            self._select_radio_safe("是否发生不良反应", data["has_adverse_event"])

        if "adverse_event_symptoms" in data:
            self._select_checkbox_safe("不良反应症状", data["adverse_event_symptoms"])

        if "blood_system_reaction" in data:
            self._select_checkbox_safe("血液系统反应", data["blood_system_reaction"])

        if "ae_start_time_type" in data:
            self._select_radio_safe("AE开始时间", data["ae_start_time_type"])

        if "ae_start_date" in data:
            self.pick_date(self.MODULE_ADVERSE_EVENT, data["ae_start_date"])

        if "ae_severity" in data:
            self._select_radio_safe("严重程度分级", f"{data['ae_severity']}级")

        if "taken_measures_yes_no" in data:
            self._select_radio_safe("采取措施", data["taken_measures_yes_no"])

        if "measures_detail" in data:
            self._select_checkbox_safe("采取措施", data["measures_detail"])

        if "treatment_plan_impact" in data:
            self._select_radio_safe("对治疗方案影响", data["treatment_plan_impact"])

        if "ae_outcome" in data:
            self._select_radio_safe("AE结局", data["ae_outcome"])

        if "resolution_date" in data:
            logger.info(f"开始填写【缓解/消失时间】 = {data['resolution_date']}")
            # 根据 HTML 结构，使用 data-code="crf-bloodRemissionDate" 精确定位
            date_input = self.page.locator('div[data-code="crf-bloodRemissionDate"] input[placeholder*="请选择日期"]').first
            try:
                date_input.wait_for(state="visible", timeout=5000)
                date_input.click()
                date_input.fill("")
                date_input.fill(data["resolution_date"])
                self.page.keyboard.press("Enter")
                time.sleep(0.5)
                logger.info(f"【缓解/消失时间】填写成功")
            except Exception as e:
                logger.warning(f"填写【缓解/消失时间】失败: {e}")

        time.sleep(0.5)
        logger.info("模块三填写完成")

    # ── 提交与断言 ──
    def submit_module(self, module_name: str):
        """
        点击模块底部的【提交】按钮。
        按钮可能在视口外，先滚动到底部再定位。
        """
        # 先滚动到页面底部，确保按钮可见
        self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(0.5)

        # 策略 1: get_by_text 直接匹配"提交"
        for exact in [False, True]:
            try:
                btn = self.page.get_by_text("提交", exact=exact).first
                if self._safe_count(btn) > 0:
                    btn.scroll_into_view_if_needed()
                    time.sleep(0.3)
                    btn.click()
                    time.sleep(1)
                    logger.info(f"模块「{module_name}」已提交")
                    return
            except Exception:
                continue

        # 策略 2: locator("button:has-text('提交')")
        try:
            btn = self.page.locator("button:has-text('提交')").first
            if self._safe_count(btn) > 0:
                btn.scroll_into_view_if_needed()
                time.sleep(0.3)
                btn.click()
                time.sleep(1)
                logger.info(f"模块「{module_name}」已提交")
                return
        except Exception:
            pass

        # 策略 3: 遍历所有 button，匹配"提"字（兼容"提 交"带空格的情况）
        try:
            buttons = self.page.locator("button").all()
            for btn in buttons:
                try:
                    text = btn.inner_text()
                    if "提" in text and "交" in text:
                        btn.scroll_into_view_if_needed()
                        time.sleep(0.3)
                        btn.click()
                        time.sleep(1)
                        logger.info(f"模块「{module_name}」已提交")
                        return
                except Exception:
                    continue
        except Exception:
            pass

        # 策略 4: fallback 到"保存"按钮
        for text in ["保存", "确认"]:
            try:
                btn = self.page.get_by_text(text, exact=False).first
                if self._safe_count(btn) > 0:
                    btn.scroll_into_view_if_needed()
                    time.sleep(0.3)
                    btn.click()
                    time.sleep(1)
                    logger.info(f"模块「{module_name}」已{text}")
                    return
            except Exception:
                continue

        raise RuntimeError(f"找不到模块「{module_name}」的提交按钮")

    def assert_module_status(self, module_name: str, expected_status: str = "已完成"):
        header = self.page.get_by_text(module_name, exact=False).first
        header.wait_for(state="visible", timeout=10000)
        actual = header.inner_text()
        assert expected_status in actual, f"期望「{expected_status}」实际「{actual}」"
        logger.info(f"模块「{module_name}」状态验证通过: {expected_status}")

    # ═══════════════════════════════════════════════════════════
    #  核心安全方法：所有 count() 都包裹 try/except
    # ═══════════════════════════════════════════════════════════

    def _select_radio_safe(self, label_text: str, option_text: str):
        """
        安全版 radio 选择。所有 count() 在 try/except 中，
        任何一步失败都自动回退到下一步，最终不会抛异常。
        """
        logger.info(f"开始选择 Radio [{label_text}] = {option_text}")

        # Step 1: 定位标签元素
        label_elem = self.page.get_by_text(label_text, exact=False).first
        try:
            label_elem.wait_for(state="visible", timeout=5000)
        except Exception:
            logger.warning(f"标签未出现: {label_text}")
            return

        if self._safe_count(label_elem) == 0:
            logger.warning(f"找不到字段标签: {label_text}")
            return

        # Step 2: 向上找包含 radio 的容器（只用 xpath=..）
        container = label_elem
        for _ in range(6):
            parent = container.locator("xpath=..")
            if self._safe_count(parent) == 0:
                break
            if self._safe_count(
                parent.locator(".el-radio, .ant-radio-wrapper, input[type='radio']")
            ) > 0:
                container = parent
                break
            container = parent

        # Step 3: 在容器内找选项（纯 CSS）
        option = container.locator(
            f".ant-radio-wrapper:has-text('{option_text}'), "
            f"label:has-text('{option_text}'), "
            f".el-radio:has-text('{option_text}')"
        ).first

        if self._safe_count(option) == 0:
            # Step 4: 全局 CSS 搜索
            option = self.page.locator(
                f".ant-radio-wrapper:has-text('{option_text}'), "
                f"label:has-text('{option_text}'), "
                f".el-radio:has-text('{option_text}')"
            ).first

        if self._safe_count(option) == 0:
            # Step 5: 直接用 get_by_text 匹配选项文字（终极兜底）
            option = self.page.get_by_text(option_text, exact=False).first

        if self._safe_count(option) == 0:
            logger.warning(f"找不到选项: {option_text} (字段: {label_text})")
            return

        # Step 6: 点击
        try:
            option.scroll_into_view_if_needed()
            time.sleep(0.3)
            option.click()
            time.sleep(0.3)
            logger.info(f"Radio [{label_text}] = {option_text} 成功")
        except Exception as e:
            logger.warning(f"点击选项失败: {e}")

    def _fill_text_safe(self, label_text: str, value: str):
        """安全版文本填充。所有 count() 在 try/except 中。"""
        logger.info(f"开始填充 Text [{label_text}] = {value}")

        input_elem = None

        # 策略 A: label 相邻/兄弟选择器
        try:
            el = self.page.locator(f"label:has-text('{label_text}') + input").first
            if self._safe_count(el) > 0:
                input_elem = el
        except Exception:
            pass

        if input_elem is None:
            try:
                el = self.page.locator(f"label:has-text('{label_text}') ~ input").first
                if self._safe_count(el) > 0:
                    input_elem = el
            except Exception:
                pass

        if input_elem is None:
            try:
                el = self.page.locator(
                    f".el-form-item:has(label:has-text('{label_text}')) input"
                ).first
                if self._safe_count(el) > 0:
                    input_elem = el
            except Exception:
                pass

        if input_elem is None:
            try:
                el = self.page.get_by_label(label_text, exact=False).first
                if self._safe_count(el) > 0:
                    input_elem = el
            except Exception:
                pass

        # 策略 B: 标签文字向上遍历（只用 xpath=..）
        if input_elem is None:
            try:
                label = self.page.get_by_text(label_text, exact=False).first
                label.wait_for(state="visible", timeout=3000)
                if self._safe_count(label) > 0:
                    container = label
                    for _ in range(6):
                        parent = container.locator("xpath=..")
                        if self._safe_count(parent) == 0:
                            break
                        inp = parent.locator("input, textarea").first
                        if self._safe_count(inp) > 0:
                            input_elem = inp
                            break
                        container = parent
            except Exception:
                pass

        if input_elem is None or self._safe_count(input_elem) == 0:
            logger.warning(f"找不到输入框: {label_text}")
            return

        try:
            input_elem.scroll_into_view_if_needed()
            time.sleep(0.3)
            input_elem.click()
            input_elem.fill("")
            input_elem.fill(value)
            time.sleep(0.3)
            logger.info(f"Text [{label_text}] = {value} 成功")
        except Exception as e:
            logger.warning(f"填充文本失败: {e}")

    def _select_checkbox_safe(self, label_text: str, labels: list):
        """安全版 checkbox 选择。所有 count() 在 try/except 中。"""
        if isinstance(labels, str):
            labels = [labels]

        logger.info(f"开始选择 Checkbox [{label_text}] = {labels}")

        label_elem = self.page.get_by_text(label_text, exact=False).first
        try:
            label_elem.wait_for(state="visible", timeout=5000)
        except Exception:
            logger.warning(f"标签未出现: {label_text}")
            return

        if self._safe_count(label_elem) == 0:
            logger.warning(f"找不到字段标签: {label_text}")
            return

        # 向上找容器
        container = label_elem
        for _ in range(6):
            parent = container.locator("xpath=..")
            if self._safe_count(parent) == 0:
                break
            if self._safe_count(
                parent.locator(".el-checkbox, .ant-checkbox-wrapper")
            ) > 0:
                container = parent
                break
            container = parent

        for label in labels:
            checkbox = container.locator(
                f".ant-checkbox-wrapper:has-text('{label}'), "
                f"label:has-text('{label}'), "
                f".el-checkbox:has-text('{label}')"
            ).first

            if self._safe_count(checkbox) == 0:
                checkbox = self.page.locator(
                    f".ant-checkbox-wrapper:has-text('{label}'), "
                    f"label:has-text('{label}')"
                ).first

            if self._safe_count(checkbox) == 0:
                checkbox = self.page.get_by_text(label, exact=False).first

            if self._safe_count(checkbox) == 0:
                logger.warning(f"找不到 checkbox 选项: {label}")
                continue

            try:
                checkbox.scroll_into_view_if_needed()
                time.sleep(0.2)
                checkbox.click()
                time.sleep(0.2)
                logger.info(f"Checkbox [{label_text}] += {label} 成功")
            except Exception as e:
                logger.warning(f"点击 checkbox 失败: {e}")