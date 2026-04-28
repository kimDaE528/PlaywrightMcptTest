#!/usr/bin/env python3
# ============================================
# run_tests.py —— CRF 自动化测试运行脚本
# ============================================
# 职责：
#   提供命令行入口，封装 pytest 调用逻辑，支持多种运行模式：
#     - 运行全部用例（--all）
#     - 按模块运行（--module）
#     - 按患者 ID 过滤（--patient）
#     - 指定具体用例路径（--path）
#   同时支持 headed 模式、浏览器选择、并行执行等参数。
#
# 用法示例：
#     python run_tests.py --all
#     python run_tests.py --module previous_treatment
#     python run_tests.py --patient patient_001
#     python run_tests.py --path tests/test_crf_follow_up.py::TestCRFFollowUp::test_fill_full_crf_form_success
# ============================================

import argparse
import os
import sys
import subprocess
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).parent
# HTML 报告输出目录
REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)


def build_cmd(args) -> list:
    """
    根据命令行参数构建 pytest 执行命令列表。

    基础命令：python -m pytest -v --tb=short
    附加项：
      - HTML 报告（--html）
      - 并行执行（-n，需安装 pytest-xdist）
      - 用例过滤（tests/ 目录、模块文件、-k 关键字、指定路径）

    Args:
        args: argparse 解析后的命名空间对象
    Returns:
        可传递给 subprocess.call 的命令字符串列表
    """
    cmd = [sys.executable, "-m", "pytest", "-v", "--tb=short"]

    # ---------- HTML 报告 ----------
    # 根据运行模式生成报告文件名，如 report_all.html / report_test.html
    report_name = "all" if args.all else (args.module or args.patient or "test")
    html_report = REPORT_DIR / f"report_{report_name}.html"
    cmd += [f"--html={html_report}", "--self-contained-html"]

    # ---------- 并行执行（可选） ----------
    # 若指定 --n 参数，启用 pytest-xdist 多进程并行
    if args.n:
        cmd += ["-n", str(args.n)]

    # ---------- 用例范围分支 ----------
    if args.all:
        # 运行 tests/ 目录下全部用例
        cmd += ["tests/"]
    elif args.module:
        # 按模块名匹配测试文件，如 --module previous_treatment → tests/test_previous_treatment.py
        pattern = f"tests/test_{args.module}.py"
        cmd += [pattern]
    elif args.patient:
        # 按患者 ID 过滤，通过 pytest -k 关键字匹配用例名
        cmd += ["tests/", "-k", args.patient]
    elif args.path:
        # 直接指定用例路径，如 tests/test_xxx.py::TestClass::test_method
        cmd += [args.path]
    else:
        # 默认运行 tests/ 目录下所有用例
        cmd += ["tests/"]

    return cmd


def main():
    """
    主入口函数：解析命令行参数，设置环境变量，调用 pytest 执行测试。
    """
    parser = argparse.ArgumentParser(description="CRF Test Runner")
    parser.add_argument("--all", action="store_true", help="运行全部用例")
    parser.add_argument("--module", type=str, help="按模块运行，如 previous_treatment")
    parser.add_argument("--patient", type=str, help="按患者ID运行，如 patient_001")
    parser.add_argument(
        "--path", type=str,
        help="指定用例路径，如 tests/test_crf_follow_up.py::TestCRFFollowUp::test_fill_full_crf_form_success"
    )
    parser.add_argument("--headed", action="store_true", help="headed 模式运行（浏览器可见）")
    parser.add_argument(
        "--browser", type=str, default="chromium",
        choices=["chromium", "firefox", "webkit"],
        help="指定浏览器类型，默认 chromium"
    )
    parser.add_argument("--n", type=int, default=0, help="pytest-xdist 并行进程数，0 表示不并行")
    args = parser.parse_args()

    # ---------- 环境变量设置 ----------
    env = os.environ.copy()
    if args.headed:
        env["HEADLESS"] = "false"   # 覆盖 .env 中的 HEADLESS 设置，强制显示浏览器窗口
    env["BROWSER"] = args.browser   # 设置目标浏览器类型

    # ---------- 构建并执行命令 ----------
    cmd = build_cmd(args)
    print(f"Running: {' '.join(cmd)}")
    sys.exit(subprocess.call(cmd, cwd=str(BASE_DIR), env=env))


if __name__ == "__main__":
    main()
