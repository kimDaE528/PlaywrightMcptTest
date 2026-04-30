# ============================================
# conftest.py —— pytest 配置文件（测试基础设施）
# ============================================
# 用途说明：
#   1. pytest 启动时会自动加载此文件
#   2. 定义全局 fixture（浏览器、page 对象、登录逻辑）
#   3. 配置日志系统（同时输出到控制台和文件）
#   4. 注册失败自动截图钩子
#   5. 管理浏览器生命周期（session 级别只启动一次）
# ============================================

import os
import sys
import time
import logging
from datetime import datetime
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright, Page
from dotenv import load_dotenv

# 加载 .env 环境变量文件，override=True 表示覆盖系统已存在的同名变量
load_dotenv(override=True)

# 项目根目录
BASE_DIR = Path(__file__).parent
# 截图、报告、日志目录
SCREENSHOT_DIR = BASE_DIR / "screenshots"
REPORT_DIR = BASE_DIR / "reports"
LOG_DIR = BASE_DIR / "logs"

# 创建目录（如果不存在）
for d in (SCREENSHOT_DIR, REPORT_DIR, LOG_DIR):
    d.mkdir(parents=True, exist_ok=True)

# ============================================
# 日志配置
# ============================================
# 同时输出到：
#   1. 控制台（StreamHandler）
#   2. 日志文件（FileHandler），文件名包含时间戳
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / f"test_{datetime.now():%Y%m%d_%H%M%S}.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


# ============================================
# pytest 钩子：测试失败时自动截图
# ============================================
@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    用途：当测试用例失败时，自动截取当前页面截图保存到 screenshots 目录
    
    执行时机：
      - tryfirst=True：优先执行此钩子
      - hookwrapper=True：包裹测试执行过程，可以获取执行结果
      - 只有 report.when == "call" 且 report.failed 时才截图
    """
    outcome = yield  # 执行测试用例
    report = outcome.get_result()  # 获取测试报告
    
    # 只在测试执行阶段（call）且失败时截图
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")  # 从测试用例中获取 page 对象
        if page:
            try:
                # 生成截图文件名：{测试名}_{时间戳}.png
                path = SCREENSHOT_DIR / f"{item.name}_{datetime.now():%Y%m%d_%H%M%S}.png"
                page.screenshot(path=str(path), full_page=True)
                logger.error(f"Screenshot saved: {path}")
            except Exception as e:
                logger.error(f"Screenshot failed: {e}")


# ============================================
# Session 级别 Fixture：整个测试会话只执行一次
# ============================================

@pytest.fixture(scope="session")
def browser_type_name():
    """
    用途：从环境变量读取浏览器类型
    环境变量：BROWSER（默认 chromium，可选 firefox/webkit）
    """
    return os.getenv("BROWSER", "chromium").lower()


@pytest.fixture(scope="session")
def browser(browser_type_name):
    """
    用途：启动浏览器实例（整个测试会话只启动一次）
    
    浏览器配置：
      - headless：无头模式（默认 false，可通过环境变量 HEADLESS=true 开启）
      - args：浏览器启动参数
        * --disable-web-security：禁用跨域限制（方便测试）
        * --window-size=1920,1080：窗口大小
        * --window-position=0,0：窗口位置
        * --force-device-scale-factor=1：强制设备缩放比例
        * --high-dpi-support=1：支持高 DPI
        * --disable-features=UseOzonePlatform：禁用 Ozone 平台（避免 Linux 兼容问题）
      - slow_mo：操作慢动作延迟（毫秒），默认 100ms，方便观察测试过程
    """
    with sync_playwright() as p:
        bt = getattr(p, browser_type_name, p.chromium)
        browser = bt.launch(
            headless=os.getenv("HEADLESS", "false").lower() == "true",
            args=[
                "--disable-web-security",
                "--window-size=1920,1080",
                "--window-position=0,0",
                "--force-device-scale-factor=1",
                "--high-dpi-support=1",
                "--disable-features=UseOzonePlatform",
            ],
            slow_mo=int(os.getenv("SLOW_MO", "100")),
        )
        yield browser  # 返回给测试使用
        browser.close()  # 测试结束后关闭浏览器


@pytest.fixture(scope="session")
def page(browser):
    """
    用途：创建 page 对象并执行登录（整个测试会话只登录一次）
    
    为什么用 session 级别：
      - 避免每个测试都重新登录（节省时间）
      - 保持登录态（JS 内存中的 token 不会丢失）
      - 多个测试共享同一个 page 对象
    
    登录流程：
      1. 打开登录页
      2. 点击"进入"按钮（欢迎页）
      3. 填写用户名
      4. 填写密码
      5. 点击登录按钮
      6. 等待页面加载
      7. 检查是否登录成功（检查错误提示和 URL）
      8. 设置默认超时时间
      9. yield page 给测试使用
    """
    # 从环境变量读取配置
    base_url = os.getenv("BASE_URL", "https://xinda-test.huimeimt.com/login")
    username = os.getenv("LOGIN_USERNAME", "19157661337")
    password = os.getenv("LOGIN_PASSWORD", "123456")
    patient_page_path = os.getenv("PATIENT_PAGE_PATH", "/lung/user")

    # 创建浏览器上下文（独立于其他上下文）
    ctx = browser.new_context(
        viewport={"width": 1920, "height": 1080},  # 视口大小
        device_scale_factor=1,  # 设备缩放比例
    )
    pg = ctx.new_page()  # 创建新页面

    try:
        logger.info("[session] 开始登录...")

        # 1. 打开登录页
        pg.goto(base_url)
        pg.wait_for_load_state("networkidle")
        time.sleep(3)

        # 2. 欢迎页：点击"进入"或"开始"按钮
        enter_btn = pg.locator("button:has-text('进入'), button:has-text('开始')").first
        if enter_btn.is_visible(timeout=3000):
            enter_btn.click()
            time.sleep(2)

        # 3. 等待登录表单加载
        pg.wait_for_selector(
            "input[placeholder*='手机'], input[placeholder*='账号'], input[type='text']",
            timeout=15000,
        )
        time.sleep(1)

        # 4. 填写用户名（使用 type 模拟人工输入）
        username_input = pg.locator(
            "input[placeholder*='手机'], input[placeholder*='账号'], input[type='text']"
        ).first
        username_input.click()
        username_input.fill("")
        username_input.type(username, delay=100)  # delay=100 表示每个字符间隔 100ms
        logger.info(f"[session] 用户名: {username}")
        time.sleep(1)

        # 5. 填写密码
        password_input = pg.locator("input[type='password'], input[placeholder*='密码']").first
        password_input.click()
        password_input.fill("")
        password_input.type(password, delay=100)
        logger.info("[session] 密码已填")
        time.sleep(1)

        # 6. 点击登录按钮
        login_btn = pg.locator("button:has-text('登录')").first
        if not login_btn.is_visible(timeout=3000):
            login_btn = pg.locator("button[type='submit']").first
        login_btn.scroll_into_view_if_needed()
        login_btn.click()
        logger.info("[session] 点击登录")

        pg.wait_for_load_state("networkidle")
        time.sleep(3)

        # 7. 检查登录是否成功
        error = pg.locator(".el-message--error, .ant-message-error")
        if error.is_visible(timeout=2000):
            raise RuntimeError(f"登录失败: {error.inner_text()}")

        if "login" in pg.url.lower():
            raise RuntimeError(f"登录失败: 仍在登录页, url={pg.url}")

        # 8. 登录后默认已在待办列表（包含患者管理页）
        pg.wait_for_load_state("networkidle")
        time.sleep(2)

        logger.info(f"[session] 登录成功，当前页面: {pg.url}")

        # 9. 设置默认超时时间
        pg.set_default_timeout(int(os.getenv("DEFAULT_TIMEOUT", "30000")))
        pg.set_default_navigation_timeout(int(os.getenv("NAV_TIMEOUT", "60000")))

        yield pg  # 返回 page 对象给测试使用

    except Exception as e:
        logger.error(f"[session] 登录失败: {e}")
        try:
            pg.screenshot(path=str(SCREENSHOT_DIR / "login_failed.png"), full_page=True)
        except Exception:
            pass
        raise

    finally:
        # Session 结束时关闭 page 和 context
        try:
            pg.close()
        except Exception:
            pass
        try:
            ctx.close()
        except Exception:
            pass


# ============================================
# Function 级别 Fixture：每个测试函数执行前调用
# ============================================

@pytest.fixture(scope="function", autouse=True)
def reset_page(page):
    """
    用途：确保每个测试开始前都在患者管理页
    
    为什么需要：
      - 上一个测试可能导航到了其他页面
      - 提交表单后页面刷新回到初始位置
      - 需要确保测试从统一的起始状态开始
    
    autouse=True：自动应用到所有测试函数，无需手动声明
    """
    base_url = os.getenv("BASE_URL", "http://192.168.60.19:18081")
    patient_page_path = os.getenv("PATIENT_PAGE_PATH", "/lung/user")
    patient_url = base_url.rstrip("/") + patient_page_path

    # 如果当前不在患者管理页，导航回去
    if "/lung/user" not in page.url:
        logger.info(f"[reset] 导航回患者管理页")
        page.goto(patient_url)
        page.wait_for_load_state("networkidle")
        time.sleep(2)

    yield page
