# ============================================
# conftest.py —— 只用一个 page，不关闭，避免 JS 内存登录态丢失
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

load_dotenv(override=True)

BASE_DIR = Path(__file__).parent
SCREENSHOT_DIR = BASE_DIR / "screenshots"
REPORT_DIR = BASE_DIR / "reports"
LOG_DIR = BASE_DIR / "logs"

for d in (SCREENSHOT_DIR, REPORT_DIR, LOG_DIR):
    d.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / f"test_{datetime.now():%Y%m%d_%H%M%S}.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page:
            try:
                path = SCREENSHOT_DIR / f"{item.name}_{datetime.now():%Y%m%d_%H%M%S}.png"
                page.screenshot(path=str(path), full_page=True)
                logger.error(f"Screenshot saved: {path}")
            except Exception as e:
                logger.error(f"Screenshot failed: {e}")


# ============================================
# Session 级：只启动一次浏览器，只登录一次，只创建一个 page
# ============================================

@pytest.fixture(scope="session")
def browser_type_name():
    return os.getenv("BROWSER", "chromium").lower()


@pytest.fixture(scope="session")
def browser(browser_type_name):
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
        yield browser
        browser.close()


@pytest.fixture(scope="session")
def page(browser):
    """
    Session 级 page：只创建一次，登录后不关闭。
    所有测试共享同一个 page，避免 JS 内存登录态丢失。
    """
    base_url = os.getenv("BASE_URL", "http://192.168.60.19:18081")
    username = os.getenv("LOGIN_USERNAME", "19157661337")
    password = os.getenv("LOGIN_PASSWORD", "123456")
    patient_page_path = os.getenv("PATIENT_PAGE_PATH", "/lung/user")

    ctx = browser.new_context(
        viewport={"width": 1920, "height": 1080},
        device_scale_factor=1,
    )
    pg = ctx.new_page()

    try:
        logger.info("[session] 开始登录...")

        # 1. 打开首页
        pg.goto(base_url)
        pg.wait_for_load_state("networkidle")
        time.sleep(3)

        # 2. 欢迎页
        enter_btn = pg.locator("button:has-text('进入'), button:has-text('开始')").first
        if enter_btn.is_visible(timeout=3000):
            enter_btn.click()
            time.sleep(2)

        # 3. 等登录表单
        pg.wait_for_selector(
            "input[placeholder*='手机'], input[placeholder*='账号'], input[type='text']",
            timeout=15000,
        )
        time.sleep(1)

        # 4. 填用户名
        username_input = pg.locator(
            "input[placeholder*='手机'], input[placeholder*='账号'], input[type='text']"
        ).first
        username_input.click()
        username_input.fill("")
        username_input.type(username, delay=100)
        logger.info(f"[session] 用户名: {username}")
        time.sleep(1)

        # 5. 填密码
        password_input = pg.locator("input[type='password'], input[placeholder*='密码']").first
        password_input.click()
        password_input.fill("")
        password_input.type(password, delay=100)
        logger.info("[session] 密码已填")
        time.sleep(1)

        # 6. 点登录
        login_btn = pg.locator("button:has-text('登录')").first
        if not login_btn.is_visible(timeout=3000):
            login_btn = pg.locator("button[type='submit']").first
        login_btn.scroll_into_view_if_needed()
        login_btn.click()
        logger.info("[session] 点击登录")

        pg.wait_for_load_state("networkidle")
        time.sleep(3)

        # 7. 检查登录错误
        error = pg.locator(".el-message--error, .ant-message-error")
        if error.is_visible(timeout=2000):
            raise RuntimeError(f"登录失败: {error.inner_text()}")

        if "login" in pg.url.lower():
            raise RuntimeError(f"登录失败: 仍在登录页, url={pg.url}")

        # 8. 导航到患者管理页
        patient_url = base_url.rstrip("/") + patient_page_path
        pg.goto(patient_url)
        pg.wait_for_load_state("networkidle")
        time.sleep(2)

        logger.info(f"[session] 登录成功，已在患者管理页: {patient_url}")

        # 9. 关键：不关闭 pg，yield 出去给测试用
        pg.set_default_timeout(int(os.getenv("DEFAULT_TIMEOUT", "30000")))
        pg.set_default_navigation_timeout(int(os.getenv("NAV_TIMEOUT", "60000")))

        yield pg

    except Exception as e:
        logger.error(f"[session] 登录失败: {e}")
        try:
            pg.screenshot(path=str(SCREENSHOT_DIR / "login_failed.png"), full_page=True)
        except Exception:
            pass
        raise

    finally:
        # Session 结束再关闭
        try:
            pg.close()
        except Exception:
            pass
        try:
            ctx.close()
        except Exception:
            pass


# ============================================
# Function 级：复用同一个 page，确保在每个测试前回到患者管理页
# ============================================

@pytest.fixture(scope="function", autouse=True)
def reset_page(page):
    """
    每个测试函数开始前，确保 page 在患者管理页起始状态。
    如果上一个测试导航到了其他页面，这里恢复回来。
    """
    base_url = os.getenv("BASE_URL", "http://192.168.60.19:18081")
    patient_page_path = os.getenv("PATIENT_PAGE_PATH", "/lung/user")
    patient_url = base_url.rstrip("/") + patient_page_path

    # 如果不在患者管理页，导航回去
    if "/lung/user" not in page.url:
        logger.info(f"[reset] 导航回患者管理页")
        page.goto(patient_url)
        page.wait_for_load_state("networkidle")
        time.sleep(2)

    yield page