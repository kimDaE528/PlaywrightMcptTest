# CRF 随访表单自动化测试项目

基于 Python + Playwright + pytest 的医疗 CRF 随访表单自动化测试框架。

## 一、环境搭建

### 1. 安装依赖

```bash
cd D:\Environment\pythonWorkspace\PlaywrightMcptTest
pip install -r requirements.txt
playwright install chromium
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`：

```bash
cp .env.example .env
```

`.env` 已配置目标系统：

```ini
BASE_URL=http://192.168.60.19:18081
USERNAME=19157661337
PASSWORD=123456
BROWSER=chromium
HEADLESS=false
```

## 二、项目结构

```
.
├── conftest.py                     # 全局 fixture（浏览器、自动登录、失败截图、日志）
├── requirements.txt                # 依赖清单
├── run_tests.py                    # 运行脚本
├── .env.example                    # 环境变量模板
├── pages/                          # 页面对象模型（PO 模式）
│   ├── base_page.py                # 通用元素操作封装
│   └── crf_followup_page.py        # CRF 随访表单专用封装
├── tests/                          # 测试用例
│   └── test_followup_form.py       # 随访表单填写用例
├── utils/                          # 工具类
│   ├── yaml_reader.py              # YAML 数据读取
│   ├── assertions.py               # 断言封装
│   └── screenshot_helper.py        # 截图工具
├── data/                           # 测试数据
│   └── patients/
│       └── followup_patient_001.yaml  # 随访表单测试数据
├── screenshots/                    # 失败自动截图
├── reports/                        # HTML 测试报告
└── logs/                           # 运行日志
```

## 三、运行用例

### 使用 run_tests.py 脚本

```bash
# 运行全部用例
python run_tests.py --all --headed

# 仅运行随访表单用例
python run_tests.py --module followup_form --headed

# 指定单条用例
python run_tests.py --path tests/test_followup_form.py::TestFollowupForm::test_fill_complete_followup_form --headed
```

### 直接使用 pytest

```bash
# 全部用例
pytest tests/ -v --html=reports/report.html --self-contained-html

# 仅随访表单
pytest tests/test_followup_form.py -v

# 单条用例
pytest tests/test_followup_form.py::TestFollowupForm::test_fill_complete_followup_form -v
```

## 四、核心功能

| 功能 | 说明 |
|------|------|
| 自动登录 | `login_once` fixture 全局登录一次，保存 `storage_state.json` 复用会话 |
| 模块展开 | 自动展开折叠面板（模块一/二/三） |
| 表单填写 | 文本框、单选、多选、日期选择器全覆盖 |
| 失败截图 | `pytest_runtest_makereport` hook 自动截取失败页面 |
| 日志记录 | 运行日志输出至 `logs/` 目录 |
| HTML 报告 | 集成 `pytest-html`，报告位于 `reports/` |
| 数据驱动 | YAML 组织测试数据 |

## 五、维护与扩展

1. **新增模块**：在 `pages/crf_followup_page.py` 添加模块专用方法。
2. **调整选择器**：若前端结构变化，修改 `base_page.py` 中的定位器。
3. **切换环境**：修改 `.env` 中的 `BASE_URL`、`USERNAME`、`PASSWORD`。
4. **清理登录态**：删除 `.auth/storage_state.json` 可强制重新登录。
