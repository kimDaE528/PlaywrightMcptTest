# ============================================
# yaml_reader.py —— YAML 测试数据读取工具
# ============================================
# 职责：
#   提供统一的 YAML 文件加载接口，用于读取 data/patients/ 目录下的
#   患者测试数据。支持按患者 ID 读取完整数据，或按模块读取子集。
# ============================================

import yaml
from pathlib import Path
from typing import Any, Dict, List, Union

# 数据文件根目录：项目根目录下的 data/ 文件夹
BASE_DATA_DIR = Path(__file__).parent.parent / "data"


def load_yaml(file_path: Union[Path, str]) -> Any:
    """
    加载指定路径的 YAML 文件。

    Args:
        file_path: YAML 文件路径（Path 对象或字符串）
    Returns:
        解析后的 Python 对象（通常为 dict / list）
    """
    with open(file_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_patient_data(patient_id: str, module: str = "") -> Dict[str, Any]:
    """
    按患者 ID 读取测试数据。

    文件查找规则：data/patients/{patient_id}.yaml

    Args:
        patient_id: 患者数据文件 ID，如 "patient_001"
        module:     可选，指定模块名称（如 "follow_up_basic_info"）。
                    若提供，仅返回该模块的数据子集。
    Returns:
        患者数据字典，或指定模块的子字典
    """
    path = BASE_DATA_DIR / f"patients/{patient_id}.yaml"
    data = load_yaml(path)
    if module:
        return data.get(module, {})
    return data


def list_patients() -> List[str]:
    """
    列出 data/patients/ 目录下所有患者数据文件的 ID（不含扩展名）。

    Returns:
        患者 ID 字符串列表，如 ["patient_001", "patient_002"]
    """
    patients_dir = BASE_DATA_DIR / "patients"
    if not patients_dir.exists():
        return []
    return [p.stem for p in patients_dir.glob("*.yaml")]
