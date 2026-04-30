# ============================================
# patient_management_page.py —— 患者管理与随访节点定位页面对象
# ============================================
# 职责：
#   封装患者查找、服务计划页面导航、随访节点定位与校验逻辑
# ============================================

import os
import re
import logging
import time

from playwright.sync_api import Page

from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class PatientManagementPage(BasePage):
    """
    患者管理与服务计划页面对象。

    核心功能：
      1. 在患者管理页面查找目标患者（直接查找或搜索）
      2. 进入患者服务计划页面
      3. 在时间轴上定位「下次服务」随访节点
      4. 点击节点后检查模块状态，全部「待完成」才返回成功
    """

    def __init__(self, page: Page):
        super().__init__(page)

    # ==========================================
    # 患者查找流程
    # ==========================================

    def find_and_open_patient(self, patient_id: str, keyword: str = None):
        """
        查找并选择患者（自动判断窗口期/非窗口期）。
        1) 窗口期：列表中直接显示【本次服务】患者，直接点击
        2) 非窗口期：列表为空，自动搜索后显示【下次服务】患者
        """
        search_keyword = keyword or patient_id
        logger.info(f"开始查找患者: {patient_id}, 关键词: {search_keyword}")

        self.wait_for_selector("text=窗口期用户", timeout=10000)
        time.sleep(2)

        # 先尝试在列表中直接找（窗口期逻辑）
        patient_card = self._find_patient_card_in_list(patient_id, patient_name=search_keyword)
        if patient_card:
            logger.info(f"在窗口期用户列表中直接找到患者: {patient_id}")
            patient_card.click()
            self.page.wait_for_load_state("networkidle")
            time.sleep(2)
            return True

        # 列表中不存在，执行搜索（非窗口期逻辑）
        logger.info(f"列表中未找到 {patient_id}，执行搜索")
        search_success = self._search_patient(search_keyword)
        if not search_success:
            logger.error(f"搜索失败: {search_keyword}")
            return False

        time.sleep(2)

        # 搜索后点击患者卡片
        result_card = self._find_patient_card_in_list(patient_id, patient_name=search_keyword)
        if result_card:
            result_card.click()
            self.page.wait_for_load_state("networkidle")
            time.sleep(2)
            logger.info(f"搜索后点击卡片进入患者服务计划: {patient_id}")
            return True

        logger.error(f"未能找到患者: {patient_id}")
        return False

    def _find_patient_card_in_list(self, patient_id: str, patient_name: str = None):
        """
        不依赖 class 名，通过文本向上找父容器定位患者卡片。
        """
        try:
            text_locators = []
            if patient_name:
                text_locators.append(self.page.get_by_text(patient_name, exact=False).first)
            if patient_id:
                text_locators.append(self.page.get_by_text(patient_id, exact=False).first)

            for text_elem in text_locators:
                try:
                    if not text_elem.is_visible(timeout=2000):
                        continue

                    # 向上找 3 层父容器
                    card = text_elem.locator("xpath=ancestor::div[1]").first
                    for _ in range(2):
                        parent = card.locator("xpath=ancestor::div[1]").first
                        if parent.count() > 0:
                            card = parent

                    card_text = card.inner_text()
                    match_id = patient_id and patient_id in card_text
                    match_name = patient_name and patient_name in card_text

                    if (match_id or match_name) and card.is_visible():
                        logger.info(f"匹配到患者卡片: {card_text[:50]}")
                        return card
                except Exception:
                    continue

            logger.warning(f"未找到患者卡片: id={patient_id}, name={patient_name}")
        except Exception as e:
            logger.error(f"查找患者卡片异常: {e}")

        return None

    def _search_patient(self, keyword: str) -> bool:
        """搜索框输入关键词触发搜索。支持图标按钮或 Enter 键。"""
        try:
            search_input = self.page.locator(
                "input[placeholder*='姓名或编号'], input[placeholder*='搜索患者']"
            ).first
            if not search_input.is_visible(timeout=3000):
                search_input = self.page.locator(".search-box input, .filter-box input").first

            search_input.click()
            search_input.fill("")
            search_input.fill(keyword)
            time.sleep(0.5)

            # 图标按钮优先
            search_btn = self.page.locator(
                ".search-icon, .el-icon-search, .anticon-search, [class*='search-icon'], "
                "i.search-btn, .search-btn-icon, button svg, div[role='button']:has(.search-icon)"
            ).first

            if search_btn.count() > 0 and search_btn.is_visible(timeout=2000):
                search_btn.click()
            else:
                self.page.keyboard.press("Enter")
                time.sleep(0.5)

            self.page.wait_for_load_state("networkidle")
            time.sleep(2)

            logger.info(f"搜索患者完成: {keyword}")
            return True
        except Exception as e:
            logger.error(f"搜索患者失败: {e}")
            return False

    # ==========================================
    # 随访节点定位与校验
    # ==========================================

    def find_and_enter_next_service_followup(self) -> str:
        """
        在时间轴上逐步滚动，找到模块全部为「待完成」的随访节点。
        
        业务规则：
        - 窗口期用户：优先查找「本次服务」节点，如果不符合条件再查找「下次服务」节点
        - 非窗口期用户：查找「下次服务」节点
        - 点击节点后表单直接内联展示（不需要页面跳转）
        - 检查模块一、二、三是否全部「待完成」
        - 有任一模块「已完成」→ 继续向右滚动找下一个节点
        
        Returns:
            str: 成功找到并点击的节点标识符（包含日期的文本），用于后续重新定位。
                 失败返回空字符串。
        """
        logger.info("开始查找符合条件的随访节点（优先本次服务，其次下次服务）...")

        self.page.wait_for_load_state("networkidle")
        time.sleep(2)

        # 1. 定位时间轴容器
        scroll_container = self._find_timeline_container()
        if not scroll_container:
            logger.warning("未找到时间轴容器")
            return ""

        container_handle = scroll_container.element_handle()

        # 2. 获取滚动参数
        try:
            scroll_width = self.page.evaluate("el => el.scrollWidth", container_handle)
            client_width = self.page.evaluate("el => el.clientWidth", container_handle)
            logger.info(f"时间轴 scrollWidth: {scroll_width}, clientWidth: {client_width}")
        except Exception:
            scroll_width = 2000
            client_width = 500

        step = 300
        max_scroll = max(0, scroll_width - client_width)
        tried_nodes = set()  # 记录已尝试的节点，避免重复点击同一节点

        # 3. 逐步横向滚动
        for offset in range(0, max_scroll + step, step):
            self.page.evaluate(f"el => el.scrollLeft = {offset}", container_handle)
            time.sleep(0.8)
            logger.info(f"滚动到位置 {offset}...")

            # 优先查找「本次服务」元素（窗口期用户）
            current_service_elems = self.page.get_by_text("本次服务").all()
            logger.info(f"位置 {offset} 找到 {len(current_service_elems)} 个'本次服务'元素")

            # 再查找「下次服务」元素（非窗口期用户或本次服务不符合条件时）
            next_service_elems = self.page.get_by_text("下次服务").all()
            logger.info(f"位置 {offset} 找到 {len(next_service_elems)} 个'下次服务'元素")

            # 合并两种节点（本次服务优先）
            all_service_elems = current_service_elems + next_service_elems

            for elem in all_service_elems:
                try:
                    # 检查元素是否在可视区域
                    bbox = elem.bounding_box()
                    if not bbox:
                        continue
                    center_x = bbox["x"] + bbox["width"] / 2
                    if not (offset <= center_x <= offset + client_width):
                        continue

                    # 向上找节点卡片（包含随访/临时任务/计划服务日期）
                    current = elem
                    node_card = None
                    node_text = ""
                    for _ in range(5):
                        parent = current.locator("xpath=..")
                        if parent.count() == 0:
                            break
                        pt = parent.inner_text()
                        # 匹配包含「随访」或「临时任务」或「计划服务日期」的卡片
                        if "随访" in pt or "临时任务" in pt or "计划服务日期" in pt:
                            node_card = parent
                            node_text = pt
                            logger.debug(f"找到节点卡片: {node_text[:60]}")
                            break
                        current = parent

                    if not node_card:
                        logger.debug(f"未找到符合条件的节点卡片，跳过")
                        continue

                    # 用节点文字去重，避免重复尝试同一节点
                    node_id = node_text[:60].strip()
                    if node_id in tried_nodes:
                        logger.debug(f"跳过已尝试的节点: {node_id[:30]}")
                        continue
                    tried_nodes.add(node_id)

                    logger.info(f"尝试节点: {node_id}")

                    # 点击节点，表单内联切换
                    node_card.scroll_into_view_if_needed()
                    time.sleep(0.5)
                    node_card.click()
                    time.sleep(2)

                    # 检查模块状态
                    if self._check_modules_all_pending():
                        logger.info("该节点全部模块【待完成】，符合条件，开始填报")
                        # 提取日期关键词用于后续重新定位（查找 YYYY-MM-DD 格式）
                        date_match = re.search(r"\d{4}-\d{2}-\d{2}", node_id)
                        date_keyword = date_match.group() if date_match else node_id[:30]
                        logger.info(f"提取节点日期关键词: {date_keyword}")
                        return date_keyword
                    else:
                        logger.warning("该节点有模块【已完成】，继续查找下一个...")
                        # 不需要回退/关闭，直接继续 for 循环找下一个节点

                except Exception as e:
                    logger.debug(f"处理元素异常: {e}")
                    continue

            logger.info(f"位置 {offset} 无符合节点，继续滚动...")

        logger.error(f"遍历 {len(tried_nodes)} 个节点，未找到全部待完成的随访节点")
        return ""

    def relocate_to_target_node(self, patient_id: str, keyword: str, date_keyword: str, need_search: bool = False) -> bool:
        """
        提交刷新后重新定位到目标节点。
        
        Args:
            patient_id: 患者编号
            keyword: 患者姓名/编号关键词
            date_keyword: 日期关键词（用于定位目标节点）
            need_search: 是否需要搜索（非窗口期为 True，窗口期为 False）
        
        Returns:
            bool: 是否成功定位
        """
        logger.info(f"重新定位到目标节点: patient={patient_id}, date={date_keyword}, need_search={need_search}")
        
        # 等待页面加载完成
        self.page.wait_for_load_state("networkidle")
        time.sleep(2)
        
        # 非窗口期需要重新搜索
        if need_search:
            logger.info(f"非窗口期患者，重新搜索: {keyword}")
            search_success = self._search_patient(keyword)
            if not search_success:
                logger.error(f"重新搜索患者失败: {keyword}")
                return False
            time.sleep(2)
        
        # 点击患者卡片（窗口期直接点，非窗口期搜索后点）
        patient_card = self._find_patient_card_in_list(patient_id, patient_name=keyword)
        if not patient_card:
            logger.error(f"未找到患者卡片: {patient_id}")
            return False
        
        patient_card.click()
        self.page.wait_for_load_state("networkidle")
        time.sleep(2)
        
        # 重新定位到目标节点
        return self.relocate_to_service_node(date_keyword)

    def relocate_to_service_node(self, date_keyword: str) -> bool:
        """
        通过日期关键词重新定位到目标随访节点。
        用于模块提交后重新回到同一节点填写后续模块。
        
        Args:
            date_keyword: 计划服务日期关键词，如 "2026-05-01"
        
        Returns:
            bool: 是否成功定位
        """
        logger.info(f"重新定位到服务节点: {date_keyword}")
        
        self.page.wait_for_load_state("networkidle")
        time.sleep(2)
        
        # 定位时间轴容器
        scroll_container = self._find_timeline_container()
        if not scroll_container:
            logger.warning("未找到时间轴容器")
            return False
        
        container_handle = scroll_container.element_handle()
        
        try:
            scroll_width = self.page.evaluate("el => el.scrollWidth", container_handle)
            client_width = self.page.evaluate("el => el.clientWidth", container_handle)
        except Exception:
            scroll_width = 2000
            client_width = 500
        
        step = 300
        max_scroll = max(0, scroll_width - client_width)
        tried_nodes = set()  # 记录已尝试的节点，避免重复
        
        # 逐步滚动查找包含日期的节点
        for offset in range(0, max_scroll + step, step):
            self.page.evaluate(f"el => el.scrollLeft = {offset}", container_handle)
            time.sleep(0.5)
            
            # 查找包含该日期的元素
            date_elems = self.page.get_by_text(date_keyword).all()
            for elem in date_elems:
                try:
                    bbox = elem.bounding_box()
                    if not bbox:
                        continue
                    center_x = bbox["x"] + bbox["width"] / 2
                    if not (offset <= center_x <= offset + client_width):
                        continue
                    
                    # 向上找节点卡片（包含随访/临时任务/计划服务日期）
                    current = elem
                    node_card = None
                    node_text = ""
                    for _ in range(5):
                        parent = current.locator("xpath=..")
                        if parent.count() == 0:
                            break
                        pt = parent.inner_text()
                        # 匹配包含「随访」或「临时任务」或「计划服务日期」的卡片
                        if "随访" in pt or "临时任务" in pt or "计划服务日期" in pt:
                            node_card = parent
                            node_text = pt
                            break
                        current = parent
                    
                    if not node_card:
                        continue
                    
                    # 用节点文字去重，避免重复尝试同一节点
                    node_id = node_text[:60].strip()
                    if node_id in tried_nodes:
                        continue
                    tried_nodes.add(node_id)
                    
                    # 验证节点文本是否包含目标日期（防止匹配到邻近节点）
                    if date_keyword not in node_text:
                        logger.debug(f"节点不包含目标日期 {date_keyword}，跳过: {node_text[:40]}")
                        continue
                    
                    # 点击节点
                    node_card.scroll_into_view_if_needed()
                    time.sleep(0.5)
                    node_card.click()
                    time.sleep(2)
                    
                    logger.info(f"成功定位到节点: {date_keyword}")
                    return True
                        
                except Exception:
                    continue
        
        logger.error(f"未找到包含日期 {date_keyword} 的节点")
        return False

    def _find_timeline_container(self):
        """定位横向滚动的时间轴容器"""
        # 从「已完成」元素向上找宽容器
        status_elem = self.page.get_by_text("已完成").first
        if status_elem.count() > 0:
            current = status_elem
            for _ in range(6):
                parent = current.locator("xpath=..")
                if parent.count() == 0:
                    break
                box = parent.bounding_box()
                if box and box["width"] > 500:
                    logger.info(f"找到时间轴容器，宽度: {box['width']:.0f}")
                    return parent
                current = parent

        # body 兜底
        return self.page.locator("body").first

    def expand_module(self, module_name: str):
        """
        展开指定模块（点击左侧箭头）。
        模块二、三默认折叠，需要点击展开后再填写。
        
        Args:
            module_name: 模块名称，如 "模块二：患者生存质量"
        """
        logger.info(f"展开模块: {module_name}")
        try:
            header = self.page.get_by_text(module_name, exact=False).first
            if header.count() > 0:
                header.click()
                time.sleep(0.5)
                logger.info(f"已展开模块: {module_name}")
        except Exception as e:
            logger.warning(f"展开模块失败: {module_name}, {e}")

    def _check_modules_all_pending(self) -> bool:
        """
        检查模块一、二、三是否全部为「待完成」。
        返回 True = 全部待完成，可以填报。
        """
        try:
            # 等待表单区域出现（模块标题）
            self.page.wait_for_selector("text=随访基本信息", timeout=5000)
            time.sleep(0.5)

            for module_name in ["随访基本信息", "患者生存质量", "不良反应记录"]:
                header = self.page.get_by_text(module_name, exact=False).first
                if header.count() == 0:
                    logger.warning(f"未找到模块标题: {module_name}")
                    return False

                text = header.inner_text()
                logger.info(f"模块 '{module_name}' 状态: {text[:40]}")

                if "已完成" in text:
                    logger.info(f"模块 '{module_name}' 已是【已完成】，不符合")
                    return False

            logger.info("三个模块全部【待完成】，符合条件")
            return True

        except Exception as e:
            logger.error(f"检查模块状态异常: {e}")
            return False
